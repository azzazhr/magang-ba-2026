import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.collector import (
    CollectorError,
    _buat_instaloader,
    _komentar_via_sesi_instaloader,
    _load_env_file,
    _instagram,
    _shortcode_dari_permalink,
    deteksi_mode_target,
    kumpulkan_data,
)
from src import db


class CollectorInputTests(unittest.TestCase):
    def test_target_prefix_selects_search_mode(self):
        self.assertEqual(deteksi_mode_target("  #layananpublik "), ("hashtag", "layananpublik"))
        self.assertEqual(deteksi_mode_target("@akun_resmi"), ("account", "akun_resmi"))
        self.assertEqual(deteksi_mode_target("layanan publik"), ("keyword", "layanan publik"))

    def test_instagram_hashtag_uses_graph_api_and_maps_comments(self):
        responses = [
            {"data": [{"id": "hashtag-1"}]},
            {
                "data": [
                    {
                        "id": "media-1",
                        "username": "akunpublik",
                        "permalink": "https://instagram.com/p/post1/",
                        "timestamp": "2026-12-01T10:00:00+0000",
                        "caption": "Informasi layanan publik",
                        "media_type": "IMAGE",
                    }
                ]
            },
            {
                "data": [
                    {
                        "id": "comment-1",
                        "timestamp": "2026-12-01T11:00:00+0000",
                        "text": "Informasi yang bermanfaat",
                    }
                ]
            },
        ]
        with patch.dict(
            os.environ,
            {
                "META_GRAPH_API_VERSION": "v27.0",
                "IG_ACCESS_TOKEN": "test-token",
                "IG_USER_ID": "test-user",
            },
        ), patch("src.collector._request_json", side_effect=responses) as request:
            posts, comments = _instagram("hashtag", "layananpublik", 1, 1)

        self.assertEqual(posts.iloc[0]["post_id"], "IG-media-1")
        self.assertEqual(posts.iloc[0]["source_account"], "akunpublik")
        self.assertEqual(comments.iloc[0]["text_original"], "Informasi yang bermanfaat")
        self.assertEqual(request.call_count, 3)

    def test_missing_platform_credential_is_reported_without_sample_data(self):
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": ""}):
            with self.assertRaisesRegex(CollectorError, "YOUTUBE_API_KEY"):
                kumpulkan_data("YouTube", "keyword", "layanan publik")

    def test_placeholder_instagram_token_is_not_used_for_api_request(self):
        with patch.dict(
            os.environ,
            {
                "META_GRAPH_API_VERSION": "v27.0",
                "IG_ACCESS_TOKEN": "ISI_TOKEN_DARI_META",
                "IG_USER_ID": "ISI_ID_AKUN_INSTAGRAM",
            },
        ):
            with self.assertRaisesRegex(CollectorError, "IG_ACCESS_TOKEN"):
                kumpulkan_data("Instagram", "hashtag", "layananpublik")

    def test_env_file_loads_values_without_overriding_process_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "COLLECTOR_TEST_PLAIN=plain value # note\n"
                'COLLECTOR_TEST_QUOTED="value=with # symbols"\n'
                "COLLECTOR_TEST_EXISTING=from-file\n",
                encoding="utf-8",
            )
            with patch.dict(
                os.environ, {"COLLECTOR_TEST_EXISTING": "from-process"}
            ):
                _load_env_file(env_file)
                self.assertEqual(os.environ["COLLECTOR_TEST_PLAIN"], "plain value")
                self.assertEqual(
                    os.environ["COLLECTOR_TEST_QUOTED"], "value=with # symbols"
                )
                self.assertEqual(
                    os.environ["COLLECTOR_TEST_EXISTING"], "from-process"
                )

    def test_selected_platform_receives_detected_target(self):
        with patch("src.collector._youtube", return_value=("posts", "comments")) as youtube:
            result = kumpulkan_data(
                "YouTube", "keyword", "layanan publik", max_posts=7, max_comments_per_post=2
            )

        self.assertEqual(result, ("posts", "comments"))
        youtube.assert_called_once_with("keyword", "layanan publik", 7, 2)

    def test_x_platform_is_routed_to_x_collector(self):
        with patch("src.collector._x", return_value=("posts", "comments")) as x_collector:
            result = kumpulkan_data("X", "hashtag", "pemprovjatim", 3, 5)

        self.assertEqual(result, ("posts", "comments"))
        x_collector.assert_called_once_with("hashtag", "pemprovjatim", 3, 5)

    def test_facebook_page_posts_and_comments_are_mapped(self):
        responses = [
            {
                "data": [
                    {
                        "id": "page1_post1",
                        "message": "Unggahan #pemprovjatim",
                        "created_time": "2026-12-01T10:00:00+0000",
                        "permalink_url": "https://facebook.com/page1/posts/1",
                    }
                ]
            },
            {
                "data": [
                    {
                        "id": "komentar-1",
                        "message": "Komentar warga",
                        "created_time": "2026-12-01T11:00:00+0000",
                    }
                ]
            },
        ]
        env = {
            "META_GRAPH_API_VERSION": "v27.0",
            "FB_PAGE_ID": "page1",
            "FB_PAGE_ACCESS_TOKEN": "test-token",
        }
        with patch.dict(os.environ, env), patch(
            "src.collector._request_json", side_effect=responses
        ):
            posts, comments = kumpulkan_data("Facebook", "hashtag", "pemprovjatim", 1, 1)

        self.assertEqual(posts.iloc[0]["platform"], "Facebook")
        self.assertEqual(posts.iloc[0]["post_id"], "FB-page1_post1")
        self.assertEqual(comments.iloc[0]["text_original"], "Komentar warga")

    def test_threads_connected_account_posts_and_replies_are_mapped(self):
        responses = [
            {
                "data": [
                    {
                        "id": "media-1",
                        "text": "Unggahan #pemprovjatim",
                        "username": "pemprovjatim",
                        "timestamp": "2026-12-01T10:00:00+0000",
                        "permalink": "https://www.threads.net/@pemprovjatim/post/abc",
                    }
                ]
            },
            {
                "data": [
                    {
                        "id": "balasan-1",
                        "text": "Balasan warga",
                        "username": "warga",
                        "timestamp": "2026-12-01T11:00:00+0000",
                    }
                ]
            },
        ]
        env = {
            "THREADS_USER_ID": "user-1",
            "THREADS_ACCESS_TOKEN": "test-token",
        }
        with patch.dict(os.environ, env), patch(
            "src.collector._request_json", side_effect=responses
        ):
            posts, comments = kumpulkan_data("Threads", "hashtag", "pemprovjatim", 1, 1)

        self.assertEqual(posts.iloc[0]["platform"], "Threads")
        self.assertEqual(posts.iloc[0]["post_id"], "TH-media-1")
        self.assertEqual(comments.iloc[0]["text_original"], "Balasan warga")

    def test_shortcode_extracted_from_instagram_permalink(self):
        self.assertEqual(
            _shortcode_dari_permalink("https://www.instagram.com/p/DhSqDwlSaCv/"),
            "DhSqDwlSaCv",
        )
        self.assertEqual(
            _shortcode_dari_permalink("https://www.instagram.com/reel/ABC123/?igsh=x"),
            "ABC123",
        )
        self.assertEqual(_shortcode_dari_permalink(""), "")

    def test_instaloader_loads_session_from_env(self):
        env = {
            "IG_SESSION_ID": "dummy-session",
            "IG_USERNAME": "akun_uji",
            "IG_CSRF_TOKEN": "csrf-uji",
        }
        with patch.dict(os.environ, env):
            loader = _buat_instaloader()

        self.assertTrue(loader.context.is_logged_in)
        self.assertEqual(loader.context.username, "akun_uji")

    def test_session_comments_are_mapped_to_api_posts(self):
        from datetime import datetime, timezone
        from types import SimpleNamespace

        fake_comment = SimpleNamespace(
            id=123,
            text="Komentar asli dari sesi login",
            created_at_utc=datetime(2026, 12, 1, 11, 0, tzinfo=timezone.utc),
        )
        fake_post = SimpleNamespace(
            shortcode="ABC123",
            get_comments=lambda: iter([fake_comment]),
        )
        fake_loader = SimpleNamespace(context=object())
        with patch.dict(os.environ, {"IG_SESSION_ID": "dummy-session"}), patch(
            "src.collector._buat_instaloader", return_value=fake_loader
        ), patch(
            "instaloader.Post.from_shortcode",
            return_value=fake_post,
        ) as from_shortcode:
            comments = _komentar_via_sesi_instaloader(
                {"ABC123": "IG-999"},
                "Koleksi pemprovjatim",
                max_comments=5,
            )

        from_shortcode.assert_called_once_with(fake_loader.context, "ABC123")

        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0]["post_id"], "IG-999")
        self.assertEqual(comments[0]["text_original"], "Komentar asli dari sesi login")
        self.assertEqual(comments[0]["platform"], "Instagram")

    def test_existing_database_is_migrated_for_collection_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "existing.db"
            connection = sqlite3.connect(database_path)
            connection.executescript(
                """
                CREATE TABLE posts (
                    post_id TEXT PRIMARY KEY, platform TEXT, published_at TEXT,
                    text_content TEXT
                );
                CREATE TABLE comments (
                    comment_id TEXT PRIMARY KEY, post_id TEXT, text_content TEXT
                );
                """
            )
            connection.close()

            with patch.object(db, "DB_PATH", str(database_path)):
                db.init_db()

            connection = sqlite3.connect(database_path)
            post_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(posts)")
            }
            comment_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(comments)")
            }
            connection.close()

        self.assertTrue({"source_account", "post_url", "context_text"} <= post_columns)
        self.assertTrue({"platform", "text_original", "commented_at"} <= comment_columns)


if __name__ == "__main__":
    unittest.main()
