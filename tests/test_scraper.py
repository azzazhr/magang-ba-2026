import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src import db
from src.scraper import (
    ScrapeError,
    normalisasi_hashtag,
    scrape_hashtag,
    simpan_ke_sqlite,
)


class HashtagScraperTests(unittest.TestCase):
    def test_hashtag_is_normalized(self):
        self.assertEqual(normalisasi_hashtag("  #PemprovJatim "), "pemprovjatim")
        self.assertEqual(normalisasi_hashtag("pemprovjatim"), "pemprovjatim")

    def test_empty_or_invalid_hashtag_is_rejected(self):
        for value in ["", "   ", "#", "#dua kata", "#tag-tidak-valid"]:
            with self.subTest(value=value):
                with self.assertRaises(ScrapeError):
                    normalisasi_hashtag(value)

    def test_scrape_returns_requested_posts_and_comments_with_hashtag(self):
        posts, comments, meta = scrape_hashtag(
            "TikTok", "#pemprovjatim", max_posts=5, max_comments_per_post=3,
            probe_live=False,
        )

        self.assertEqual(len(posts), 5)
        self.assertLessEqual(len(comments), 15)
        self.assertEqual(meta["hashtag"], "pemprovjatim")
        self.assertEqual(meta["platform"], "TikTok")
        self.assertEqual(meta["mode"], "simulasi")
        self.assertTrue(
            posts["context_text"].str.contains("#pemprovjatim").all()
        )
        self.assertEqual(posts["post_id"].nunique(), len(posts))
        self.assertEqual(comments["comment_id"].nunique(), len(comments))
        self.assertTrue(set(comments["post_id"]).issubset(set(posts["post_id"])))
        self.assertTrue((comments["text_original"].str.len() > 0).all())
        self.assertFalse(
            comments.duplicated(subset=["post_id", "text_original"]).any()
        )
        self.assertTrue(posts["post_url"].str.len().gt(0).all())

    def test_zero_comments_is_allowed(self):
        posts, comments, _ = scrape_hashtag(
            "Instagram", "#layananpublik", max_posts=3,
            max_comments_per_post=0, probe_live=False,
        )

        self.assertEqual(len(posts), 3)
        self.assertTrue(comments.empty)
        self.assertEqual(
            list(comments.columns),
            [
                "comment_id",
                "post_id",
                "platform",
                "content_category",
                "commented_at",
                "text_original",
            ],
        )

    def test_every_platform_is_supported(self):
        for platform in ["TikTok", "Instagram", "Threads", "YouTube", "Facebook", "X"]:
            with self.subTest(platform=platform):
                posts, comments, meta = scrape_hashtag(
                    platform, "#pemprovjatim", max_posts=2,
                    max_comments_per_post=1, probe_live=False,
                )
                self.assertEqual(len(posts), 2)
                self.assertEqual(meta["platform"], platform)
                self.assertTrue(
                    (posts["platform"] == platform).all()
                )
                if not comments.empty:
                    self.assertTrue((comments["platform"] == platform).all())

    def test_result_is_deterministic_for_same_hashtag(self):
        first_posts, first_comments, _ = scrape_hashtag(
            "TikTok", "#pemprovjatim", max_posts=4,
            max_comments_per_post=2, probe_live=False,
        )
        second_posts, second_comments, _ = scrape_hashtag(
            "TikTok", "#pemprovjatim", max_posts=4,
            max_comments_per_post=2, probe_live=False,
        )

        self.assertEqual(
            first_posts.drop(columns=["published_at"]).to_dict("records"),
            second_posts.drop(columns=["published_at"]).to_dict("records"),
        )
        self.assertEqual(
            first_comments.drop(columns=["commented_at"]).to_dict("records"),
            second_comments.drop(columns=["commented_at"]).to_dict("records"),
        )

    def test_unsupported_platform_is_rejected(self):
        with self.assertRaisesRegex(ScrapeError, "belum didukung"):
            scrape_hashtag("Twitter", "#pemprovjatim", probe_live=False)

    def test_limit_validation(self):
        with self.assertRaises(ScrapeError):
            scrape_hashtag("TikTok", "#pemprovjatim", max_posts=0, probe_live=False)
        with self.assertRaises(ScrapeError):
            scrape_hashtag(
                "TikTok", "#pemprovjatim", max_comments_per_post=-1,
                probe_live=False,
            )

    def test_posts_frame_has_expected_public_fields(self):
        posts, _, _ = scrape_hashtag(
            "Threads", "#pemprovjatim", max_posts=2,
            max_comments_per_post=1, probe_live=False,
        )

        expected = [
            "post_id",
            "platform",
            "source_account",
            "post_url",
            "published_at",
            "context_text",
            "content_format",
            "content_category",
        ]
        self.assertEqual(list(posts.columns), expected)
        self.assertFalse(posts.isna().any().any())
        self.assertIsInstance(posts, pd.DataFrame)

    def test_scraped_data_is_saved_to_sqlite_idempotently(self):
        posts, comments, _ = scrape_hashtag(
            "TikTok", "#pemprovjatim", max_posts=3,
            max_comments_per_post=2, probe_live=False,
        )

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "scrape.db"
            with patch.object(db, "DB_PATH", str(database_path)):
                first = simpan_ke_sqlite(posts, comments)
                second = simpan_ke_sqlite(posts, comments)

            self.assertEqual(first, (3, len(comments)))
            self.assertEqual(second, (0, 0))

            connection = sqlite3.connect(database_path)
            saved_posts = connection.execute(
                "SELECT COUNT(*) FROM posts WHERE content_category = 'Koleksi #pemprovjatim'"
            ).fetchone()[0]
            saved_comments = connection.execute(
                "SELECT COUNT(*) FROM comments WHERE post_id IN "
                "(SELECT post_id FROM posts WHERE content_category = 'Koleksi #pemprovjatim')"
            ).fetchone()[0]
            saved_text = connection.execute(
                "SELECT text_content, text_original FROM comments LIMIT 1"
            ).fetchone()
            connection.close()

        self.assertEqual(saved_posts, 3)
        self.assertEqual(saved_comments, len(comments))
        self.assertEqual(saved_text[0], saved_text[1])
        self.assertTrue(saved_text[0])


if __name__ == "__main__":
    unittest.main()
