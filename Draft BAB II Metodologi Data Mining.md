# BAB II — METODOLOGI

Bab ini menguraikan kerangka kerja, sumber data, tahapan prapemrosesan teks, pembedahan algoritma pemodelan, metode evaluasi, serta rancangan pemanfaatan hasil dan visualisasi pada aplikasi Streamlit. Seluruh tahapan dirancang mengikuti kerangka standar proyek Data Mining **CRISP-DM (*Cross-Industry Standard Process for Data Mining*)** dan disesuaikan dengan ketentuan Final Project Data Mining pada task **Cluster Analysis**.

---

## 2.1 Kerangka Kerja Proyek Data Mining (CRISP-DM)

Penelitian ini menerapkan metodologi **CRISP-DM** yang terdiri atas enam tahapan berkesinambungan: (1) *Business Understanding*, (2) *Data Understanding*, (3) *Data Preparation*, (4) *Modeling*, (5) *Evaluation*, dan (6) *Deployment*. Pemilihan CRISP-DM didasarkan pada sifat proses penambangan data teks publikasi ilmiah yang iteratif—khususnya antara tahap pembersihan kosakata (*Data Preparation*), ekstraksi topik/klaster (*Modeling*), dan evaluasi koherensi makna (*Evaluation*).

Secara garis besar, alur pengerjaan proyek ditunjukkan pada diagram berikut:

```mermaid
flowchart TD
    A["1. Business Understanding: Perumusan masalah pemetaan kepakaran dosen & task Cluster Analysis"] --> B["2. Data Acquisition: Pengambilan dataset mentah publikasi dosen Prodi SI dari OpenAlex API (CSV/JSON)"]
    B --> C["3. Data Understanding (EDA): Eksplorasi atribut, kelengkapan abstrak, sebaran tahun/dosen, bahasa, & frekuensi kata"]
    C --> D["4. Data Preparation: Rekonstruksi abstrak, deduplikasi paper, seleksi data valid, & text preprocessing dwibahasa"]
    D --> E["5. Feature Representation: Matriks Bag-of-Words (untuk LDA) dan Matriks TF-IDF L2-Normalized (untuk K-Means & NMF)"]
    E --> F["6. Modeling (Cluster Analysis & Topic Modeling): Eksperimen K-Means, LDA, dan NMF pada rentang jumlah klaster K = 4..15"]
    F --> G["7. Evaluation & Validation: Pengukuran Topic Coherence (Cv), Silhouette Score, Davies-Bouldin Index, & interpretasi topik"]
    G -->|Iterasi perbaikan stopword / K| D
    G --> H["8. Post-Mining & Pencocokan Domain: Pemetaan klaster ke bidang Prodi SI (SOLUSI & MSI) dan agregasi profil kepakaran dosen"]
    H --> I["9. Deployment (Streamlit): Visualisasi EDA, evaluasi klaster/topik, serta simulasi pencocokan judul skripsi & rekomendasi dosen"]
```

---

## 2.2 Pemahaman Kasus dan Kesesuaian Task Data Mining (*Business Understanding*)

### 2.2.1 Konteks Permasalahan ke Tujuan Data Mining
Mahasiswa Program Studi Sistem Informasi UPN "Veteran" Jawa Timur membutuhkan acuan objektif untuk menemukan referensi penelitian dosen dan menentukan calon dosen pembimbing skripsi yang sesuai dengan rencana topik skripsinya. Di sisi lain, ratusan artikel ilmiah dosen yang tersebar pada basis data indeksasi ilmiah belum dikelompokkan ke dalam bidang kajian spesifik secara terstruktur dan tidak memiliki label topik baku dari sumber aslinya.

Tujuan bisnis/kasus (*project objective*) diterjemahkan menjadi tujuan teknis Data Mining (*data mining goals*) sebagai berikut:
1. Mengelompokkan korpus artikel publikasi ilmiah dosen secara otomatis tanpa label awal (*unsupervised*) ke dalam klaster-klaster topik penelitian yang koheren.
2. Membedah kata kunci penciri (*top terms*) pada setiap klaster topik untuk dipetakan ke bidang kajian Prodi Sistem Informasi (fokus Lab **SOLUSI** dan Lab **MSI**).
3. Membentuk profil distribusi kepakaran tiap dosen berdasarkan kepemilikan dan kebaruan publikasi pada masing-masing klaster topik, sehingga rencana judul skripsi mahasiswa dapat dicocokkan dengan artikel referensi dan kandidat dosen pembimbing yang paling relevan.

### 2.2.2 Alasan Pemilihan Task *Cluster Analysis* Berbasis *Topic Modeling*
Dari tiga task Data Mining yang tersedia (*Klasifikasi*, *Cluster Analysis*, dan *Association Rules Analysis*), penelitian ini memilih **Cluster Analysis** pada data teks (*Document Clustering* dan *Topic Modeling*) dengan alasan metodologis berikut:
1. **Ketiadaan label kelas *ground-truth* pada data mentah**: Data publikasi yang diambil dari portal ilmiah tidak memiliki label bidang minat spesifik program studi. Memaksakan task *Klasifikasi* menggunakan label yang dibuat dari aturan kata kunci otomatis berisiko menimbulkan *circular reasoning* (model hanya meniru aturan buatan peneliti).
2. **Karakteristik publikasi ilmiah yang bersifat multi-topik**: Satu artikel ilmiah kerap memadukan lebih dari satu kajian (misalnya penggabungan *Pengujian Perangkat Lunak* dengan *Manajemen Proyek Agile*). Oleh sebab itu, selain algoritma *hard clustering* klasik (**K-Means**), penelitian ini membedah algoritma **Topic Modeling** (**LDA** dan **NMF**) yang bekerja sebagai *soft/probabilistic document clustering*, di mana setiap dokumen direpresentasikan sebagai distribusi proporsi beberapa topik laten dan dikelompokkan berdasarkan topik dominannya (*dominant topic assignment*).

---

## 2.3 Sumber Dataset dan Pemahaman Data (*Data Understanding*)

### 2.3.1 Sumber dan Akuisisi Dataset Mentah
Dataset dikumpulkan dari sumber ilmiah terbuka **OpenAlex API** (`https://api.openalex.org/works`) berdasarkan daftar ID penulis (*author ID*) dosen Program Studi Sistem Informasi UPN "Veteran" Jawa Timur. Penggunaan API resmi OpenAlex dipilih karena menyediakan metadata bibliometrik yang legal, terstruktur, dapat direproduksi (*reproducible*), serta memuat abstrak dalam format indeks terbalik (*inverted index*).

Sesuai ketentuan luaran dataset mentah, hasil respons pengambilan awal disimpan langsung ke dalam berkas mentah (`CSV`/`JSON`) **sebelum** dilakukan pembersihan, deduplikasi, maupun transformasi teks. Atribut utama pada dataset mentah meliputi:

| Nama Atribut | Tipe Data | Deskripsi |
|---|---|---|
| `openalex_id` | Teks (Kategorikal/ID) | Identitas unik karya ilmiah pada basis data OpenAlex (misal `W4396228852`) |
| `doi` | Teks | *Digital Object Identifier* publikasi (dapat bernilai kosong/*null* pada sebagian prosiding) |
| `lecturer_id` / `lecturer_name` | Teks | Nama dosen penulis dari Prodi Sistem Informasi yang terafiliasi pada karya tersebut |
| `title` (`display_name`) | Teks tidak terstruktur | Judul asli artikel ilmiah (berbahasa Indonesia atau Inggris) |
| `abstract_raw` | Teks / JSON | Representasi mentah abstrak (`abstract_inverted_index`) dari OpenAlex |
| `publication_year` | Numerik (Integer) | Tahun terbit publikasi |
| `venue` | Teks | Nama jurnal atau prosiding tempat artikel diterbitkan |
| `cited_by_count` | Numerik (Integer) | Jumlah sitasi yang tercatat pada OpenAlex |
| `type` | Kategorikal | Jenis karya ilmiah (misal `article`, `proceedings-article`, `book-chapter`) |
| `authorships_raw` | Teks / JSON | Daftar seluruh penulis pada publikasi (untuk mendeteksi publikasi kolaborasi antar-dosen) |

### 2.3.2 Rancangan *Exploratory Data Analysis* (EDA)
Tahap *Data Understanding* dilakukan melalui eksplorasi statistik dan visualisasi awal untuk menemukan masalah kualitas data yang harus ditangani pada tahap *Data Preparation*:
1. **Pemeriksaan kualitas data**: Menghitung jumlah nilai kosong (*missing values*) pada kolom `doi`, `abstract_raw`, dan `venue`, serta mendeteksi baris duplikat akibat penulisan bersama (*co-authorship*) antar-dosen dalam satu prodi.
2. **Analisis distribusi bibliometrik**: Memetakan jumlah publikasi per dosen, tren jumlah publikasi per tahun terbit, serta sebaran sitasi.
3. **Karakteristik korpus teks**: Menghitung distribusi panjang kata pada judul dan abstrak, mengidentifikasi proporsi bahasa dokumen (Bahasa Indonesia vs Bahasa Inggris), serta menampilkan *top unigram* dan *bigram* mentah sebelum pembersihan *stopwords*.

---

## 2.4 Persiapan dan Prapemrosesan Data (*Data Preparation*)

Setiap teknik pada tahap *Data Preparation* dipilih berdasarkan temuan karakteristik data publikasi ilmiah Indonesia yang bersifat dwibahasa dan rawan duplikasi lintas-penulis.

### 2.4.1 Rekonstruksi Abstrak, Deduplikasi, dan Seleksi Dokumen
1. **Rekonstruksi Abstrak**: OpenAlex menyimpan abstrak dalam bentuk pemetaan kata ke indeks posisi (`{kata: [posisi]}`). Tahap pertama menyusun kembali indeks tersebut secara berurutan menjadi teks utuh.
2. **Deduplikasi Artikel Lintas-Dosen**: Apabila dua dosen Prodi SI menulis satu paper bersama, penarikan per dosen menghasilkan dua baris dengan artikel yang sama. Jika duplikat ini dibiarkan saat pemodelan klaster, bobot kata pada paper tersebut akan terhitung ganda dan mendistorsi pembentukan pusat klaster (*centroid*). Oleh karena itu, dokumen digabungkan menjadi **satu baris unik per artikel** berdasarkan urutan: (a) kesamaan `doi` ternormalisasi, (b) kesamaan `openalex_id`, dan (c) kesamaan hash judul ternormalisasi pada selisih tahun maksimal 1 tahun, sembari tetap menyimpan daftar seluruh dosen penulisnya pada atribut relasi penulis.
3. **Penanganan *Missing Abstract* dan Konstruksi Korpus**: Dokumen yang tidak memiliki judul valid dihapus. Untuk menguji pengaruh kelengkapan konteks teks terhadap kualitas klaster, disiapkan dua skenario korpus:
   - **Skenario Fitur 1 (Judul Saja)**: `teks = title`
   - **Skenario Fitur 2 (Judul + Abstrak)**: `teks = title + " " + abstract` *(judul digabungkan bersama abstrak agar kata kunci inti pada judul tetap terekam kuat bersama konteks metode dan domain pada abstrak).*

### 2.4.2 Tahapan *Text Preprocessing* dan Alasan Pemilihannya
Korpus teks diproses melalui *pipeline* berurutan sebagai berikut:

1. **Case Folding & Pembersihan Karakter (*Noise Removal*)**
   - Mengubah seluruh huruf menjadi huruf kecil (*lowercase*), menghapus URL, tag HTML, alamat surel, tanda baca, simbol non-alfanumerik, serta angka berdiri sendiri (seperti tahun atau nomor halaman), namun tetap mempertahankan istilah teknis alfanumerik penting (seperti `cobit2019` → `cobit`, `iso27001`, `esp32`, `fts5`).
   - *Alasan*: Menyeragamkan variasi penulisan huruf besar/kecil dan menghilangkan token non-informatif yang memperbesar dimensi matriks tanpa memberi makna topik.

2. **Tokenisasi dan Normalisasi Istilah Dwibahasa (*Bilingual Term Normalization*)**
   - Memecah kalimat menjadi token kata serta menyelaraskan padanan istilah teknis Bahasa Indonesia–Inggris yang sangat umum di Prodi SI ke bentuk kanonik (misalnya `analisis sentimen` → `sentiment_analysis`, `tata kelola` → `governance`, `pengalaman pengguna` → `user_experience`, `sistem pendukung keputusan` → `decision_support_system`, `peramalan` → `forecasting`).
   - *Alasan*: Publikasi dosen terdiri atas artikel berbahasa Indonesia (jurnal nasional/SINTA) dan berbahasa Inggris (prosiding/jurnal internasional). Tanpa penyelarasan istilah kunci, algoritma *clustering* berisiko memisahkan klaster berdasarkan **perbedaan bahasa**, bukan berdasarkan **kesamaan bidang ilmu**.

3. **Penghapusan Kata Henti Berlapis (*Multi-Layer Stopword Removal*)**
   - Menggunakan gabungan tiga daftar kata henti: (a) *Stopwords* umum Bahasa Indonesia, (b) *Stopwords* umum Bahasa Inggris, dan (c) **Academic Boilerplate Stopwords** khusus karya ilmiah (seperti: *penelitian, bertujuan, metode, hasil, kesimpulan, analisis, implementasi, studi, menggunakan, pada, berdasarkan, study, research, paper, proposed, method, result, using, based, approach*).
   - *Alasan*: Kata-kata struktural abstrak muncul hampir di setiap artikel lintas bidang. Jika tidak dihapus, klaster atau topik yang terbentuk akan didominasi oleh kata generik akademik dan gagal membedakan topik keilmuan.

4. **Normalisasi Morfologi Ringan (*Lemmatization / Light Stemming*)**
   - Menerapkan *lemmatization* untuk kosakata Bahasa Inggris dan *stemming* selektif untuk kata berimbuhan umum Bahasa Indonesia, dengan daftar pengecualian (*whitelist*) pada istilah teknis bidang TI (misalnya kata `testing`, `networking`, `cloud`, `modeling`, `erp` tidak dipotong sembarangan).
   - *Alasan*: Mengurangi variasi imbuhan kata yang bermakna sama (*mengukur, pengukuran* → *ukur*) sekaligus mencegah *over-stemming* yang dapat merusak arti terminologi komputasi.

### 2.4.3 Ekstraksi dan Pembobotan Fitur Teks (*Feature Representation*)
Karena algoritma yang dibandingkan memiliki asumsi matematis yang berbeda, disiapkan dua skema representasi matriks dokumen-kata (*Document-Term Matrix*):

1. **Matriks Frekuensi Kata (*Bag-of-Words / Count Vectorizer*) — Khusus untuk LDA**
   - Menggunakan `CountVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.85)`.
   - *Alasan pemilihan*: Secara matematis, LDA adalah model probabilistik generatif berbasis distribusi Multinomial yang memodelkan frekuensi kemunculan diskrit (bilangan bulat non-negatif) kata di dalam dokumen. Memasukkan nilai pecahan TF-IDF ke dalam LDA melanggar asumsi distribusi generatifnya. Parameter `ngram_range=(1, 2)` digunakan agar frasa dua kata bermakna tunggal (seperti `naive bayes`, `design thinking`, `system dynamics`, `black box`) tertangkap utuh. Parameter `min_df=3` membuang salah ketik (*typo*) atau kata yang hanya muncul di 1–2 dokumen, sedangkan `max_df=0.85` membuang kata yang masih terlalu umum.

2. **Matriks TF-IDF Ternormalisasi L2 (*TF-IDF Vectorizer*) — Untuk K-Means dan NMF**
   - Menggunakan `TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.85, sublinear_tf=True, norm='l2')`. Bobot TF-IDF dihitung dengan:

     $$\text{TF-IDF}(t, d) = \left(1 + \ln \text{tf}(t, d)\right) \times \left(\ln \frac{1 + N}{1 + \text{df}(t)} + 1\right)$$

     di mana $\text{tf}(t,d)$ adalah frekuensi term $t$ pada dokumen $d$, $\text{df}(t)$ adalah jumlah dokumen yang memuat term $t$, dan $N$ adalah total dokumen.
   - *Alasan pemilihan*: Skala logaritmik (`sublinear_tf=True`) meredam dominasi satu kata yang diulang berlebihan dalam satu abstrak. Normalisasi vektor satuan (`norm='l2'`) memastikan panjang dokumen tidak memengaruhi perhitungan jarak, serta membuat minimisasi jarak Euclidean pada K-Means secara matematis setara dengan pemaksimalan **Cosine Similarity**. Khusus pada percobaan K-Means, diuji pula reduksi dimensi **TruncatedSVD / LSA** (misal 50–100 komponen) diikuti normalisasi L2 untuk mengurangi masalah *sparsity* berdimensi tinggi (*curse of dimensionality*).

---

## 2.5 Pemodelan Data Mining (*Modeling*) — Pembedahan Algoritma

Pada tahap *Modeling*, dilakukan eksperimen komparatif terhadap **tiga algoritma** di bawah payung *Cluster Analysis* teks untuk menemukan struktur kelompok topik terbaik, yaitu: (1) **K-Means Clustering**, (2) **Latent Dirichlet Allocation (LDA)**, dan (3) **Non-Negative Matrix Factorization (NMF)**.

### 2.5.1 Algoritma 1: *K-Means Clustering* (*Hard Document Clustering*)
K-Means mengelompokkan $N$ vektor dokumen $\mathbf{x}_i \in \mathbb{R}^M$ ke dalam $K$ klaster saling lepas (*mutually exclusive* / *hard assignment*) $C = \{C_1, C_2, \dots, C_K\}$ dengan meminimalkan fungsi objektif *Within-Cluster Sum of Squares* (WCSS / *Inertia*):

$$J = \sum_{k=1}^{K} \sum_{\mathbf{x}_i \in C_k} \|\mathbf{x}_i - \boldsymbol{\mu}_k\|_2^2$$

di mana $\boldsymbol{\mu}_k$ adalah vektor pusat (*centroid*) klaster ke-$k$. Karena setiap vektor dokumen $\mathbf{x}_i$ telah dinormalisasi L2 ($\|\mathbf{x}_i\|_2 = 1$), maka $\|\mathbf{x}_i - \boldsymbol{\mu}_k\|_2^2 = 1 + \|\boldsymbol{\mu}_k\|_2^2 - 2\mathbf{x}_i^\top \boldsymbol{\mu}_k$, sehingga pengelompokan dokumen ke *centroid* terdekat ekuivalen dengan kedekatan sudut kosinus (*Cosine Similarity*).

- **Mekanisme kerja**: (1) Inisialisasi $K$ *centroid* awal menggunakan metode `k-means++` agar titik awal tersebar optimal; (2) *Assignment step*: tetapkan setiap dokumen ke *centroid* terdekat; (3) *Update step*: hitung ulang $\boldsymbol{\mu}_k$ sebagai rata-rata vektor anggota klaster; (4) Ulangi hingga konvergen.
- **Alasan dipilih**: Menjadi *baseline* standar *Cluster Analysis* berbasis jarak geometris. Namun memiliki keterbatasan karena memaksa setiap artikel hanya masuk ke satu klaster tunggal.

### 2.5.2 Algoritma 2: *Latent Dirichlet Allocation* (LDA — *Probabilistic Topic Modeling*)
LDA memandang setiap dokumen bukan sebagai anggota tunggal satu klaster, melainkan campuran probabilitas dari $K$ topik laten. Proses generatif LDA mengasumsikan:
1. Untuk setiap dokumen $d$, distribusi proporsi topik $\boldsymbol{\theta}_d$ diambil dari distribusi Dirichlet: $\boldsymbol{\theta}_d \sim \text{Dir}(\boldsymbol{\alpha})$.
2. Untuk setiap topik $k \in \{1, \dots, K\}$, distribusi kosakata $\boldsymbol{\phi}_k$ diambil dari distribusi Dirichlet: $\boldsymbol{\phi}_k \sim \text{Dir}(\boldsymbol{\beta})$.
3. Untuk setiap posisi kata dalam dokumen $d$, dipilih satu topik $z_{d,n} \sim \text{Multinomial}(\boldsymbol{\theta}_d)$, lalu dipilih kata $w_{d,n} \sim \text{Multinomial}(\boldsymbol{\phi}_{z_{d,n}})$.

Peluang bersama (*joint distribution*) yang diestimasi melalui *Variational Bayes* adalah:

$$P(\mathbf{W}, \mathbf{Z}, \boldsymbol{\theta}, \boldsymbol{\phi} \mid \boldsymbol{\alpha}, \boldsymbol{\beta}) = \prod_{k=1}^{K} P(\boldsymbol{\phi}_k \mid \boldsymbol{\beta}) \prod_{d=1}^{N} P(\boldsymbol{\theta}_d \mid \boldsymbol{\alpha}) \prod_{n=1}^{L_d} P(z_{d,n} \mid \boldsymbol{\theta}_d) P(w_{d,n} \mid \boldsymbol{\phi}_{z_{d,n}})$$

- **Cara membentuk klaster dokumen**: Setelah matriks distribusi dokumen-topik $\boldsymbol{\Theta} \in \mathbb{R}^{N \times K}$ diperoleh, setiap artikel memiliki profil campuran topik $\boldsymbol{\theta}_d = [\theta_{d,1}, \dots, \theta_{d,K}]$ dengan $\sum_k \theta_{d,k} = 1$, dan klaster utama dokumen ditetapkan melalui $k^* = \arg\max_k \theta_{d,k}$.
- **Alasan dipilih**: Mampu menangkap sifat multidisiplin publikasi dosen (satu artikel memuat beberapa topik sekaligus) dan memiliki dasar inferensi probabilistik yang kuat.

### 2.5.3 Algoritma 3: *Non-Negative Matrix Factorization* (NMF — *Algebraic Topic Modeling*)
NMF memfaktorkan matriks fitur TF-IDF berdimensi $N \times M$ (dokumen $\times$ kata) yang seluruh elemennya non-negatif ($\mathbf{V} \ge 0$) menjadi hasil kali dua matriks berdimensi rendah yang juga non-negatif:

$$\mathbf{V}_{N \times M} \approx \mathbf{W}_{N \times K} \times \mathbf{H}_{K \times M} \quad \text{dengan } \mathbf{W} \ge 0, \; \mathbf{H} \ge 0$$

dengan meminimalkan galat rekonstruksi norma Frobenius terregularisasi:

$$\min_{\mathbf{W} \ge 0, \mathbf{H} \ge 0} \frac{1}{2} \|\mathbf{V} - \mathbf{W}\mathbf{H}\|_F^2$$

melalui pembaruan *Coordinate Descent* dan inisialisasi deterministik **NNDSVD (*Non-Negative Double Singular Value Decomposition*)**.

- **Interpretasi langsung kedua matriks**:
  - Matriks $\mathbf{H}_{K \times M}$ (*Topic-Term Matrix*): Baris ke-$k$ menunjukkan bobot kontribusi setiap kata pembentuk topik ke-$k$ (dipakai untuk mengambil *Top-10 kata penciri klaster*).
  - Matriks $\mathbf{W}_{N \times K}$ (*Document-Topic Matrix*): Baris ke-$d$ menunjukkan derajat keanggotaan artikel ke-$d$ terhadap masing-masing dari $K$ klaster topik, dan klaster utama ditentukan dari $\arg\max_k W_{d,k}$.
- **Alasan dipilih**: Untuk korpus teks berukuran menengah (ratusan hingga beberapa ribu abstrak ilmiah) dengan istilah teknis spesifik, NMF di atas matriks TF-IDF terbukti sering menghasilkan topik yang lebih tajam, lebih bersih dari kata pengganggu, dan lebih konsisten (deterministik dengan NNDSVD) dibandingkan LDA.

### 2.5.4 Desain Eksperimen Penentuan Jumlah Klaster/Topik ($K$) dan Pencegahan Kesalahan Metodologis
1. **Pencarian Jumlah Klaster Optimal ($K$)**: Jumlah topik tidak ditetapkan secara tebakan, melainkan diuji secara sistematis pada rentang $K \in \{4, 5, 6, \dots, 15\}$ untuk ketiga algoritma pada skenario fitur *Judul Saja* dan *Judul + Abstrak*.
2. **Pencegahan Kesalahan Metodologis**:
   - **Tanpa *Data Leakage* / *Circular Labeling***: Seluruh proses pengelompokan berjalan murni *unsupervised* tanpa menggunakan label aturan kata kunci lama.
   - **Konsistensi Ruang Vektor pada Data Baru**: Saat sistem menerima input rencana judul skripsi baru dari mahasiswa pada tahap penggunaan, teks mahasiswa hanya melewati fungsi `.transform()` pada *vectorizer* dan model topik yang sudah dilatih sebelumnya (tidak melakukan `.fit()` ulang yang mengubah struktur klaster).

---

## 2.6 Evaluasi dan Validasi Model (*Evaluation*)

Evaluasi pada *unsupervised text clustering* tidak dapat hanya mengandalkan satu metrik tunggal, karena metrik geometris murni belum tentu menjamin kumpulan katanya mudah dipahami manusia. Oleh sebab itu, digunakan kombinasi **metrik koherensi semantik**, **metrik pemisahan geometris klaster**, dan **validasi interpretabilitas domain**:

1. **Topic Coherence Score ($C_v$) — Metrik Utama Kualitas Makna Topik**
   - Mengukur tingkat keterkaitan semantik antar $T$ kata teratas (*top terms*, misal $T = 10$) di dalam setiap topik/klaster berdasarkan peluang kemunculan bersama kata pada jendela konteks (*sliding window*) menggunakan *Normalized Pointwise Mutual Information* (NPMI) dan kemiripan kosinus vektor konteksnya.
   - *Alasan pemilihan*: Terbukti dalam literatur *Topic Modeling* memiliki korelasi tertinggi terhadap penilaian keterbacaan topik oleh pakar manusia. Nilai $C_v$ yang lebih tinggi menandakan kata-kata penciri klaster benar-benar berasal dari satu bidang keilmuan yang utuh.

2. **Silhouette Coefficient (Berbasis Jarak Cosine) — Metrik Kepadatan & Pemisahan Klaster**
   - Untuk setiap dokumen $i$, dihitung:

     $$s(i) = \frac{b(i) - a(i)}{\max\{a(i), b(i)\}}$$

     di mana $a(i)$ adalah rata-rata jarak *cosine* dokumen $i$ ke dokumen lain dalam klaster yang sama (*intra-cluster cohesion*), dan $b(i)$ adalah rata-rata jarak *cosine* minimum dokumen $i$ ke klaster lain terdekat (*inter-cluster separation*). Rentang nilai $[-1, 1]$; makin mendekati $1$ makin baik pemisahan klasternya.
   - *Alasan pemilihan*: Mengevaluasi seberapa tegas batas pemisahan antar-kelompok dokumen publikasi.

3. **Davies-Bouldin Index (DBI) & Metrik Spesifik Model (*Inertia / Reconstruction Error / Perplexity*)**
   - DBI mengukur rasio rata-rata kemiripan sebaran dalam klaster terhadap jarak antar pusat klaster (nilai makin **kecil** mendekati $0$ makin baik).
   - Dilengkapi kurva *Elbow* (*Inertia* pada K-Means, *Frobenius Reconstruction Error* pada NMF, dan *Log-Likelihood / Perplexity* pada LDA) untuk melihat titik siku perubahan kualitas model terhadap penambahan $K$.

4. **Validasi Interpretabilitas Domain (*Manual Topic-to-Domain Alignment*)**
   - Setelah pasangan algoritma dan nilai $K^*$ terbaik terpilih berdasarkan kurva *Coherence Score* dan *Silhouette Score*, dilakukan pembedahan isi tiap klaster dengan memeriksa **10–15 kata berbobot tertinggi** dan **5 judul artikel paling representatif** (berbobot keanggotaan tertinggi) pada setiap klaster.
   - Peneliti kemudian memetakan setiap klaster ke bidang kajian Prodi Sistem Informasi serta kesesuaiannya dengan fokus laboratorium (**Lab SOLUSI** dan **Lab MSI**) untuk dibahas secara kritis pada BAB IV.

---

## 2.7 Pemanfaatan Hasil untuk Pencocokan dan Visualisasi Streamlit (*Deployment*)

Sesuai tahap akhir CRISP-DM dan ketentuan luaran Final Project, hasil model *Cluster Analysis / Topic Modeling* terbaik dimanfaatkan ke dalam mekanisme rekomendasi berbasis bukti dan disajikan melalui aplikasi interaktif **Streamlit**.

### 2.7.1 Agregasi Profil Kepakaran Dosen dan Pencocokan Rencana Judul Skripsi
Hasil pemodelan dihubungkan ke kasus pemilihan dosen pembimbing melalui tiga langkah terukur:

1. **Perhitungan Kekuatan Dosen per Klaster Topik**:
   Untuk setiap dosen $l$ dan klaster topik $k$, dihitung bobot kekuatan bukti dengan mempertimbangkan derajat keanggotaan artikel $w_{p,k}$ pada klaster $k$ serta faktor kebaruan tahun terbit publikasi (*exponential recency decay* dengan waktu paruh $h = 2$ tahun):

   $$\text{recency}(p) = 0{,}5^{\max(0, \; Y_{\text{sekarang}} - Y_p) / h}$$

   $$\text{strength}(l, k) = \sum_{p \in P_l} \text{recency}(p) \cdot w_{p,k}, \qquad \text{score}(l, k) = \frac{\text{strength}(l, k)}{\text{strength}(l, k) + 2}$$

   Fungsi penyusutan (*shrinkage*) $\frac{x}{x+2}$ digunakan agar dosen yang kebetulan baru memiliki satu artikel tipis pada suatu topik tidak langsung mendominasi dosen yang konsisten menerbitkan banyak karya pada topik tersebut.

2. **Pencocokan Rencana Judul Skripsi Mahasiswa (*Query Matching*)**:
   Ketika mahasiswa memasukkan rencana judul (dan/atau ringkasan ide) skripsi $q$:
   - Teks $q$ dibersihkan dengan *pipeline preprocessing* yang identik, diubah menjadi vektor fitur $\mathbf{v}_q = \text{Vectorizer.transform}(q)$, lalu dipetakan ke distribusi klaster topik $\mathbf{w}_q = \text{Model.transform}(\mathbf{v}_q)$.
   - Sistem mengidentifikasi **Klaster Bidang Utama** (beserta bidang sekunder bila relevan) yang paling sesuai dengan ide mahasiswa.
   - Sistem menghitung **Cosine Similarity** antara $\mathbf{v}_q$ dan seluruh vektor artikel dosen pada klaster terkait untuk mengambil **Daftar Artikel Referensi Dosen** yang paling mirip dengan ide judul mahasiswa.

3. **Pemeringkatan Kandidat Dosen Pembimbing**:
   Skor kecocokan akhir tiap dosen terhadap rencana judul mahasiswa menggabungkan kecocokan distribusi klaster topik dosen dengan kedekatan artikel buktinya, kemudian diterjemahkan ke peringkat kandidat dosen beserta kategori kekuatan bukti (**Kuat**, **Cukup**, atau **Lemah**) dan daftar publikasi pendukungnya.

### 2.7.2 Rancangan Antarmuka Visualisasi pada Aplikasi Streamlit
Aplikasi **Streamlit** dirancang menjadi empat tampilan utama yang konsisten dengan laporan dan kode program Python:
1. **Eksplorasi Data (EDA)**: Ringkasan dataset mentah vs hasil pembersihan, grafik distribusi publikasi per tahun dan per dosen, proporsi bahasa, serta frekuensi kata/frasa sebelum dan sesudah *preprocessing*.
2. **Evaluasi & Pembedahan Model**: Grafik perbandingan *Coherence Score*, *Silhouette Score*, dan *Davies-Bouldin Index* antar algoritma (K-Means, LDA, NMF) pada berbagai nilai $K$, serta alasan pemilihan model terbaik.
3. **Peta Klaster Topik & Kepakaran Dosen**: Visualisasi proyeksi 2D klaster dokumen (PCA/UMAP), grafik kata kunci penciri (*top terms*) beserta nama bidang hasil pemetaan per klaster, serta *Heatmap* matriks distribusi kepakaran **Dosen × Klaster Topik**.
4. **Simulasi Pencocokan Judul & Rekomendasi Pembimbing**: Formulir interaktif tempat pengguna memasukkan rencana judul skripsi (atau memilih klaster bidang secara manual) untuk menampilkan klaster bidang yang cocok, artikel publikasi dosen paling relevan sebagai referensi, dan peringkat rekomendasi dosen pembimbing.
