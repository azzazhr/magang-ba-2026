import sys
from pathlib import Path

# Tambahkan direktori root proyek ke sys.path paling awal
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import os
import streamlit as st
import sqlite3
import pandas as pd
from src.predict import load_model, predict_and_store
from src.db import get_conn, init_db
from src.ui import inject_css, page_header

st.set_page_config(page_title="Analisis Sentimen", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

inject_css()
page_header(
    title="Analisis Sentimen",
    subtitle=(
        "Jalankan inferensi model terpilih secara interaktif untuk menilai "
        "sentimen komentar dan menyimpan hasilnya ke database."
    ),
    badge="Tahap 3 • Inferensi Model",
    chips=["Model tersimpan", "Inferensi batch", "Simpan otomatis ke database"],
)

init_db()
conn = get_conn()

# ==========================================
# 1. TAMPILKAN INFORMASI MODEL AKTIF
# ==========================================
st.subheader("1. Informasi Model Aktif")
try:
    clf, card = load_model()
    st.success(f"Model Aktif: **{card.get('model_id')}**")
    st.info(f"Versi/ID: `{card.get('experiment_id')}` | Max Length: `{card.get('max_length')}` | Score Type: `{card.get('score_type')}`")
except Exception as e:
    st.error(f"Gagal memuat model: {e}")
    st.stop()
# ==========================================
# 2. FILTER KOMENTAR & EKSEKUSI ANALISIS
# ==========================================
st.subheader("2. Filter Komentar untuk Dianalisis")

source_filter = st.selectbox("Pilih Sumber Data", ["Semua Data", "Validation Set (Contoh)"])

if st.button("Jalankan Analisis"):
    with st.spinner("Sedang memproses prediksi model..."):
        candidate_query = """
            SELECT c.comment_id
            FROM comments c
            WHERE NOT EXISTS (
                SELECT 1
                FROM predictions p
                WHERE p.comment_id = c.comment_id
                  AND p.model_version = ?
            )
        """
        query_params = [card.get("experiment_id")]
        if source_filter == "Validation Set (Contoh)":
            candidate_query += (
                " AND lower(COALESCE(c.split, '')) "
                "IN ('validation', 'val', 'validasi')"
            )
        candidate_query += " ORDER BY c.comment_id LIMIT 50"

        candidates = pd.read_sql(candidate_query, conn, params=query_params)
        sample_ids = candidates["comment_id"].tolist()
        if not sample_ids:
            st.warning("Tidak ada komentar baru yang belum dianalisis untuk sumber data ini.")
            st.stop()

        processed_count = predict_and_store(conn, sample_ids)

        st.success(f"Analisis selesai! Sebanyak **{processed_count} komentar** berhasil diproses dan disimpan.")
        st.info(f"Metadata tercatat dengan Model Version: `{card.get('experiment_id')}`")

# ==========================================
# 3. PRATINJAU HASIL PREDIKSI DARI DATABASE
# ==========================================
st.subheader("3. Pratinjau Hasil Prediksi Terbaru")
try:
    df_preds = pd.read_sql("""
        SELECT c.text_original, p.predicted_label, p.score, p.predicted_at, p.model_version
        FROM predictions p
        JOIN comments c ON p.comment_id = c.comment_id
        ORDER BY p.prediction_id DESC
        LIMIT 10
    """, conn)
    
    if not df_preds.empty:
        st.write("10 Riwayat Prediksi Terakhir:")
        st.dataframe(df_preds, use_container_width=True)
    else:
        st.info("Belum ada data prediksi yang tersimpan di database.")
except Exception as e:
    st.info("Menunggu eksekusi analisis pertama...")

conn.close()
