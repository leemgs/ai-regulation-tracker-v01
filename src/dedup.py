from __future__ import annotations
import re
from typing import List, Set, Tuple
from .utils import debug_log

def extract_section(md_text: str, section_title: str) -> str:
    """Markdown 텍스트에서 특정 섹션 제목 아래의 내용을 추출합니다."""
    lines = md_text.split("\n")
    start = None
    end = None
    for i, line in enumerate(lines):
        if line.strip() == section_title:
            start = i + 1
            continue
        if start and line.startswith("## "):
            end = i
            break
    if start is None:
        return ""
    if end is None:
        end = len(lines)
    return "\n".join(lines[start:end])

def table_block(section_md: str) -> List[str]:
    """섹션 안의 첫 번째 Markdown 테이블(연속된 '|' 라인)만 반환합니다.

    섹션 뒤에 이어지는 <details> 안의 다른 테이블(예: 평가 척도 표)은 포함하지 않습니다.
    """
    block: List[str] = []
    for l in section_md.split("\n"):
        if l.strip().startswith("<details>"):
            break
        if l.strip().startswith("|"):
            block.append(l)
        elif block:
            break
    return block

def parse_table(section_md: str) -> Tuple[List[str], List[List[str]], Tuple[str, str]]:
    """Markdown 테이블을 헤더, 행 데이터, 메타데이터(헤더/구분선 라인)로 파싱합니다."""
    lines = table_block(section_md)
    if len(lines) < 3:
        return [], [], ("", "")

    header = lines[0]
    separator = lines[1]
    rows = lines[2:]

    def split_row(row_text: str) -> List[str]:
        # 역슬래시로 이스케이프되지 않은 파이프만 분할
        return [c.strip() for c in re.split(r'(?<!\\)\|', row_text.strip())[1:-1]]

    header_cols = split_row(header)
    parsed_rows = []
    for row in rows:
        cols = split_row(row)
        if len(cols) == len(header_cols):
            parsed_rows.append(cols)
        else:
            debug_log(f"Table row column mismatch: expected {len(header_cols)}, got {len(cols)}. Row: {row[:100]}...")

    return header_cols, parsed_rows, (header, separator)

def extract_article_url(cell: str) -> str | None:
    """Markdown 링크 셀에서 URL을 추출합니다."""
    m = re.search(r"\((https?://[^\)]+)\)", cell)
    if m:
        return m.group(1).split("&hl=")[0]
    return None

def apply_deduplication(md: str, comments: List[dict]) -> Tuple[str, dict | None]:
    """
    이전 GitHub 댓글들을 분석하여 중복된 데이터를 'skip' 처리하고 요약을 추가합니다.
    """
    if not comments:
        return md, None

    # 1) Base Snapshot Key Set 생성 (모든 이전 댓글 대상)
    base_article_set: Set[str] = set()
    base_docket_set: Set[str] = set()

    for comment in comments:
        body = comment.get("body") or ""
        
        # News 처리
        news_section_base = extract_section(body, "## 📰 AI Regulation News")
        h_news, r_news, _ = parse_table(news_section_base)
        if "제목" in h_news:
            idx = h_news.index("제목")
            for r in r_news:
                url = extract_article_url(r[idx])
                if url:
                    base_article_set.add(url)

    # 2) 현재 Markdown 처리 (News)
    current_md = md
    news_section = extract_section(current_md, "## 📰 AI Regulation News")
    n_headers, n_rows, n_table_meta = parse_table(news_section)

    news_table = table_block(news_section)
    if news_table and ("제목" not in n_headers or len(n_rows) != len(news_table) - 2):
        # Never rewrite a table that could not be parsed completely.
        debug_log("Preserving malformed news table; deduplication skipped.")
        return md, None

    new_article_count = 0
    total_article_count = len(n_rows)

    if n_headers and "제목" in n_headers:
        title_idx = n_headers.index("제목")
        no_idx = n_headers.index("No.") if "No." in n_headers else None
        date_idx = n_headers.index("기사일자⬇️") if "기사일자⬇️" in n_headers else None

        header_line, separator_line = n_table_meta
        non_skip_rows = []

        for r in n_rows:
            url = extract_article_url(r[title_idx])
            if url in base_article_set:
                debug_log(f"Skipping duplicate News: {r[title_idx]} ({url})")
            else:
                non_skip_rows.append(r)
                new_article_count += 1
        
        if new_article_count == 0:
            new_news_section = "새로운 규제 소식이 0건입니다.\n"
        else:
            final_rows = non_skip_rows
            new_lines = [header_line, separator_line]
            for row_idx, r in enumerate(final_rows, start=1):
                if no_idx is not None:
                    r[no_idx] = str(row_idx)
                new_lines.append("| " + " | ".join(r) + " |")
            new_news_section = "\n".join(new_lines)
        # 뉴스 테이블 부분만 교체 (Source Articles / 평가 척도 <details> 섹션은 유지)
        old_table = "\n".join(news_table)
        section_start = current_md.splitlines(keepends=True)
        offset = 0
        for line in section_start:
            offset += len(line)
            if line.strip() == "## 📰 AI Regulation News":
                break
        table_start = current_md.index(old_table, offset)
        current_md = (
            current_md[:table_start] + new_news_section
            + current_md[table_start + len(old_table):]
        )


    # 4) 중복 제거 요약 생성
    base_news_count = len(base_article_set)
    dup_news_count = total_article_count - new_article_count

    new_label = f"{new_article_count} (New)"
    if new_article_count > 0:
        new_label = f"🔴 **{new_label}**"

    summary_header = (
        "### 중복 제거 요약:\n"
        "🔁 Dedup Summary\n"
        f"└ News {base_news_count} (Baseline): "
        f"{dup_news_count} (Dup), "
        f"{new_label}\n\n"
    )

    stats = {
        "base_news": base_news_count,
        "dup_news": dup_news_count,
        "new_news": new_article_count,
    }

    return summary_header + current_md, stats
