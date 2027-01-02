<p align="center">
  <img src="assets/repo-logo.svg" alt="ai-regulation-tracker-v01 logo" width="100%">
</p>

# AI Regulation Sensing (Global AI Policy & Legislation Tracker)

> 📊 **Docs & visual dashboard:** [docs/README.md](docs/README.md) — sensing pipeline, intensity-score scale, module map and repository dashboard charts generated from this repository's own files.

AI 모델 및 제품 출시와 관련하여 각국의 법안, 정책, 가이드라인 등 규제 동향을 추적하고 분석하는 자동화 도구입니다. Google News **RSS**에서 최근 규제 관련 기사를 수집하고, 기사 본문을 분석해 국가·주요 내용·규제 강도 점수를 붙인 뒤 **GitHub Issue 댓글**과 **Slack** 메시지로 리포트를 제공합니다. 이를 통해 AI 제품 출시 전후에 발생 가능한 법적/정책적 위험을 조기에 파악하도록 돕습니다.

## ✨ 핵심 기능

### 1. 🔍 글로벌 규제 센싱
- **규제 중심 탐색**: `src/queries.py`의 `NEWS_QUERIES`(AI regulation/governance/Act/policy, AI copyright, AI 규제/거버넌스/기본법/가이드라인, EU AI Act, AI 저작권/책임법/윤리 가이드라인 등)로 Google News RSS를 검색합니다. 쿼리 자체에 `when:3d`가 포함되어 있습니다.
- **다국어 키워드 지원**: 영어 및 한국어 키워드를 함께 사용합니다.
- **관련성 필터링**: 기사 본문(최대 20,000자)에 규제 관련 키워드(`regulation`, `policy`, `copyright`, `규제`, `기본법`, `저작권` 등)가 하나도 없으면 제외합니다.
- **국가 추정**: 제목/본문의 국가명 키워드로 국가를 추정합니다(없으면 `기타`).
- **알려진 사례 매칭**: `data/known_cases.yml`에 `match.any` / `enrich` 항목을 넣으면 국가·규제명·사유를 덮어씁니다(현재는 예시 주석만 있음).

### 2. 📊 규제 강도 분석
- **AI 규제 강도 점수(0~100)**: 기사 제목과 주요 내용의 키워드로 점수를 계산하고 🟢 / 🟡 / ⚠️ / 🔥 로 표시합니다(`src/render.py`).
- **주요 내용 요약**: 키워드 기반 휴리스틱으로 규제 성격(저작권, 거버넌스, EU AI Act 등)을 한 줄로 설명합니다.

### 3. 🤖 리포팅 & 중복 제거
- **일자별 통합 이슈**: KST 날짜별로 `"<ISSUE_TITLE_BASE> (YYYY-MM-DD)"` 이슈를 하나 만들고, 실행 결과를 댓글로 누적합니다.
- **중복 제거 (Dedup Summary)**: 같은 이슈의 이전 댓글에 있던 기사 URL은 뉴스 표에서 제외하고, Baseline / Dup / New 건수를 요약합니다(`src/dedup.py`). 뉴스가 없는 경우 평가 척도 표는 집계하지 않으며, 뉴스 표의 행을 완전히 파싱할 수 없으면 원문을 보존합니다.
- **Slack 알림**: 중복 제거 요약, 수집 건수, GitHub 이슈 링크를 Incoming Webhook으로 전송합니다.
- **자동 관리**: 같은 라벨을 가진 이전 날짜의 열린 이슈에 다음 리포트 링크를 남기고 Close 합니다.

## 📁 디렉터리 구조

```text
ai-regulation-tracker-v01
├── .github/workflows/regulation-monitor.yml.20260419  # (비활성화된) GitHub Actions 워크플로
├── .env.example          # 환경 변수 예시
├── requirements.txt      # Python 의존성
├── create_pr.py          # GitHub PR 생성용 일회성 보조 스크립트
├── data/known_cases.yml  # 알려진 법안/정책 매칭 정보(선택)
├── doc/SOURCE_TREE.md    # 소스 트리 상세 설명
├── callgraph/            # 정적 분석 호출 그래프(dot/png)
├── src/
│   ├── run.py            # 엔트리포인트 (python -m src.run)
│   ├── queries.py        # Google News 검색 쿼리
│   ├── fetch.py          # RSS 수집
│   ├── extract.py        # 기사 본문 수집·국가/규제명 추출
│   ├── render.py         # Markdown 리포트 및 강도 점수
│   ├── dedup.py          # 이전 댓글 기준 중복 제거
│   ├── github_issue.py   # GitHub Issue/댓글 API
│   ├── slack.py          # Slack Webhook 전송
│   └── utils.py          # DEBUG 로그
└── test/
    ├── test_dedup.py         # 중복 제거·국가 추출 단위 테스트
    ├── verify_debug_log.py   # debug_log / import 확인 스크립트
    └── cl-api-token-test.sh  # (이전 소송 트래커에서 남은) CourtListener API 토큰 확인 스크립트
```

## 📦 요구 사항
- Python 3 (워크플로는 3.11 사용)
- `requirements.txt`: `feedparser`, `requests`, `python-dateutil`, `PyYAML`, `beautifulsoup4`, `lxml`
- GitHub 토큰(`issues: write` 권한), Slack Incoming Webhook

## 🛠️ 설정

코드가 읽는 환경 변수는 다음과 같습니다.

| Name | 필수 | 기본값 | 설명 |
|---|---|---|---|
| `GITHUB_OWNER` | ✅ | - | Repository 소유자 |
| `GITHUB_REPO` | ✅ | - | Repository 이름 |
| `GITHUB_TOKEN` | ✅ | - | GitHub API 토큰 |
| `SLACK_WEBHOOK_URL` | ✅ | - | Slack Incoming Webhook URL |
| `LOOKBACK_DAYS` | | `3` | 기사 게시일 기준 수집 기간(일) |
| `ISSUE_TITLE_BASE` | | `AI 규제/정책/법안 모니터링` | 이슈 기본 제목 |
| `ISSUE_LABEL` | | `ai-regulation-monitor` | 이슈 라벨 |
| `DEBUG` | | (미설정) | `1`이면 상세 실행 로그 출력 |

필수 변수 중 하나라도 없으면 `src/run.py`가 `ValueError`로 종료합니다.

## 🚀 실행

### 로컬 실행
```bash
pip install -r requirements.txt
cp .env.example .env      # 값 채우기
set -a; . ./.env; set +a  # 코드가 .env를 직접 읽지 않으므로 셸에 export
python -m src.run
```
> 실행하면 실제로 GitHub 이슈/댓글을 만들고 Slack 메시지를 보냅니다.

### GitHub Actions
- 워크플로 파일이 `regulation-monitor.yml.20260419`로 이름이 바뀌어 있어 **현재 Actions에서 실행되지 않습니다.**
- 다시 사용하려면 `.github/workflows/regulation-monitor.yml`로 이름을 되돌리면 됩니다. 설정된 스케줄은 `0 */2 * * *`(UTC 기준 2시간마다)이며 `workflow_dispatch`로 수동 실행도 가능합니다.
- 워크플로에서 `GITHUB_OWNER`/`GITHUB_REPO`/`GITHUB_TOKEN`은 GitHub 컨텍스트에서 채워지고, `SLACK_WEBHOOK_URL`은 Secret, `LOOKBACK_DAYS`·`DEBUG`는 Variables에서 읽습니다. `ISSUE_TITLE_BASE`는 `AI 규제 모니터링`으로 지정되어 있습니다.
- 워크플로에 정의된 `COURTLISTENER_TOKEN`, `SHOW_DOCKET_CANDIDATES`, `COLLAPSE_LONG_CELLS`, `COLLAPSE_ARTICLE_URLS`는 현재 코드에서 사용하지 않습니다.

## 🧪 테스트
```bash
python -m pytest -q test/          # test_dedup.py + test_dedup_safety.py (feedparser 불필요)
python -m unittest discover -s test -p test_dedup_safety.py  # 표준 라이브러리만 필요, 네트워크 없음
python test/verify_debug_log.py    # debug_log 동작 및 src.run import 확인
```

## 📊 AI 규제 강도 점수(0~100) 평가 척도

| 항목 | 조건 (주요 키워드) | 점수 |
|---|---|---|
| 법안/규제 직접 명시 | Act, Law, Regulation, Bill, Legislation, 규제, 기본법, 법안 | +30 |
| 강력한 규제 조치 | Penalty, Fine, Prohibit, Restriction, Ban, Enforcement, 처벌, 과징금, 금지 | +30 |
| 글로벌 규제 프레임워크 | EU AI Act, Governance, Policy, Framework, Guideline, 거버넌스, 정책, 가이드라인 | +15 |
| 저작권/IP 관련 규제 | Copyright, Intellectual Property, IP, Infringement, 저작권, 지식재산권 | +15 |
| 법적 분쟁 및 규제 조치 | Regulation, Litigation, Legal, Dispute, 소송, 분쟁, 규제 | +10 |

점수는 최대 100으로 제한됩니다.

- **80~100 🔥**: 법적 구속력 발생 및 고강도 제재 (운영 중단 위험)
- **60~79 ⚠️**: 법안 발의 및 정부 차원의 강력 권고/가이드라인
- **40~59 🟡**: 정책 도입 논의 중 및 규제 도입 예고
- **0~39 🟢**: 자율 규제 준수 요청 또는 일반적인 가이드라인

## 📝 참고 사항
- **KST 기준**: 이슈 제목 날짜와 타임스탬프는 한국 표준시(Asia/Seoul) 기준입니다.
- **목적**: 본 도구는 정보를 센싱하여 사전 대응 준비를 돕는 도구이며, 최종 법적 판단은 전문가의 검토가 필요합니다.
- **GitHub Permissions**: 워크플로 실행 시 `issues: write` 권한이 필요합니다.
- 소스 구조와 호출 관계는 `doc/SOURCE_TREE.md`, `callgraph/README.md`를 참고하세요.
