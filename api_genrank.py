#!/usr/bin/env python3
"""GenRank.com API v2 호출 코드 — JSON 스냅샷(data/snapshot.json, data/snapshot.js) 생성.

이 파일이 GenRank.com API를 실제로 부르는 소스입니다 (Authorization: Bearer $GENRANK_API_KEY):
  GET /categories?language=ko&limit=1000
  GET /models?language=ko · GET /runs?language=ko
  GET /categories/{key}/questions · GET /categories/{key}/rankings
  GET /questions/results?slugs=… (질문별 AI 6곳 1순위 + citations[].domain)
(같은 코드가 scripts/fetch_snapshot.py에도 있습니다.)

Run weekly (Monday KST) or on demand:
    GENRANK_API_KEY=... python3 scripts/fetch_snapshot.py

The API key stays on the server / in GitHub Actions secrets. This script writes
only aggregated, attributable facts (question text, each AI service's first
pick, cited source domains, category leader) plus source and week metadata.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

API = "https://www.genrank.com/api/v2"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "snapshot.json"
RAW = ROOT / "data" / "raw"  # local cache only (git-ignored)

# Consumer-friendly categories: (category key, short Korean label)
CATEGORIES: list[tuple[str, str]] = [
    ("services-restaurant-brands", "외식 프랜차이즈"),
    ("places-cafes", "카페·베이커리"),
    ("products-food-coffee", "커피"),
    ("products-food-snacks", "스낵·과자"),
    ("products-food-beer", "맥주"),
    ("products-food-wine", "와인"),
    ("products-baby-boardgames", "보드게임·퍼즐"),
    ("software-entertainment-videostreaming", "영상 스트리밍 앱"),
    ("software-entertainment-musicstreaming", "음악 스트리밍 앱"),
    ("software-entertainment-webtoon", "웹툰·웹소설 플랫폼"),
    ("software-ai-assistants", "AI 어시스턴트·챗봇"),
    ("software-ai-image", "AI 이미지 생성기"),
    ("products-electronics-computers", "컴퓨터·노트북"),
    ("products-home-appliances-major", "대형 가전"),
    ("products-home-coffee-machines", "커피머신"),
    ("services-beauty-hair", "미용실"),
    ("services-travel-airlines", "항공사"),
    ("places-travel", "여행지·관광"),
    ("content-film-korean", "한국 영화"),
    ("people-entertainment", "엔터테인먼트·유명인"),
]

MAX_PER_CATEGORY = 3       # questions taken per category
MAX_QUESTIONS = 48         # one bulk /questions/results call holds up to 50
MIN_DIVERSITY = 2          # at least two different first picks among the 6 AI services

# Same brand written differently by different AI services -> one option name.
ALIASES = {
    "메가엠지씨커피": "메가커피",
    "기네스": "Guinness Draught",
    "spotifyfree": "Spotify",
    "chatgptimages": "ChatGPT",
    "bbq(제너시스bbq)": "BBQ",
    "제너시스bbq": "BBQ",
    "캐리어인버터벽걸이": "캐리어 인버터 벽걸이",
    "필립스1200시리즈": "필립스 1200 시리즈",
    "필립스1200시리즈ep1200/03": "필립스 1200 시리즈",
}


def canon(name: str) -> str:
    """Normalise one AI service's pick into a single display name."""
    import re
    n = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()          # drop trailing (…)
    key = re.sub(r"[\s\-·_/]", "", n).lower()
    if key in ALIASES:
        return ALIASES[key]
    return n or name


def get(path: str, params: dict | None = None) -> dict:
    key = os.environ.get("GENRANK_API_KEY")
    if not key:
        raise SystemExit("GENRANK_API_KEY is not set")
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "genrank-ai-twin/1.0 (contest entry; weekly snapshot)",
        })
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429 and attempt < 3:
                wait = 20 * (attempt + 1)
                print(f"429 rate limited, waiting {wait}s ...", file=sys.stderr)
                time.sleep(wait)
                continue
            raise SystemExit(f"HTTP {e.code} for {url}: {body}")
        except Exception as e:  # network hiccup
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise SystemExit(f"request failed for {url}: {e}")
    raise SystemExit("unreachable")


FRESH = ("--fresh" in sys.argv) or (os.environ.get("GENRANK_FRESH") == "1")


def cached(path: str, params: dict | None, name: str) -> dict:
    """Local cache so re-runs during development don't burn API quota.

    With --fresh (or GENRANK_FRESH=1) the cache is ignored and every response is
    fetched again from GenRank.com — the weekly scheduler always runs with --fresh.
    """
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / f"{name}.json"
    if not FRESH and f.exists() and f.stat().st_size > 50:
        return json.loads(f.read_text(encoding="utf-8"))
    data = get(path, params)
    f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def pick_from_response(resp: dict) -> dict | None:
    """First entity of one AI service's answer for the question."""
    ents = [e for e in (resp.get("entities") or []) if e.get("name") and e.get("rank")]
    if not ents:
        return None
    best_rank = min(e["rank"] for e in ents)
    first = next(e for e in ents if e["rank"] == best_rank)
    domains: list[str] = []
    for c in resp.get("citations") or []:
        d = c.get("domain")
        if d and d not in domains:
            domains.append(d)
    return {
        "pick": canon(first["name"]),
        "pick_raw": first["name"],
        "pick_rank": best_rank,
        "pick_tied": sum(1 for e in ents if e["rank"] == best_rank) > 1,
        "sources": domains[:3],
    }


def main() -> None:
    kst = timezone(timedelta(hours=9))
    today_kst = datetime.now(kst)
    if today_kst.weekday() == 6:
        # Sunday (KST) is the weekly measurement day: the API stays at base limits.
        print("warning: today is Sunday KST — contest API limits are at base tier", file=sys.stderr)

    models_meta = cached("/models", {"language": "ko"}, "models_ko")
    models = [
        {"id": m["model_id"], "name": m["name"], "provider": m["provider"], "weight": m["weight"]}
        for m in models_meta.get("models", [])
    ]

    cat_leaders: dict[str, dict] = {}
    candidates: list[dict] = []
    for key, label in CATEGORIES:
        qs = cached(f"/categories/{key}/questions", {"language": "ko", "limit": 50}, f"questions_{key}")
        rank = cached(f"/categories/{key}/rankings", {"language": "ko", "limit": 3}, f"rankings_{key}")
        rankings = rank.get("rankings") or []
        if rankings:
            cat_leaders[key] = {
                "key": key,
                "label": label,
                "name": label,
                "leader": rankings[0]["name"],
                "week_start": rank.get("week_start"),
                "top3": [{"rank": r["rank"], "name": r["name"]} for r in rankings[:3]],
            }
        active = [
            q for q in qs.get("questions", [])
            if q.get("status") == "active" and not q.get("region_id") and q.get("text")
        ]
        for q in active[:MAX_PER_CATEGORY]:
            candidates.append({"slug": q["slug"], "text": q["text"], "category": key})
        time.sleep(1.2)  # stay well inside 30 req/min

    candidates = candidates[:MAX_QUESTIONS]
    slugs = [c["slug"] for c in candidates]
    bulk = cached("/questions/results", {"slugs": ",".join(slugs), "language": "ko"}, "bulk_results_ko")
    results = {r["question"]["slug"]: r for r in bulk.get("results", [])}
    missing = bulk.get("missing") or []

    questions: list[dict] = []
    for c in candidates:
        r = results.get(c["slug"])
        if not r:
            continue
        week = r.get("week_start")
        picks = {}
        for resp in r.get("responses", []):
            if resp.get("status") != "ok":
                continue
            p = pick_from_response(resp)
            if p:
                picks[resp["model_id"]] = p
        if len(picks) < 5:
            continue
        counts: dict[str, int] = {}
        for v in picks.values():
            counts[v["pick"]] = counts.get(v["pick"], 0) + 1
        if len(counts) < MIN_DIVERSITY:
            continue
        balance = round(max(counts.values()) / sum(counts.values()), 3)  # 0.2(고루)~0.8(쏠림)
        leader = (cat_leaders.get(c["category"]) or {}).get("leader")
        questions.append({
            "slug": c["slug"],
            "text": c["text"],
            "category": c["category"],
            "category_label": dict(CATEGORIES)[c["category"]],
            "week_start": week,
            "methodology_version": r.get("methodology_version"),
            "picks": picks,
            "diversity": len(counts),
            "balance": balance,
            "leader": leader,
        })

    # Most contested questions first: many different first picks, evenly split.
    questions.sort(key=lambda q: (-q["diversity"], q["balance"], q["category"], q["slug"]))
    week_starts = sorted({q["week_start"] for q in questions if q["week_start"]})
    snapshot = {
        "source": "GenRank.com",
        "source_url": "https://www.genrank.com/ko-kr/contest",
        "data_url": "https://www.genrank.com",
        "attribution": "출처: GenRank.com",
        "license_note": "GenRank.com API v2로 생성한 주간 스냅샷. AI 추천 순위는 품질·판매 순위가 아닙니다.",
        "generated_at": today_kst.isoformat(timespec="seconds"),
        "week_start": week_starts[-1] if week_starts else None,
        "weeks": week_starts,
        "methodology_version": next((q["methodology_version"] for q in questions if q["methodology_version"]), None),
        "models": models,
        "category_leaders": cat_leaders,
        "questions": questions,
        "stats": {
            "categories": len(CATEGORIES),
            "questions_requested": len(slugs),
            "questions_kept": len(questions),
            "questions_missing": missing,
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    # Also emit the same snapshot as a script so the app renders without a fetch
    # (works even in static renderers that block relative fetch; still no API key).
    JS_OUT = ROOT / "data" / "snapshot.js"
    JS_OUT.write_text(
        "/* GenRank.com API v2 주간 스냅샷 — 출처: GenRank.com */\nwindow.GENRANK_SNAPSHOT = "
        + json.dumps(snapshot, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT} — {len(questions)} questions / {len(cat_leaders)} categories / week {snapshot['week_start']}")
    for q in questions[:10]:
        print(f"  [{q['diversity']}] {q['category_label']}: {q['text']}")


if __name__ == "__main__":
    main()
