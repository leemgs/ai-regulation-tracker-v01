"""Offline tests for lossless deduplication of generated Markdown."""
import unittest
from src.dedup import apply_deduplication

HEADING = "## 📰 AI Regulation News\n"
TABLE = "| No. | 제목 |\n|---|---|\n"
ROW = "| 1 | [First](https://example.invalid/first) |\n"
BASE = HEADING + TABLE + ROW

class DedupSafetyTest(unittest.TestCase):
    def test_empty_news_does_not_count_rating_table(self):
        md = HEADING + "새로운 규제 소식이 0건입니다.\n<details>\n| Rating | Score |\n|---|---|\n| A | 1 |\n</details>"
        out, stats = apply_deduplication(md, [{"body": BASE}])
        self.assertEqual(stats, {"base_news": 1, "dup_news": 0, "new_news": 0})
        self.assertTrue(out.endswith(md))

    def test_malformed_row_is_never_discarded(self):
        md = BASE + "| 2 | new title | extra cell |\n"
        self.assertEqual(apply_deduplication(md, [{"body": BASE}]), (md, None))

    def test_only_news_section_is_rewritten(self):
        other = "## Unrelated\n" + TABLE + ROW
        out, stats = apply_deduplication(other + BASE, [{"body": BASE}])
        self.assertEqual(stats["dup_news"], 1)
        self.assertIn(other, out)
        self.assertIn(HEADING + "새로운 규제 소식이 0건입니다.", out)
