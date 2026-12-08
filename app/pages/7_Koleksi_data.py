import sys
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.collector import CollectorError, deteksi_mode_target, kumpulkan_data
from src.db import get_conn, init_db

st.set_page_config(page_title="Koleksi Data Media Sosial", page_icon="🔍", layout="wide")

st.title("🔍 Koleksi Data Otomatis")
st.markdown(
    "Tarik postingan dan komentar publik dari **Instagram, YouTube, Twitter, atau TikTok**. "
    "Data yang terkumpul disimpan ke SQLite."
)
st.caption(
    "Awali target dengan `#` untuk hashtag atau `@` untuk akun. Tanpa awalan, "
    "target dianggap sebagai kata kunci; Instagram hanya mendukung hashtag atau akun. "
    "API resmi tiap platform memerlukan kredensial."
)


def simpan_ke_sqlite(
    df_posts: pd.DataFrame, df_comments: pd.DataFrame
) -> tuple[int, int]:
    """Simpan postingan dan komentar ke skema SQLite aplikasi."""
    init_db()
    conn = get_conn()
    try:
        cursor = conn.cursor()
        posts_inserted = 0
        for row in df_posts.to_dict(orient="records"):
            cursor.execute(
                """
                INSERT OR IGNORE INTO posts (
                    post_id, platform, source_account, post_url, published_at,
                    context_text, content_format, content_category, text_content
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["post_id"],
                    row["platform"],
                    row["source_account"],
                    row["post_url"],
                    row["published_at"],
                    row["context_text"],
                    row["content_format"],
                    row["content_category"],
                    row["context_text"],
                ),
            )
            posts_inserted += cursor.rowcount > 0

        post_contexts = {
            row["post_id"]: row["context_text"]
            for row in df_posts.to_dict(orient="records")
        }
        comments_inserted = 0
        for row in df_comments.to_dict(orient="records"):
            cursor.execute(
                """
                INSERT OR IGNORE INTO comments (
                    comment_id, post_id, platform, text_content, text_original,
                    content_category, commented_at, published_at, context_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["comment_id"],
                    row["post_id"],
                    row["platform"],
                    row["text_original"],
                    row["text_original"],
                    row["content_category"],
                    row["commented_at"],
                    row["commented_at"],
                    post_contexts.get(row["post_id"], ""),
                ),
            )
            comments_inserted += cursor.rowcount > 0
        conn.commit()
        return posts_inserted, comments_inserted
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


with st.form("form_koleksi_data"):
    col1, col2 = st.columns(2)
    with col1:
        platform = st.selectbox(
            "Pilih Platform", ["Instagram", "YouTube", "Twitter", "TikTok"]
        )
        target_input = st.text_input(
            "Masukkan Hashtag, Akun, atau Kata Kunci",
            placeholder="Contoh: #pemprovjatim, @pemprovjatim, atau layanan publik",
        )
    with col2:
        max_posts = st.slider("Maksimal Postingan", min_value=1, max_value=50, value=5)
        max_comments = st.slider(
            "Maksimal Komentar per Postingan", min_value=0, max_value=20, value=10
        )

    submit_btn = st.form_submit_button("Tarik & Simpan Data ke Database")

if submit_btn:
    if not target_input.strip():
        st.warning("Masukkan nama akun, hashtag, atau kata kunci terlebih dahulu.")
    else:
        mode, target = deteksi_mode_target(target_input)
        with st.spinner(
            f"Sedang menarik data {mode} '{target}' dari {platform}..."
        ):
            try:
                df_posts, df_comments = kumpulkan_data(
                    platform=platform,
                    mode=mode,
                    target=target,
                    max_posts=max_posts,
                    max_comments_per_post=max_comments,
                )
            except CollectorError as error:
                st.error(str(error))
            else:
                if df_posts.empty:
                    st.info("Tidak ada postingan yang cocok dengan target tersebut.")
                else:
                    try:
                        new_posts, new_comments = simpan_ke_sqlite(
                            df_posts, df_comments
                        )
                    except sqlite3.Error as error:
                        st.error(
                            f"Data berhasil ditarik, tetapi gagal disimpan ke SQLite: {error}"
                        )
                    else:
                        st.success(
                            f"Selesai! Ditarik {len(df_posts)} postingan dan "
                            f"{len(df_comments)} komentar. Tersimpan: {new_posts} "
                            f"post baru dan {new_comments} komentar baru."
                        )
                    st.subheader("Pratinjau Postingan Terkumpul")
                    st.dataframe(df_posts, use_container_width=True)
                    st.subheader("Pratinjau Komentar Terkumpul")
                    if df_comments.empty:
                        st.info("Postingan ditemukan, tetapi tidak ada komentar yang tersedia.")
                    else:
                        st.dataframe(df_comments, use_container_width=True)
