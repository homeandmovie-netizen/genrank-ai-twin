# AI 취향 쌍둥이 — 내 선택과 가장 닮은 AI 찾기

카톡방에서 “오늘 뭐 먹지?”를 두고 메뉴 룰렛을 돌리는 20~30대 친구·연인·팀원이, **AI 6곳이 같은 질문에 각자 1순위로 고른 후보** 중 하나를 고르며 나와 취향이 맞는 **‘AI 쌍둥이’**를 찾는 3분 놀이입니다. 지금은 각자 다른 AI에게 따로 물어보거나 룰렛·사다리로 끝내는데, 이 앱은 GenRank.com이 매주 측정한 AI 6곳의 1순위를 나란히 보여 주고 내 선택과 가장 닮은 AI, 그리고 AI 합의(GenRank.com 카테고리 1위)와의 일치율을 **공유할 수 있는 결과 카드**로 남깁니다.

- **배포 주소**: https://genrank-ai-twin.netlify.app/ (이 GitHub 저장소가 원본 소스 · 정적 사이트를 Netlify로 배포)
- **공모전**: GenRank.com 개발·영상 공모전 2027 — **개발 트랙** 출품작 (참가번호 0112, 윤효빈)
- **데이터 출처**: [GenRank.com](https://www.genrank.com) API v2 주간 스냅샷 · 측정 주 `2026-12-20`(2026-52주) · 방법론 7.2 · **출처: GenRank.com**

## GenRank.com API 호출 코드 (어디서 부르나)
- **`api_genrank.py` (저장소 루트)** · `scripts/fetch_snapshot.py` — GenRank.com API v2를 실제로 부르는 파이썬 소스입니다. `Authorization: Bearer $GENRANK_API_KEY`로 아래를 호출합니다.
  - `GET /categories?language=ko&limit=1000` · `GET /models?language=ko` · `GET /runs?language=ko`
  - `GET /categories/{key}/questions` · `GET /categories/{key}/rankings`
  - `GET /questions/results?slugs=…&language=ko` (질문별 AI 6곳 1순위 + `citations[].domain`)
- 실행: `GENRANK_API_KEY=… python3 api_genrank.py --fresh` → `data/snapshot.json`·`data/snapshot.js` 생성 → `prerender.py`·`prerender_pages.py`로 HTML 재생성 → Netlify 재배포.
- 브라우저 앱(`app.js`)은 API를 직접 부르지 않고 위 스크립트가 받은 주간 스냅샷만 읽습니다(키는 저장소·화면에 없음).
- 정적 페이지(`q/`·`c/`·`e/`·`sitemap.xml`)는 `scripts/prerender_pages.py`가 배포 때마다 생성하며 저장소에는 생성 코드만 둡니다.

## 스크린샷
| 시작 화면 | 라운드 질문 | 라운드 리빌 | 결과 카드 |
|---|---|---|---|
| `docs/screen-1-landing.png` | `docs/screen-2-question.png` | `docs/screen-3-reveal.png` | `docs/screen-4-result.png` |

## 이번 주 데이터에서 (화면에 보이는 발견)
첫 화면의 **‘이번 주 GenRank.com 데이터에서’** 상자는 이번 주 스냅샷에서 바로 계산합니다.
- 39개 질문 중 **27개**에서 AI 6곳의 1순위가 3가지 이상으로 갈렸습니다.
- **가장 크게 갈린 질문** — AI 6곳이 서로 다른 6가지(또는 그 이상)를 1순위로 고른 질문.
- **가장 많이 겹친 답** — AI 6곳 중 4곳이 같은 답을 1순위로 꼽은 질문.
- **카테고리 주간 1~3위** — `/categories/{key}/rankings`의 top3.

## 따로 여는 주소 · GenRank.com 바로가기
- **정적 페이지 118개** (`scripts/prerender_pages.py`가 배포 때 생성): 질문마다 `/q/<slug>/`, 카테고리마다 `/c/<key>/`, 브랜드마다 `/e/<이름>/` — 각 페이지가 자기만의 제목·meta description·og:image(1200×630)·본문을 가진 HTML 파일이고 `sitemap.xml`·`robots.txt`에 모두 올라 있습니다.
- `?q=<질문 slug>` · `?c=<카테고리 key>` — 첫 화면에서도 같은 내용을 필터해 열 수 있음 (질문마다 제목이 바뀜)
- 리빌·표심 화면에서 **질문 → `genrank.com/ko-kr/q/<slug>`**, **카테고리 → `genrank.com/ko-kr/c/<key>`**, **브랜드 → `genrank.com/ko-kr/e/<이름>`** 페이지로 바로 갑니다.
- 결과는 이 기기의 `localStorage`에 저장되어 첫 화면에 “지난번 나의 AI 쌍둥이”로 다시 보입니다.
- 주간 자동 갱신 일정은 `schedule/update-data.yml`(GitHub Actions 정의)과 `schedule/crontab.txt`, 실행 스크립트 `scripts/weekly_update.sh`, `scripts/deploy_netlify.py`로 저장소에 들어 있습니다.

## 어떻게 노나요 (5라운드 · 3분)
1. **첫 화면** — 한 줄 설명과 “5라운드 · 3분” 안내, 시작 버튼.
2. **라운드** — AI에게 이번 주 물은 질문(예: “치킨 프랜차이즈 순위 알려줘”)과 **AI 6곳이 각자 1순위로 고른 후보**가 보기로 나옵니다. 내 마음에 드는 것 하나를 고릅니다.
3. **리빌** — 내 선택을 1순위로 꼽은 AI와 표 수, 6개 AI별 1순위 목록, **GenRank.com 카테고리 주간 1위**와의 일치 여부, 이 라운드에서 AI들이 근거로 인용한 **출처 도메인**, 측정 주·출처를 보여 줍니다.
4. **결과** — 5라운드가 끝나면 나와 1순위가 가장 많이 겹친 **AI 쌍둥이**, AI별 일치 횟수 막대, **GenRank.com 카테고리 1위와 일치한 라운드 수**를 보여 주고, 공유 문구 복사·**결과 카드 PNG 저장**·다시 하기를 제공합니다.
5. **이번 주 표심** 탭 — 이번 주 스냅샷의 모든 질문과 AI별 1순위를 검색해서 볼 수 있습니다.

## 데이터 — 무엇을 쓸까
GenRank.com 공개 **API v2**(`https://www.genrank.com/api/v2`, 키 필요)에서 주 1회 받은 스냅샷만 사용합니다. 브라우저는 API를 직접 부르지 않습니다(키는 저장소·화면에 없음).

| 화면의 값 | API 엔드포인트 · 필드 |
|---|---|
| 질문 문장·카테고리 | `GET /categories/{key}/questions` → `questions[].text` |
| **AI 서비스별 1순위** (6곳 비교) | `GET /questions/results?slugs=…&language=ko` → `results[].responses[].entities` 에서 해당 AI 응답의 최소 rank 엔티티 |
| **AI별 인용 출처** | 같은 응답의 `responses[].citations[].domain` |
| **카테고리 주간 1위** | `GET /categories/{key}/rankings?language=ko` → `rankings[0].name`, `week_start` |
| AI 6곳 패널 | `GET /models?language=ko` → GPT-6 Luna · Naver AI Briefing · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Tab |
| 측정 주·방법론 | `week_start`(2026-12-20) · `methodology_version`(7.2) |

- 스냅샷에는 **20개 카테고리 · 39개 질문**이 담겨 있고, 그중 **1순위가 3종류 이상으로 갈린 27개 질문**을 놀이 라운드에 씁니다(1순위가 한 곳으로 쏠린 질문은 변별력이 낮아 제외).
- 같은 브랜드의 다른 표기(“BBQ”/“BBQ (제너시스BBQ)”, “메가커피”/“메가엠지씨커피” 등)는 하나로 합쳤습니다(`scripts/fetch_snapshot.py`의 `ALIASES`). 원문 표기는 스크립트가 처리합니다.
- 모든 화면에 **측정 주와 “출처: GenRank.com”**을 표기합니다. GenRank.com의 ‘1위’는 **AI가 추천(언급)한 순위**이며 품질·판매 순위가 아닙니다.

## 구조·주간 갱신
```
api_genrank.py                   GenRank.com API v2 호출 소스 (루트) — data/snapshot.json·data/snapshot.js 생성
index.src.html                   HTML 템플릿 (플레이스홀더 포함)
index.html                       배포본 — scripts/prerender.py가 이번 주 스냅샷·CSS를 통째로 넣어 미리 렌더링 (JS 없이도 전체 내용이 HTML에 있음)
style.css · app.js               스타일·놀이 로직 (index.html의 정적 내용 위에 얹어 동작)
data/snapshot.js                 이번 주 스냅샷을 페이지에 바로 싣는 스크립트 (window.GENRANK_SNAPSHOT)
data/snapshot.json               같은 스냅샷의 JSON 원본 (fetch 대체용)
og.png                           공유 카드 그림 (og:image, 1200×630)
scripts/fetch_snapshot.py        API v2 → 스냅샷 생성 (키는 환경변수 GENRANK_API_KEY, --fresh로 캐시 무시하고 새로 받음)
scripts/prerender.py             스냅샷 + CSS → index.html 미리 렌더링
scripts/prerender_pages.py       질문/카테고리/브랜드 정적 페이지 118개 + og 이미지 + sitemap.xml + robots.txt
scripts/weekly_update.sh · deploy_netlify.py   주간 갱신 실행·Netlify 배포
schedule/update-data.yml · crontab.txt         주간 자동 갱신 일정 정의 (매주 월 05:00 KST)
```
- **왜 스냅샷인가**: GenRank.com FAQ·심사 기준이 “순위는 일주일에 한 번 바뀌니 응답을 저장해 두고 쓰라”고 권장합니다. 대회 API 한도(분당 30·하루 1,000·한 달 10,000건, 일요일은 기본 한도) 안에서 안전하고, **API 키가 프런트엔드에 노출되지 않습니다**.
- 매주 월요일 05:00 KST 자동 갱신: `GENRANK_API_KEY`를 주입해 `scripts/weekly_update.sh` 실행(= `python3 scripts/fetch_snapshot.py --fresh`로 캐시 무시하고 GenRank.com에서 새로 받음 → `prerender.py`·`prerender_pages.py`로 index.html·정적 페이지 다시 만들기 → 바뀐 스냅샷·페이지를 커밋·푸시 → Netlify 배포). 일정은 `schedule/update-data.yml`·`schedule/crontab.txt`에 있고, 공모전 기간에는 같은 절차를 외부 주간 스케줄러가 실행합니다. 수집은 일요일(측정일)을 피해 돕니다.
- 직접 갱신: `GENRANK_API_KEY=… python3 scripts/fetch_snapshot.py`
- 로컬 실행: `python3 -m http.server 8000` 후 `http://localhost:8000`

## 심사 기준 대응 (GenRank.com 개발 트랙 배점)
- **독창성(25)** — 흔한 “AI 노출 진단·순위 대시보드·챗봇”이 아니라, 6개 AI의 1순위를 **개인 취향 놀이 + 공유 카드**로 바꾼 소비자용 서비스.
- **데이터 활용(20)** — 한 축이 아니라 **AI 서비스별 차이 + 주간 카테고리 순위 + 인용 출처** 세 갈래를 한 화면에 엮고, 첫 화면에 **이번 주 데이터에서 발견한 사실**(가장 갈린 질문·가장 겹친 답·카테고리 top3)을 바로 보여 줍니다. 화면 숫자는 전부 스냅샷(같은 주 API 응답)에서 파생, 측정 주·출처 표기, 질문·카테고리·브랜드마다 GenRank.com 원문 페이지 링크.
- **확산(20)** — 결과 카드 PNG·공유 문구로 친구와 비교(“넌 무슨 AI 쌍둥이야?”). 시연 영상·소개 글 공개, GitHub 공개 저장소.
- **완성도(20)** — 로그인·설치 없음, 첫 화면→5라운드→결과→공유까지 모바일에서 완주. 로드 실패·재시도·빈 검색 결과·카드 저장 실패 안내. 휴대폰 세로 화면 기준 설계(버튼 48px 이상, 본문 15px 이상).
- **문제와 사용자(15)** — README 첫 문단에 사람·상황·지금 방식·나아지는 점. 첫 화면에 3분·5라운드·다시 열 이유(매주 새 측정) 표시.

## 규칙·고지
- **출처 표기**: 화면 곳곳과 결과 카드에 “측정 주 2026-12-20 · 출처: GenRank.com” 표기. 순위는 “AI가 추천(언급)한 순위”로만 표현하며 품질·판매 순위처럼 말하지 않습니다. 특정 브랜드를 깎아내리는 내용은 없습니다.
- **AI 도구 사용 고지**: 이 작품의 코드·문구·화면 초안 작성에 **Claude(Anthropic, Claude Code)** 를 사용했습니다. 사람(윤효빈)의 지시·검수 아래 제작했습니다. 외부 이미지·음악·폰트 파일은 사용하지 않았습니다(기기 기본 글꼴, CSS로 그린 도형).
- **개인정보**: 로그인·이름·연락처를 수집하지 않습니다. 선택·결과는 브라우저 메모리에서만 계산됩니다.
- **저작권**: 코드와 문구는 작성자에게 있습니다. 데이터·순위의 권리는 GenRank.com에 있으며 출처를 표기해 사용합니다.

## 만든 사람
GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작 · 참가번호 0112 · 윤효빈 (개인 참가).
