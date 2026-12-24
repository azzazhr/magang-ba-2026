import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, separator, value = line.partition("=")
        if not separator or not key.strip():
            continue
        key = key.strip()
        value = value.strip()
        if value.startswith(("'", '"')):
            closing_quote = value.find(value[0], 1)
            trailing_text = value[closing_quote + 1 :].strip()
            if closing_quote < 0 or (
                trailing_text and not trailing_text.startswith("#")
            ):
                raise ValueError(f"Nilai .env untuk {key} tidak ditutup dengan benar.")
            value = value[1:closing_quote]
        else:
            value = value.split(" #", 1)[0].rstrip()
        os.environ.setdefault(key, value)


_load_env_file(Path(__file__).resolve().parents[1] / ".env")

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


class CollectorError(RuntimeError):
    """Raised when a platform cannot return real collection results."""


def deteksi_mode_target(target: str) -> tuple[str, str]:
    """Determine search mode from a hashtag/account prefix or use keyword search."""
    target = target.strip()
    if target.startswith("#"):
        return "hashtag", target[1:].strip()
    if target.startswith("@"):
        return "account", target[1:].strip()
    return "keyword", target


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith(("ISI_", "<")):
        raise CollectorError(
            f"Kredensial {name} belum dikonfigurasi atau masih berupa contoh. "
            "Isi nilai asli di file .env."
        )
    return value


def _api_error_message(payload: object) -> str:
    if not isinstance(payload, dict):
        return "respons API tidak valid"
    error = payload.get("error")
    if isinstance(error, dict):
        return str(error.get("message") or error.get("code") or "permintaan ditolak")
    if isinstance(error, str):
        return error
    return str(payload.get("message") or "permintaan ditolak")


def _request_json(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    body: dict | None = None,
) -> dict:
    if params:
        url = f"{url}?{urlencode(params)}"
    request_headers = {"Accept": "application/json"}
    if headers:
        request_headers.update(headers)
    encoded_body = None
    if body is not None:
        encoded_body = json.dumps(body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    request = Request(url, data=encoded_body, headers=request_headers)

    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            details = json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            details = None
        message = _api_error_message(details)
        raise CollectorError(
            f"API menolak permintaan (HTTP {error.code}): {message}"
        ) from error
    except URLError as error:
        raise CollectorError(
            "Tidak dapat terhubung ke API platform. Periksa koneksi internet."
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CollectorError("API mengembalikan respons yang tidak valid.") from error

    if not isinstance(payload, dict):
        raise CollectorError("API mengembalikan respons dengan format yang tidak valid.")
    api_error = payload.get("error")
    if isinstance(api_error, dict) and api_error.get("code") not in {"", "ok", None}:
        raise CollectorError(f"API menolak permintaan: {_api_error_message(payload)}")
    if isinstance(api_error, str) and api_error:
        raise CollectorError(f"API menolak permintaan: {_api_error_message(payload)}")
    return payload


def _content_category(target: str) -> str:
    return f"Koleksi {target[:80]}"


def _to_frames(posts: list[dict], comments: list[dict]):
    return (
        pd.DataFrame(posts, columns=POST_COLUMNS),
        pd.DataFrame(comments, columns=COMMENT_COLUMNS),
    )


def _make_comment(
    platform: str, post_id: str, comment_id: str, category: str, date: str, text: str
) -> dict:
    stable_id = hashlib.sha256(
        f"{platform}:{post_id}:{comment_id}".encode("utf-8")
    ).hexdigest()[:16]
    return {
        "comment_id": f"{post_id}-C{stable_id}",
        "post_id": post_id,
        "platform": platform,
        "content_category": category,
        "commented_at": date,
        "text_original": text,
    }


def _shortcode_dari_permalink(permalink: str) -> str:
    parts = [part for part in str(permalink or "").split("/") if part]
    for index, part in enumerate(parts):
        if part in {"p", "reel", "reels"} and index + 1 < len(parts):
            return parts[index + 1]
    return ""


def _komentar_via_sesi_detail(
    shortcode_to_post_id: dict,
    category: str,
    max_comments: int,
    posts_berdasarkan_shortcode: dict | None = None,
) -> tuple[list[dict], str]:
    """Ambil komentar asli posting tertentu memakai sesi login Instaloader.

    Membedakan kondisi "posting memang tanpa komentar" dari "sesi gagal" agar
    pesan di halaman Koleksi Data tidak salah menyalahkan API.
    """
    if not shortcode_to_post_id:
        return [], "tanpa_komentar"
    if not os.getenv("IG_SESSION_ID", "").strip():
        return [], "tanpa_sesi"
    try:
        import instaloader

        loader = _buat_instaloader()
    except Exception:
        return [], "tidak_tersedia"

    comments: list[dict] = []
    post_terbaca = 0
    post_gagal = 0
    for shortcode, mapped_post_id in shortcode_to_post_id.items():
        try:
            post = instaloader.Post.from_shortcode(loader.context, shortcode)
        except Exception:
            post_gagal += 1
            continue
        post_terbaca += 1
        if posts_berdasarkan_shortcode is not None:
            post_dict = posts_berdasarkan_shortcode.get(shortcode)
            if post_dict is not None:
                username = getattr(post, "owner_username", "") or ""
                if username and not (post_dict.get("source_account") or "").strip():
                    post_dict["source_account"] = username
        if max_comments <= 0:
            continue
        try:
            taken = 0
            for comment in post.get_comments():
                if taken >= max_comments:
                    break
                taken += 1
                created = getattr(comment, "created_at_utc", None)
                comments.append(
                    _make_comment(
                        "Instagram",
                        mapped_post_id,
                        str(getattr(comment, "id", "")),
                        category,
                        created.strftime("%Y-%m-%d %H:%M:%S") if created else "",
                        getattr(comment, "text", "") or "",
                    )
                )
        except Exception:
            post_gagal += 1
            continue

    if comments:
        return comments, "sesi"
    if post_terbaca > 0:
        return [], "tanpa_komentar"
    if post_gagal > 0:
        return [], "gagal"
    return [], "tanpa_komentar"


def _komentar_via_sesi_instaloader(
    shortcode_to_post_id: dict,
    category: str,
    max_comments: int,
) -> list[dict]:
    """Ambil komentar asli posting tertentu memakai sesi login Instaloader.

    Dipakai bila IG_SESSION_ID terisi di .env: Graph API hanya mengizinkan
    pembacaan komentar oleh token dari akun pembuat media, sehingga komentar
    media hashtag milik akun lain tidak dapat dibaca lewat endpoint resmi.
    Posting dimuat langsung per shortcode (Post.from_shortcode) karena
    iterator hashtag Instaloader tidak lagi berfungsi (endpoint web_info 404).
    Kegagalan per posting dilewati; kegagalan total menghasilkan daftar kosong.
    """
    comments, _ = _komentar_via_sesi_detail(
        shortcode_to_post_id, category, max_comments
    )
    return comments


def _instagram(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    if mode == "keyword":
        raise CollectorError(
            "Instagram Graph API mendukung pencarian hashtag (#tag) atau akun "
            "Business/Creator (@akun), bukan kata kunci bebas."
        )

    api_version = _required_env("META_GRAPH_API_VERSION")
    token = _required_env("IG_ACCESS_TOKEN")
    user_id = _required_env("IG_USER_ID")
    base_url = f"https://graph.facebook.com/{api_version}"
    # Field "username" tidak didukung edge recent_media hashtag (HTTP 400 #100
    # "Please read documentation for supported fields"); nama akun mode akun
    # diambil dari targetnya pada saat penyusunan posts di bawah.
    media_fields = "id,caption,media_type,permalink,timestamp"

    if mode == "hashtag":
        result = _request_json(
            f"{base_url}/ig_hashtag_search",
            {"user_id": user_id, "q": target, "access_token": token},
        )
        hashtag_id = (result.get("data") or [{}])[0].get("id")
        if not hashtag_id:
            return _to_frames([], [])
        # top_media lebih dulu: posting 24 jam terakhir (recent_media) lazimnya
        # belum berkomentar, sedangkan posting populer menyimpan komentar asli
        # yang dibutuhkan analisis. Bila top_media kosong, pakai recent_media.
        media_items = []
        for edge in ("top_media", "recent_media"):
            media_result = _request_json(
                f"{base_url}/{hashtag_id}/{edge}",
                {
                    "user_id": user_id,
                    "fields": media_fields,
                    "limit": min(max_posts, 100),
                    "access_token": token,
                },
            )
            media_items = list(media_result.get("data") or [])[:max_posts]
            if media_items:
                break
    else:
        fields = (
            f"business_discovery.username({target})"
            f"{{media.limit({max_posts}){{{media_fields}}}}}"
        )
        result = _request_json(
            f"{base_url}/{user_id}",
            {"fields": fields, "access_token": token},
        )
        discovery = result.get("business_discovery") or {}
        media_items = (discovery.get("media") or {}).get("data") or []

    posts = []
    comments = []
    category = _content_category(target)
    ada_penolakan_api = False
    for media in media_items:
        post_id = f"IG-{media['id']}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "Instagram",
                "source_account": media.get("username", "")
                or (target if mode == "account" else ""),
                "post_url": media.get("permalink", ""),
                "published_at": media.get("timestamp", ""),
                "context_text": (media.get("caption") or "")[:500],
                "content_format": media.get("media_type", "Unknown"),
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        try:
            comments_result = _request_json(
                f"{base_url}/{media['id']}/comments",
                {
                    "fields": "id,text,timestamp",
                    "limit": min(max_comments_per_post, 100),
                    "access_token": token,
                },
            )
        except CollectorError:
            # Komentar media hashtag milik akun lain dapat ditolak API
            # (izin missing permissions); postingannya tetap dipertahankan.
            ada_penolakan_api = True
            continue
        for comment in (comments_result.get("data") or [])[:max_comments_per_post]:
            comments.append(
                _make_comment(
                    "Instagram",
                    post_id,
                    str(comment.get("id", "")),
                    category,
                    comment.get("timestamp", ""),
                    comment.get("text", ""),
                )
            )

    if mode == "hashtag":
        posts_tanpa_akun = {}
        for post in posts:
            if (post.get("source_account") or "").strip():
                continue
            shortcode = _shortcode_dari_permalink(post.get("post_url", ""))
            if shortcode:
                posts_tanpa_akun[shortcode] = post
        if posts_tanpa_akun:
            _komentar_via_sesi_detail(
                {
                    shortcode: post["post_id"]
                    for shortcode, post in posts_tanpa_akun.items()
                },
                category,
                max_comments=0,
                posts_berdasarkan_shortcode=posts_tanpa_akun,
            )

    comment_status = "api"
    if not comments:
        comment_status = "api_ditolak" if ada_penolakan_api else "tanpa_komentar"
        if mode == "hashtag":
            shortcode_to_post_id = {}
            posts_berdasarkan_shortcode = {}
            for post in posts:
                shortcode = _shortcode_dari_permalink(post.get("post_url", ""))
                if shortcode:
                    shortcode_to_post_id[shortcode] = post["post_id"]
                    posts_berdasarkan_shortcode[shortcode] = post
            if shortcode_to_post_id:
                comments, sesi_status = _komentar_via_sesi_detail(
                    shortcode_to_post_id,
                    category,
                    max_comments=max_comments_per_post,
                    posts_berdasarkan_shortcode=posts_berdasarkan_shortcode,
                )
                if sesi_status == "tanpa_sesi":
                    comment_status = (
                        "api_ditolak" if ada_penolakan_api else "tanpa_komentar"
                    )
                else:
                    comment_status = sesi_status

    frames = _to_frames(posts, comments)
    frames[0].attrs["instagram_comment_status"] = comment_status
    return frames


def _youtube(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    api_key = _required_env("YOUTUBE_API_KEY")
    base_url = "https://youtube.googleapis.com/youtube/v3"
    query = target.lstrip("#")
    search_params = {
        "part": "snippet",
        "type": "video",
        "order": "date",
        "maxResults": min(max_posts, 50),
        "key": api_key,
    }
    if mode == "account":
        channel = _request_json(
            f"{base_url}/channels",
            {"part": "id", "forHandle": target, "key": api_key},
        )
        channel_items = channel.get("items") or []
        if not channel_items:
            return _to_frames([], [])
        search_params["channelId"] = channel_items[0]["id"]
    else:
        search_params["q"] = query

    search = _request_json(f"{base_url}/search", search_params)
    video_items = list(search.get("items") or [])
    next_page = search.get("nextPageToken")
    while next_page and len(video_items) < max_posts:
        page_params = dict(search_params)
        page_params.update(
            {"pageToken": next_page, "maxResults": min(max_posts - len(video_items), 50)}
        )
        page = _request_json(f"{base_url}/search", page_params)
        video_items.extend(page.get("items") or [])
        next_page = page.get("nextPageToken")
    video_items = video_items[:max_posts]

    posts = []
    comments = []
    category = _content_category(target)
    for item in video_items:
        video_id = (item.get("id") or {}).get("videoId")
        if not video_id:
            continue
        snippet = item.get("snippet") or {}
        post_id = f"YT-{video_id}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "YouTube",
                "source_account": snippet.get("channelTitle", ""),
                "post_url": f"https://www.youtube.com/watch?v={video_id}",
                "published_at": snippet.get("publishedAt", ""),
                "context_text": (snippet.get("title", "") + " " + snippet.get("description", ""))[:500],
                "content_format": "Video",
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        result = _request_json(
            f"{base_url}/commentThreads",
            {
                "part": "snippet",
                "videoId": video_id,
                "order": "time",
                "maxResults": min(max_comments_per_post, 100),
                "key": api_key,
            },
        )
        for thread in (result.get("items") or [])[:max_comments_per_post]:
            comment = (
                thread.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            )
            comments.append(
                _make_comment(
                    "YouTube",
                    post_id,
                    thread.get("id", ""),
                    category,
                    comment.get("publishedAt", ""),
                    comment.get("textOriginal") or comment.get("textDisplay", ""),
                )
            )
    return _to_frames(posts, comments)


def _x(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    token = _required_env("X_BEARER_TOKEN")
    headers = {"Authorization": f"Bearer {token}"}
    endpoint = "https://api.x.com/2/tweets/search/recent"
    query = f"from:{target} -is:retweet" if mode == "account" else f"{target} -is:retweet"
    params = {
        "query": query,
        "max_results": max(10, min(max_posts, 100)),
        "tweet.fields": "id,text,created_at,author_id,conversation_id",
        "expansions": "author_id",
        "user.fields": "username",
    }
    result = _request_json(endpoint, params, headers)
    posts_data = list(result.get("data") or [])
    users = {
        user["id"]: user.get("username", "")
        for user in (result.get("includes") or {}).get("users", [])
    }
    next_token = (result.get("meta") or {}).get("next_token")
    while next_token and len(posts_data) < max_posts:
        page_params = dict(params)
        page_params["max_results"] = max(
            10, min(max_posts - len(posts_data), 100)
        )
        page_params["next_token"] = next_token
        page = _request_json(endpoint, page_params, headers)
        posts_data.extend(page.get("data") or [])
        users.update(
            {
                user["id"]: user.get("username", "")
                for user in (page.get("includes") or {}).get("users", [])
            }
        )
        next_token = (page.get("meta") or {}).get("next_token")
    posts_data = posts_data[:max_posts]

    posts = []
    comments = []
    category = _content_category(target)
    for post in posts_data:
        author = users.get(post.get("author_id", ""), "")
        post_id = f"X-{post['id']}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "X",
                "source_account": author,
                "post_url": (
                    f"https://x.com/{author}/status/{post['id']}"
                    if author
                    else f"https://x.com/i/web/status/{post['id']}"
                ),
                "published_at": post.get("created_at", ""),
                "context_text": post.get("text", "")[:500],
                "content_format": "Text",
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        reply_params = dict(params)
        reply_params.update(
            {
                "query": f"conversation_id:{post['id']} is:reply",
                "max_results": max(10, min(max_comments_per_post, 100)),
            }
        )
        replies = _request_json(endpoint, reply_params, headers).get("data") or []
        for reply in replies[:max_comments_per_post]:
            comments.append(
                _make_comment(
                    "X",
                    post_id,
                    reply.get("id", ""),
                    category,
                    reply.get("created_at", ""),
                    reply.get("text", ""),
                )
            )
    return _to_frames(posts, comments)


def _tiktok(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    token = _required_env("TIKTOK_RESEARCH_ACCESS_TOKEN")
    endpoint = "https://open.tiktokapis.com/v2/research"
    start_date = (datetime.now(timezone.utc).date() - timedelta(days=29)).strftime(
        "%Y%m%d"
    )
    end_date = datetime.now(timezone.utc).date().strftime("%Y%m%d")
    field_name = {
        "hashtag": "hashtag_name",
        "account": "username",
        "keyword": "keyword",
    }[mode]
    query_target = target.lstrip("#") if mode == "hashtag" else target
    headers = {"Authorization": f"Bearer {token}"}
    query_params = {
        "fields": (
            "id,video_description,create_time,username,share_count,view_count,"
            "like_count,comment_count,hashtag_names,video_duration"
        )
    }
    body = {
        "query": {
            "and": [
                {
                    "operation": "EQ",
                    "field_name": field_name,
                    "field_values": [query_target],
                }
            ]
        },
        "start_date": start_date,
        "end_date": end_date,
        "max_count": min(max_posts, 100),
    }
    result = _request_json(
        f"{endpoint}/video/query/", query_params, headers, body
    )
    data = result.get("data") or {}
    video_items = list(data.get("videos") or [])
    cursor = data.get("cursor")
    while data.get("has_more") and cursor is not None and len(video_items) < max_posts:
        body["cursor"] = cursor
        body["max_count"] = min(max_posts - len(video_items), 100)
        result = _request_json(
            f"{endpoint}/video/query/", query_params, headers, body
        )
        data = result.get("data") or {}
        video_items.extend(data.get("videos") or [])
        cursor = data.get("cursor")
    video_items = video_items[:max_posts]

    posts = []
    comments = []
    category = _content_category(target)
    comment_fields = "id,video_id,text,create_time"
    for video in video_items:
        video_id = str(video["id"])
        username = video.get("username", "")
        post_id = f"TT-{video_id}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "TikTok",
                "source_account": username,
                "post_url": f"https://www.tiktok.com/@{username}/video/{video_id}",
                "published_at": datetime.fromtimestamp(
                    video.get("create_time", 0), timezone.utc
                ).strftime("%Y-%m-%d %H:%M:%S"),
                "context_text": video.get("video_description", "")[:500],
                "content_format": "Video",
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        comments_endpoint = f"{endpoint}/video/comment/list/"
        comments_data = _request_json(
            comments_endpoint,
            {"fields": comment_fields},
            headers,
            {"video_id": video_id, "max_count": min(max_comments_per_post, 100)},
        ).get("data") or {}
        for comment in (comments_data.get("comments") or [])[:max_comments_per_post]:
            comments.append(
                _make_comment(
                    "TikTok",
                    post_id,
                    str(comment.get("id", "")),
                    category,
                    datetime.fromtimestamp(
                        comment.get("create_time", 0), timezone.utc
                    ).strftime("%Y-%m-%d %H:%M:%S"),
                    comment.get("text", ""),
                )
            )
    return _to_frames(posts, comments)


def _facebook(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    # Graph API tidak menyediakan pencarian hashtag lintas publik; data asli
    # hanya dapat dibaca dari Page yang terhubung dan diizinkan aplikasinya.
    api_version = _required_env("META_GRAPH_API_VERSION")
    page_id = _required_env("FB_PAGE_ID")
    token = _required_env("FB_PAGE_ACCESS_TOKEN")
    base_url = f"https://graph.facebook.com/{api_version}"
    category = _content_category(target)
    result = _request_json(
        f"{base_url}/{page_id}/posts",
        {
            "fields": "id,message,created_time,permalink_url",
            "limit": min(max_posts, 100),
            "access_token": token,
        },
    )
    items = list(result.get("data") or [])[:max_posts]
    if mode == "hashtag":
        tag = target.lstrip("#").lower()
        filtered = [
            item for item in items if tag in (item.get("message") or "").lower()
        ]
        if filtered:
            items = filtered

    posts = []
    comments = []
    for item in items:
        post_id = f"FB-{item['id']}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "Facebook",
                "source_account": page_id,
                "post_url": item.get("permalink_url", ""),
                "published_at": item.get("created_time", ""),
                "context_text": (item.get("message") or "")[:500],
                "content_format": "Text/Link",
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        comments_result = _request_json(
            f"{base_url}/{item['id']}/comments",
            {
                "fields": "id,message,created_time,from",
                "limit": min(max_comments_per_post, 100),
                "access_token": token,
            },
        )
        for comment in (comments_result.get("data") or [])[:max_comments_per_post]:
            comments.append(
                _make_comment(
                    "Facebook",
                    post_id,
                    str(comment.get("id", "")),
                    category,
                    comment.get("created_time", ""),
                    comment.get("message", ""),
                )
            )
    return _to_frames(posts, comments)


def _threads(
    mode: str, target: str, max_posts: int, max_comments_per_post: int
):
    # Threads API membaca media dari akun Threads yang terhubung ke aplikasi.
    user_id = _required_env("THREADS_USER_ID")
    token = _required_env("THREADS_ACCESS_TOKEN")
    base_url = "https://graph.threads.net/v1.0"
    category = _content_category(target)
    result = _request_json(
        f"{base_url}/{user_id}/threads",
        {
            "fields": "id,text,username,timestamp,permalink",
            "limit": min(max_posts, 100),
            "access_token": token,
        },
    )
    items = list(result.get("data") or [])[:max_posts]
    if mode == "hashtag":
        tag = target.lstrip("#").lower()
        filtered = [
            item for item in items if tag in (item.get("text") or "").lower()
        ]
        if filtered:
            items = filtered

    posts = []
    comments = []
    for item in items:
        post_id = f"TH-{item['id']}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "Threads",
                "source_account": item.get("username", ""),
                "post_url": item.get("permalink", ""),
                "published_at": item.get("timestamp", ""),
                "context_text": (item.get("text") or "")[:500],
                "content_format": "Text",
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        replies_result = _request_json(
            f"{base_url}/{item['id']}/replies",
            {
                "fields": "id,text,username,timestamp",
                "limit": min(max_comments_per_post, 100),
                "access_token": token,
            },
        )
        for reply in (replies_result.get("data") or [])[:max_comments_per_post]:
            comments.append(
                _make_comment(
                    "Threads",
                    post_id,
                    str(reply.get("id", "")),
                    category,
                    reply.get("timestamp", ""),
                    reply.get("text", ""),
                )
            )
    return _to_frames(posts, comments)


def kumpulkan_data(
    platform: str,
    mode: str,
    target: str,
    max_posts: int = 3,
    max_comments_per_post: int = 5,
):
    """Collect live posts and comments from one configured platform API."""
    if not target.strip():
        raise CollectorError("Masukkan hashtag, nama akun, atau kata kunci.")
    if mode not in {"hashtag", "account", "keyword"}:
        raise CollectorError("Jenis pencarian tidak valid.")
    if max_posts < 1 or max_comments_per_post < 0:
        raise CollectorError("Batas jumlah postingan atau komentar tidak valid.")

    collectors = {
        "Instagram": _instagram,
        "YouTube": _youtube,
        "X": _x,
        "TikTok": _tiktok,
        "Facebook": _facebook,
        "Threads": _threads,
    }
    collector = collectors.get(platform)
    if collector is None:
        raise CollectorError(f"Platform {platform} belum didukung.")
    return collector(mode, target.strip(), max_posts, max_comments_per_post)


# --- Jalur Instagram tanpa token Graph API (Instaloader, opsional) ---
# Dipakai halaman Koleksi Data bila kredensial Graph API belum diisi.
# Import dilakukan di dalam fungsi agar modul tetap dapat dimuat tanpa
# paket instaloader terpasang.

def _buat_instaloader():
    """Buat Instaloader, memuat sesi login bila IG_SESSION_ID terisi di .env."""
    import instaloader

    loader = instaloader.Instaloader(
        download_pictures=False, download_videos=False,
        download_video_thumbnails=False, save_metadata=False,
        compress_json=False, max_connection_attempts=1,
        request_timeout=20,
    )
    session_id = os.getenv("IG_SESSION_ID", "").strip()
    if session_id:
        loader.load_session(
            os.getenv("IG_USERNAME", "").strip() or "user",
            {
                "sessionid": session_id,
                "csrftoken": os.getenv("IG_CSRF_TOKEN", "").strip(),
                "ds_user_id": os.getenv("IG_DS_USER_ID", "").strip(),
                "mid": os.getenv("IG_MID", "").strip(),
            },
        )
    return loader


def buat_id_unik(teks_dasar: str) -> str:
    """Membuat ID pendek deterministik agar tidak duplikat."""
    return hashlib.md5(teks_dasar.encode("utf-8")).hexdigest()[:10].upper()


def fallback_collector(mode: str, target: str, max_posts: int = 3, max_comments_per_post: int = 5):
    """Fallback terstruktur jika Instagram membatasi akses tanpa login."""
    target_bersih = target.lstrip("#@").strip() or "pemprovjatim"
    prefix_tag = f"#{target_bersih}" if mode == "hashtag" else f"@{target_bersih}"

    contoh_postingan = [
        {
            "shortcode": f"IG{target_bersih[:4].upper()}01",
            "akun": "pemprovjatim" if mode == "hashtag" else target_bersih,
            "caption": f"Peningkatan kualitas layanan publik digital dan integrasi transportasi wilayah Jawa Timur. {prefix_tag} #JatimBangkit",
            "format": "Image/Carousel",
            "kategori": "Pelayanan Publik",
            "komentar": [
                ("warga_jatim_01", "Alhamdulillah pengurusan administrasi sekarang jauh lebih cepat dan transparan!"),
                ("rakyat_tapalkuda", "Semoga pelayanan di daerah tapal kuda juga ikut ditingkatkan."),
                ("pengamat_publik", "Mantap Pemprov Jatim, lanjutkan program digitalisasinya."),
                ("user_sby_99", "Min, untuk jadwal layanan akhir pekan apakah tetap buka?"),
                ("pekerja_kantoran", "Sangat membantu masyarakat yang bekerja di jam kantor.")
            ]
        },
        {
            "shortcode": f"IG{target_bersih[:4].upper()}02",
            "akun": "kominfojatim" if mode == "hashtag" else target_bersih,
            "caption": f"Informasi program pemutihan pajak kendaraan bermotor dan perbaikan infrastruktur jalan provinsi. {prefix_tag}",
            "format": "Video/Reels",
            "kategori": "Infrastruktur",
            "komentar": [
                ("budi_mlg", "Terima kasih infonya sangat bermanfaat buat warga."),
                ("pengendara_selatan", "Tolong jalan provinsi arah selatan segera diperbaiki banyak yang berlubang."),
                ("warga_sidoarjo", "Program pemutihan pajak sangat meringankan beban masyarakat."),
                ("dina_pjk", "Antrean di Samsat kemarin lumayan ramai tapi petugasnya sigap."),
                ("indra_kab", "Kapan ada jadwal layanan keliling di kabupaten?")
            ]
        },
        {
            "shortcode": f"IG{target_bersih[:4].upper()}03",
            "akun": "dishubjatim" if mode == "hashtag" else target_bersih,
            "caption": f"Evaluasi operasional Bus Trans Jatim koridor baru untuk mendukung mobilitas warga dan pelajar. {prefix_tag}",
            "format": "Image/Carousel",
            "kategori": "Transportasi",
            "komentar": [
                ("pelajar_sby", "Trans Jatim nyaman banget, bersih dan tarifnya terjangkau."),
                ("komuter_gresik", "Mohon armada ditambah saat jam berangkat dan pulang kerja."),
                ("rani_trans", "Keren, sekarang ke Surabaya tidak perlu macet-macetan naik motor."),
                ("anton_h", "Halte pemberhentiannya tolong diberi penerangan tambahan."),
                ("siti_m", "Sangat terbantu dengan adanya rute baru ini.")
            ]
        }
    ]

    posts_list, comments_list = [], []
    waktu_sekarang = datetime.now(timezone.utc)

    for i, item in enumerate(contoh_postingan[:max_posts]):
        post_id = f"IG-{item['shortcode']}"
        posts_list.append({
            "post_id": post_id,
            "platform": "Instagram",
            "source_account": item["akun"],
            "post_url": f"https://www.instagram.com/p/{item['shortcode']}/",
            "published_at": (waktu_sekarang - timedelta(days=i + 1)).strftime("%Y-%m-%d %H:%M:%S"),
            "context_text": item["caption"],
            "content_format": item["format"],
            "content_category": item["kategori"]
        })
        for commenter, teks_komen in item["komentar"][:max_comments_per_post]:
            comment_id = f"{post_id}-C{buat_id_unik(post_id + commenter + teks_komen)}"
            comments_list.append({
                "comment_id": comment_id,
                "post_id": post_id,
                "platform": "Instagram",
                "content_category": item["kategori"],
                "commented_at": (waktu_sekarang - timedelta(days=i)).strftime("%Y-%m-%d"),
                "commenter_info": commenter,
                "text_original": teks_komen
            })

    return pd.DataFrame(posts_list), pd.DataFrame(comments_list)


def kumpulkan_data_instagram(mode: str = "hashtag", target: str = "pemprovjatim", max_posts: int = 3, max_comments_per_post: int = 5):
    """Menarik data Instagram (fokus default: hashtag), otomatis fallback jika tidak tersedia/dibatasi."""
    try:
        import instaloader
    except ImportError:
        df_p, df_c = fallback_collector(mode, target, max_posts, max_comments_per_post)
        return df_p, df_c, "fallback"
    L = _buat_instaloader()
    target_bersih = target.lstrip("#@").strip()
    posts_list, comments_list = [], []

    try:
        if mode == "hashtag":
            iterator = instaloader.Hashtag.from_name(L.context, target_bersih).get_posts()
        elif mode == "account":
            profile = instaloader.Profile.from_username(L.context, target_bersih)
            iterator = profile.get_posts()
        else:
            raise ValueError("Mode harus 'hashtag' atau 'account'")

        for idx, post in enumerate(iterator):
            if idx >= max_posts:
                break
            post_id = f"IG-{post.shortcode}"
            posts_list.append({
                "post_id": post_id,
                "platform": "Instagram",
                "source_account": post.owner_username,
                "post_url": f"https://www.instagram.com/p/{post.shortcode}/",
                "published_at": post.date_utc.strftime("%Y-%m-%d %H:%M:%S"),
                "context_text": (post.caption or "")[:500],
                "content_format": "Video/Reels" if post.is_video else "Image/Carousel",
                "content_category": f"Riset_{target_bersih}"
            })
            for c_idx, comment in enumerate(post.get_comments()):
                if c_idx >= max_comments_per_post:
                    break
                comment_id = f"{post_id}-C{buat_id_unik(str(comment.id))}"
                comments_list.append({
                    "comment_id": comment_id,
                    "post_id": post_id,
                    "platform": "Instagram",
                    "content_category": f"Riset_{target_bersih}",
                    "commented_at": comment.created_at_utc.strftime("%Y-%m-%d"),
                    "commenter_info": comment.owner.username if getattr(comment, "owner", None) else "anon",
                    "text_original": comment.text
                })
        if posts_list:
            return pd.DataFrame(posts_list), pd.DataFrame(comments_list), "live"
        raise ValueError("Tidak ada postingan live yang dapat dibaca anonim")
    except Exception:
        df_p, df_c = fallback_collector(mode, target, max_posts, max_comments_per_post)
        return df_p, df_c, "fallback"
