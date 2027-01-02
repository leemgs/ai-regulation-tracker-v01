#!/usr/bin/env python3
"""Regenerate the SVG figures in docs/figures/ (run: python3 docs/figures/make_figures.py).

Values come from README.md, src/*.py, src/queries.py, requirements.txt, .env.example,
test/, callgraph/callgraph.dot, .github/workflows/ and git ls-files. Uses the vendored svgchart.py.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import svgchart as S
from svgchart import E

BLUE, GREEN, AMBER, RED, GREY, PURPLE, CYAN, PINK = '#2563eb', '#16a34a', '#d97706', '#dc2626', '#64748b', '#7c3aed', '#0891b2', '#db2777'
EXTRA = ('<style>.pt{font-size:13px;font-weight:700}.tag{font-size:10px;fill:#6b7280}'
         '.big{font-size:26px;font-weight:800}.kl{font-size:12px}'
         '.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:10px}'
         '@media (prefers-color-scheme: dark){.tag{fill:#9ca3af}}</style>')
ARROW = ('<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
         '<path d="M0,0 L6,3 L0,6 z" fill="#64748b"/></marker></defs>')


def _read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


SRC_FILES = sorted(f for f in os.listdir(os.path.join(ROOT, 'src')) if f.endswith('.py'))
LINES = {f'src/{f}': _read('src/' + f).count('\n') for f in SRC_FILES}
MODULES = [f for f in SRC_FILES if f != '__init__.py']
QUERIES = re.findall(r"^\s+'", _read('src/queries.py'), re.M)
REQS = [l.strip() for l in _read('requirements.txt').splitlines() if l.strip()]
ENV_EX = [l.split('=')[0].strip() for l in _read('.env.example').splitlines()
          if l.strip() and not l.strip().startswith('#')]
TEST_FILES = sorted(os.listdir(os.path.join(ROOT, 'test')))
TEST_COUNTS = {t: len(re.findall(r'def test_', _read('test/' + t))) for t in TEST_FILES if t.endswith('.py')}
DOT = _read('callgraph/callgraph.dot')
NODES = set(re.findall(r'"([^"]+)"\s*\[', DOT))
EDGES = re.findall(r'"([^"]+)"\s*->\s*"([^"]+)"', DOT)
EXT_NODES = sum(1 for n in NODES if n.startswith('ext:') or '.ext.' in n)
WF = [f for f in os.listdir(os.path.join(ROOT, '.github', 'workflows'))]


def pipeline():
    W, H = 760, 640
    o = [EXTRA, ARROW,
         f'<text class="s" x="14" y="46">README.md와 src/ 모듈({len(MODULES)}개 + __init__.py, {sum(LINES.values())}줄) 기준. 현 워크플로 파일은 .yml.20260419로 이름이 바뀌어 Actions에서 실행되지 않습니다.</text>']
    steps = [
        ('1 · queries.py — Google News 검색 쿼리', f'{len(QUERIES)}개 NEWS_QUERIES · 모두 when:3d · 영·한 키워드 (AI regulation/governance/Act, AI 규제/기본법, EU AI Act, 저작권 등)', BLUE),
        ('2 · fetch.py — RSS 수집', 'Google News RSS에서 최근 기사 수집 (NewsItem, LOOKBACK_DAYS 기본 3일)', CYAN),
        ('3 · extract.py — 기사 분석', '본문 최대 20,000자 · 규제 키워드 없으면 제외 · 국가 추정(없으면 기타) · data/known_cases.yml 매칭 · 요약 휴리스틱', PURPLE),
        ('4 · render.py — 강도 점수 · Markdown 리포트', '규제 강도 점수 0~100 (🟢 / 🟡 / ⚠️ / 🔥) · 키워드 기반 주요 내용 요약 · 평가 척도 표', AMBER),
        ('5 · dedup.py — 중복 제거', '같은 이슈의 이전 댓글에 있던 기사 URL 제외 · Baseline / Dup / New 요약 · 뉴스 없으면 척도 표 미집계 · 파싱 불가 행은 원문 보존', GREEN),
        ('6 · github_issue.py · slack.py — 리포트 전달', 'KST 날짜별 통합 이슈에 댓글 누적 · 이전 날짜 열린 이슈에 링크 남기고 Close · Slack Webhook 요약', RED),
    ]
    y = 62
    for i, (title, desc, col) in enumerate(steps):
        o.append(f'<rect class="card" x="24" y="{y}" width="712" height="58" rx="9"/>'
                 f'<rect x="24" y="{y}" width="5" height="58" rx="2" fill="{col}"/>'
                 f'<text class="pt" x="40" y="{y+22}">{E(title)}</text>'
                 f'<text class="s" x="40" y="{y+42}">{E(desc)}</text>')
        if i < len(steps) - 1:
            o.append(f'<line x1="380" y1="{y+58}" x2="380" y2="{y+69}" stroke="#64748b" stroke-width="1.8" marker-end="url(#ar)"/>')
        y += 70
    o.append(f'<rect class="card" x="24" y="{y}" width="712" height="108" rx="10"/>'
             f'<text class="pt" x="40" y="{y+23}">엔트리포인트 · 자동 실행</text>'
             f'<text class="l" x="40" y="{y+45}">• src/run.py — 필수 환경변수 4개(GITHUB_OWNER · GITHUB_REPO · GITHUB_TOKEN ·</text>'
             f'<text class="l" x="40" y="{y+63}">  SLACK_WEBHOOK_URL) 검증 후 실행, 누락 시 ValueError · KST 날짜별 이슈 제목 생성</text>'
             f'<text class="l" x="40" y="{y+83}">• GitHub Actions: Python 3.11 · cron "0 */2 * * *" (UTC 2시간마다) · workflow_dispatch · issues: write</text>'
             f'<text class="s" x="40" y="{y+100}">• 워크플로 파일: .github/workflows/regulation-monitor.yml.20260419 — 파일명 때문에 현재 Actions에서 실행되지 않음</text>')
    body = ''.join(o)
    return S._wrap(W, H, 'AI 규제 센싱 파이프라인 — RSS 수집 → 분석 → 중복 제거 → GitHub Issue·Slack', body,
                   'README.md §핵심 기능 · §디렉터리 구조 · src/*.py · .github/workflows/regulation-monitor.yml.20260419',
                   'ai-regulation-tracker-v01이 Google News RSS 기사를 수집·분석·중복 제거해 GitHub 이슈와 Slack으로 보고하는 흐름')


def score():
    W, H = 760, 486
    o = [EXTRA,
         '<text class="s" x="14" y="46">src/render.py calculate_regulation_intensity_score()와 README §평가 척도 기준 — 점수는 최대 100으로 제한됩니다.</text>',
         '<text class="pt" x="24" y="76">가중치 5개 항목 (합계 100)</text>']
    rows = [
        ('법안/규제 직접 명시', 'Act, Law, Regulation, Bill, Legislation, 규제, 기본법, 법안', 30, BLUE),
        ('강력한 규제 조치', 'Penalty, Fine, Prohibit, Restriction, Ban, Enforcement, 처벌, 과징금, 금지', 30, PURPLE),
        ('글로벌 규제 프레임워크', 'EU AI Act, Governance, Policy, Framework, Guideline, 거버넌스, 정책, 가이드라인', 15, CYAN),
        ('저작권/IP 관련 규제', 'Copyright, Intellectual Property, IP, Infringement, 저작권, 지식재산권', 15, GREEN),
        ('법적 분쟁 및 규제 조치', 'Regulation, Litigation, Legal, Dispute, 소송, 분쟁, 규제', 10, AMBER),
    ]
    y = 90
    for label, kw, val, col in rows:
        o.append(f'<text class="l" x="24" y="{y+17}">{E(label)}</text>'
                 f'<rect class="card" x="24" y="{y+24}" width="712" height="16" rx="4"/>'
                 f'<rect x="24" y="{y+24}" width="{600*val/30:.1f}" height="16" rx="4" fill="{col}"/>'
                 f'<text class="v" x="{24+600*val/30+8:.1f}" y="{y+37}">+{val}</text>'
                 f'<text class="s" x="24" y="{y+55}">{E(kw)}</text>')
        y += 66
    # bands
    o.append('<text class="pt" x="24" y="426">4단계 구간 (0~100)</text>')
    bands = [('0–39 🟢', '자율 규제 준수 요청 · 일반 가이드라인', 40, GREEN),
             ('40–59 🟡', '정책 도입 논의 중 · 규제 도입 예고', 20, AMBER),
             ('60–79 ⚠️', '법안 발의 · 정부 강력 권고/가이드라인', 20, '#ea580c'),
             ('80–100 🔥', '법적 구속력 · 고강도 제재(운영 중단 위험)', 20, RED)]
    x = 24
    bw_total = 712
    for rng, desc, pct, col in bands:
        w = bw_total * pct / 100
        o.append(f'<rect x="{x:.1f}" y="436" width="{w:.1f}" height="26" fill="{col}" opacity="0.9"/>'
                 f'<text class="v" x="{x+w/2:.1f}" y="453" text-anchor="middle" style="fill:#fff">{E(rng)}</text>')
        x += w
    body = ''.join(o)
    return S._wrap(W, H + 26, 'AI 규제 강도 점수(0~100) — 키워드 가중치와 4단계 구간', body,
                   'src/render.py calculate_regulation_intensity_score() · format_intensity() · README §평가 척도',
                   '규제 강도 점수의 5개 가중치 항목(+30/+30/+15/+15/+10)과 0~100 구간별 의미')


def modules():
    W, H = 760, 520
    o = [EXTRA,
         f'<text class="s" x="14" y="46">src/*.py {len(SRC_FILES)}개 파일({len(MODULES)}개 모듈, {sum(LINES.values())}줄 · __init__.py 0줄)와 test/·callgraph/ 실측.</text>']
    order = sorted([(k, v) for k, v in LINES.items() if v > 0], key=lambda kv: -kv[1])
    mx = order[0][1] or 1
    y = 62
    o.append('<text class="pt" x="24" y="72">모듈별 줄 수</text>')
    for i, (name, n) in enumerate(order):
        ry = 84 + i * 24
        bw = 380 * n / mx
        o.append(f'<text class="mono" x="172" y="{ry+13}" text-anchor="end">{E(os.path.basename(name))}</text>'
                 f'<rect x="180" y="{ry+1}" width="{max(bw,2):.1f}" height="16" rx="4" fill="{[PURPLE, CYAN, AMBER, BLUE, GREEN, PINK, GREY, GREY, GREY][i % 9]}"/>'
                 f'<text class="v" x="{186+bw:.1f}" y="{ry+14}">{n}</text>')
    y = 84 + len(order) * 24 + 10
    # tests card
    o.append(f'<rect class="card" x="24" y="{y}" width="352" height="126" rx="10"/>'
             f'<text class="pt" x="36" y="{y+23}">테스트 — 단위 테스트 {sum(TEST_COUNTS.values())}개</text>')
    tlines = [f'test/{t}: {_read("test/" + t).count(chr(10))}줄 · {TEST_COUNTS[t]}개 테스트' for t in TEST_COUNTS]
    tlines += [f'test/{t}: {_read("test/" + t).count(chr(10))}줄' for t in TEST_FILES if not t.endswith('.py')]
    for i, ln in enumerate(tlines):
        o.append(f'<text class="s" x="36" y="{y+46+i*18}">{E(ln)}</text>')
    o.append(f'<text class="s" x="36" y="{y+116}">python -m pytest -q test/ (test_dedup_safety.py는 표준 라이브러리만)</text>')
    # callgraph card
    x2 = 392
    o.append(f'<rect class="card" x="{x2}" y="{y}" width="{W-14-x2}" height="126" rx="10"/>'
             f'<text class="pt" x="{x2+12}" y="{y+23}">callgraph/ — 정적 분석 산출물</text>'
             f'<text class="s" x="{x2+12}" y="{y+46}">callgraph.dot: 노드 {len(NODES)} · 엣지 {len(EDGES)} (외부 ext 노드 {EXT_NODES})</text>'
             f'<text class="s" x="{x2+12}" y="{y+64}">callgraph.png 2.8 MB · module_callgraph.png 380 KB</text>'
             f'<text class="s" x="{x2+12}" y="{y+86}">AST 기반 정적 분석 — callgraph/README.md는 이 산출물이</text>'
             f'<text class="s" x="{x2+12}" y="{y+102}">이전 ai-law-suit-tracker 프로젝트 기준이라고 밝힘</text>'
             f'<text class="s" x="{x2+12}" y="{y+120}">(동적 import·리플렉션은 반영되지 않음)</text>')
    y += 126
    body = ''.join(o)
    return S._wrap(W, y + 30, '모듈 지도 — src/ 모듈 줄 수, 테스트, callgraph 산출물', body,
                   'src/*.py · test/* · callgraph/callgraph.dot · callgraph/README.md',
                   'ai-regulation-tracker-v01의 모듈별 줄 수와 테스트·정적 분석 산출물 현황')


def dashboard():
    W = 760
    kpis = [
        ('28', '추적 파일', 'git ls-files'),
        (str(len(QUERIES)), 'RSS 검색 쿼리', 'src/queries.py (모두 when:3d)'),
        (str(len(REQS)), '고정 pip 의존성', 'requirements.txt'),
        (str(len(MODULES)), 'src 모듈', f'{sum(LINES.values())}줄 (__init__.py 별도)'),
        (str(sum(TEST_COUNTS.values())), '단위 테스트', ' + '.join(f'{k} {v}' for k, v in TEST_COUNTS.items())),
        (str(len(ENV_EX)), '환경 변수 (.env.example)', '필수 4 · 선택 4'),
        ('2시간', '워크플로 cron', '0 */2 * * * UTC · 현재 비활성'),
        ('1', 'GitHub stars', 'gh repo view'),
    ]
    colors = [BLUE, PURPLE, CYAN, GREEN, AMBER, PINK, RED, GREY]
    o = [EXTRA]
    y = 48
    per, gap = 4, 10
    cw = (W - 28 - (per - 1) * gap) / per
    for i, (val, lab, tag) in enumerate(kpis):
        r, c = divmod(i, per)
        x = 14 + c * (cw + gap)
        yy = y + r * 84
        col = colors[i % len(colors)]
        o.append(f'<rect class="card" x="{x:.1f}" y="{yy}" width="{cw:.1f}" height="74" rx="10"/>'
                 f'<rect x="{x:.1f}" y="{yy}" width="4" height="74" rx="2" fill="{col}"/>'
                 f'<text class="big" x="{x+12:.1f}" y="{yy+34}" style="fill:{col}">{E(val)}</text>'
                 f'<text class="kl" x="{x+12:.1f}" y="{yy+53}">{E(lab)}</text>'
                 f'<text class="tag" x="{x+12:.1f}" y="{yy+67}">{E(tag)}</text>')
    y += 2 * 84 + 10
    # env vars card
    o.append(f'<rect class="card" x="14" y="{y}" width="352" height="176" rx="10"/>'
             f'<text class="pt" x="26" y="{y+23}">환경 변수 (README §설정)</text>'
             f'<text class="l" x="26" y="{y+45}">필수 4개:</text>'
             f'<text class="mono" x="26" y="{y+62}">GITHUB_OWNER · GITHUB_REPO · GITHUB_TOKEN ·</text>'
             f'<text class="mono" x="26" y="{y+78}">SLACK_WEBHOOK_URL</text>'
             f'<text class="l" x="26" y="{y+99}">선택 4개 (기본값):</text>'
             f'<text class="mono" x="26" y="{y+116}">LOOKBACK_DAYS=3 · ISSUE_TITLE_BASE=AI 규제/정책/법안 모니터링</text>'
             f'<text class="mono" x="26" y="{y+132}">ISSUE_LABEL=ai-regulation-monitor · DEBUG</text>'
             f'<text class="s" x="26" y="{y+152}">필수 변수 누락 시 src/run.py가 ValueError로 종료</text>'
             f'<text class="s" x="26" y="{y+168}">.env는 코드가 직접 읽지 않아 셸에 export 필요</text>')
    # workflow card
    x2 = 380
    o.append(f'<rect class="card" x="{x2}" y="{y}" width="{W-14-x2}" height="176" rx="10"/>'
             f'<text class="pt" x="{x2+12}" y="{y+23}">워크플로 · 기타 (README §GitHub Actions)</text>'
             f'<text class="s" x="{x2+12}" y="{y+44}">파일 {", ".join(WF)}</text>'
             f'<text class="s" x="{x2+12}" y="{y+62}">→ 이름 때문에 현재 Actions에서 실행되지 않음</text>'
             f'<text class="s" x="{x2+12}" y="{y+80}">다시 쓰려면 .yml로 되돌리면 됨 (Python 3.11)</text>'
             f'<text class="l" x="{x2+12}" y="{y+104}">• 워크플로에 남은 미사용 변수 4개:</text>'
             f'<text class="s" x="{x2+12}" y="{y+121}">COURTLISTENER_TOKEN · SHOW_DOCKET_CANDIDATES</text>'
             f'<text class="s" x="{x2+12}" y="{y+137}">COLLAPSE_LONG_CELLS · COLLAPSE_ARTICLE_URLS</text>'
             f'<text class="s" x="{x2+12}" y="{y+161}">• data/known_cases.yml: 예시 주석만 있음 · img/ 스크린샷 1장</text>')
    y += 176
    return S._wrap(W, y + 30, 'ai-regulation-tracker-v01 저장소 현황 — 파일·쿼리·설정 실측', ''.join(o),
                   'README.md · git ls-files · src/queries.py · requirements.txt · .env.example · .github/workflows/',
                   'ai-regulation-tracker-v01의 파일·쿼리·의존성·테스트·환경 변수·워크플로 상태')


if __name__ == '__main__':
    S.save(os.path.join(HERE, 'regulation-pipeline.svg'), pipeline())
    S.save(os.path.join(HERE, 'regulation-score.svg'), score())
    S.save(os.path.join(HERE, 'regulation-modules.svg'), modules())
    S.save(os.path.join(HERE, 'regulation-dashboard.svg'), dashboard())
    print('wrote 4 SVGs to', HERE)
