# Skenario Eksperimen & Perbandingan Model Clustering

Dokumen ini merancang **6 skenario pemodelan *Cluster Analysis* (*Document Clustering & Topic Modeling*)** pada korpus bersih `data/processed/publikasi_penelitian_clean.csv` (hasil dari `notebook/01_data_preparation.ipynb`) agar perbandingan antar-algoritma berjalan secara adil (*apple-to-apple*), terukur, dan siap langsung digunakan sebagai rancangan eksperimen pada `notebook/02_modeling_clustering.ipynb` serta laporan **BAB II, BAB III, dan BAB IV**.

---

## 1. Ringkasan Korpus Masukan & Tujuan Komparasi

Berdasarkan hasil *Data Preparation* pada `data/hasil_publikasi_dosen_final.csv`:
- **Korpus modeling**: Artikel **Penelitian** unik lintas-dosen setelah deduplikasi *co-authorship* dan pembersihan anomali disambiguasi biomedis (`~1.060+` artikel penelitian dari 30 dosen Prodi Sistem Informasi UPN "Veteran" Jawa Timur).
- **Karakteristik teks**: Teks pendek (*short text* — hanya kolom `judul_clean`, rata-rata ~7 token bersih per artikel), bersifat dwibahasa (Indonesia–Inggris yang telah dinormalisasi istilah kuncinya), dan kaya terminologi metode/teknologi SI.
- **Tujuan komparasi skenario**: Menentukan kombinasi **representasi fitur teks + algoritma clustering/topic modeling + jumlah klaster ($K$)** terbaik yang:
  1. Menghasilkan klaster dengan **koherensi makna topik tertinggi** dan **tumpang tindih rendah**,
  2. Memiliki **distribusi ukuran klaster yang sehat** (tidak menumpuk di satu klaster raksasa), dan
  3. **Paling akurat & cepat** ketika dipakai di aplikasi **Streamlit** untuk mencocokkan rencana judul skripsi mahasiswa ke daftar artikel referensi dosen.

---

## 2. Alur Komparasi 6 Skenario Pemodelan

```mermaid
flowchart TD
    A["Korpus Bersih: publikasi_penelitian_clean.csv (judul_clean)"] --> B1["Representasi 1: TF-IDF L2 (1-2 gram)"]
    A --> B2["Representasi 2: Bag-of-Words / Count (1-2 gram)"]
    A --> B3["Representasi 3: Multilingual SBERT Embedding (384-d)"]

    B1 --> S1["Skenario 1: TF-IDF + K-Means (Baseline Hard Clustering)"]
    B1 --> R1["Reduksi Dimensi: TruncatedSVD (LSA) + L2 Norm"]
    R1 --> S2["Skenario 2: TF-IDF + LSA + K-Means"]
    R1 --> S3["Skenario 3: TF-IDF + LSA + Agglomerative (Hierarchical)"]
    B1 --> S5["Skenario 5: TF-IDF + NMF (Algebraic Topic Modeling)"]

    B2 --> S4["Skenario 4: BoW + LDA (Probabilistic Topic Modeling)"]

    B3 --> R2["Reduksi Dimensi: UMAP (Cosine)"]
    R2 --> S6["Skenario 6: Multilingual SBERT + UMAP + K-Means / HDBSCAN"]

    S1 --> E["Evaluasi Seragam: Topic Coherence (Cv), Topic Diversity, Silhouette, DBI, Cluster Balance, & Uji Query Mahasiswa"]
    S2 --> E
    S3 --> E
    S4 --> E
    S5 --> E
    S6 --> E
    E --> F["Pemilihan Model Terbaik untuk BAB III-IV & Deployment Streamlit"]
```

---

## 3. Ringkasan Tabel Perbandingan 6 Skenario

| Kode | Nama Skenario | Representasi Fitur | Reduksi Dimensi | Algoritma | Sifat Klaster | Rentang Eksperimen |
|---|---|---|---|---|---|---|
| **S1** | *Baseline Lexical Hard Clustering* | TF-IDF L2 (`1-2 gram`) | Tidak ada | **K-Means** (`k-means++`) | *Hard Clustering* | $K \in \{5, 6, 7, 8, 9, 10, 12\}$ |
| **S2** | *LSA-Enhanced Hard Clustering* | TF-IDF L2 (`1-2 gram`) | **TruncatedSVD (LSA)** + L2 | **K-Means** (`k-means++`) | *Hard Clustering* | $K \in \{5..12\}$, `n_comp` $\in \{30, 50, 100\}$ |
| **S3** | *Hierarchical Document Clustering* | TF-IDF L2 (`1-2 gram`) | **TruncatedSVD (LSA)** + L2 | **Agglomerative Clustering** | *Hard + Hierarki* | $K \in \{5..12\}$, `linkage` $\in \{\text{ward}, \text{average}\}$ |
| **S4** | *Probabilistic Topic Modeling* | Bag-of-Words / Count (`1-2 gram`) | Tidak ada | **LDA** (*Latent Dirichlet Allocation*) | *Soft / Probabilistic* | $K \in \{5..12\}$, tuning prior $\alpha, \beta$ |
| **S5** | *Algebraic Topic Modeling* | TF-IDF L2 (`1-2 gram`) | Tidak ada (faktorisasi langsung) | **NMF** (*Non-Negative Matrix Factorization*) | *Soft / Matrix Factor* | $K \in \{5..12\}$, `beta_loss` $\in \{\text{frobenius}, \text{kl}\}$ |
| **S6** | *Semantic Embedding Clustering (Advanced)* | **Multilingual SBERT** (`paraphrase-multilingual-MiniLM-L12-v2`) | **UMAP** (metric=`cosine`) | **K-Means (S6A)** & **HDBSCAN (S6B)** | *Semantic Hard / Density* | S6A: $K \in \{5..12\}$; S6B: `min_cluster_size` $\in \{15, 25, 35, 50\}$ |

---

## 4. Bedah Detail Masing-Masing Skenario

### Skenario 1 (S1): TF-IDF + K-Means *(Baseline)*
- **Tujuan Skenario**: Menjadi tolok ukur dasar (*baseline*) seberapa baik pengelompokan artikel bekerja langsung di atas ruang vektor TF-IDF tanpa reduksi dimensi maupun pemodelan topik.
- **Konfigurasi Utama**:
  - `TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.85, sublinear_tf=True, norm="l2")`
  - `KMeans(n_clusters=K, init="k-means++", n_init=20, max_iter=300, random_state=42)`
- **Kelebihan yang Diharapkan**: Sangat cepat, deterministik dengan *seed* tetap, mudah menjelaskan rumus *centroid*, dan inferensi judul baru mahasiswa sangat ringan (`kmeans.predict`).
- **Kelemahan / Hipotesis yang Diuji**: Karena matriks TF-IDF judul pendek sangat jarang (*sparsity* > 98%), jarak antar dokumen cenderung seragam sehingga nilai *Silhouette Score* biasanya rendah dan rawan memunculkan 1 klaster "keranjang sampah" yang menampung judul-judul tanpa irisan kata persis.

---

### Skenario 2 (S2): TF-IDF + TruncatedSVD (LSA) + K-Means
- **Tujuan Skenario**: Menguji apakah reduksi dimensi **LSA (*Latent Semantic Analysis*)** mampu mengatasi kelemahan *sparsity* pada S1 dan menangkap keterkaitan kata yang muncul dalam konteks serupa (mis. `flutter` dengan `android`, `cobit` dengan `it_governance`).
- **Konfigurasi Utama**:
  - `TF-IDF` → `TruncatedSVD(n_components=50, random_state=42)` (uji juga `30` dan `100`, cek *cumulative explained variance*) → `Normalizer(norm="l2", copy=False)` → `KMeans(init="k-means++", n_init=20)`.
- **Kelebihan yang Diharapkan**: Pemisahan geometris klaster (*Silhouette* & *Davies-Bouldin*) meningkat drastis dibanding S1 karena *noise* dimensi rendah dibuang dan sinonim kontekstual dipadatkan.
- **Kelemahan / Hipotesis yang Diuji**: Komponen SVD bisa bernilai negatif sehingga makna kata kunci tiap klaster tidak bisa dibaca langsung dari komponen SVD, melainkan diekstrak ulang menggunakan **c-TF-IDF** (TF-IDF berbasis gabungan dokumen per klaster).

---

### Skenario 3 (S3): TF-IDF + TruncatedSVD (LSA) + Agglomerative Hierarchical Clustering
- **Tujuan Skenario**: Membandingkan *partitional clustering* (K-Means pada S2) melawan *hierarchical clustering* (*bottom-up*) yang tidak bergantung pada titik awal acak *centroid*.
- **Konfigurasi Utama**:
  - Menggunakan ruang LSA L2-normalized yang sama dengan S2.
  - Uji 2 variasi *linkage*:
    - **S3A**: `AgglomerativeClustering(n_clusters=K, metric="euclidean", linkage="ward")` *(pada vektor L2-norm)*
    - **S3B**: `AgglomerativeClustering(n_clusters=K, metric="cosine", linkage="average")`
- **Kelebihan yang Diharapkan**: Menghasilkan **Dendrogram** yang sangat informatif untuk BAB III & IV—dapat memperlihatkan bagaimana klaster-klaster spesifik (mis. *UI/UX* dan *Rancang Bangun*, atau *Audit COBIT* dan *Adopsi UTAUT*) bergabung menjadi dua cabang besar yang mencerminkan **Lab SOLUSI** dan **Lab MSI**.
- **Kelemahan / Hipotesis yang Diuji**: `AgglomerativeClustering` tidak memiliki metode `.predict()` bawaan untuk teks baru; sehingga untuk pencocokan judul mahasiswa di Streamlit, perlu dihitung **centroid klaster** dari rata-rata vektor anggotanya (*Nearest Centroid Cosine Similarity*).

---

### Skenario 4 (S4): Bag-of-Words + LDA (*Latent Dirichlet Allocation*)
- **Tujuan Skenario**: Menguji pendekatan **Probabilistic Topic Modeling** klasik di mana setiap judul artikel dimodelkan sebagai campuran probabilitas beberapa topik laten (*soft clustering*).
- **Konfigurasi Utama**:
  - **Wajib pakai matriks hitungan diskrit**: `CountVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.85)`.
  - `LatentDirichletAllocation(n_components=K, learning_method="batch", max_iter=30, random_state=42)` (atau `gensim.models.LdaModel`), dengan pengujian variasi prior `doc_topic_prior` ($\alpha$) untuk teks pendek (mis. `0.1` vs default `1/K`).
  - Penetapan klaster dominan: $k^* = \arg\max_k \theta_{d,k}$.
- **Kelebihan yang Diharapkan**: Mampu menampilkan persentase campuran topik untuk artikel multidisiplin (contoh: 60% *Testing* + 40% *Manajemen Proyek*), serta bisa langsung melakukan `.transform()` pada rencana judul baru mahasiswa.
- **Kelemahan / Hipotesis yang Diuji**: Secara teoritis, LDA dirancang untuk dokumen panjang (seperti abstrak/artikel penuh). Pada korpus **judul pendek** (~7 token), LDA sering menghasilkan *Topic Coherence* lebih rendah dibanding NMF karena sinyal *co-occurrence* dalam satu dokumen tipis. Temuan perbandingan ini menjadi bahan pembahasan BAB IV yang sangat kuat.

---

### Skenario 5 (S5): TF-IDF + NMF (*Non-Negative Matrix Factorization*)
- **Tujuan Skenario**: Menguji pendekatan **Algebraic Topic Modeling** berbasis faktorisasi matriks non-negatif di atas bobot TF-IDF, yang secara literatur sangat kuat untuk korpus teks pendek dan istilah teknis spesifik.
- **Konfigurasi Utama**:
  - Menggunakan matriks `TF-IDF L2` yang sama dengan S1.
  - Uji 2 fungsi galat (*beta loss*):
    - **S5A**: `NMF(n_components=K, init="nndsvd", solver="cd", beta_loss="frobenius", max_iter=400, random_state=42)`
    - **S5B**: `NMF(n_components=K, init="nndsvda", solver="mu", beta_loss="kullback-leibler", max_iter=400, random_state=42)`
  - Matriks $H$ langsung memberikan bobot *top terms* tiap topik, matriks $W$ memberikan bobot *soft assignment* tiap artikel ke seluruh topik, dan $\arg\max_k W_{d,k}$ menetapkan klaster dominan.
- **Kelebihan yang Diharapkan**: Topik jauh lebih tajam, bersih, dan konsisten (inisialisasi NNDSVD bersifat deterministik), *Topic Coherence ($C_v$)* dan *Topic Diversity* cenderung tinggi pada korpus judul pendek, serta langsung mendukung `.transform()` cepat di Streamlit tanpa butuh GPU/model besar.
- **Kelemahan / Hipotesis yang Diuji**: Masih berbasis pencocokan leksikal (*bag-of-n-grams*); jika mahasiswa mengetik kata sinonim yang belum masuk kamus normalisasi dan tidak pernah muncul di korpus, bobotnya bisa lemah.

---

### Skenario 6 (S6): Multilingual Sentence-BERT + UMAP + K-Means / HDBSCAN *(Advanced / BERTopic-Style)*
- **Tujuan Skenario**: Menguji pendekatan *clustering* semantik modern berbasis **Transformer Embedding dwibahasa** agar komputer memahami kedekatan makna antar-kalimat Indonesia dan Inggris tanpa hanya mengandalkan kesamaan ejaan kata.
- **Konfigurasi Utama**:
  - **Embedding**: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensi, mendukung Bahasa Indonesia & Inggris; dijalankan pada `Judul` yang dibersihkan ringan agar struktur kalimat tetap utuh untuk *transformer*).
  - **Reduksi Dimensi**: `UMAP(n_neighbors=15, n_components=5, metric="cosine", random_state=42)` untuk pemodelan, dan `n_components=2` khusus untuk visualisasi peta 2D di Streamlit.
  - **Dua sub-skenario algoritma**:
    - **S6A (SBERT + UMAP + K-Means)**: Jumlah klaster $K \in \{5..12\}$ disamakan dengan S1–S5 agar perbandingan *apple-to-apple* dan seluruh artikel mendapat klaster.
    - **S6B (SBERT + UMAP + HDBSCAN)**: Menemukan jumlah klaster secara otomatis berdasarkan kepadatan (*density-based*) sekaligus memisahkan judul-judul anomali/non-inti sebagai *outlier* (`label = -1`), lalu mengekstrak nama topik dengan **c-TF-IDF** (arsitektur inti **BERTopic**).
- **Kelebihan yang Diharapkan**: Paling kuat menangkap kedekatan makna lintas bahasa dan kosakata baru saat mahasiswa mengetik rencana judul bebas di Streamlit!
- **Kelemahan / Hipotesis yang Diuji**: Membutuhkan paket tambahan (`sentence-transformers`, `umap-learn`, `hdbscan`) dan ukuran model lebih besar saat deploy ke Streamlit Cloud; selain itu pada **S6B (HDBSCAN)** perlu dipantau agar persentase *outlier* (`-1`) tidak terlalu tinggi (ideal < 15–20%).

---

## 5. Protokol Evaluasi Adil (*Fair Comparison Protocol*)

Agar perbandingan antara S1 sampai S6 **valid secara ilmiah dan tidak menyesatkan**, seluruh skenario dievaluasi menggunakan **4 kelompok metrik**:

### 5.1 Metrik Kualitas Makna Topik *(Paling Adil Lintas-Representasi)*
Karena tiap skenario memakai ruang vektor berbeda (TF-IDF, LSA, BoW, SBERT/UMAP), kita mengekstrak **Top-10 kata penciri** setiap klaster secara seragam menggunakan **c-TF-IDF** (untuk S1, S2, S3, S6) dan matriks bobot topik (untuk S4, S5), lalu mengukur:
1. **Topic Coherence ($C_v$ / NPMI)** terhadap korpus token `judul_clean` yang sama persis → makin tinggi makin bermakna dan nyambung kata-kata dalam satu klaster.
2. **Topic Diversity ($TD$)** = rasio jumlah kata unik terhadap total $K \times 10$ kata teratas:

   $$TD = \frac{\left|\bigcup_{k=1}^{K} \text{Top10}(k)\right|}{K \times 10}$$

   Nilai mendekati `1.0` menandakan setiap klaster benar-benar unik dan tidak kembar topiknya.

### 5.2 Metrik Pemisahan Geometris Klaster
1. **Silhouette Score (Cosine)** — dihitung pada **dua ruang** agar adil dan anti-bias:
   - *Native-space Silhouette* (pada ruang fitur masing-masing model), **dan**
   - *Common-space Silhouette* (pada ruang TF-IDF L2 bersama) — **penting** karena reduksi dimensi non-linear seperti UMAP secara alami melambungkan *native Silhouette* sehingga tidak adil bila dibandingkan langsung dengan TF-IDF mentah!
2. **Davies-Bouldin Index (DBI)** *(makin rendah makin baik)* dan **Calinski-Harabasz Index (CH)** *(makin tinggi makin baik)*.

### 5.3 Metrik Kesehatan & Keseimbangan Klaster
1. **Cluster Balance Ratio** (perbandingan ukuran klaster terbesar terhadap rata-rata / *entropy* distribusi klaster) — memastikan tidak ada 1 klaster raksasa yang menelan mayoritas data.
2. **Outlier Ratio** (khusus S6B HDBSCAN) — memastikan terlalu banyak artikel tidak terbuang sebagai noise `-1`.

### 5.4 Uji Kualitatif & Simulasi Pencocokan Judul Skripsi *(Domain & Application Check)*
Untuk 2–3 model kandidat teratas, lakukan uji langsung menggunakan **5–8 contoh rencana judul skripsi nyata mahasiswa Prodi SI** (mencakup bidang *UI/UX*, *Audit COBIT*, *Adopsi UTAUT*, *Data Mining/Sentimen*, *Rancang Bangun Web/Mobile*, dan *SPK*):
- Apakah klaster yang diprediksi masuk akal?
- Apakah **Top-5 artikel publikasi dosen** yang keluar benar-benar relevan sebagai referensi mahasiswa?
- Berapa waktu komputasi (*training time* & *inference time*) untuk dijalankan di **Streamlit**?

---

## 6. Template Matriks Hasil Perbandingan (Siap Dipakai di BAB III Laporan)

Setelah `notebook/02_modeling_clustering.ipynb` dijalankan, seluruh skenario dirangkum ke dalam satu tabel evaluasi utama berikut:

| Skenario | Model | $K$ Optimal | Coherence ($C_v$) ↑ | Topic Diversity ↑ | Silhouette (Native) ↑ | Silhouette (Common TF-IDF) ↑ | DBI ↓ | Ukuran Min–Max Klaster | Waktu Fit (detik) | Catatan Interpretasi |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1** | TF-IDF + K-Means | *(diisi hasil)* | | | | | | | | Baseline leksikal |
| **S2** | TF-IDF + LSA + K-Means | *(diisi hasil)* | | | | | | | | Efek reduksi dimensi LSA |
| **S3** | TF-IDF + LSA + Agglomerative | *(diisi hasil)* | | | | | | | | Hierarki + Dendrogram |
| **S4** | BoW + LDA | *(diisi hasil)* | | | | | | | | Soft probabilistic topic |
| **S5** | TF-IDF + NMF | *(diisi hasil)* | | | | | | | | Soft algebraic topic |
| **S6A** | Multilingual SBERT + UMAP + K-Means | *(diisi hasil)* | | | | | | | | Semantik dwibahasa (K tetap) |
| **S6B** | Multilingual SBERT + UMAP + HDBSCAN | *(otomatis)* | | | | | | | | Density-based + deteksi outlier |

> **Catatan Strategis Deployment Streamlit:**
> - Bila **S5 (TF-IDF + NMF)** atau **S2 (TF-IDF + LSA + K-Means)** unggul atau setara dengan S6 pada uji *Coherence* & *Query Matching*, maka sangat ideal untuk *deployment* **Streamlit Community Cloud** karena super ringan (hanya butuh `scikit-learn`, tanpa mengunduh bobot *deep learning* ratusan MB).
> - Bila **S6 (Multilingual SBERT)** jauh lebih unggul pada uji pencocokan judul dwibahasa mahasiswa, model *embedding* dapat digunakan (dengan *caching* `@st.cache_resource` di Streamlit) sekaligus menjadi nilai kompleksitas tertinggi pada rubrik penilaian FP.
