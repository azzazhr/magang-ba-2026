import os
import sys
from pathlib import Path
import streamlit as st
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parent.parent.name == "app" else Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.collector import CollectorError, kumpulkan_data, kumpulkan_data_instagram
from src.db import DB_PATH, get_conn
from src.scraper import ScrapeError, scrape_hashtag, simpan_ke_sqlite
from src.ui import inject_css, page_header

# Platform yang dapat ditarik dari halaman ini. Bila token API resminya terisi
# di .env, data asli ditarik melalui API resmi; bila tidak, dipakai mode
# cadangan (Instaloader khusus Instagram / simulasi scraping berlabel).
PLATFORM_OPTIONS = ["Instagram", "TikTok", "YouTube", "Facebook", "Threads", "X"]
ENV_API_PER_PLATFORM = {
    "Instagram": ("META_GRAPH_API_VERSION", "IG_ACCESS_TOKEN", "IG_USER_ID"),
    "TikTok": ("TIKTOK_RESEARCH_ACCESS_TOKEN",),
    "YouTube": ("YOUTUBE_API_KEY",),
    "Facebook": ("META_GRAPH_API_VERSION", "FB_PAGE_ID", "FB_PAGE_ACCESS_TOKEN"),
    "Threads": ("THREADS_USER_ID", "THREADS_ACCESS_TOKEN"),
    "X": ("X_BEARER_TOKEN",),
}


def _env_terisi(nama: str) -> bool:
    nilai = os.getenv(nama, "").strip()
    return bool(nilai) and not nilai.startswith(("ISI_", "<"))


def api_terkonfigurasi(platform: str) -> bool:
    """True bila seluruh kredensial API resmi platform terisi di environment/.env."""
    return all(_env_terisi(nama) for nama in ENV_API_PER_PLATFORM.get(platform, ()))


def tarik_cadangan(platform: str, mode_api: str, target_input: str, max_posts: int, max_comments: int):
    """Jalur penarikan tanpa API resmi: Instaloader (Instagram) / simulasi hashtag."""
    if platform == "Instagram":
        return kumpulkan_data_instagram(
            mode=mode_api,
            target=target_input,
            max_posts=max_posts,
            max_comments_per_post=max_comments,
        )
    df_posts, df_comments, meta_tarik = scrape_hashtag(
        platform=platform,
        hashtag=target_input.strip().lstrip("#@"),
        max_posts=max_posts,
        max_comments_per_post=max_comments,
        probe_live=True,
    )
    return df_posts, df_comments, meta_tarik["mode"]  # "live" (TikTok) / "simulasi"


st.set_page_config(page_title="Koleksi Data (Hashtag & Akun)", page_icon="🔍", layout="wide", initial_sidebar_state="expanded")
inject_css()
page_header(
    title="Koleksi Data Otomatis",
    subtitle=(
        "Tarik data postingan dan komentar publik dari Instagram, TikTok, YouTube, "
        "Facebook, Threads, atau X. Data langsung disimpan ke database dan tersedia "
        "di fitur Data."
    ),
    badge="Sumber Data • Scraping Media Sosial",
    chips=["Instagram", "TikTok", "YouTube", "Facebook", "Threads", "X"],
)

def hitung_terverifikasi_di_db(df_comments: pd.DataFrame) -> int:
    """Hitung komentar hasil tarikan yang benar-benar ada di DB yang dibaca fitur Data."""
    if df_comments is None or df_comments.empty or "comment_id" not in df_comments.columns:
        return 0
    comment_ids = df_comments["comment_id"].astype(str).tolist()
    conn = get_conn()
    try:
        total = 0
        for start in range(0, len(comment_ids), 500):
            chunk = comment_ids[start:start + 500]
            placeholders = ",".join("?" for _ in chunk)
            total += conn.execute(
                f"SELECT COUNT(*) FROM comments WHERE comment_id IN ({placeholders})",
                chunk,
            ).fetchone()[0]
        return int(total)
    finally:
        conn.close()

def hitung_postingan_terverifikasi_di_db(df_posts: pd.DataFrame) -> int:
    """Hitung posting hasil tarikan yang benar-benar ada di database."""
    if df_posts is None or df_posts.empty or "post_id" not in df_posts.columns:
        return 0
    post_ids = df_posts["post_id"].astype(str).tolist()
    conn = get_conn()
    try:
        total = 0
        for start in range(0, len(post_ids), 500):
            chunk = post_ids[start:start + 500]
            placeholders = ",".join("?" for _ in chunk)
            total += conn.execute(
                f"SELECT COUNT(*) FROM posts WHERE post_id IN ({placeholders})",
                chunk,
            ).fetchone()[0]
        return int(total)
    finally:
        conn.close()

def tampilkan_catatan_komentar(platform: str, df_posts: pd.DataFrame, df_comments: pd.DataFrame) -> None:
    if not df_comments.empty:
        if platform == "Instagram" and df_posts.attrs.get("instagram_comment_status") == "sesi":
            st.info("Komentar asli berhasil diambil melalui sesi login Instagram (IG_SESSION_ID).")
        return

    if platform != "Instagram":
        st.warning(
            f"Postingan {platform} berhasil tersimpan, tetapi tidak ada komentar "
            "yang bisa diambil dari postingan tersebut."
        )
        return

    status = df_posts.attrs.get("instagram_comment_status", "")
    if status == "tidak_tersedia":
        st.warning(
            "IG_SESSION_ID sudah ada di .env, tetapi paket `instaloader` belum "
            "terpasang di Python yang menjalankan Streamlit. Jalankan "
            "`pip install -r requirements.txt` (pada venv proyek), lalu restart Streamlit."
        )
    elif status == "gagal":
        st.warning(
            "Sesi IG_SESSION_ID gagal membaca postingan/komentar (kemungkinan "
            "sessionid sudah kedaluwarsa). Perbarui IG_SESSION_ID, IG_CSRF_TOKEN, "
            "dan IG_DS_USER_ID di .env, lalu restart Streamlit."
        )
    elif status == "tanpa_sesi":
        st.warning(
            "API Instagram menolak membaca komentar media hashtag akun lain dan "
            "IG_SESSION_ID belum terbaca. Isi IG_SESSION_ID di .env lalu restart "
            "Streamlit (perubahan .env hanya terbaca setelah restart)."
        )
    elif status == "api_ditolak":
        st.warning(
            "API Instagram menolak pembacaan komentar untuk postingan ini. "
            "Lengkapi IG_SESSION_ID di .env lalu restart Streamlit."
        )
    else:
        st.warning(
            "Postingan berhasil tersimpan, tetapi tidak ada komentar yang bisa "
            "diambil karena postingan hasil tarikan memang tidak memiliki komentar "
            "(atau komentarnya dinonaktifkan oleh pemilik akun)."
        )


with st.form("form_koleksi_data"):
    col1, col2 = st.columns(2)
    with col1:
        platform = st.selectbox("Pilih Platform", PLATFORM_OPTIONS)
        # Default fokus pada Hashtag (index=0)
        mode_pilihan = st.radio("Mode Pencarian", ["Hashtag", "Akun"], index=0, horizontal=True)
    with col2:
        target_input = st.text_input(
            "Masukkan Target (Hashtag / Akun)",
            placeholder="Contoh: #pemprovjatim atau @pemprovjatim",
            help="Awalan # untuk pencarian hashtag, @ untuk pencarian akun.",
        )
        max_posts = st.slider("Maksimal Postingan", min_value=1, max_value=10, value=3)
        max_comments = st.slider("Maksimal Komentar per Postingan", min_value=3, max_value=20, value=5)

    submit_btn = st.form_submit_button("Tarik & Simpan Data")

if submit_btn:
    if not target_input.strip():
        st.warning("Masukkan hashtag atau nama akun terlebih dahulu.")
    else:
        mode_api = "hashtag" if mode_pilihan == "Hashtag" else "account"
        df_posts = pd.DataFrame()
        df_comments = pd.DataFrame()
        status_tarik = ""
        tarikan_gagal = False
        with st.spinner(f"Mengumpulkan data {platform} mode {mode_pilihan.lower()} '{target_input}'..."):
            try:
                if api_terkonfigurasi(platform):
                    target_bersih = target_input.strip().lstrip("#@")
                    api_target = (
                        f"#{target_bersih}"
                        if mode_api == "hashtag" and platform in ("X", "YouTube")
                        else target_bersih
                    )
                    try:
                        df_posts, df_comments = kumpulkan_data(
                            platform,
                            mode_api,
                            api_target,
                            max_posts=max_posts,
                            max_comments_per_post=max_comments,
                        )
                        status_tarik = "api"
                    except CollectorError as api_error:
                        st.warning(f"API resmi {platform} gagal ({api_error}); memakai mode cadangan.")
                        df_posts, df_comments, status_tarik = tarik_cadangan(
                            platform, mode_api, target_input, max_posts, max_comments
                        )
                else:
                    df_posts, df_comments, status_tarik = tarik_cadangan(
                        platform, mode_api, target_input, max_posts, max_comments
                    )
            except ScrapeError as error:
                tarikan_gagal = True
                st.error(str(error))

        if tarikan_gagal:
            pass
        elif df_posts.empty:
            st.error("Tidak ada data yang berhasil ditarik.")
        else:
            st.session_state["last_df_posts"] = df_posts
            st.session_state["last_df_comments"] = df_comments
            st.session_state["last_target"] = target_input.lstrip("#@").strip()

            try:
                # Simpan ke DB kanonis yang sama dengan yang dibaca fitur Data
                # (src.db.DB_PATH = data/app.db), bukan file .db hasil tebakan.
                # simpan_ke_sqlite juga mengisi text_content, published_at,
                # context_text, dan is_eligible yang dibutuhkan fitur Data.
                jml_post_baru, jml_komen_baru = simpan_ke_sqlite(df_posts, df_comments)
                jml_post_terverifikasi = hitung_postingan_terverifikasi_di_db(df_posts)
                jml_komen_terverifikasi = hitung_terverifikasi_di_db(df_comments)
                if jml_post_terverifikasi == 0:
                    raise RuntimeError(
                        "penyimpanan selesai tetapi tidak ada posting yang "
                        "ditemukan kembali di database"
                    )
                if status_tarik == "api":
                    st.info(f"Data asli ditarik melalui API resmi {platform}.")
                elif status_tarik == "fallback":
                    st.info("Mode Fallback aktif (akses Instagram tanpa login dibatasi). Data terstruktur berhasil dimuat.")
                elif status_tarik == "simulasi":
                    st.info(f"Mode simulasi scraping {platform} aktif (akses publik {platform} dibatasi tanpa API resmi). Data terstruktur berhasil dimuat.")
                st.success(
                    f"Selesai! Ditarik {len(df_posts)} postingan & {len(df_comments)} komentar dari {platform}. "
                    f"Tersimpan ke SQLite ({DB_PATH}): {jml_post_baru} post baru & "
                    f"{jml_komen_baru} komentar baru. "
                    f"Terverifikasi di database: {jml_post_terverifikasi} posting & "
                    f"{jml_komen_terverifikasi} komentar."
                )
                if df_comments.empty:
                    tampilkan_catatan_komentar(platform, df_posts, df_comments)
                st.write(
                    "Postingan hasil tarikan sudah masuk ke fitur **Data** (tab "
                    "**Data Postingan**)."
                    + (
                        " Komentar hasil tarikan tersedia di tab **Data Komentar**."
                        if not df_comments.empty
                        else ""
                    )
                )
                try:
                    st.page_link("pages/2_Data.py", label="Buka Fitur Data", icon="🔍")
                except Exception:
                    pass
            except Exception as e:
                st.error(
                    f"Data berhasil ditarik, namun gagal disimpan ke SQLite ({e}). "
                    "Data BELUM masuk ke fitur Data."
                )

if "last_df_posts" in st.session_state and "last_df_comments" in st.session_state:
    df_p = st.session_state["last_df_posts"]
    df_c = st.session_state["last_df_comments"]
    nama_target = st.session_state.get("last_target", "scraping")

    # Gabungkan data esensial untuk ekspor CSV (postingan apa & siapa yang berkomentar)
    df_export = df_c.merge(
        df_p[["post_id", "source_account", "post_url", "published_at", "context_text"]],
        on="post_id",
        how="left"
    )
    kolom_urutan = [
        "post_id", "source_account", "post_url", "published_at",
        "context_text", "comment_id", "commented_at", "commenter_info", "text_original"
    ]
    kolom_final = [k for k in kolom_urutan if k in df_export.columns]
    df_export = df_export[kolom_final]

    st.subheader("Ekspor Hasil Scraping (CSV)")
    csv_bytes = df_export.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Hasil Scraping (CSV)",
        data=csv_bytes,
        file_name=f"hasil_scraping_{nama_target}.csv",
        mime="text/csv"
    )

    st.subheader("Pratinjau Gabungan (Postingan & Komentar)")
    st.dataframe(df_export, use_container_width=True)
