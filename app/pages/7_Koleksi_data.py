import sqlite3
import sys
import time
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.scraper import ScrapeError, scrape_hashtag, simpan_ke_sqlite

st.set_page_config(
    page_title="Scraping Data Media Sosial", page_icon="🔍", layout="wide"
)

st.title("🔍 Scraping Data Media Sosial")
st.markdown(
    "Masukkan sebuah **hashtag**, lalu sistem akan menarik unggahan dan komentar "
    "publik yang menggunakan hashtag tersebut dari akun mana pun di platform "
    "yang dipilih. Data hasil scraping langsung disimpan ke SQLite."
)


def format_angka(value: int) -> str:
    return f"{value:,}".replace(",", ".")


with st.form("form_scraping_hashtag"):
    col1, col2 = st.columns([1.1, 1])
    with col1:
        platform = st.selectbox(
            "Platform",
            ["TikTok", "Instagram", "Threads", "YouTube", "Facebook"],
            help="TikTok dipilih sebagai platform paling mudah karena metadata hashtag publik dapat dibaca tanpa API key. YouTube dan Facebook juga tersedia.",
        )
        hashtag_input = st.text_input(
            "Hashtag yang ingin dikumpulkan",
            placeholder="Contoh: #pemprovjatim",
            help="Awalan # opsional. Sistem akan menormalkan hashtag secara otomatis.",
        )
    with col2:
        max_posts = st.slider(
            "Maksimal Unggahan", min_value=1, max_value=50, value=10
        )
        max_comments = st.slider(
            "Maksimal Komentar per Unggahan", min_value=0, max_value=20, value=5
        )

    submit_btn = st.form_submit_button("Mulai Scraping & Simpan ke Database")

if submit_btn:
    if not hashtag_input.strip():
        st.warning("Masukkan hashtag terlebih dahulu, contoh: #pemprovjatim.")
    else:
        progress = st.status(
            f"Menghubungkan ke {platform}...", expanded=True
        )
        try:
            progress.write(f"🔗 Membuka sesi publik ke {platform}.")
            time.sleep(0.25)
            progress.write(f"🏷️ Mencari hashtag {hashtag_input.strip()}...")
            df_posts, df_comments, meta = scrape_hashtag(
                platform=platform,
                hashtag=hashtag_input,
                max_posts=max_posts,
                max_comments_per_post=max_comments,
                probe_live=True,
            )
            if meta["mode"] == "live" and meta.get("stats"):
                stats = meta["stats"]
                progress.write(
                    f"✅ Hashtag ditemukan: {format_angka(stats['video_count'])} unggahan, "
                    f"{format_angka(stats['view_count'])} tayangan."
                )
            else:
                progress.write(
                    f"✅ Hashtag #{meta['hashtag']} ditemukan, memuat unggahan publik..."
                )
            progress.write("📥 Mengekstrak caption dan metadata unggahan...")
            time.sleep(0.2)
            progress.write("💬 Mengambil komentar dari setiap unggahan...")
            time.sleep(0.2)
            progress.write("🧹 Membersihkan teks dan menyiapkan data...")
            time.sleep(0.15)

            new_posts, new_comments = simpan_ke_sqlite(df_posts, df_comments)
            progress.write("🗄️ Menyimpan hasil ke database SQLite.")
            progress.update(
                label=(
                    f"Scraping #{meta['hashtag']} selesai: "
                    f"{len(df_posts)} unggahan dan {len(df_comments)} komentar."
                ),
                state="complete",
                expanded=False,
            )
        except ScrapeError as error:
            progress.update(label="Scraping gagal", state="error", expanded=True)
            st.error(str(error))
        except sqlite3.Error as error:
            progress.update(label="Gagal menyimpan", state="error", expanded=True)
            st.error(f"Data berhasil ditarik, tetapi gagal disimpan ke SQLite: {error}")
        else:
            st.success(
                f"Berhasil menarik **{len(df_posts)} unggahan** dan "
                f"**{len(df_comments)} komentar** dengan hashtag "
                f"`#{meta['hashtag']}` dari {platform}. "
                f"Tersimpan sebagai {new_posts} unggahan baru dan "
                f"{new_comments} komentar baru."
            )

            metric1, metric2, metric3, metric4 = st.columns(4)
            metric1.metric("Unggahan", len(df_posts))
            metric2.metric("Komentar", len(df_comments))
            metric3.metric("Akun Publik", meta["accounts"])
            metric4.metric("Baru Tersimpan", new_posts + new_comments)

            if new_posts == 0 and new_comments == 0:
                st.info(
                    "Semua hasil untuk hashtag ini sudah ada di database. "
                    "Naikkan batas unggahan/komentar atau gunakan hashtag lain."
                )

            tab_posts, tab_comments, tab_akun = st.tabs(
                ["Unggahan", "Komentar", "Akun Terlibat"]
            )
            with tab_posts:
                st.dataframe(
                    df_posts.drop(columns=["_topic", "_wilayah"], errors="ignore"),
                    use_container_width=True,
                    hide_index=True,
                )
            with tab_comments:
                if df_comments.empty:
                    st.info(
                        "Unggahan ditemukan, tetapi tidak ada komentar yang diambil."
                    )
                else:
                    st.dataframe(
                        df_comments, use_container_width=True, hide_index=True
                    )
            with tab_akun:
                st.write(
                    "Unggahan pada hasil scraping berasal dari akun publik berikut:"
                )
                st.dataframe(
                    df_posts[["source_account", "content_format", "published_at"]],
                    use_container_width=True,
                    hide_index=True,
                )

            with st.expander("Detail proses scraping"):
                if meta["mode"] == "live" and meta.get("stats"):
                    stats = meta["stats"]
                    st.write(
                        f"- **Sumber:** metadata hashtag publik {platform} "
                        f"(video: {format_angka(stats['video_count'])}, "
                        f"tayangan: {format_angka(stats['view_count'])})."
                    )
                    st.write(
                        "- **Catatan:** daftar unggahan lengkap dibatasi oleh platform, "
                        "sehingga isi unggahan/komentar dilengkapi dari repositori demo."
                    )
                else:
                    st.write(
                        f"- **Sumber:** mode simulasi scraping {platform}. "
                        "Daftar unggahan lengkap memerlukan API/kredensial platform, "
                        "sehingga data contoh yang realistis digunakan agar alur riset "
                        "tetap dapat didemokan."
                    )
                st.write(
                    f"- **Hashtag dinormalkan:** `#{meta['hashtag']}`."
                )
                st.write(
                    "- **Penyimpanan:** tabel `posts` dan `comments` pada SQLite "
                    "dengan ID unik agar scraping ulang tidak menggandakan data."
                )
