import os
import streamlit as st
import pandas as pd
import sys

# Menambahkan path src agar dapat diimpor secara aman
try:
    current_dir = os.path.dirname(os.path.abspath(__file__))
except NameError:
    current_dir = os.getcwd()

sys.path.append(os.path.abspath(os.path.join(current_dir, '../../')))
from src.db import get_conn, init_db
from src.queries import filter_comments, filter_posts
from src.ui import inject_css, page_header

st.set_page_config(page_title="Eksplorasi & Filter Data", page_icon="🔍", layout="wide", initial_sidebar_state="expanded")

inject_css(has_sidebar=True)
page_header(
    title="Eksplorasi & Filter Data",
    subtitle=(
        "Gunakan panel filter di sidebar sebelah kiri untuk menyaring data "
        "komentar dan postingan hasil scraping secara dinamis."
    ),
    badge="Tahap 2 • Eksplorasi Data",
    chips=["Filter sidebar", "Data Komentar", "Data Postingan", "Pencarian kata kunci"],
)

init_db()

# --- KONTROL FILTER DI SIDEBAR ---
st.sidebar.header("Filter Data Lanjutan")

# Ambil koneksi database terlebih dahulu untuk memuat platform unik secara dinamis.
# Platform baku selalu ditawarkan (meski belum ada barisnya di database),
# ditambah nilai platform lain yang sudah ada di database (mis. Twitter lama).
PLATFORM_BAKU = ["Instagram", "TikTok", "YouTube", "Facebook", "Threads", "X"]
conn = get_conn()
try:
    df_all = pd.read_sql("SELECT DISTINCT platform FROM comments", conn)
    db_platforms = [
        str(value).strip()
        for value in df_all['platform'].dropna().unique().tolist()
        if str(value).strip() and str(value).strip().lower() != "nan"
    ]
except Exception:
    db_platforms = []
available_platforms = PLATFORM_BAKU + [
    platform for platform in sorted(set(db_platforms))
    if platform not in PLATFORM_BAKU
]

# 1. Filter Platform (menggunakan multiselect agar TikTok dan lainnya bisa dipilih)
platforms_selected = st.sidebar.multiselect(
    "Pilih Platform:",
    available_platforms,
    default=available_platforms
)

# 2. Filter Rentang Tanggal
date_from = st.sidebar.date_input("Dari Tanggal:", value=None)
date_to = st.sidebar.date_input("Sampai Tanggal:", value=None)

# 3. Filter Kategori Konten (termasuk kategori hasil Koleksi Data, mis. Riset_*)
try:
    df_categories = pd.concat([
        pd.read_sql(
            "SELECT DISTINCT content_category FROM comments "
            "WHERE content_category IS NOT NULL AND TRIM(content_category) <> ''",
            conn,
        ),
        pd.read_sql(
            "SELECT DISTINCT content_category FROM posts "
            "WHERE content_category IS NOT NULL AND TRIM(content_category) <> ''",
            conn,
        ),
    ])
    db_categories = df_categories['content_category'].dropna().astype(str).str.strip()
    db_categories = [c for c in db_categories.unique().tolist() if c and c.lower() != "nan"]
except Exception:
    db_categories = []
available_categories = ["Sosial", "Ekonomi", "Pendidikan"] + [
    category for category in sorted(db_categories)
    if category not in ["Sosial", "Ekonomi", "Pendidikan"]
]
categories_selected = st.sidebar.multiselect(
    "Pilih Kategori:",
    available_categories,
    default=[]
)

# 4. Filter Kata Kunci
keyword = st.sidebar.text_input("Kata Kunci Teks:", "")

# Konversi input menjadi argumen (None jika kosong)
platforms_arg = platforms_selected if platforms_selected else None
categories_arg = categories_selected if categories_selected else None
date_from_arg = date_from if date_from else None
date_to_arg = date_to if date_to else None
keyword_arg = keyword if keyword else None

# Eksekusi fungsi filter_comments dan filter_posts dengan koneksi yang sama
df_res = filter_comments(
    conn,
    platforms=platforms_arg,
    date_from=date_from_arg,
    date_to=date_to_arg,
    categories=categories_arg,
    keyword=keyword_arg
)
df_posts_res = filter_posts(
    conn,
    platforms=platforms_arg,
    date_from=date_from_arg,
    date_to=date_to_arg,
    categories=categories_arg,
    keyword=keyword_arg
)
conn.close()

try:
    df_res = (
        df_res.assign(
            _urut=pd.to_datetime(
                df_res["commented_at"], errors="coerce", format="mixed", dayfirst=True
            )
        )
        .sort_values("_urut", ascending=False, na_position="last")
        .drop(columns=["_urut"])
    )
except Exception:
    pass

try:
    df_posts_res = (
        df_posts_res.assign(
            _urut=pd.to_datetime(
                df_posts_res["published_at"],
                errors="coerce",
                utc=True,
                format="mixed",
                dayfirst=True,
            )
        )
        .sort_values("_urut", ascending=False, na_position="last")
        .drop(columns=["_urut"])
    )
except Exception:
    pass

# --- TAMPILAN UTAMA ---
tab_komentar, tab_postingan = st.tabs(["💬 Data Komentar", "📝 Data Postingan"])

with tab_komentar:
    count = len(df_res)
    st.subheader(f"Ditemukan {count} Komentar")

    if count > 0:
        st.caption(
            "Setiap baris adalah satu komentar unik. Kolom **Caption Unggahan** berisi "
            "caption unggahan induk, sehingga caption yang sama wajar muncul pada "
            "beberapa komentar yang berasal dari unggahan yang sama."
        )
        display_columns = [
            ("comment_id", "ID Komentar"),
            ("platform", "Platform"),
            ("content_category", "Kategori"),
            ("text_original", "Teks Komentar"),
            ("commented_at", "Waktu Komentar"),
            ("post_id", "ID Unggahan"),
            ("context_text", "Caption Unggahan"),
            ("model_label", "Prediksi Model"),
            ("verified_label", "Hasil Verifikasi"),
            ("is_eligible", "Layak"),
        ]
        available_columns = [
            (column, label)
            for column, label in display_columns
            if column in df_res.columns
        ]
        df_tampil = df_res[[column for column, _ in available_columns]].rename(
            columns=dict(available_columns)
        )
        st.dataframe(df_tampil, use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada data yang cocok dengan kriteria filter tersebut.")

with tab_postingan:
    count_posts = len(df_posts_res)
    st.subheader(f"Ditemukan {count_posts} Postingan")

    if count_posts > 0:
        st.caption(
            "Postingan hasil scraping dari fitur **Koleksi Data** tampil di sini, "
            "termasuk postingan yang belum memiliki komentar."
        )
        display_post_columns = [
            ("post_id", "ID Unggahan"),
            ("platform", "Platform"),
            ("source_account", "Akun / Sumber"),
            ("published_at", "Waktu Unggah"),
            ("content_category", "Kategori"),
            ("content_format", "Format"),
            ("comment_count", "Jumlah Komentar"),
            ("context_text", "Caption"),
            ("post_url", "URL"),
        ]
        available_post_columns = [
            (column, label)
            for column, label in display_post_columns
            if column in df_posts_res.columns
        ]
        df_posts_tampil = df_posts_res[
            [column for column, _ in available_post_columns]
        ].rename(columns=dict(available_post_columns))
        st.dataframe(df_posts_tampil, use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada postingan yang cocok dengan kriteria filter tersebut.")
