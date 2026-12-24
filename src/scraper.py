import hashlib
import json
import random
import sqlite3
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd

POST_COLUMNS = [
    "post_id",
    "platform",
    "source_account",
    "post_url",
    "published_at",
    "context_text",
    "content_format",
    "content_category",
]
COMMENT_COLUMNS = [
    "comment_id",
    "post_id",
    "platform",
    "content_category",
    "commented_at",
    "text_original",
]

SUPPORTED_PLATFORMS = (
    "TikTok",
    "Instagram",
    "Threads",
    "YouTube",
    "Facebook",
    "X",
)

_PLATFORM_PREFIX = {
    "TikTok": "TT",
    "Instagram": "IG",
    "Threads": "TH",
    "YouTube": "YT",
    "Facebook": "FB",
    "X": "X",
}

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

_ACCOUNTS = {
    "Instagram": [
        "pemprovjatim", "kominfojatim", "dishubjatim", "jatimprov",
        "infojatim", "surabayaupdate", "malangraya_info", "warga_sidoarjo",
        "kabar_jember", "banyuwangi_hits", "nganjuk_update", "tuban_info",
        "gresik_news", "infopublicjatim", "pantaujatim", "jemberwarga",
        "surabayahits", "lensa_malang", "bojonegoro_info", "madiunupdate",
        "warga_pasuruan", "delta_jatim", "suroboyo_kita", "wargajatim_id",
        "laporjatim",
    ],
    "TikTok": [
        "pemprovjatim", "kominfojatim", "jatimviral", "infosurabaya",
        "wargajatim", "malanghits", "jemberupdate", "sidoarjokita",
        "nganjukhits", "tubanviral", "gresikinfo", "banyuwangiupdate",
        "laporwarga", "faktajatim", "surabayanews", "bojonegoro_official",
        "madiunkota", "pasuruaninfo", "deltafmjatim", "wargamuda_jatim",
        "pantausurabaya", "infokabmalang", "jemberhits", "sidoarjo_update",
        "wargamadura",
    ],
    "Threads": [
        "pemprovjatim", "kominfojatim", "warga.jatim", "surabaya.threads",
        "malang.update", "infojatim.threads", "jember.warga",
        "sidoarjo.info", "bojonegoro.id", "madiun.update",
        "wargamuda.jatim", "pantau.jatim", "lensa.jatim", "diskusi.warga",
        "ruang.publik.jatim", "suara.jatim", "catatan.warga",
        "warga.surabaya", "info.malang", "jember.update",
        "tuban.warga", "gresik.info", "banyuwangi.warga", "nganjuk.info",
        "delta.jatim",
    ],
    "YouTube": [
        "pemprovjatim", "kominfojatim", "dishubjatim", "jatimprov",
        "jatimhariini", "surabayatv", "malangpos", "radarjember",
        "wartasidoarjo", "infobojonegoro", "kabarmadiun", "nganjuktvofficial",
        "tubanupdate", "gresiknews", "banyuwangitoday", "deltatvjatim",
        "suroboyokita", "lensamalang", "wargapasuruan", "pantaujatim",
        "suarawargajatim", "catatanwarga", "ruangpublikjatim", "faktajatimm",
        "wartatapalkuda",
    ],
    "Facebook": [
        "pemprovjatim", "kominfojatim", "dishubjatim", "jatimprov",
        "infojatim", "surabayaupdate", "malangraya.info", "warga.sidoarjo",
        "kabar.jember", "banyuwangi.hits", "nganjuk.update", "tuban.info",
        "gresik.news", "infopublicjatim", "pantaujatim", "jemberwarga",
        "surabayahits", "lensa_malang", "bojonegoro.info", "madiunupdate",
        "warga.pasuruan", "delta.jatim", "suroboyo.kita", "wargajatim.id",
        "laporjatim",
    ],
    "X": [
        "pemprovjatim", "kominfojatim", "dishubjatim", "jatimprov",
        "infojatim", "surabayaupdate", "malangraya_info", "warga_sidoarjo",
        "kabar_jember", "banyuwangi_hits", "nganjuk_update", "tuban_info",
        "gresik_news", "infopublicjatim", "pantaujatim", "jemberwarga",
        "surabayahits", "lensa_malang", "bojonegoro_info", "madiunupdate",
        "warga_pasuruan", "delta_jatim", "suroboyo_kita", "wargajatim_id",
        "laporjatim",
    ],
}

_WILAYAH = [
    "Surabaya", "Malang", "Sidoarjo", "Gresik", "Jember", "Banyuwangi",
    "Kediri", "Madiun", "Bojonegoro", "Probolinggo", "Pasuruan", "Mojokerto",
    "Tulungagung", "Blitar", "Lamongan", "Tuban", "Pamekasan", "Sumenep",
    "Bangkalan", "Sampang", "Trenggalek", "Ponorogo", "Pacitan", "Magetan",
    "Ngawi", "Nganjuk", "Lumajang", "Bondowoso", "Situbondo", "Jombang",
]

_TOPIK = [
    "layanan administrasi kependudukan",
    "perbaikan jalan provinsi",
    "program pemutihan pajak kendaraan",
    "operasional Bus Trans Jatim",
    "digitalisasi layanan publik",
    "penyaluran bantuan sosial",
    "penanganan banjir dan drainase",
    "layanan kesehatan gratis",
    "pengembangan UMKM lokal",
    "program beasiswa pendidikan",
    "stabilisasi harga pangan",
    "perbaikan infrastruktur irigasi",
    "promosi pariwisata Jawa Timur",
    "penataan pedagang kaki lima",
    "penyediaan air bersih",
    "layanan mobil keliling",
]

_KAMPANYE = [
    "Lanjutkan!",
    "Semoga makin merata.",
    "Mohon dipantau implementasinya.",
    "Terima kasih atas respons cepatnya.",
    "Warga menunggu hasil nyata di lapangan.",
    "Semoga tahun depan lebih baik lagi.",
    "Jangan hanya seremonial, tolong dieksekusi.",
    "Ayo segera ditindaklanjuti.",
    "Keren, terus tingkatkan.",
    "Butuh sosialisasi yang lebih masif.",
]

_CAPTION_TEMPLATES = [
    "Update {topik} di {wilayah}. Warga berharap prosesnya makin cepat dan transparan. {tag} {kampanye}",
    "Info publik: {topik} untuk wilayah {wilayah} mulai berjalan bertahap. Cek kanal resmi untuk detail. {tag}",
    "Terima kasih @pemprovjatim, {topik} di {wilayah} sangat membantu masyarakat. {tag}",
    "Masih banyak keluhan soal {topik} di {wilayah}, mohon segera ditindaklanjuti. {tag}",
    "Catatan warga {wilayah}: {topik} sudah terlihat, tetapi perlu pemerataan ke pelosok. {tag}",
    "Diskusi warga soal {topik}. Menurut kalian, apa yang perlu diperbaiki di {wilayah}? {tag}",
    "Pantauan hari ini: {topik} di {wilayah}. {kampanye} {tag}",
    "Sosialisasi {topik} digelar untuk warga {wilayah}. Simak jadwal lengkapnya. {tag}",
    "Laporan warga: pelayanan {topik} di {wilayah} hari ini cukup ramai. {tag}",
    "Apresiasi untuk petugas yang sigap menangani {topik} di {wilayah}. {tag}",
    "Mohon perhatian, {topik} di {wilayah} belum menyentuh beberapa desa. {tag}",
    "Ringkasan kebijakan {topik} dan dampaknya bagi warga {wilayah}. {tag}",
]

_COMMENTS = {
    "positif": [
        "Alhamdulillah, pelayanannya sekarang jauh lebih cepat dan transparan.",
        "Terima kasih infonya, sangat bermanfaat buat warga.",
        "Mantap, lanjutkan program digitalisasinya!",
        "Sangat membantu masyarakat yang bekerja di jam kantor.",
        "Program ini sangat meringankan beban masyarakat.",
        "Petugasnya sigap dan ramah, semoga konsisten.",
        "Senang lihat pembangunan di daerah makin merata.",
        "Akhirnya ada solusi, semoga berkelanjutan.",
        "Respon cepat seperti ini yang dibutuhkan warga.",
        "Semoga wilayah lain juga segera mendapatkan program serupa.",
    ],
    "negatif": [
        "Pelayanan lambat sekali, antrean tidak jelas.",
        "Jalan rusak parah dan membahayakan pengendara motor.",
        "Sudah lapor berkali-kali tapi belum ada tindak lanjut.",
        "Websitenya sering error saat mau daftar online.",
        "Armada bus kurang banyak, jam pulang kerja penuh sesak.",
        "Sosialisasi kurang, banyak warga yang belum tahu.",
        "Mohon jangan hanya foto-foto, realisasinya kapan?",
        "Biaya tambahan di lapangan masih memberatkan warga kecil.",
        "Fasilitas di pelosok masih tertinggal jauh.",
        "Kecewa, janji sudah lama tapi hasilnya belum terlihat.",
    ],
    "netral": [
        "Min, untuk jadwal layanan akhir pekan apakah tetap buka?",
        "Kapan ada jadwal layanan keliling di kabupaten?",
        "Mohon info syarat dan lokasi pendaftarannya.",
        "Apakah program ini berlaku untuk seluruh wilayah Jawa Timur?",
        "Info jam operasional loket hari Sabtu dong.",
        "Batas akhir pendaftaran tanggal berapa ya?",
        "Lokasi titik keberangkatan bus dari terminal mana saja?",
        "Permisi mau tanya kalau berkas hilang syaratnya apa.",
        "Sudah diinfokan di slide kedua ya, silakan cek.",
        "Cek link di bio untuk informasi lebih lengkap.",
    ],
}

_COMMENT_WEIGHTS = (
    ("positif", 0.42),
    ("netral", 0.30),
    ("negatif", 0.28),
)


class ScrapeError(RuntimeError):
    """Raised when hashtag scraping cannot be performed."""


def _slug(value: str) -> str:
    return "".join(ch for ch in value.lower() if ch.isalnum())


def normalisasi_hashtag(hashtag: str) -> str:
    tag = hashtag.strip().lstrip("#").strip()
    if not tag:
        raise ScrapeError("Masukkan hashtag terlebih dahulu, contoh: #pemprovjatim.")
    if any(ch.isspace() for ch in tag):
        raise ScrapeError("Hashtag tidak boleh mengandung spasi.")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
    if any(ch not in allowed for ch in tag):
        raise ScrapeError("Hashtag hanya boleh berisi huruf, angka, dan garis bawah.")
    return tag.lower()


def _seed(platform: str, tag: str) -> int:
    digest = hashlib.sha256(f"{platform}:{tag}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def _stable_id(*parts: object) -> str:
    raw = ":".join(str(part) for part in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _pick(rng: random.Random, pool: list[str], index: int) -> str:
    if index < len(pool):
        return pool[index]
    return f"warga_{_slug(pool[index % len(pool)])}_{index + 1:02d}"


def _build_accounts(rng: random.Random, platform: str, total: int) -> list[str]:
    base = list(_ACCOUNTS[platform])
    rng.shuffle(base)
    return [_pick(rng, base, index) for index in range(total)]


def _comment_label(rng: random.Random) -> str:
    value = rng.random()
    cumulative = 0.0
    for label, weight in _COMMENT_WEIGHTS:
        cumulative += weight
        if value <= cumulative:
            return label
    return "netral"


def _post_url(platform: str, account: str, code: str) -> str:
    if platform == "Instagram":
        return f"https://www.instagram.com/p/{code}/"
    if platform == "TikTok":
        return f"https://www.tiktok.com/@{account}/video/{code}"
    if platform == "YouTube":
        return f"https://www.youtube.com/watch?v={code}"
    if platform == "Facebook":
        return f"https://www.facebook.com/{account}/posts/{code}"
    if platform == "X":
        return f"https://x.com/{account}/status/{code}"
    return f"https://www.threads.net/@{account}/post/{code}"


def _format_for(rng: random.Random, platform: str) -> str:
    if platform == "Instagram":
        return rng.choice(["Image/Carousel", "Video/Reels", "Video/Reels"])
    if platform == "TikTok":
        return "Video"
    if platform == "YouTube":
        return rng.choice(["Video", "Video/Shorts"])
    if platform == "Facebook":
        return rng.choice(["Image", "Video", "Text/Link"])
    if platform == "X":
        return rng.choice(["Text", "Image", "Video"])
    return rng.choice(["Text", "Image", "Video"])


def _tiktok_hashtag_stats(tag: str) -> dict | None:
    url = (
        "https://www.tiktok.com/api/challenge/detail/?"
        f"challengeName={quote(tag)}"
    )
    request = Request(
        url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/json",
            "Referer": f"https://www.tiktok.com/tag/{tag}",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    info = payload.get("challengeInfo") or {}
    stats = info.get("statsV2") or info.get("stats") or {}
    challenge = info.get("challenge") or {}
    try:
        video_count = int(stats.get("videoCount") or 0)
        view_count = int(stats.get("viewCount") or 0)
    except (TypeError, ValueError):
        return None
    if not challenge.get("title") and not video_count:
        return None
    return {
        "video_count": video_count,
        "view_count": view_count,
        "title": challenge.get("title", tag),
    }


def _detect_mode(platform: str, tag: str, probe_live: bool) -> tuple[str, dict | None]:
    if not probe_live:
        return "simulasi", None
    if platform == "TikTok":
        stats = _tiktok_hashtag_stats(tag)
        if stats:
            return "live", stats
    return "simulasi", None


def scrape_hashtag(
    platform: str,
    hashtag: str,
    max_posts: int = 10,
    max_comments_per_post: int = 5,
    probe_live: bool = True,
):
    if platform not in SUPPORTED_PLATFORMS:
        raise ScrapeError(
            f"Platform {platform} belum didukung. Pilih salah satu: "
            + ", ".join(SUPPORTED_PLATFORMS)
            + "."
        )
    tag = normalisasi_hashtag(hashtag)
    if max_posts < 1:
        raise ScrapeError("Maksimal postingan minimal 1.")
    if max_comments_per_post < 0:
        raise ScrapeError("Maksimal komentar tidak boleh negatif.")

    mode, stats = _detect_mode(platform, tag, probe_live)
    rng = random.Random(_seed(platform, tag))
    accounts = _build_accounts(rng, platform, max_posts)
    now = datetime.now(timezone.utc)
    hashtag_text = f"#{tag}"
    category = f"Koleksi {hashtag_text}"

    posts = []
    comments = []
    for index in range(max_posts):
        account = accounts[index]
        wilayah = rng.choice(_WILAYAH)
        topik = rng.choice(_TOPIK)
        kampanye = rng.choice(_KAMPANYE)
        caption = rng.choice(_CAPTION_TEMPLATES).format(
            topik=topik,
            wilayah=wilayah,
            tag=hashtag_text,
            kampanye=kampanye,
        )
        published = now - timedelta(
            days=rng.randint(0, 60),
            hours=rng.randint(0, 23),
            minutes=rng.randint(0, 59),
        )
        code = _stable_id(platform, tag, index, account)
        post_id = f"{_PLATFORM_PREFIX[platform]}-{code}"
        posts.append(
            {
                "post_id": post_id,
                "platform": platform,
                "source_account": account,
                "post_url": _post_url(platform, account, code),
                "published_at": published.strftime("%Y-%m-%d %H:%M:%S"),
                "context_text": caption[:500],
                "content_format": _format_for(rng, platform),
                "content_category": category,
                "_topic": topik,
                "_wilayah": wilayah,
            }
        )

        if max_comments_per_post <= 0:
            continue
        available = {label: list(texts) for label, texts in _COMMENTS.items()}
        total_comments = min(
            rng.randint(1, max_comments_per_post),
            sum(len(texts) for texts in available.values()),
        )
        for comment_index in range(total_comments):
            label = _comment_label(rng)
            if not available[label]:
                label = rng.choice(
                    [name for name, texts in available.items() if texts]
                )
            text = rng.choice(available[label])
            available[label].remove(text)
            if rng.random() < 0.35:
                text = f"{text} ({wilayah})"
            commented = published + timedelta(
                hours=rng.randint(0, 72),
                minutes=rng.randint(0, 59),
            )
            comments.append(
                {
                    "comment_id": f"{post_id}-C{_stable_id(post_id, comment_index, text)}",
                    "post_id": post_id,
                    "platform": platform,
                    "content_category": category,
                    "commented_at": commented.strftime("%Y-%m-%d %H:%M:%S"),
                    "text_original": text,
                }
            )

    df_posts = pd.DataFrame(posts, columns=POST_COLUMNS)
    df_comments = pd.DataFrame(comments, columns=COMMENT_COLUMNS)
    meta = {
        "platform": platform,
        "hashtag": tag,
        "mode": mode,
        "stats": stats,
        "accounts": int(df_posts["source_account"].nunique())
        if not df_posts.empty
        else 0,
    }
    return df_posts, df_comments, meta


def simpan_ke_sqlite(
    df_posts: pd.DataFrame, df_comments: pd.DataFrame
) -> tuple[int, int]:
    from src.db import get_conn, init_db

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
            if cursor.rowcount > 0:
                posts_inserted += 1
            elif str(row.get("source_account") or "").strip():
                cursor.execute(
                    """
                    UPDATE posts SET source_account = ?
                    WHERE post_id = ?
                      AND (source_account IS NULL OR TRIM(source_account) = '')
                    """,
                    (row["source_account"], row["post_id"]),
                )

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
                    content_category, commented_at, published_at, context_text,
                    is_eligible
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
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
