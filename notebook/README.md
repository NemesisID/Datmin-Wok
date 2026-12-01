# Panduan Folder `notebook/` — Final Project Data Mining

Folder ini berisi rangkaian notebook Python terpisah untuk setiap tahapan *Data Preparation*, 6 skenario pemodelan *Cluster Analysis* (*Document Clustering & Topic Modeling*), serta komparasi akhir untuk aplikasi Streamlit.

## 1. Daftar File & Penjelasannya

| File | Peran | Output yang Dihasilkan |
|---|---|---|
| `01_data_preparation.ipynb` | Eksplorasi data mentah (`hasil_publikasi_dosen_final.csv`), pembersihan disambiguasi biomedis, deduplikasi *co-authorship*, pemisahan *Abdimas*, pembersihan judul dwibahasa, & pemilihan fitur | `data/processed/publikasi_penelitian_clean.csv`, `dosen_publikasi_relasi.csv`, `ringkasan_data_prep.json` |
| `eval_utils.py` | Modul utilitas bersama untuk pembobotan TF-IDF/BoW, ekstraksi c-TF-IDF, metrik evaluasi (*NPMI Coherence*, *C_v* opsional, *Topic Diversity*, *Silhouette Native & Common*, *DBI*, *Calinski-Harabasz*), serta simulasi rekomendasi artikel & dosen | Diimpor oleh notebook `02`–`07` |
| `02_skenario1_tfidf_kmeans.ipynb` | **Skenario 1 (S1)**: `TF-IDF L2 + K-Means` (*Baseline Hard Clustering*) | `data/results/S1/`, `models/s1_tfidf_kmeans.joblib` |
| `03_skenario2_tfidf_lsa_kmeans.ipynb` | **Skenario 2 (S2)**: `TF-IDF L2 + TruncatedSVD (LSA) + L2 Norm + K-Means` | `data/results/S2/`, `models/s2_lsa_kmeans.joblib` |
| `04_skenario3_tfidf_lsa_agglomerative.ipynb` | **Skenario 3 (S3)**: `TF-IDF L2 + LSA + Agglomerative Clustering` (*Ward* vs *Cosine-Average* + Dendrogram) | `data/results/S3/`, `models/s3_lsa_agglomerative.joblib` |
| `05_skenario4_bow_lda.ipynb` | **Skenario 4 (S4)**: `Bag-of-Words + LDA` (*Probabilistic Soft Topic Modeling*) | `data/results/S4/`, `models/s4_bow_lda.joblib` |
| `06_skenario5_tfidf_nmf.ipynb` | **Skenario 5 (S5)**: `TF-IDF L2 + NMF` (*Frobenius* vs *KL-Divergence* + Heatmap Dosen × Topik) | `data/results/S5/`, `models/s5_tfidf_nmf.joblib` |
| `07_skenario6_sbert_umap_kmeans_hdbscan.ipynb` | **Skenario 6 (S6A & S6B)**: `Multilingual Sentence-BERT + UMAP + K-Means / HDBSCAN` (*Semantic Clustering*) | `data/results/S6A/`, `data/results/S6B/`, `models/s6_sbert_artifacts.joblib` |
| `08_perbandingan_semua_skenario.ipynb` | **Komparasi Akhir**: Membaca seluruh hasil `S1`–`S6B` dan membuat tabel & grafik perbandingan BAB III–IV | `data/results/master_comparison.csv` |

---

## 2. Urutan Eksekusi

1. **Wajib pertama:** Jalankan `01_data_preparation.ipynb` sampai selesai agar file bersih tersedia di `data/processed/`.
2. **Jalankan skenario pemodelan (`02` sampai `07`)** secara berurutan atau bebas satu per satu.
3. **Terakhir:** Jalankan `08_perbandingan_semua_skenario.ipynb` untuk menghasilkan tabel dan grafik komparasi akhir semua model.

---

## 3. Dependensi Python

Untuk **Notebook `01` s.d. `06` dan `08`**:
```bash
pip install pandas numpy matplotlib seaborn scikit-learn scipy joblib
```

Tambahan opsional untuk menghitung *Topic Coherence $C_v$* (selain NPMI bawaan yang sudah berjalan tanpa `gensim`):
```bash
pip install gensim
```

Tambahan khusus **Notebook `07` (Skenario 6 — Semantic Embedding Clustering)** (memakai `sklearn.cluster.HDBSCAN` bawaan scikit-learn, sehingga tidak memerlukan paket eksternal `hdbscan`):
```bash
pip install sentence-transformers umap-learn
```
