"""Utilitas evaluasi dan rekomendasi bersama untuk seluruh skenario clustering."""

from __future__ import annotations

import html
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    silhouette_score,
)
from sklearn.metrics.pairwise import cosine_similarity

K_RANGE = [5, 6, 7, 8, 9, 10, 12]

DEFAULT_TEST_QUERIES = [
    "Perancangan UI/UX Aplikasi Mobile Pemesanan Makanan Menggunakan Design Thinking",
    "Audit Tata Kelola Teknologi Informasi Menggunakan Framework COBIT 2019",
    "Analisis Faktor Penerimaan Pengguna Aplikasi Dompet Digital Menggunakan UTAUT2",
    "Analisis Sentimen Ulasan Aplikasi E-Commerce Menggunakan Support Vector Machine",
    "Rancang Bangun Sistem Informasi Manajemen Inventaris Berbasis Web dengan Laravel",
    "Sistem Pendukung Keputusan Pemilihan Karyawan Terbaik Menggunakan Metode TOPSIS",
]

# Aturan normalisasi ringan agar query mahasiswa selaras dengan token judul_clean
_QUERY_PHRASE_RULES = [
    (re.compile(r"\bui\s*/\s*ux\b", re.I), "ui_ux"),
    (re.compile(r"\buser\s+interface\b|\bantarmuka\b", re.I), "user_interface"),
    (re.compile(r"\buser\s+experience\b|\bpengalaman\s+pengguna\b", re.I), "user_experience"),
    (re.compile(r"\bdesign\s+thinking\b", re.I), "design_thinking"),
    (re.compile(r"\bsystem\s+usability\s+scale\b", re.I), "sus"),
    (re.compile(r"\bsentiment\s+analysis\b|\banalisis\s+sentimen\b", re.I), "sentiment_analysis"),
    (re.compile(r"\bsupport\s+vector\s+machine\b", re.I), "svm"),
    (re.compile(r"\bnaive\s+bayes\b", re.I), "naive_bayes"),
    (re.compile(r"\brandom\s+forest\b", re.I), "random_forest"),
    (re.compile(r"\bdeep\s+learning\b", re.I), "deep_learning"),
    (re.compile(r"\bmachine\s+learning\b", re.I), "machine_learning"),
    (re.compile(r"\bdata\s+mining\b", re.I), "data_mining"),
    (re.compile(r"\bdelone\s*(?:&|and|dan)?\s*mclean\b", re.I), "delone_mclean"),
    (re.compile(r"\butaut\s*2\b|\butaut2\b", re.I), "utaut"),
    (re.compile(r"\btechnology\s+acceptance\s+model\b", re.I), "tam"),
    (re.compile(r"\bpenerimaan\s+pengguna\b|\badopsi\s+teknologi\b", re.I), "user_acceptance"),
    (re.compile(r"\bcobit\s*(?:5|2019|4\.1)?\b", re.I), "cobit"),
    (re.compile(r"\btata\s+kelola\s*(?:ti|teknologi\s+informasi|it)?\b", re.I), "it_governance"),
    (re.compile(r"\baudit\s+(?:sistem\s+informasi|ti|teknologi\s+informasi)\b", re.I), "it_audit"),
    (
        re.compile(
            r"\bsistem\s+pendukung\s+keputusan\b|\bdecision\s+support\s+system\b", re.I
        ),
        "spk",
    ),
    (re.compile(r"\brancang\s+bangun\b", re.I), "rancang_bangun"),
    (re.compile(r"\be-commerce\b|\be\s+commerce\b", re.I), "ecommerce"),
    (re.compile(r"\bblack\s*-?\s*box\b", re.I), "blackbox"),
]

_QUERY_STOPWORDS = {
    "yang",
    "dan",
    "di",
    "ke",
    "dari",
    "pada",
    "untuk",
    "dengan",
    "dalam",
    "menggunakan",
    "berbasis",
    "sistem",
    "informasi",
    "aplikasi",
    "metode",
    "analisis",
    "perancangan",
    "pengembangan",
    "implementasi",
    "studi",
    "kasus",
    "framework",
    "the",
    "of",
    "and",
    "in",
    "to",
    "for",
    "using",
    "based",
}

_KEEP_2CHAR = {"ai", "ui", "ux", "bi", "ml", "it", "xp", "ar", "vr", "hr"}


def clean_query_basic(text: str) -> str:
    """Bersihkan teks query mahasiswa agar sejalan dengan token judul_clean."""
    if not isinstance(text, str) or not text.strip():
        return ""
    t = unicodedata.normalize("NFKC", html.unescape(text)).lower()
    t = re.sub(r'[""\'\'""`]', " ", t)
    t = re.sub(r"[–—]", " ", t)
    for pattern, repl in _QUERY_PHRASE_RULES:
        t = pattern.sub(f" {repl} ", t)
    t = re.sub(r"[^a-z0-9_\s]", " ", t)
    t = re.sub(r"\b\d+\b", " ", t)
    tokens = []
    for tok in t.split():
        tok = tok.strip("_")
        if not tok or tok in _QUERY_STOPWORDS:
            continue
        if len(tok) < 3 and tok not in _KEEP_2CHAR:
            continue
        tokens.append(tok)
    return " ".join(tokens)


def load_modeling_corpus(data_dir: str | Path = "../data") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Muat korpus bersih penelitian dan relasi dosen-publikasi."""
    base = Path(data_dir)
    processed = base / "processed"
    corpus_path = processed / "publikasi_penelitian_clean.csv"
    relasi_path = processed / "dosen_publikasi_relasi.csv"
    if not corpus_path.exists() or not relasi_path.exists():
        raise FileNotFoundError(
            "File hasil Data Preparation belum ditemukan. "
            "Jalankan notebook/01_data_preparation.ipynb terlebih dahulu agar "
            f"'{corpus_path}' dan '{relasi_path}' tersedia."
        )
    df = pd.read_csv(corpus_path, encoding="utf-8-sig")
    df["judul_clean"] = df["judul_clean"].fillna("").astype(str)
    df["Judul"] = df["Judul"].fillna("").astype(str)
    df_relasi = pd.read_csv(relasi_path, encoding="utf-8-sig")
    return df, df_relasi


def build_tfidf_matrix(texts: pd.Series | list[str]) -> tuple[TfidfVectorizer, Any]:
    """Bangun matriks TF-IDF L2-normalized standar proyek."""
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.85,
        sublinear_tf=True,
        norm="l2",
    )
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix


def build_bow_matrix(texts: pd.Series | list[str]) -> tuple[CountVectorizer, Any]:
    """Bangun matriks Bag-of-Words diskrit standar untuk LDA."""
    vectorizer = CountVectorizer(
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.85,
    )
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix


def extract_ctfidf_top_terms(
    texts: pd.Series | list[str],
    labels: np.ndarray | list[int],
    top_n: int = 10,
) -> dict[int, list[str]]:
    """Ekstrak Top-N kata penciri tiap klaster berbasis c-TF-IDF (abaikan label -1)."""
    text_list = list(texts)
    label_arr = np.asarray(labels)
    unique_labels = sorted(int(lbl) for lbl in np.unique(label_arr) if int(lbl) != -1)
    if not unique_labels:
        return {}

    cluster_docs = []
    for lbl in unique_labels:
        joined = " ".join(
            text_list[idx] for idx in np.where(label_arr == lbl)[0] if text_list[idx]
        )
        cluster_docs.append(joined)

    vec = CountVectorizer(ngram_range=(1, 2), min_df=1)
    tf = vec.fit_transform(cluster_docs).toarray().astype(float)
    terms = np.array(vec.get_feature_names_out())

    # c-TF-IDF: tf_c_t / total_words_c * log(1 + avg_words_per_cluster / total_tf_t)
    row_sums = np.maximum(tf.sum(axis=1, keepdims=True), 1.0)
    tf_norm = tf / row_sums
    avg_len = float(row_sums.mean())
    col_sums = np.maximum(tf.sum(axis=0, keepdims=True), 1.0)
    idf = np.log1p(avg_len / col_sums)
    ctfidf = tf_norm * idf

    top_terms: dict[int, list[str]] = {}
    for row_idx, lbl in enumerate(unique_labels):
        order = ctfidf[row_idx].argsort()[::-1][:top_n]
        top_terms[lbl] = [str(terms[i]) for i in order if ctfidf[row_idx, i] > 0]
    return top_terms


def extract_matrix_top_terms(
    components: np.ndarray,
    feature_names: np.ndarray | list[str],
    top_n: int = 10,
) -> dict[int, list[str]]:
    """Ekstrak Top-N kata per topik langsung dari matriks topik-kata (LDA / NMF)."""
    names = np.asarray(feature_names)
    top_terms: dict[int, list[str]] = {}
    for topic_idx, weights in enumerate(components):
        order = np.asarray(weights).argsort()[::-1][:top_n]
        top_terms[int(topic_idx)] = [str(names[i]) for i in order if weights[i] > 0]
    return top_terms


def _build_ngram_doc_sets(tokenized_docs: list[list[str]]) -> list[set[str]]:
    """Ubah daftar token dokumen menjadi himpunan unigram + bigram per dokumen."""
    doc_sets: list[set[str]] = []
    for toks in tokenized_docs:
        items = set(toks)
        if len(toks) >= 2:
            items.update(f"{toks[i]} {toks[i + 1]}" for i in range(len(toks) - 1))
        doc_sets.append(items)
    return doc_sets


def compute_npmi_coherence(
    top_terms_by_cluster: dict[int, list[str]],
    tokenized_docs: list[list[str]],
    eps: float = 1e-12,
) -> float:
    """Hitung rata-rata NPMI Topic Coherence pada himpunan dokumen yang seragam."""
    if not top_terms_by_cluster or not tokenized_docs:
        return 0.0

    doc_sets = _build_ngram_doc_sets(tokenized_docs)
    n_docs = len(doc_sets)
    needed_terms = {t for terms in top_terms_by_cluster.values() for t in terms}

    term_doc_ids: dict[str, set[int]] = {t: set() for t in needed_terms}
    for doc_id, items in enumerate(doc_sets):
        for term in items & needed_terms:
            term_doc_ids[term].add(doc_id)

    topic_scores: list[float] = []
    for terms in top_terms_by_cluster.values():
        if len(terms) < 2:
            continue
        pair_scores: list[float] = []
        for i in range(len(terms)):
            for j in range(i + 1, len(terms)):
                docs_i = term_doc_ids.get(terms[i], set())
                docs_j = term_doc_ids.get(terms[j], set())
                if not docs_i or not docs_j:
                    continue
                p_i = len(docs_i) / n_docs
                p_j = len(docs_j) / n_docs
                p_ij = len(docs_i & docs_j) / n_docs
                if p_ij <= 0:
                    npmi = -1.0
                else:
                    pmi = math.log((p_ij + eps) / (p_i * p_j + eps))
                    npmi = pmi / (-math.log(p_ij + eps))
                pair_scores.append(npmi)
        if pair_scores:
            topic_scores.append(float(np.mean(pair_scores)))
    return round(float(np.mean(topic_scores)), 4) if topic_scores else 0.0


def compute_cv_coherence(
    top_terms_by_cluster: dict[int, list[str]],
    tokenized_docs: list[list[str]],
) -> float | None:
    """Hitung C_v coherence jika gensim terpasang; kembalikan None jika tidak tersedia."""
    try:
        from gensim.corpora import Dictionary
        from gensim.models.coherencemodel import CoherenceModel
    except ImportError:
        return None

    # Gensim membutuhkan token tunggal; ubah spasi bigram menjadi underscore bila perlu
    docs_underscored = []
    for toks in tokenized_docs:
        bigrams = [f"{toks[i]}_{toks[i + 1]}" for i in range(len(toks) - 1)]
        docs_underscored.append(toks + bigrams)

    topics = [[t.replace(" ", "_") for t in terms] for terms in top_terms_by_cluster.values() if terms]
    if not topics:
        return None
    dictionary = Dictionary(docs_underscored)
    valid_topics = [[w for w in topic if w in dictionary.token2id] for topic in topics]
    valid_topics = [t for t in valid_topics if len(t) >= 2]
    if not valid_topics:
        return None
    cm = CoherenceModel(
        topics=valid_topics,
        texts=docs_underscored,
        dictionary=dictionary,
        coherence="c_v",
    )
    return round(float(cm.get_coherence()), 4)


def compute_topic_diversity(top_terms_by_cluster: dict[int, list[str]], top_n: int = 10) -> float:
    """Hitung Topic Diversity = jumlah kata unik / (jumlah_klaster * top_n)."""
    if not top_terms_by_cluster:
        return 0.0
    all_terms = [term for terms in top_terms_by_cluster.values() for term in terms[:top_n]]
    if not all_terms:
        return 0.0
    return round(len(set(all_terms)) / len(all_terms), 4)


def _safe_dense(matrix: Any) -> np.ndarray:
    return matrix.toarray() if hasattr(matrix, "toarray") else np.asarray(matrix)


def compute_cluster_metrics(
    *,
    labels: np.ndarray | list[int],
    X_native: Any,
    X_common_tfidf: Any,
    top_terms_by_cluster: dict[int, list[str]],
    tokenized_docs: list[list[str]],
    ref_tags: pd.Series | list[str] | None = None,
    fit_time_sec: float = 0.0,
) -> dict[str, Any]:
    """Hitung seluruh metrik evaluasi klaster secara seragam lintas-skenario."""
    label_arr = np.asarray(labels, dtype=int)
    non_outlier_mask = label_arr != -1
    clean_labels = label_arr[non_outlier_mask]
    unique_clusters = np.unique(clean_labels)
    n_clusters_found = int(len(unique_clusters))
    outlier_count = int((label_arr == -1).sum())
    outlier_pct = round(100.0 * outlier_count / max(len(label_arr), 1), 2)

    sizes = Counter(clean_labels.tolist())
    min_size = int(min(sizes.values())) if sizes else 0
    max_size = int(max(sizes.values())) if sizes else 0
    mean_size = float(np.mean(list(sizes.values()))) if sizes else 1.0
    balance_ratio = round(max_size / max(mean_size, 1e-9), 3) if sizes else 0.0

    sil_native = float("nan")
    sil_common = float("nan")
    dbi = float("nan")
    chi = float("nan")

    if n_clusters_found >= 2 and len(clean_labels) > n_clusters_found:
        native_sub = _safe_dense(X_native)[non_outlier_mask]
        common_sub = _safe_dense(X_common_tfidf)[non_outlier_mask]

        # Gunakan cosine untuk ruang teks/embedding; fallback euclidean bila ada vektor nol
        try:
            sil_native = round(float(silhouette_score(native_sub, clean_labels, metric="cosine")), 4)
        except Exception:
            sil_native = round(float(silhouette_score(native_sub, clean_labels, metric="euclidean")), 4)

        try:
            sil_common = round(float(silhouette_score(common_sub, clean_labels, metric="cosine")), 4)
        except Exception:
            sil_common = float("nan")

        dbi = round(float(davies_bouldin_score(native_sub, clean_labels)), 4)
        chi = round(float(calinski_harabasz_score(native_sub, clean_labels)), 2)

    coherence_npmi = compute_npmi_coherence(top_terms_by_cluster, tokenized_docs)
    coherence_cv = compute_cv_coherence(top_terms_by_cluster, tokenized_docs)
    topic_diversity = compute_topic_diversity(top_terms_by_cluster)

    ari_posthoc = float("nan")
    nmi_posthoc = float("nan")
    if ref_tags is not None and n_clusters_found >= 2:
        tags_sub = np.asarray(list(ref_tags))[non_outlier_mask]
        ari_posthoc = round(float(adjusted_rand_score(tags_sub, clean_labels)), 4)
        nmi_posthoc = round(float(normalized_mutual_info_score(tags_sub, clean_labels)), 4)

    return {
        "n_clusters_found": n_clusters_found,
        "outlier_count": outlier_count,
        "outlier_pct": outlier_pct,
        "coherence_npmi": coherence_npmi,
        "coherence_cv": coherence_cv,
        "topic_diversity": topic_diversity,
        "silhouette_native": sil_native,
        "silhouette_common_tfidf": sil_common,
        "davies_bouldin": dbi,
        "calinski_harabasz": chi,
        "min_cluster_size": min_size,
        "max_cluster_size": max_size,
        "balance_ratio": balance_ratio,
        "ari_posthoc": ari_posthoc,
        "nmi_posthoc": nmi_posthoc,
        "fit_time_sec": round(float(fit_time_sec), 3),
    }


def save_scenario_artifacts(
    results_dir: str | Path,
    scenario_code: str,
    summary_row: dict[str, Any],
    sweep_df: pd.DataFrame,
    doc_clusters_df: pd.DataFrame,
    top_terms_by_cluster: dict[int, list[str]],
) -> Path:
    """Simpan ringkasan metrik, sweep, hasil klaster dokumen, dan top terms."""
    out_dir = Path(results_dir) / scenario_code
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "summary.json").write_text(
        json.dumps(summary_row, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    sweep_df.to_csv(out_dir / "k_sweep.csv", index=False, encoding="utf-8-sig")
    doc_clusters_df.to_csv(out_dir / "doc_clusters.csv", index=False, encoding="utf-8-sig")
    (out_dir / "top_terms.json").write_text(
        json.dumps({str(k): v for k, v in top_terms_by_cluster.items()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return out_dir


def _evidence_label(score: float) -> str:
    if score < 0.20:
        return "Lemah"
    if score <= 0.45:
        return "Cukup"
    return "Kuat"


def recommend_articles_and_lecturers(
    *,
    query_text: str,
    df_docs: pd.DataFrame,
    df_relasi: pd.DataFrame,
    cluster_labels: np.ndarray | list[int],
    query_vector_common: Any,
    corpus_vectors_common: Any,
    predicted_cluster: int,
    top_terms_by_cluster: dict[int, list[str]],
    top_n_papers: int = 5,
    top_n_lecturers: int = 3,
) -> dict[str, Any]:
    """Cocokkan query mahasiswa ke klaster, artikel referensi dosen, dan kandidat pembimbing."""
    sims = cosine_similarity(query_vector_common, corpus_vectors_common).ravel()
    labels_arr = np.asarray(cluster_labels, dtype=int)

    work = df_docs[["paper_id", "Judul", "Tahun", "Jurnal", "daftar_dosen", "metode_terdeteksi", "recency_weight", "DOI_Link"]].copy()
    work["cluster_id"] = labels_arr
    work["similarity"] = sims

    # Prioritaskan artikel dalam klaster terpilih; bila terlalu sedikit (< top_n_papers), lengkapi global
    in_cluster = work[work["cluster_id"] == predicted_cluster].sort_values(
        ["similarity", "recency_weight"], ascending=[False, False]
    )
    if len(in_cluster) >= top_n_papers:
        top_papers = in_cluster.head(top_n_papers)
    else:
        fallback = work.sort_values(["similarity", "recency_weight"], ascending=[False, False])
        top_papers = pd.concat([in_cluster, fallback]).drop_duplicates("paper_id").head(top_n_papers)

    # Agregasi kandidat dosen dari artikel yang relevan (similarity > 0 atau dalam klaster)
    rel = df_relasi.merge(
        work[["paper_id", "cluster_id", "similarity", "recency_weight"]],
        on="paper_id",
        how="inner",
    )
    rel["in_cluster_bonus"] = np.where(rel["cluster_id"] == predicted_cluster, 1.0, 0.25)
    rel["contribution"] = rel["recency_weight"] * np.maximum(rel["similarity"], 0.05) * rel["in_cluster_bonus"]

    lect_scores = (
        rel[rel["cluster_id"] == predicted_cluster]
        .groupby("Dosen", as_index=False)
        .agg(
            paper_di_klaster=("paper_id", "nunique"),
            avg_similarity=("similarity", "mean"),
            strength=("contribution", "sum"),
        )
    )
    if lect_scores.empty:
        lect_scores = (
            rel.groupby("Dosen", as_index=False)
            .agg(
                paper_di_klaster=("paper_id", "nunique"),
                avg_similarity=("similarity", "mean"),
                strength=("contribution", "sum"),
            )
        )
    lect_scores["score"] = lect_scores["strength"] / (lect_scores["strength"] + 2.0)
    lect_scores["label_bukti"] = lect_scores["score"].apply(_evidence_label)
    lect_scores = lect_scores.sort_values(
        ["score", "paper_di_klaster", "avg_similarity"], ascending=[False, False, False]
    ).head(top_n_lecturers)

    return {
        "query": query_text,
        "predicted_cluster": int(predicted_cluster),
        "cluster_terms": top_terms_by_cluster.get(int(predicted_cluster), [])[:8],
        "top_papers": top_papers,
        "top_lecturers": lect_scores,
    }


def display_cluster_summary(
    df_docs: pd.DataFrame,
    labels: np.ndarray | list[int],
    top_terms_by_cluster: dict[int, list[str]],
    n_examples: int = 3,
) -> pd.DataFrame:
    """Buat tabel ringkasan tiap klaster: ukuran, top-10 kata penciri, dan contoh judul."""
    arr = np.asarray(labels, dtype=int)
    rows = []
    for cid in sorted(int(c) for c in np.unique(arr)):
        idx = np.where(arr == cid)[0]
        examples = df_docs.iloc[idx]["Judul"].head(n_examples).tolist()
        rows.append(
            {
                "cluster_id": cid,
                "jumlah_artikel": int(len(idx)),
                "top_terms": ", ".join(top_terms_by_cluster.get(cid, ["(outlier)"])),
                "contoh_judul": " | ".join(examples),
            }
        )
    return pd.DataFrame(rows)


def plot_k_sweep(sweep_df: pd.DataFrame, x_col: str, title: str) -> None:
    """Plot kurva metrik evaluasi lintas jumlah klaster K."""
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.2))
    sns.lineplot(data=sweep_df, x=x_col, y="coherence_npmi", marker="o", ax=axes[0], color="#2563eb")
    axes[0].set_title("NPMI Topic Coherence (Lebih Tinggi Lebih Baik)")
    axes[0].set_xlabel(x_col)

    sns.lineplot(data=sweep_df, x=x_col, y="silhouette_native", marker="o", ax=axes[1], label="Native", color="#059669")
    if "silhouette_common_tfidf" in sweep_df.columns and sweep_df["silhouette_common_tfidf"].notna().any():
        sns.lineplot(
            data=sweep_df,
            x=x_col,
            y="silhouette_common_tfidf",
            marker="s",
            ax=axes[1],
            label="Common TF-IDF",
            color="#d97706",
        )
    axes[1].set_title("Silhouette Score Cosine (Lebih Tinggi Lebih Baik)")
    axes[1].set_xlabel(x_col)

    sns.lineplot(data=sweep_df, x=x_col, y="davies_bouldin", marker="o", ax=axes[2], color="#dc2626")
    axes[2].set_title("Davies-Bouldin Index (Lebih Rendah Lebih Baik)")
    axes[2].set_xlabel(x_col)

    plt.suptitle(title, fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.show()


def plot_2d_projection(
    vectors: Any,
    labels: np.ndarray | list[int],
    title: str,
    already_2d: bool = False,
) -> None:
    """Visualisasi sebaran dokumen 2D (TruncatedSVD jika vektor berdimensi > 2)."""
    if already_2d:
        coords = _safe_dense(vectors)[:, :2]
    else:
        svd = TruncatedSVD(n_components=2, random_state=42)
        coords = svd.fit_transform(vectors)

    plot_df = pd.DataFrame(
        {
            "x": coords[:, 0],
            "y": coords[:, 1],
            "cluster": [f"Outlier (-1)" if int(c) == -1 else f"Klaster {int(c)}" for c in labels],
        }
    )
    plt.figure(figsize=(10, 6))
    sns.scatterplot(
        data=plot_df,
        x="x",
        y="y",
        hue="cluster",
        palette="tab10",
        alpha=0.75,
        s=45,
    )
    plt.title(title)
    plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left", borderaxespad=0)
    plt.tight_layout()
    plt.show()
