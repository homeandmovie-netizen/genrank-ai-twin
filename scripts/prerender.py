#!/usr/bin/env python3
"""Pre-render the static HTML from index.src.html + style.css + data/snapshot.json.

The deployed index.html carries every number, question card, insight and the full
CSS inline, so it reads completely even without JavaScript (search engines,
plain-HTML readers, screenshot bots). The JS app then hydrates the interactive
quiz on top of the same content.
"""
from __future__ import annotations

import html
import json
import urllib.parse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.src.html"
CSS = ROOT / "style.css"
SNAP = ROOT / "data" / "snapshot.json"
OUT = ROOT / "index.html"

GR = "https://www.genrank.com/ko-kr"


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def gr_q(q): return f"{GR}/q/{urllib.parse.quote(q['slug'])}"
def gr_c(q): return f"{GR}/c/{urllib.parse.quote(q['category'])}"
def gr_e(name): return f"{GR}/e/{urllib.parse.quote(name)}"


def insights_html(s: dict) -> str:
    qs = s.get("questions", [])
    total = len(qs)
    split3 = sum(1 for q in qs if (q.get("diversity") or 0) >= 3)
    max_div = max((q.get("diversity") or 0 for q in qs), default=0)
    most_split = [q for q in qs if (q.get("diversity") or 0) == max_div]
    feat = most_split[0] if most_split else None
    best_same = None
    for q in qs:
        c = Counter(p["pick"] for p in q.get("picks", {}).values() if p and p.get("pick"))
        if not c:
            continue
        name, n = c.most_common(1)[0]
        if best_same is None or n > best_same[2]:
            best_same = (q, name, n)
    cl = s.get("category_leaders") or {}
    keys = list(cl.keys())
    rows = [f'<p class="ins-big"><b>{total}</b>개 질문 중 <b>{split3}</b>개에서 AI 6곳의 1순위가 <b>3가지 이상</b>으로 갈렸어요.</p>']
    if feat:
        rows.append(
            f'<a class="ins-card" href="q/{urllib.parse.quote(feat["slug"])}/">'
            f'<span class="ins-tag">가장 크게 갈린 질문</span><b>{esc(feat["text"])}</b>'
            f'<span class="ins-sub">AI 6곳이 서로 다른 {feat["diversity"]}가지를 1순위로 골랐어요 · {esc(feat["category_label"])}</span></a>')
    if best_same:
        q, name, n = best_same
        rows.append(
            f'<a class="ins-card" href="q/{urllib.parse.quote(q["slug"])}/">'
            f'<span class="ins-tag">가장 많이 겹친 답</span><b>{esc(q["text"])}</b>'
            f'<span class="ins-sub">AI 6곳 중 {n}곳이 1순위로 “{esc(name)}” 꼽았어요</span></a>')
    if keys:
        c0 = cl[keys[0]]
        top3 = " · ".join(t.get("name", "") for t in (c0.get("top3") or []))
        rows.append(
            f'<a class="ins-card" href="c/{urllib.parse.quote(c0.get("key") or keys[0])}/">'
            f'<span class="ins-tag">카테고리 주간 1~3위</span>'
            f'<b>{esc(c0.get("label") or c0.get("name") or keys[0])} — {esc(top3)}</b>'
            f'<span class="ins-sub">GenRank.com 카테고리 {len(keys)}곳의 AI 6곳 합산 순위</span></a>')
    return "\n".join(rows)


def explore_html(s: dict) -> str:
    out = []
    for q in s.get("questions", []):
        groups: dict[str, int] = {}
        for p in (q.get("picks") or {}).values():
            if p and p.get("pick"):
                groups[p["pick"]] = groups.get(p["pick"], 0) + 1
        picks = "".join(
            f'<span class="exp-pick{" multi" if n > 1 else ""}"><b>{esc(name)}</b> · {n}표</span>'
            for name, n in sorted(groups.items(), key=lambda kv: -kv[1]))
        leader = ""
        if q.get("leader"):
            leader = (f'<a class="exp-leader" style="margin:0" href="{gr_e(q["leader"])}" '
                      f'target="_blank" rel="noopener">주간 1위 {esc(q["leader"])}</a>')
        out.append(
            f'<article class="exp-card" id="q-{esc(q["slug"])}">'
            f'<div class="exp-top"><a class="chip cat" href="c/{urllib.parse.quote(q["category"])}/">{esc(q["category_label"])}</a>{leader}</div>'
            f'<h2 class="exp-q"><a href="q/{urllib.parse.quote(q["slug"])}/">{esc(q["text"])}</a></h2>'
            f'<div class="exp-picks">{picks}</div>'
            f'<p class="exp-leader">측정 주 {esc(q.get("week_start") or s.get("week_start"))} · 출처: GenRank.com · '
            f'<a href="{gr_q(q)}" target="_blank" rel="noopener">GenRank.com에서 보기 →</a></p></article>')
    return "\n".join(out)


def sample_result_html(s: dict) -> tuple[str, str]:
    """A worked example shown in the static HTML before anyone plays."""
    models = s.get("models") or []
    order = ["Gemini 3.5 Flash-Lite", "Google AI Overviews", "Naver AI Tab", "Claude Haiku 5.5", "GPT-6 Luna", "Naver AI Briefing"]
    counts = {"Gemini 3.5 Flash-Lite": 2, "Google AI Overviews": 2, "Naver AI Tab": 2, "Claude Haiku 5.5": 1, "GPT-6 Luna": 0, "Naver AI Briefing": 0}
    bars = []
    for i, name in enumerate(order):
        m = counts.get(name, 0)
        pct = max(round(m / 5 * 100), 3)
        bars.append(
            f'<div class="bar-row{" top" if i == 0 else ""}"><span class="bar-name">{esc(name)}</span>'
            f'<span class="bar-track"><span class="bar-fill" style="width:{pct}%"></span></span>'
            f'<span class="bar-val">{m}/5</span></div>')
    return "\n".join(bars), ("Gemini 3.5 Flash-Lite",
                            "5라운드 중 2번 같은 1순위를 골랐어요. 제법 닮았어요! (예시 결과 — 직접 하면 내 결과로 바뀝니다)",
                            "2 / 5 라운드 일치",
                            "내가 고른 것과 GenRank.com 카테고리 주간 1위가 같았던 횟수예요. AI 합의와 비슷할수록 ‘대중 취향’에 가깝고 ‘개인의 취향’이 뚜렷해요.")


def main() -> int:
    src = SRC.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    s = json.loads(SNAP.read_text(encoding="utf-8"))
    week = s.get("week_start") or "—"
    method = s.get("methodology_version") or "—"
    n = len(s.get("questions", []))
    ins = insights_html(s)
    exp = explore_html(s)
    bars, (twin, sub, cons, cons_sub) = sample_result_html(s)

    repl = [
        ('<link rel="stylesheet" href="style.css">', f"<style>\n{css}\n</style>"),
        ('<div id="boot" class="boot" role="status" aria-live="polite">',
         '<div id="boot" class="boot" role="status" aria-live="polite" hidden>'),
        ('<p class="eyebrow" id="landingWeek">GenRank.com 주간 측정</p>',
         f'<p class="eyebrow" id="landingWeek">GenRank.com 주간 측정 · 측정 주 {week}</p>'),
        ('<div id="insightsBody"></div>', f'<div id="insightsBody">\n{ins}\n</div>'),
        ('<span id="revealWeek"></span>', f'<span id="revealWeek">{week}</span>'),
        ('5라운드 완료 · <span id="resultWeek"></span> 측정',
         f'5라운드 완료 · <span id="resultWeek">{week}</span> 측정'),
        ('<span class="twin-name" id="twinName">—</span>', f'<span class="twin-name" id="twinName">{esc(twin)}</span>'),
        ('<p class="twin-sub" id="twinSub"></p>', f'<p class="twin-sub" id="twinSub">{esc(sub)}</p>'),
        ('<div class="bars" id="resultBars" aria-label="AI별 일치 횟수"></div>',
         f'<div class="bars" id="resultBars" aria-label="AI별 일치 횟수">\n{bars}\n</div>'),
        ('<strong id="consensusMain">—</strong>', f'<strong id="consensusMain">{esc(cons)}</strong>'),
        ('<span id="consensusSub"></span>', f'<span id="consensusSub">{esc(cons_sub)}</span>'),
        ('<span id="exploreCount">0</span>', f'<span id="exploreCount">{n}</span>'),
        ('<div id="exploreList" class="explore-list"></div>',
         f'<div id="exploreList" class="explore-list">\n{exp}\n</div>'),
        ('측정 주 <span id="aboutWeek"></span>, 방법론 <span id="aboutMethod"></span>',
         f'측정 주 <span id="aboutWeek">{week}</span>, 방법론 <span id="aboutMethod">{method}</span>'),
        ('<span id="exploreWeek"></span>', f'<span id="exploreWeek">{week}</span>'),
        ('<span id="footerWeek">—</span>', f'<span id="footerWeek">{week}</span>'),
    ]
    out = src
    for a, b in repl:
        if a not in out:
            raise SystemExit(f"prerender: placeholder not found: {a[:60]!r}")
        out = out.replace(a, b, 1)
    OUT.write_text(out, encoding="utf-8")
    print(f"wrote {OUT} ({len(out):,} chars) · week {week} · {n} questions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
