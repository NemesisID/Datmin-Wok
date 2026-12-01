# Analisis Kesesuaian Metode Data Mining — Sistem Rekomendasi Dosen Pembimbing Skripsi

Dokumen ini mengevaluasi proyek **Sistem Rekomendasi Dosen Pembimbing Skripsi** (Prodi Sistem Informasi UPN Veteran Jawa Timur) terhadap ketentuan **Final Project Data Mining** (`Panduan Final Project Data Mining [UPDATED].pdf`), menentukan task Data Mining yang paling cocok (**Klasifikasi**, **Clustering**, atau **Association Rules**), menjelaskan ulang masing-masing metode, serta memaparkan ide konkret beserta alur pengerjaannya.

---

## 1. Hasil Pengecekan (Audit) Proyek Saat Ini

### 1.1 Gambaran Sistem yang Sudah Ada
Berdasarkan pemeriksaan kode di `app/`, `seeds/`, dan `docs/`:

| Komponen | Kondisi Saat Ini | Lokasi Kode / File |
|---|---|---|
| Sumber data publikasi | OpenAlex API (spike 10 dosen menghasilkan **408 publikasi 3 tahun terakhir**, **100% memiliki abstrak**) + ekspor Google Scholar (CSV/BibTeX) | `app/providers/openalex.py`, `docs/openalex-spike.md`, `scripts/spike_openalex.py` |
| Sumber data skripsi | Impor CSV/XLSX riwayat skripsi (judul, pembimbing 1 & 2, tahun lulus, topik opsional) | `app/thesis_import.py`, `seeds/theses.example.csv` |
| Taksonomi domain | **20 topik utama** + **3 sub-topik** di bawah Data Mining, terbagi ke 2 lab (**SOLUSI** dan **MSI**), ~166 kata kunci | `seeds/taxonomy.yaml`, `Topik Skripsi Solusi dan MSI.md` |
| Pembersihan / Deduplikasi | Normalisasi DOI, ID OpenAlex/Scholar, hash judul bebas stopword, dan fuzzy matching (`rapidfuzz` ≥ 0,90) | `app/dedupe.py` |
| Pelabelan topik | **Rule-based keyword matching** (`confidence = m / (m + 2)`) + LLM opsional untuk kasus ambigu | `app/classify.py`, `app/llm.py` |
| Rekomendasi dosen | **Heuristic scoring saat query** (recency exponential decay + shrinkage `strength / (strength + 2)` + coverage + SQLite FTS5) | `app/recommend.py`, `app/fts.py` |
| Evaluasi | Precision, Recall, Micro-F1, dan Macro-F1 terhadap golden set manual | `app/evaluation.py`, `scripts/evaluate_classifier.py` |
| Antarmuka web | FastAPI + Jinja2 + SQLite (bukan Streamlit) | `app/main.py`, `templates/` |

### 1.2 Kekuatan untuk Final Project Data Mining
1. **Studi kasus nyata dan bermakna**: Membantu mahasiswa memilih dosen pembimbing skripsi berdasarkan bukti publikasi ilmiah dan rekam jejak bimbingan.
2. **Dataset memenuhi syarat sumber ilmiah (Ketentuan A.3)**: Data berasal dari portal ilmiah terbuka **OpenAlex API** (dan dapat dilengkapi data skripsi nyata prodi), bukan data dummy/sintetis atau forum tidak jelas.
3. **Kaya fitur gabungan (teks tidak terstruktur + metadata terstruktur)**: Judul, abstrak (bilingual ID/EN), venue/jurnal, tahun terbit, jumlah sitasi, daftar penulis (*authorships*), serta riwayat bimbingan.

### 1.3 Catatan Kritis (Gap) terhadap Panduan Final Project
Jika proyek ini diajukan apa adanya sebagai **Final Project Data Mining**, ada **3 gap penting** yang wajib diperbaiki terlebih dahulu:

1. **Belum menggunakan algoritma pemodelan Data Mining sejati**:
   - `app/classify.py` saat ini masih **berbasis aturan kata kunci (*rule-based*)**, bukan algoritma pembelajaran Data Mining (*Supervised Classification*, *Cluster Analysis*, atau *Association Rule Mining*).
   - `app/recommend.py` memakai rumus pembobotan heuristik (*information retrieval / scoring*), bukan hasil induksi model dari data.
   - Pada rubrik penilaian FP, **Modeling (15%)** dan **Evaluation/Validation (10%)** menilai ketepatan pemilihan algoritma, proses eksperimen/validasi, serta ketiadaan *data leakage*.
2. **Dataset mentah (`CSV`/`JSON`) sebelum Data Preparation belum dipisahkan**:
   - Ketentuan A.4 dan B.2 mewajibkan pengumpulan **dataset mentah** sebelum pembersihan/deduplikasi agar tahapan *Data Understanding* dan *Data Preparation* (total bobot 30%) benar-benar dapat ditelusuri di kode Python.
   - Saat ini data langsung masuk ke SQLite setelah diproses oleh `app/sync.py` dan `app/dedupe.py`. Perlu skrip ekstraksi data mentah (mis. seluruh dosen Prodi SI dari OpenAlex API + data skripsi mentah) disimpan ke file `CSV`/`JSON` terlebih dahulu.
3. **Visualisasi wajib menggunakan Streamlit (bobot 10%)**:
   - Aplikasi utama saat ini dibangun dengan FastAPI + Jinja2 (seperti dicatat di `Teknik dan Alur Sistem.md`, aplikasi FastAPI + SQLite ini memang tidak cocok dideploy langsung ke Streamlit Community Cloud).
   - Untuk memenuhi luaran FP, perlu dibuat **aplikasi Streamlit terpisah** (`streamlit_app.py`) khusus untuk menampilkan **EDA**, **hasil evaluasi model**, dan **demo interaktif hasil rekomendasi/analisis** dengan membaca dataset + file model terlatih (`.joblib`/`.pkl`), sehingga bisa dideploy dengan mudah ke Streamlit Community Cloud.

---

## 2. Lebih Cocok Mengarah ke Mana? (Perbandingan 3 Task)

Sesuai panduan, hanya ada 3 task yang diperbolehkan: **Klasifikasi**, **Cluster Analysis**, dan **Association Rules Analysis**. Berikut perbandingan objektifnya terhadap karakteristik data dan masalah proyek ini:

| Aspek Penilaian | Klasifikasi (*Classification*) | Clustering (*Cluster Analysis*) | Asosiasi (*Association Rules*) |
|---|---|---|---|
| **Kesesuaian dengan masalah rekomendasi dosen** | **Sangat Tinggi (★★★★★)** — Langsung memetakan teks judul/abstrak ke topik, lab, atau probabilitas dosen pembimbing (*Top-K*) | **Tinggi (★★★★☆)** — Mengelompokkan publikasi/skripsi menjadi klaster kepakaran alami, lalu memetakan profil dosen ke tiap klaster | **Sedang (★★★☆☆)** — Lebih cocok menemukan pola kemunculan bersama (*co-occurrence*), kurang fleksibel untuk input teks judul baru yang bebas |
| **Kebutuhan label ground-truth** | Wajib punya target kelas (`y`). **Aman tanpa pelabelan manual** jika target = *Dosen Pembimbing/Penulis* atau *Lab Dosen*; **butuh pelabelan manual/resmi** jika target = *20 Topik* | **Tidak butuh label** (*unsupervised*). Sangat ideal untuk data mentah OpenAlex yang tidak memiliki label topik prodi | **Tidak butuh label**, tetapi perlu transformasi teks menjadi item diskrit (topik/keyword/metode/dosen) |
| **Risiko metodologis** | Rawan **circular labeling / data leakage** jika label diambil dari `app/classify.py` (rule-based) lalu dilatih ulang. Juga rawan kebocoran *co-author* (paper yang sama muncul di train dan test) | Pemilihan jumlah klaster ($k$) bisa subjektif; teks pendek (hanya judul) dapat menghasilkan klaster kurang tajam dibanding judul + abstrak | Teks mentah terlalu *sparse* (banyak kata unik); `min_support` terlalu tinggi → aturan kosong, terlalu rendah → ledakan aturan sepele |
| **Kualitas evaluasi di laporan** | Sangat kuat & jelas: Confusion Matrix, Precision, Recall, Macro/Micro F1, ROC-AUC, dan **Top-K Accuracy / MRR** | Kuat & visual: Elbow Method, Silhouette Score, Davies-Bouldin Index, Calinski-Harabasz, + interpretasi kata dominan per klaster | Jelas dengan Support, Confidence, Lift, Conviction + analisis jaringan aturan (*rule graph*) |
| **Daya tarik visualisasi Streamlit** | Tinggi: EDA korpus, Confusion Matrix interaktif, distribusi kelas, fitur penting (*top words* per kelas), & **form input judul skripsi → Top-K rekomendasi dosen** | Sangat Tinggi: EDA, plot 2D PCA/UMAP klaster interaktif, Silhouette plot, WordCloud/Top Terms per klaster, Heatmap *Dosen × Klaster*, & pencocokan judul ke klaster | Menarik untuk eksplorasi: Scatter plot Support vs Confidence vs Lift, tabel filter aturan interaktif, graf jaringan topik-dosen |
| **Rekomendasi** | **PILIHAN UTAMA #1** (jika target = Prediksi Dosen / Lab / Topik berlabel asli) | **PILIHAN UTAMA #2 / ALTERNATIF TERBAIK** (jika fokus korpus OpenAlex tanpa label manual) | **PILIHAN #3** (jika rumusan masalah difokuskan ke pemetaan pola topik–metode–kolaborasi) |

### Kesimpulan Penentuan Arah

1. **Paling cocok secara keseluruhan: KLASIFIKASI** — karena tujuan utama proyek adalah **memetakan masukan teks (judul/abstrak) ke kategori kepakaran (topik/lab) atau langsung ke kandidat dosen pembimbing**.
   - **Kunci agar tidak salah metodologi**: Jangan melatih model klasifikasi memakai label hasil rule-based `app/classify.py` (karena model hanya akan meniru aturan kata kunci). Gunakan **label alami/asli**, yaitu:
     - **Prediksi Dosen Pembimbing / Penulis (`Top-K Classification`)** — 100% ground truth alami dari penulis paper OpenAlex & pembimbing skripsi asli, tanpa perlu melabeli manual!
     - Atau **Prediksi Lab (`SOLUSI` vs `MSI`)** berdasarkan pemetaan resmi lab tiap dosen / arsip skripsi prodi.
     - Atau **Klasifikasi Multi-Label Topik** apabila kelompok benar-benar memiliki **data skripsi asli yang sudah punya kolom topik resmi** atau **golden set berlabel manual yang terverifikasi**.
2. **Sangat cocok sebagai alternatif utama: CLUSTERING** — jika kelompok hanya mengambil **data mentah OpenAlex (ratusan–ribuan publikasi)** tanpa label topik manual, dan ingin **menemukan peta klaster kepakaran riset dosen secara objektif berbasis data** (*data-driven*), bukan memaksakan kata kunci manual. Hasil klaster tetap dapat dipakai untuk merekomendasikan dosen pembimbing!
3. **Asosiasi (Association Rules)** sebaiknya dipilih **hanya jika** rumusan masalah kelompok memang diarahkan untuk **menggali pola hubungan** (misal: *"Bagaimana pola asosiasi antara topik, metode penelitian, dan kolaborasi dosen pembimbing/penulis di Prodi SI?"*), bukan semata-mata menerima teks bebas baru dari mahasiswa.

---

## 3. Penjelasan Ulang Masing-Masing Metode Data Mining

### 3.1 Klasifikasi (*Classification* — Supervised Learning)
**Konsep Dasar:**
Klasifikasi adalah teknik *supervised learning* yang mempelajari pola pemetaan dari fitur masukan ($X$) ke label kelas diskrit yang sudah diketahui ($y$) pada data latih (*training set*), lalu menggunakan pola tersebut untuk memprediksi kelas pada data baru yang belum pernah dilihat (*testing set* / input mahasiswa).

**Bagaimana diterapkan pada proyek ini?**
- **Input ($X$)**: Teks tidak terstruktur (gabungan `title + abstract + venue` pada publikasi, atau `judul` pada skripsi) yang diubah menjadi representasi numerik menggunakan **TF-IDF (*Term Frequency–Inverse Document Frequency*)** dengan unigram & bigram (1–2 kata).
- **Target ($y$)**:
  - *Multi-class*: Kelas `Nama Dosen` (atau `Lab: SOLUSI vs MSI`, atau 1 topik utama).
  - *Multi-label*: Satu paper bisa memiliki lebih dari 1 topik sekaligus (contoh: `Rancang Bangun Aplikasi` + `UI/UX`).
- **Algoritma yang tepat untuk data teks**:
  - **Multinomial Naive Bayes (MNB)**: Sangat cepat, klasik, kuat untuk baseline klasifikasi teks berdimensi tinggi.
  - **Logistic Regression** (dengan `class_weight='balanced'`): Memberikan probabilitas terkalibrasi (`predict_proba`) sehingga sangat cocok untuk meranking **Top-K dosen pembimbing**.
  - **Linear Support Vector Machine (`LinearSVC` + `CalibratedClassifierCV`)**: Umumnya meraih performa tertinggi untuk representasi teks TF-IDF berdimensi tinggi dan *sparse*.
  - **Random Forest / Complement Naive Bayes**: Pembanding non-linear dan tahan terhadap ketidakseimbangan kelas (*imbalanced classes*).
  - Untuk *multi-label*: Gunakan pembungkus **One-vs-Rest (`OneVsRestClassifier`)** atau **Classifier Chains**.
- **Metrik Evaluasi**:
  - *Accuracy*, *Precision*, *Recall*, **Macro-F1** (penting saat jumlah paper antar dosen/topik tidak seimbang), **Micro-F1**, *Confusion Matrix*.
  - Khusus rekomendasi dosen: **Top-3 Accuracy / Top-5 Accuracy** dan **MRR (*Mean Reciprocal Rank*)** — mengukur apakah dosen yang sebenarnya berada di peringkat 3 atau 5 teratas hasil rekomendasi!

---

### 3.2 Cluster Analysis (*Clustering* — Unsupervised Learning)
**Konsep Dasar:**
Clustering adalah teknik *unsupervised learning* yang mengelompokkan objek-objek data ke dalam beberapa kelompok (*cluster*) tanpa label target sebelumnya, sehingga objek di dalam satu klaster memiliki **kemiripan tinggi** (*high intra-cluster similarity*) dan objek antar klaster memiliki **perbedaan tinggi** (*low inter-cluster similarity*).

**Bagaimana diterapkan pada proyek ini?**
- **Objek yang diklasterisasi**: Dokumen publikasi/skripsi dosen (ratusan hingga ribuan baris) — jauh lebih kuat daripada mengklasterisasi 10–25 baris nama dosen saja.
- **Representasi Fitur**:
  1. Teks `title + abstract` → **TF-IDF** → reduksi dimensi dengan **TruncatedSVD (LSA / Latent Semantic Analysis)** + normalisasi L2 (sehingga jarak Euclidean setara dengan jarak Cosine), **atau**
  2. Menggunakan *multilingual sentence embeddings* (karena abstrak OpenAlex berisi campuran Bahasa Indonesia dan Bahasa Inggris).
- **Algoritma yang tepat**:
  - **K-Means (dengan fitur L2-normalized / Spherical K-Means)**: Cepat, mudah dijelaskan, memiliki centroid eksplisit sehingga judul skripsi baru dari mahasiswa mudah dihitung jaraknya ke tiap klaster.
  - **Agglomerative Hierarchical Clustering (Cosine/Ward)**: Menghasilkan **Dendrogram** yang sangat bagus untuk memperlihatkan hierarki rumpun topik (mirip hierarki Lab → Topik → Sub-topik).
  - **HDBSCAN / DBSCAN**: Mampu menemukan klaster dengan ukuran tidak seragam dan otomatis memisahkan paper di luar bidang inti sebagai *noise/outlier* (topik minor atau pengabdian masyarakat non-inti).
- **Metrik Evaluasi**:
  - **Kuantitatif (Internal Validation)**: *Silhouette Score* (makin mendekati 1 makin baik), *Davies-Bouldin Index* (makin kecil makin baik), *Calinski-Harabasz Index* (makin besar makin baik), dan *Elbow Method* (inertia/SSE).
  - **Kualitatif (Domain Interpretability)**: Ekstraksi **Top-10 kata kunci (TF-IDF)** per klaster untuk memberi nama rumpun klaster secara bermakna, serta cross-tabulasi dengan taksonomi Lab SOLUSI/MSI untuk interpretasi Bab IV.

---

### 3.3 Association Rules Analysis (*Asosiasi* — Pattern Mining)
**Konsep Dasar:**
Association Rules adalah teknik *pattern mining* untuk menemukan aturan implikasi berbentuk **$A \Rightarrow B$** (*Antecedent* $\Rightarrow$ *Consequent*) pada data transaksional (*market basket*), yaitu item-item yang sering muncul secara bersamaan.

**Metrik Inti:**
1. **Support** $P(A \cup B)$: Proporsi transaksi yang memuat item $A$ dan $B$ sekaligus.
2. **Confidence** $P(B \mid A) = \frac{\text{Support}(A \cup B)}{\text{Support}(A)}$: Seberapa sering $B$ muncul ketika $A$ muncul.
3. **Lift** $\frac{\text{Confidence}(A \Rightarrow B)}{\text{Support}(B)}$: Mengukur kekuatan hubungan sejati.
   - $\text{Lift} > 1$: Asosiasi positif (muncul bersama lebih sering daripada kebetulan).
   - $\text{Lift} = 1$: Independen (tidak berhubungan).
   - $\text{Lift} < 1$: Asosiasi negatif (saling meniadakan).
4. **Conviction / Leverage**: Mengukur seberapa besar ketergantungan aturan terhadap kebetulan.

**Bagaimana diterapkan pada proyek ini?**
- Data publikasi/skripsi harus ditransformasikan menjadi **format transaksi (*basket*)**:
  - 1 baris transaksi = 1 paper atau 1 skripsi.
  - Isi item dalam transaksi = sekumpulan entitas diskrit, misalnya `{Keyword/Konsep_1, Keyword/Konsep_2, Metode, Venue/Lab, Dosen_Penulis/Pembimbing}`.
- **Algoritma yang tepat**:
  - **Apriori**: Algoritma klasik berbasis *candidate generation* dengan prinsip anti-monotonisitas (*Apriori property*).
  - **FP-Growth (*Frequent Pattern Growth*)**: Menggunakan struktur pohon terkompresi (*FP-Tree*) tanpa membangkitkan kandidat berulang, sehingga jauh lebih cepat dan efisien untuk ratusan item kata kunci/konsep.

---

## 4. Ide Konkret dan Alur Pengerjaan untuk Masing-Masing Metode

Seluruh alur di bawah mengikuti kerangka standar industri **CRISP-DM** (*Cross-Industry Standard Process for Data Mining*) agar selaras dengan **BAB II (Metodologi)** dan **BAB III (Hasil)** pada Panduan Final Project.

---

### 4.1 Metode 1: KLASIFIKASI (Rekomendasi Utama)

#### Pilihan Ide Kasus Klasifikasi
1. **Ide K1 (Paling Aman & Tanpa Label Manual): Klasifikasi Teks untuk Rekomendasi Top-K Dosen Pembimbing**
   - **Rumusan Masalah**: *Bagaimana memprediksi dan merekomendasikan kandidat dosen pembimbing skripsi (Top-K) berdasarkan kemiripan konten publikasi ilmiah dosen (judul & abstrak) menggunakan metode klasifikasi teks?*
   - **Data**: Publikasi seluruh dosen tetap Prodi SI dari OpenAlex (diperluas ke 5 tahun terakhir agar tiap dosen memiliki cukup sampel, mis. ≥ 15–20 paper) + data skripsi lama bila ada.
   - **Target ($y$)**: `lecturer_id` / Nama Dosen (ground truth 100% alami, tidak dibuat dari rule).
   - **Keluaran Rekomendasi**: Saat mahasiswa mengetik rencana judul & abstrak skripsi, model mengeluarkan probabilitas untuk semua dosen → diurutkan menjadi **Top-3 / Top-5 Rekomendasi Dosen** beserta tingkat kecocokan (*Kuat / Cukup / Lemah*) dan daftar publikasi pendukung (tetap mematuhi aturan produk: tidak menampilkan skor mentah 0–100 ke mahasiswa).
2. **Ide K2 (Jika Memiliki Label Topik/Lab Asli): Klasifikasi Multi-Label Topik Skripsi / Klasifikasi Lab (`SOLUSI` vs `MSI`)**
   - **Rumusan Masalah**: *Bagaimana mengklasifikasikan publikasi ilmiah dosen dan judul skripsi ke dalam taksonomi topik/lab Prodi SI secara otomatis menggunakan Machine Learning untuk menggantikan pendekatan berbasis aturan kata kunci?*
   - **Syarat Mutlak (Anti Circular Labeling)**: Target kelas `y` **harus** berasal dari label asli yang valid — misalnya:
     - Label **Lab resmi dosen/skripsi (`SOLUSI` vs `MSI`)**, ATAU
     - Dataset skripsi nyata prodi yang sudah memiliki kolom **Topik/Bidang Minat** resmi, ATAU
     - **Golden set manual** (minimal 200–300+ paper dilabeli & diverifikasi manusia secara independen dari `app/classify.py`).
   - **Bonus Evaluasi Kuat**: Membandingkan performa model ML (TF-IDF + Logistic Regression / Linear SVM / Naive Bayes) melawan *baseline* rule-based `app/classify.py` pada test set yang sama! Ini akan menghasilkan pembahasan BAB IV yang sangat tajam.

#### Alur Pengerjaan Klasifikasi (CRISP-DM)

```mermaid
flowchart TD
    A["1. Business Understanding: Rumuskan masalah rekomendasi dosen atau klasifikasi topik/lab"] --> B["2. Data Acquisition: Ekspor dataset mentah JSON/CSV dari OpenAlex API + skripsi asli"]
    B --> C["3. Data Understanding (EDA): Distribusi dosen, tahun, bahasa ID/EN, missing abstract, imbalance"]
    C --> D["4. Data Preparation: Rekonstruksi abstrak, deduplikasi, tangani co-author, text cleaning bilingual"]
    D --> E["5. Split Data (Anti-Leakage): Stratified/Group Train-Test Split atau Stratified K-Fold sebelum fit fitur"]
    E --> F["6. Feature Engineering (Fit di Train): TF-IDF (1-2 gram) + class_weight balanced dalam Pipeline"]
    F --> G["7. Modeling & Tuning: Bandingkan Naive Bayes, Logistic Regression, LinearSVC, Random Forest"]
    G --> H["8. Evaluation: Macro/Micro F1, Precision, Recall, Confusion Matrix, Top-K Accuracy, MRR, Error Analysis"]
    H --> I["9. Visualisasi Streamlit: EDA, evaluasi model, dan simulasi input judul ke rekomendasi dosen"]
```

**Penjelasan Singkat Tahap demi Tahap (Klasifikasi):**
1. **Business Understanding**: Tetapkan target prediksi — **Ide K1** (prediksi `lecturer_id` / Top-K dosen pembimbing) atau **Ide K2** (prediksi `Lab` atau `Topik` berlabel asli).
2. **Data Acquisition**: Ambil data mentah publikasi seluruh dosen Prodi SI dari OpenAlex API (dan CSV skripsi mentah bila tersedia), simpan langsung ke CSV/JSON sebelum dibersihkan.
3. **Data Understanding (EDA)**: Periksa distribusi jumlah paper per dosen/topik (*class imbalance*), sebaran tahun, proporsi bahasa (ID vs EN), panjang abstrak, missing values, dan potensi duplikat.
4. **Data Preparation**: Rekonstruksi `abstract_inverted_index`, lakukan deduplikasi (DOI / OpenAlex ID / judul), tangani paper *co-author* (multi-label atau `GroupShuffleSplit`), buang baris teks kosong/kelas sangat minoritas, lalu *text cleaning* (case folding, hapus simbol/angka, stopword bilingual ID+EN).
5. **Split Data (Anti-Leakage)**: Lakukan *Stratified Train-Test Split* (mis. 80:20) atau *Stratified K-Fold CV* **sebelum** melakukan ekstraksi fitur (`fit` TF-IDF).
6. **Feature Engineering**: Bungkus `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` di dalam `sklearn.pipeline.Pipeline` agar hanya di-`fit` pada data latih; atasi ketimpangan kelas dengan `class_weight='balanced'`.
7. **Modeling & Tuning**: Bandingkan minimal 3 algoritma (**Multinomial/Complement Naive Bayes** sebagai baseline, **Logistic Regression**, **LinearSVC + CalibratedClassifierCV**, dan **Random Forest**) lalu tuning hyperparameter lewat `GridSearchCV`.
8. **Evaluation & Error Analysis**: Evaluasi pada data uji dengan Macro-F1, Micro-F1, Precision, Recall, Confusion Matrix, serta **Top-3/Top-5 Accuracy** & **MRR** (untuk Ide K1); lakukan *error analysis* pada paper yang salah prediksi.
9. **Visualisasi Streamlit**: Ekspor pipeline terbaik (`.joblib`) dan tampilkan EDA, metrik evaluasi, kata kunci paling berpengaruh tiap kelas, serta simulasi input judul/abstrak → rekomendasi dosen.

#### Catatan Pencegahan Data Leakage Khusus Klasifikasi
- **Wajib `fit()` TF-IDF hanya di data latih** (bungkus dalam `sklearn.pipeline.Pipeline`), lalu `transform()` di data uji.
- **Wajib deduplikasi sebelum split** agar paper identik tidak muncul sekaligus di train dan test.
- **Kasus Co-Authorship (Ide K1)**: Jika 1 paper ditulis bersama oleh Dosen A dan Dosen B, jangan menaruh baris `(Paper_1, Dosen A)` di train dan `(Paper_1, Dosen B)` di test — gunakan formulasi **multi-label per paper** (1 paper → `[Dosen A, Dosen B]`) atau ambil *first/corresponding author* / `GroupShuffleSplit` berbasis `paper_id`.

---

### 4.2 Metode 2: CLUSTERING (*Cluster Analysis* — Alternatif Terbaik Tanpa Label)

#### Pilihan Ide Kasus Clustering
1. **Ide C1 (Paling Direkomendasikan untuk Clustering): Document Clustering Publikasi Dosen & Pemetaan Profil Klaster Kepakaran**
   - **Rumusan Masalah**: *Bagaimana mengelompokkan publikasi ilmiah dosen Prodi SI ke dalam klaster bidang riset secara otomatis tanpa pelabelan manual, dan bagaimana memanfaatkan profil klaster tiap dosen untuk merekomendasikan dosen pembimbing skripsi?*
   - **Mengapa kuat?**:
     - Jumlah observasi besar (ratusan hingga 1.000+ paper dari seluruh dosen Prodi SI selama 3–5 tahun terakhir).
     - Tidak memerlukan pelabelan manual sama sekali.
     - Setelah klaster publikasi terbentuk (mis. 6–10 klaster riset alami seperti *Sentiment & Machine Learning*, *IT Governance & COBIT*, *Enterprise Architecture & ERP*, *UI/UX & Usability*, *IoT & Networking*, *Web/Mobile Systems*), sistem menghitung **profil distribusi klaster setiap dosen** (mis. Dosen A: 65% Klaster 1, 25% Klaster 4, 10% Klaster 2) dengan bobot kebaruan (*recency*).
     - Saat mahasiswa mengetik rencana judul/abstrak → vektornya dicocokkan ke centroid klaster terdekat → sistem menampilkan klaster bidangnya dan **daftar dosen dengan kontribusi terkuat pada klaster tersebut** beserta bukti publikasinya.
2. **Ide C2 (Pelengkap / Second-Stage Clustering): Segmentasi Tipologi & Produktivitas Dosen**
   - **Rumusan Masalah**: *Bagaimana pengelompokan dosen berdasarkan kombinasi fokus riset (vektor proporsi klaster) dan karakteristik produktivitas publikasi (jumlah publikasi, total/rata-rata sitasi, rata-rata tahun/recency, keragaman topik/entropy)?*
   - *Catatan*: C2 lebih cocok dijadikan **analisis lanjutan setelah C1** (bukan berdiri sendiri jika jumlah dosen hanya 10–25 orang, karena sampel terlalu kecil untuk evaluasi klaster yang stabil).

#### Alur Pengerjaan Clustering (CRISP-DM)

```mermaid
flowchart TD
    A["1. Business Understanding: Petakan rumpun kepakaran riset dosen tanpa label manual"] --> B["2. Data Acquisition: Ekspor dataset mentah JSON/CSV publikasi seluruh dosen SI dari OpenAlex"]
    B --> C["3. Data Understanding (EDA): Distribusi publikasi per tahun/dosen, bahasa, panjang teks, outlier"]
    C --> D["4. Data Preparation: Rekonstruksi abstrak, deduplikasi, cleaning + hapus academic stopwords ID/EN"]
    D --> E["5. Representasi Teks: TF-IDF + TruncatedSVD (LSA) + L2 Norm, atau Multilingual Sentence Embedding"]
    E --> F["6. Modeling Klaster: Bandingkan K-Means (Elbow & Silhouette), Agglomerative, dan HDBSCAN/DBSCAN"]
    F --> G["7. Evaluasi Klaster: Silhouette, Davies-Bouldin, Calinski-Harabasz + Top Terms & penamaan klaster"]
    G --> H["8. Profil Dosen & Rekomendasi: Matriks bobot Dosen x Klaster (recency) + cosine similarity judul baru"]
    H --> I["9. Visualisasi Streamlit: EDA, Elbow/Silhouette, Scatter 2D UMAP/PCA, WordCloud, Heatmap Dosen x Klaster"]
```

**Penjelasan Singkat Tahap demi Tahap (Clustering):**
1. **Business Understanding**: Tetapkan tujuan untuk mengelompokkan korpus publikasi/skripsi menjadi klaster rumpun riset alami (*data-driven*) lalu memetakan kepakaran tiap dosen ke klaster tersebut.
2. **Data Acquisition**: Ekspor data mentah publikasi seluruh dosen Prodi SI dari OpenAlex API (`id`, `doi`, `display_name`, `abstract_inverted_index`, `publication_year`, `cited_by_count`, `venue`, `authorships`) ke CSV/JSON mentah.
3. **Data Understanding (EDA)**: Cek jumlah publikasi per dosen dan tahun, kelengkapan abstrak, proporsi bahasa (ID/EN), frekuensi kata dominan, serta outlier dokumen sangat pendek.
4. **Data Preparation**: Rekonstruksi abstrak, deduplikasi paper, buang dokumen tanpa teks memadai, lalu lakukan *text preprocessing* bilingual (lowercase, hapus angka/tanda baca/URL, stopword ID+EN, **academic boilerplate stopwords**, dan lemmatisasi/stemming ringan).
5. **Representasi Teks & Reduksi Dimensi**: Ubah teks ke vektor numerik menggunakan **Opsi A** (`TF-IDF 1–2 gram` → `TruncatedSVD / LSA` → `L2 Normalizer`) atau **Opsi B** (*Multilingual Sentence Embedding* seperti `paraphrase-multilingual-MiniLM` untuk menyatukan semantik ID & EN).
6. **Modeling Klaster**: Bandingkan **K-Means** (uji $k = 2$ s.d. $15$), **Agglomerative Hierarchical Clustering** (Cosine/Ward + Dendrogram), dan **HDBSCAN/DBSCAN** (untuk mendeteksi paper lintas-bidang/outlier).
7. **Evaluasi Kuantitatif & Kualitatif**: Evaluasi dengan *Elbow Method*, *Silhouette Score*, *Davies-Bouldin Index*, dan *Calinski-Harabasz Index*; ekstrak **Top-10 kata (TF-IDF / c-TF-IDF)** per klaster untuk memberi nama rumpun klaster, lalu lakukan validasi post-hoc dengan membandingkan sebaran klaster terhadap Lab SOLUSI/MSI.
8. **Profil Dosen & Mekanisme Rekomendasi**: Hitung matriks bobot **Dosen × Klaster** (diberi bobot kebaruan/*recency*); saat mahasiswa memasukkan rencana judul/abstrak, proyeksikan ke ruang vektor → ukur *cosine similarity* ke centroid klaster → rekomendasikan dosen paling kuat di klaster tersebut beserta paper buktinya.
9. **Visualisasi Streamlit**: Sajikan EDA, grafik Elbow & Silhouette, scatter plot 2D UMAP/PCA klaster, WordCloud per klaster, Heatmap Dosen × Klaster, dan fitur pencocokan judul skripsi.

#### Tips Agar Nilai Clustering Tinggi
- **Hapus *academic boilerplate stopwords*** (seperti `penelitian`, `bertujuan`, `hasil`, `metode`, `sistem`, `informasi`, `study`, `research`, `paper`, `results`, `using`, `proposed`, `based`). Jika kata-kata ini dibiarkan, klaster akan terpecah berdasarkan **bahasa (klaster Bahasa Indonesia vs klaster Bahasa Inggris)** alih-alih berdasarkan **topik penelitian**!
- Menggunakan **multilingual sentence embedding** atau kamus normalisasi sinonim ID–EN (mis. `sentiment analysis` = `analisis sentimen`) menjadi nilai tambah kompleksitas tinggi yang sangat relevan (sesuai kriteria penilaian: *"Pengerjaan dengan tingkat kompleksitas yang lebih tinggi, sepanjang relevan dan dilakukan dengan benar"*).

---

### 4.3 Metode 3: ASSOCIATION RULES ANALYSIS (*Asosiasi*)

#### Pilihan Ide Kasus Association Rules
1. **Ide A1: Penambangan Aturan Rekomendasi `{Konsep/Topik, Metode} => {Dosen / Lab}`**
   - **Rumusan Masalah**: *Pola asosiasi apa yang terbentuk antara konsep/topik penelitian, metode yang digunakan, dan dosen penulis/pembimbing pada korpus publikasi dan skripsi Prodi SI?*
   - **Contoh Aturan yang Diharapkan**:
     - `{COBIT, IT Governance} => {Dosen A}` *(Support = 0.04, Confidence = 0.82, Lift = 4.6)*
     - `{Usability, SUS} => {Lab SOLUSI & MSI, Dosen B}`
     - `{Sentiment Analysis, Naive Bayes} => {Data Mining, Dosen C}`
   - **Nilai Tambah**: Aturan yang memiliki `Lift > 1` dan `Confidence` tinggi disusun menjadi **mesin rekomendasi berbasis aturan hasil data mining** (menggantikan aturan manual yang ditulis tangan).
2. **Ide A2: Pola Co-Occurrence Topik Lintas Lab & Pola Kolaborasi Pembimbing/Penulis**
   - **Rumusan Masalah**: *Bagaimana pola keterkaitan antar-topik penelitian (khususnya irisan Lab SOLUSI dan MSI) serta pola kolaborasi antar-dosen dalam publikasi (co-authorship) dan pembimbingan skripsi (Pembimbing 1 & Pembimbing 2)?*
   - **Contoh Aturan yang Diharapkan**:
     - `{Rancang Bangun Aplikasi, Usability} => {UI/UX}` (menjelaskan mengapa UI/UX menjadi topik lintas lab).
     - `{Dosen X, Audit TI} => {Dosen Y}` (pola pasangan pembimbing/kolaborator yang sering bekerja sama pada topik tertentu → berguna untuk rekomendasi **pasangan Pembimbing 1 & Pembimbing 2**!).

#### Alur Pengerjaan Association Rules (CRISP-DM)

```mermaid
flowchart TD
    A["1. Business Understanding: Gali pola keterkaitan topik, metode, lab, dosen, dan kolaborasi"] --> B["2. Data Acquisition: Ekspor OpenAlex (termasuk topics/keywords/authorships) + skripsi lama"]
    B --> C["3. Data Understanding (EDA): Frekuensi item, panjang transaksi (basket size), dan sparsity"]
    C --> D["4. Transformasi Transaksi: Deduplikasi, normalisasi sinonim ID/EN, ekstraksi itemset, One-Hot Encoding"]
    D --> E["5. Frequent Itemset Mining: Bandingkan Apriori vs FP-Growth dan uji sensitivitas min_support"]
    E --> F["6. Rule Generation & Pruning: Bangkitkan aturan A => B, filter Lift > 1.2, hapus aturan redundan"]
    F --> G["7. Evaluasi & Interpretasi: Support, Confidence, Lift, Conviction, dan validasi temporal"]
    G --> H["8. Visualisasi Streamlit: EDA item, Scatter Support-Confidence-Lift, Graf Jaringan, Pencari Aturan"]
```

**Penjelasan Singkat Tahap demi Tahap (Association Rules):**
1. **Business Understanding**: Fokuskan rumusan masalah pada penemuan pola kemunculan bersama (*co-occurrence*) antara topik/konsep penelitian, metode, lab, dan dosen penulis/pembimbing.
2. **Data Acquisition**: Ekspor data mentah OpenAlex dengan menyertakan metadata `topics`, `keywords`, `concepts`, dan `authorships`, ditambah data skripsi lama (judul, Pembimbing 1 & 2, tahun).
3. **Data Understanding (EDA)**: Analisis frekuensi setiap item (konsep/metode/dosen), distribusi panjang transaksi (*basket size*), dan tingkat *sparsity* item.
4. **Transformasi Transaksi**: Lakukan deduplikasi, normalisasi nama dosen & sinonim istilah ID–EN (mis. `analisis sentimen` = `sentiment analysis`), saring item yang terlalu umum atau terlalu langka, bentuk transaksi 1 baris = 1 paper/skripsi berisi himpunan item `{Konsep/Metode, Dosen, Lab}`, lalu ubah ke matriks biner (*One-Hot Encoding*).
5. **Frequent Itemset Mining**: Bandingkan **Apriori** dan **FP-Growth** (`mlxtend`) beserta perbandingan waktu komputasi, lalu uji sensitivitas beberapa nilai `min_support` dan `min_confidence`.
6. **Rule Generation & Pruning**: Bangkitkan aturan $A \Rightarrow B$, saring hanya aturan dengan **Lift > 1,2**, buang aturan trivial/redundan, dan fokuskan *consequent* yang bermakna (mis. `=> {Dosen}` atau `=> {Topik/Metode}`).
7. **Evaluasi & Interpretasi Domain**: Analisis metrik *Support*, *Confidence*, *Lift*, *Leverage*, dan *Conviction*, serta lakukan **validasi temporal** (gali aturan di tahun lama, uji *hit rate* di tahun terbaru) lalu tafsirkan maknanya untuk rekomendasi pembimbing & pemetaan riset prodi.
8. **Visualisasi Streamlit**: Tampilkan EDA item terpopuler, scatter plot Support vs Confidence (warna = Lift), tabel filter antecedent/consequent interaktif, graf jaringan asosiasi, dan pencari aturan pembimbing berdasarkan topik/metode pilihan mahasiswa.

#### Catatan Penting Khusus Association Rules
- **Ambil field `topics` / `keywords` / `concepts` dari OpenAlex** saat mengekspor dataset mentah (selain judul dan abstrak). Di kode `app/providers/openalex.py` saat ini, `SELECT_FIELDS` belum menyertakan `topics` dan `keywords` dari OpenAlex — padahal untuk Association Rules, mengambil metadata konsep/kata kunci asli dari OpenAlex jauh lebih bersih dan objektif daripada sekadar memecah kata mentah dari abstrak.
- **Temporal Validation (Nilai Plus Evaluasi)**: Untuk membuktikan aturan asosiasi tidak kebetulan, kelompok bisa menggali aturan dari data tahun `2021–2024` lalu mengecek berapa persen aturan tersebut masih berlaku (*hit rate / precision*) pada publikasi/skripsi tahun `2025–2026`.

---

## 5. Rencana Implementasi agar Memenuhi Seluruh Luaran FP

Agar proyek ini tidak hanya berjalan baik secara teknis, tetapi juga mendapatkan nilai maksimal berdasarkan **Matriks Penilaian Panduan FP**, berikut checklist luaran yang perlu disiapkan:

### 5.1 Daftar Luaran & Penamaan File
Sesuaikan dengan format `FP-DM-[KELAS]-[NO. KELOMPOK]-[JENIS LUARAN]`:
1. **`FP-DM-[KELAS]-[NO]-DATASET.csv` (atau `.json`)**:
   - Dataset **mentah** hasil pengambilan langsung dari OpenAlex API untuk **seluruh dosen Prodi SI UPNVJT** (disarankan memperluas dari 10 dosen di spike menjadi seluruh dosen aktif Prodi SI dan jendela 3–5 tahun agar data mencapai **±600–1.500+ publikasi mentah**), dan/atau digabung dengan CSV mentah skripsi prodi.
   - **Jangan** dibersihkan dulu di file ini (biarkan duplikat, `abstract_inverted_index` / abstrak kosong, perbedaan kapitalisasi, variasi gelar dosen tetap ada di dataset mentah) supaya proses Data Cleaning & Data Preparation pada kode Python terlihat nyata.
2. **`FP-DM-[KELAS]-[NO]-KODEPROGRAM.ipynb`** (atau beberapa `.py` + `README.md`):
   - Berisi alur utuh yang dapat dijalankan ulang (*reproducible*) dari awal sampai akhir: Load Dataset Mentah → EDA → Data Cleaning & Preparation → Modeling → Evaluation/Validation → Ekspor model & artefak untuk Streamlit.
   - Pastikan setiap angka, tabel, dan grafik di Laporan BAB III berasal langsung dari output kode ini.
3. **`FP-DM-[KELAS]-[NO]-LINKSTREAMLIT.pdf`** (+ kode `streamlit_app.py`):
   - Berisi tautan aktif Streamlit Community Cloud yang menampilkan minimal 4 tab/halaman:
     - **Tab 1 — Overview & EDA**: Statistik dataset mentah vs bersih, grafik publikasi per tahun, distribusi per dosen, panjang abstrak, top unigram/bigram.
     - **Tab 2 — Metodologi & Evaluasi Model**: Perbandingan metrik antar algoritma (Confusion Matrix / Silhouette & Elbow / Support–Confidence–Lift).
     - **Tab 3 — Interpretasi & Peta Kepakaran**: Visualisasi fitur dominan per kelas, proyeksi 2D klaster + Heatmap Dosen × Klaster, atau graf jaringan asosiasi.
     - **Tab 4 — Simulasi Rekomendasi Dosen**: Pengguna memasukkan rencana judul/abstrak atau memilih kata kunci/topik → tampil peringkat kandidat dosen pembimbing, tingkat kecocokan bukti, dan daftar paper pendukung.
4. **`FP-DM-[KELAS]-[NO]-REPORT.pdf`**:
   - **BAB I**: Latar belakang, rumusan masalah, tujuan, batasan masalah (pastikan rumusan masalah selaras 1-ke-1 dengan task Data Mining yang dipilih).
   - **BAB II**: Metodologi CRISP-DM + alasan ilmiah pemilihan preprocessing, algoritma, dan metrik evaluasi.
   - **BAB III**: Hasil setiap tahap (selaras 100% dengan kode Python & Streamlit).
   - **BAB IV**: Pembahasan — *jangan sekadar mengulang angka Bab III*, tetapi tafsirkan maknanya terhadap Prodi SI (mis. dosen mana yang multidisiplin, topik mana yang tumpang tindih antara Lab SOLUSI dan MSI, penyebab misklasifikasi/overlap klaster, implikasi bagi mahasiswa saat memilih pembimbing).
   - **BAB V**: Kesimpulan yang menjawab langsung tiap rumusan masalah + saran pengembangan konkret.

### 5.2 Bagaimana Hubungannya dengan Web FastAPI yang Sudah Ada?
- Aplikasi FastAPI di folder `app/` **tidak perlu dihapus**.
- Untuk **Final Project Data Mining**, buat folder terpisah misalnya `dm_project/` (berisi skrip ekstraksi dataset mentah, notebook eksperimen Data Mining, artefak model, dan `streamlit_app.py`).
- Setelah model Data Mining terbaik terbukti bagus saat evaluasi, model tersebut bahkan dapat diintegrasikan kembali ke sistem produksi FastAPI (menggantikan atau melengkapi `app/classify.py`).

---

## 6. Panduan Cepat Memilih Keputusan Akhir

Gunakan matriks keputusan praktis berikut bersama tim:

| Kondisi Data & Fokus Kelompok Saat Ini | Task & Ide yang Paling Tepat Dipilih |
|---|---|
| Punya data publikasi OpenAlex banyak dosen Prodi SI (mis. 15–30 dosen, 600–1.500 paper) **tanpa label topik manual**, dan ingin sistem **langsung merekomendasikan dosen dari input judul/abstrak mahasiswa** | **Klasifikasi — Ide K1** (*Multi-class / Multi-label Text Classification*: Judul + Abstrak → Top-K Probabilitas Dosen Pembimbing) **atau Clustering — Ide C1** (*Document Clustering* → Profil Klaster Dosen) |
| Punya **data skripsi nyata prodi** yang sudah ada kolom **Topik / Lab (SOLUSI vs MSI)**, atau sanggup membuat **golden set berlabel manual minimal 200–300 dokumen** | **Klasifikasi — Ide K2** (Klasifikasi Topik/Lab dengan TF-IDF + Logistic Regression / Linear SVM / Naive Bayes, dibandingkan langsung dengan baseline rule-based `app/classify.py`) |
| Ingin **memetakan peta penelitian Prodi SI secara eksploratif tanpa label manual** dan mengutamakan visualisasi peta klaster yang sangat kuat di Streamlit | **Clustering — Ide C1** (TF-IDF + SVD / Multilingual Embedding → K-Means & Agglomerative / HDBSCAN → Heatmap Dosen × Klaster + Pencocokan Judul ke Klaster) |
| Punya data **riwayat skripsi (Pembimbing 1 & 2) + metadata concepts/keywords OpenAlex** dan ingin menggali **pola kolaborasi pembimbing & kombinasi topik–metode** | **Association Rules — Ide A1 / A2** (FP-Growth & Apriori pada transaksi `{Konsep/Metode, Dosen, Lab}`) |

> **Rekomendasi Singkat:** Jika kelompok ingin **paling selaras dengan tujuan proyek ("Sistem Rekomendasi Dosen Pembimbing Skripsi")** sekaligus **paling aman dari masalah pelabelan manual dan data leakage**, pilih antara:
> 1. **Klasifikasi (Ide K1 — Prediksi Top-K Dosen Pembimbing berbasis Teks Publikasi & Skripsi)**, atau
> 2. **Clustering (Ide C1 — Klasterisasi Dokumen Publikasi & Pemetaan Profil Kepakaran Dosen)**.
>
> Keduanya menggunakan dataset mentah ilmiah yang 100% sah dari OpenAlex API, bebas dari *circular rule-based labeling*, memiliki alur CRISP-DM yang kuat, dan menghasilkan dashboard Streamlit yang sangat informatif serta interaktif.
