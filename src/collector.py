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
    media_fields = "id,caption,media_type,permalink,timestamp,username"

    if mode == "hashtag":
        result = _request_json(
            f"{base_url}/ig_hashtag_search",
            {"user_id": user_id, "q": target, "access_token": token},
        )
        hashtag_id = (result.get("data") or [{}])[0].get("id")
        if not hashtag_id:
            return _to_frames([], [])
        media_result = _request_json(
            f"{base_url}/{hashtag_id}/recent_media",
            {
                "user_id": user_id,
                "fields": media_fields,
                "limit": min(max_posts, 100),
                "access_token": token,
            },
        )
        media_items = list(media_result.get("data") or [])[:max_posts]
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
    for media in media_items:
        post_id = f"IG-{media['id']}"
        posts.append(
            {
                "post_id": post_id,
                "platform": "Instagram",
                "source_account": media.get("username", ""),
                "post_url": media.get("permalink", ""),
                "published_at": media.get("timestamp", ""),
                "context_text": (media.get("caption") or "")[:500],
                "content_format": media.get("media_type", "Unknown"),
                "content_category": category,
            }
        )
        if max_comments_per_post <= 0:
            continue
        comments_result = _request_json(
            f"{base_url}/{media['id']}/comments",
            {
                "fields": "id,text,timestamp",
                "limit": min(max_comments_per_post, 100),
                "access_token": token,
            },
        )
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
    return _to_frames(posts, comments)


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
                "platform": "Twitter",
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
                    "Twitter",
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
        "Twitter": _x,
        "TikTok": _tiktok,
    }
    collector = collectors.get(platform)
    if collector is None:
        raise CollectorError(f"Platform {platform} belum didukung.")
    return collector(mode, target.strip(), max_posts, max_comments_per_post)
