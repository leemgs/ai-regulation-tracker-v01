import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.extract import RegulationInfo, extract_country
from src.render import render_markdown
from src.dedup import apply_deduplication


def _reg(title: str, url: str, date: str = "2026-01-01") -> RegulationInfo:
    return RegulationInfo(
        update_or_filed_date=date,
        country="EU",
        case_title="EU AI Act",
        article_title=title,
        case_number="N/A",
        reason="test",
        article_urls=[url],
        matched_keywords="act",
    )


class DedupTest(unittest.TestCase):
    def test_duplicates_removed_and_details_kept(self):
        r1 = _reg("First", "https://example.com/1")
        r2 = _reg("Second", "https://example.com/2")
        baseline = render_markdown([r1])
        md = render_markdown([r1, r2])

        out, stats = apply_deduplication(md, [{"body": baseline}])

        self.assertEqual(stats, {"base_news": 1, "dup_news": 1, "new_news": 1})
        self.assertNotIn("[First](https://example.com/1)", out)
        self.assertIn("| 1 | 2026-01-01 | EU | [Second](https://example.com/2) |", out)
        # Source Articles / 평가 척도 섹션이 중복 제거 후에도 남아 있어야 한다.
        self.assertIn("Source Articles", out)
        self.assertIn("AI 규제 강도 점수(0~100) 평가 척도", out)

    def test_all_duplicates(self):
        r1 = _reg("First", "https://example.com/1")
        md = render_markdown([r1])
        out, stats = apply_deduplication(md, [{"body": md}])
        self.assertEqual(stats["new_news"], 0)
        self.assertIn("새로운 규제 소식이 0건입니다.", out)
        self.assertIn("평가 척도", out)

    def test_no_comments(self):
        md = render_markdown([_reg("First", "https://example.com/1")])
        self.assertEqual(apply_deduplication(md, []), (md, None))


class CountryTest(unittest.TestCase):
    def test_mixed_case_keyword_matches(self):
        self.assertEqual(
            extract_country("", "Ascension and Tristan da Cunha AI policy"),
            "Ascension and Tristan da Cunha",
        )


if __name__ == "__main__":
    unittest.main()
