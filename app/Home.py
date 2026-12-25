import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.db import get_conn, init_db
from src.ui import feature_card, inject_css, page_header

st.set_page_config(
    page_title="Analisis Konten & Sentimen Media Sosial",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()
page_header(
    title="Aplikasi Analisis Konten & Sentimen Media Sosial",
    subtitle=(
        "Platform terpadu untuk mengumpulkan, mengimpor, mengeksplorasi, "
        "menganalisis sentimen, memverifikasi, dan mengekspor wawasan dari "
        "konten publik media sosial."
    ),
    badge="Lab Business Analytics • Versi Pengembangan",
    chips=[
        "Instagram",
        "TikTok",
        "YouTube",
        "Facebook",
        "Threads",
        "X",
    ],
)

init_db()
try:
    conn = get_conn()
    try:
        total_posts = conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
        total_comments = conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
        total_predictions = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        total_verifications = conn.execute(
            "SELECT COUNT(*) FROM verification_history"
        ).fetchone()[0]
    finally:
        conn.close()
except Exception:
    total_posts = total_comments = total_predictions = total_verifications = 0

st.markdown(
    '<div class="section-kicker">Ringkasan Database</div>'
    '<div class="section-title">Angka Terkini Aplikasi</div>',
    unsafe_allow_html=True,
)

metric_cols = st.columns(4)
metric_cols[0].metric("📄 Total Unggahan", f"{total_posts:,}")
metric_cols[1].metric("💬 Total Komentar", f"{total_comments:,}")
metric_cols[2].metric("🤖 Hasil Prediksi", f"{total_predictions:,}")
metric_cols[3].metric("✅ Koreksi Terverifikasi", f"{total_verifications:,}")

st.markdown(
    '<div class="section-kicker">Alur Kerja</div>'
    '<div class="section-title">Dari Data Mentah Menjadi Insight</div>'
    '<div class="flow-strip">'
    '<div class="flow-step"><span>1</span>Impor / Tarik Data</div>'
    '<div class="flow-step"><span>2</span>Eksplorasi & Filter</div>'
    '<div class="flow-step"><span>3</span>Analisis Sentimen</div>'
    '<div class="flow-step"><span>4</span>Verifikasi Manusia</div>'
    '<div class="flow-step"><span>5</span>Dashboard & Ekspor</div>'
    '</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-kicker">Fitur Utama</div>'
    '<div class="section-title">Jelajahi Kemampuan Aplikasi</div>',
    unsafe_allow_html=True,
)

features = [
    (
        "📥",
        "Impor Data",
        "Unggah dataset CSV posts dan comments dengan validasi struktur, duplikasi, dan konflik database.",
        "pages/1_Impor.py",
    ),
    (
        "🕸️",
        "Koleksi Data",
        "Tarik postingan dan komentar publik dari Instagram, TikTok, YouTube, Facebook, Threads, dan X.",
        "pages/7_Koleksi_data.py",
    ),
    (
        "🔍",
        "Eksplorasi Data",
        "Telusuri komentar dan postingan hasil scraping dengan filter platform, kategori, tanggal, dan kata kunci.",
        "pages/2_Data.py",
    ),
    (
        "🤖",
        "Analisis Sentimen",
        "Jalankan inferensi model terpilih secara interaktif dan simpan hasil prediksi ke database.",
        "pages/3_Analisis.py",
    ),
    (
        "✅",
        "Verifikasi",
        "Periksa detail prediksi beserta konteks unggahan, lalu lakukan koreksi label secara transparan.",
        "pages/4_Verifikasi.py",
    ),
    (
        "📊",
        "Dashboard",
        "Pantau metrik utama, distribusi sentimen, komposisi platform, kategori, dan tren mingguan.",
        "pages/5_Dashboard.py",
    ),
    (
        "📤",
        "Ekspor Data",
        "Unduh dataset terfilter dalam format CSV beserta manifest metadata untuk kebutuhan reproduktibilitas.",
        "pages/6_Ekspor.py",
    ),
]

for start in range(0, len(features), 4):
    row = features[start:start + 4]
    cols = st.columns(len(row))
    for col, (icon, title, description, link) in zip(cols, row):
        with col:
            feature_card(icon, title, description, link)

st.markdown(
    '<div class="app-footer">© 2026 Lab Business Analytics • '
    'Aplikasi Analisis Konten dan Sentimen Media Sosial</div>',
    unsafe_allow_html=True,
)
