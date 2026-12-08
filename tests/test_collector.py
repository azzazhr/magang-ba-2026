import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.collector import (
    CollectorError,
    _load_env_file,
    _instagram,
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
