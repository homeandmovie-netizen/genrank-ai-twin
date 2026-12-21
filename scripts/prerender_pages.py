#!/usr/bin/env python3
"""Build per-question / per-category / per-brand static pages + og images + sitemap.

Run after scripts/prerender.py:
    python3 scripts/prerender.py && python3 scripts/prerender_pages.py
"""
from __future__ import annotations

import html
import json
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "style.css").read_text(encoding="utf-8")
SNAP = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
BASE = "https://genrank-ai-twin.netlify.app"
GR = "https://www.genrank.com/ko-kr"
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
WEEK = SNAP.get("week_start") or ""
METHOD = SNAP.get("methodology_version") or ""
MODELS = {m["id"]: m["name"] for m in (SNAP.get("models") or [])}


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def F(size):
    return ImageFont.truetype(FONT_PATH, size)


def wrap_text(d, text, font, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if d.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def og_image(path: Path, title: str, sub: str):
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), "#fbf3e2")
    d = ImageDraw.Draw(img)
    d.ellipse([W - 320, -160, W + 180, 340], fill="#efe7f3")
    d.ellipse([-180, H - 300, 320, H + 180], fill="#e2f1e4")
    d.ellipse([60, 54, 120, 114], fill=(255, 90, 54))
    d.ellipse([104, 54, 164, 114], fill=(18, 184, 134))
    d.text((186, 56), "AI 취향 쌍둥이", font=F(46), fill=(27, 27, 31), stroke_width=1, stroke_fill=(27, 27, 31))
    f = F(58)
    lines = wrap_text(d, title, f, W - 130)[:2]
    y = 190
    for ln in lines:
        d.text((64, y), ln, font=f, fill=(27, 27, 31), stroke_width=1, stroke_fill=(27, 27, 31))
        y += 76
    fs = F(34)
    for ln in wrap_text(d, sub, fs, W - 130)[:2]:
        d.text((64, y + 14), ln, font=fs, fill=(210, 70, 40))
        y += 46
    d.text((64, H - 70), f"genrank-ai-twin.netlify.app · 측정 주 {WEEK} · 출처: GenRank.com", font=F(26), fill=(110, 106, 100))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def shell(title, desc, canonical, og_url, body, extra_head=""):
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{og_url}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{og_url}">
<meta name="theme-color" content="#f6f1e7">
{extra_head}
<style>
{CSS}
</style>
</head>
<body>
<header class="topbar">
  <a class="brand" href="/" style="text-decoration:none;color:inherit">
    <span class="brand-mark" aria-hidden="true"><i></i><i></i></span>
    <span class="brand-name">AI 취향 쌍둥이</span>
  </a>
  <nav class="tabs" aria-label="화면 이동">
    <a class="tab" href="/">놀이</a>
    <a class="tab" href="/#explore">이번 주 표심</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="footer">
  <p>데이터·순위: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · 측정 주 {esc(WEEK)} · 방법론 {esc(METHOD)} · 참가번호 0112</p>
  <p>AI가 추천(언급)한 순위는 품질이나 판매 순위가 아닙니다. · GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작</p>
</footer>
</body>
</html>
"""


def picks_chips(q):
    groups = Counter(p["pick"] for p in (q.get("picks") or {}).values() if p and p.get("pick"))
    return "".join(
        f'<span class="exp-pick{" multi" if n > 1 else ""}"><b>{esc(name)}</b> · {n}표</span>'
        for name, n in sorted(groups.items(), key=lambda kv: -kv[1]))


def model_rows(q):
    rows = []
    for mid, p in (q.get("picks") or {}).items():
        if not p or not p.get("pick"):
            continue
        rows.append(f'<li><span class="mname">{esc(MODELS.get(mid, mid))}</span>'
                    f'<span class="pname">{esc(p["pick"])}</span></li>')
    return "\n".join(rows)


def question_page(q):
    slug = q["slug"]
    canonical = f"{BASE}/q/{urllib.parse.quote(slug)}/"
    og = f"{canonical}og.png"
    title = f'{q["text"]} — AI 6곳의 1순위 · GenRank.com'
    desc = (f'GenRank.com이 이번 주(측정 주 {WEEK}) AI 6곳에 물은 "{q["text"]}"에 각 AI가 1순위로 꼽은 답. '
            f'출처: GenRank.com.')
    domains = []
    for p in (q.get("picks") or {}).values():
        for d in (p or {}).get("sources") or []:
            if d not in domains:
                domains.append(d)
    leader = q.get("leader")
    leader_html = ""
    if leader:
        leader_html = (f'<p class="leader-line">이 카테고리({esc(q["category_label"])}) GenRank.com 주간 1위는 '
                       f'<a href="/e/{urllib.parse.quote(leader)}/"><b>{esc(leader)}</b></a></p>')
    body = f"""
<section class="card">
  <p class="eyebrow"><a class="chip cat" href="/c/{urllib.parse.quote(q["category"])}/" style="text-decoration:none">{esc(q["category_label"])}</a> · 측정 주 {esc(q.get("week_start") or WEEK)}</p>
  <h1 class="h1-sm">{esc(q["text"])}</h1>
  <p class="lead sm">GenRank.com이 이번 주 AI 6곳에 똑같이 물은 질문입니다. 각 AI가 가장 먼저 꼽은 답을 모았습니다.</p>
  <div class="exp-picks">{picks_chips(q)}</div>
  {leader_html}
  <p class="fineprint">측정 주 {esc(WEEK)} · 방법론 {esc(METHOD)} · 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a></p>
  <p><a class="btn primary big" href="/" style="display:inline-flex;text-decoration:none">이 질문으로 AI 쌍둥이 놀이 하기 →</a></p>
</section>
<section class="card">
  <h2 class="h1-sm" style="font-size:18px">AI 6곳이 각자 1순위로 꼽은 답</h2>
  <ul class="pick-list">
{model_rows(q)}
  </ul>
  <p class="fineprint">AI별 인용 출처: {esc(", ".join(domains[:8]) or "없음")}</p>
  <p class="glinks">
    <a href="{GR}/q/{urllib.parse.quote(slug)}" target="_blank" rel="noopener">GenRank.com 질문 페이지에서 보기 →</a>
    <a href="{GR}/c/{urllib.parse.quote(q["category"])}" target="_blank" rel="noopener">카테고리 순위 보기 →</a>
    <a href="/#explore">이번 주 표심 전체</a>
  </p>
</section>
"""
    out = ROOT / "q" / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(shell(title, desc, canonical, og, body), encoding="utf-8")
    og_image(ROOT / "q" / slug / "og.png", q["text"], f'{q["category_label"]} · AI 6곳 1순위 · 측정 주 {WEEK}')
    return canonical


def category_page(key, c):
    label = c.get("label") or c.get("name") or key
    qs = [q for q in SNAP["questions"] if q["category"] == key]
    canonical = f"{BASE}/c/{urllib.parse.quote(key)}/"
    og = f"{canonical}og.png"
    title = f"{label} — GenRank.com 주간 순위와 AI 6곳 1순위 질문"
    desc = (f"GenRank.com {WEEK} 측정 주 {label} 카테고리 순위: "
            + ", ".join(f'{t["rank"]}위 {t["name"]}' for t in (c.get("top3") or []))
            + f". AI 6곳에 물은 질문 {len(qs)}개. 출처: GenRank.com.")
    top3 = "".join(
        f'<li><a href="/e/{urllib.parse.quote(t["name"])}/"><b>{t["rank"]}위 {esc(t["name"])}</b></a></li>'
        for t in (c.get("top3") or []))
    cards = []
    for q in qs:
        leader = (f'<a class="exp-leader" style="margin:0" href="/e/{urllib.parse.quote(q["leader"])}/">주간 1위 {esc(q["leader"])}</a>'
                  if q.get("leader") else "")
        cards.append(
            f'<article class="exp-card"><div class="exp-top"><span class="chip cat">{esc(label)}</span>{leader}</div>'
            f'<h2 class="exp-q"><a href="/q/{urllib.parse.quote(q["slug"])}/">{esc(q["text"])}</a></h2>'
            f'<div class="exp-picks">{picks_chips(q)}</div>'
            f'<p class="exp-leader">측정 주 {esc(q.get("week_start") or WEEK)} · 출처: GenRank.com · '
            f'<a href="{GR}/q/{urllib.parse.quote(q["slug"])}" target="_blank" rel="noopener">GenRank.com에서 보기 →</a></p></article>')
    body = f"""
<section class="card">
  <p class="eyebrow">GenRank.com 카테고리 · 측정 주 {esc(WEEK)}</p>
  <h1 class="h1-sm">{esc(label)}</h1>
  <p class="lead sm">AI 6곳이 답변에서 브랜드를 언급한 빈도와 위치를 합산한 이번 주 카테고리 순위입니다. 1위는 AI가 추천(언급)한 순위이며 품질·판매 순위가 아닙니다.</p>
  <ul class="pick-list">{top3}</ul>
  <p class="fineprint">방법론 {esc(METHOD)} · 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> ·
    <a href="{GR}/c/{urllib.parse.quote(key)}" target="_blank" rel="noopener">GenRank.com {esc(label)} 페이지 →</a></p>
  <p><a class="btn primary big" href="/" style="display:inline-flex;text-decoration:none">AI 취향 쌍둥이 놀이 하기 →</a></p>
</section>
<section class="explore-list">
{''.join(cards)}
</section>
"""
    out = ROOT / "c" / key / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(shell(title, desc, canonical, og, body), encoding="utf-8")
    og_image(ROOT / "c" / key / "og.png", f"{label} 주간 1~3위",
             " · ".join(f'{t["rank"]}위 {t["name"]}' for t in (c.get("top3") or [])))
    return canonical


def brand_page(name, entries):
    """entries: list of (category_label, rank, category_key)."""
    canonical = f"{BASE}/e/{urllib.parse.quote(name)}/"
    og = f"{canonical}og.png"
    entries_sorted = sorted(entries, key=lambda e: e[1])
    e0 = entries_sorted[0]
    title = f"{name} — GenRank.com {e0[0]} {e0[1]}위 (AI 6곳 추천)"
    desc = (f"GenRank.com {WEEK} 측정 주 {e0[0]} 카테고리 {e0[1]}위 {name}. "
            f"AI 6곳이 추천(언급)한 브랜드 순위이며 품질·판매 순위가 아닙니다. 출처: GenRank.com.")
    qs = [q for q in SNAP["questions"]
          if q.get("leader") == name or any((p or {}).get("pick") == name for p in (q.get("picks") or {}).values())]
    rows = "".join(
        f'<li><a href="/c/{urllib.parse.quote(ck)}/">{esc(cl)}</a> · <b>{r}위</b></li>'
        for cl, r, ck in entries)
    qcards = []
    for q in qs[:12]:
        qcards.append(
            f'<article class="exp-card"><div class="exp-top"><a class="chip cat" href="/c/{urllib.parse.quote(q["category"])}/">{esc(q["category_label"])}</a></div>'
            f'<h2 class="exp-q"><a href="/q/{urllib.parse.quote(q["slug"])}/">{esc(q["text"])}</a></h2>'
            f'<div class="exp-picks">{picks_chips(q)}</div>'
            f'<p class="exp-leader">측정 주 {esc(WEEK)} · 출처: GenRank.com</p></article>')
    body = f"""
<section class="card">
  <p class="eyebrow">GenRank.com 브랜드 · 측정 주 {esc(WEEK)}</p>
  <h1 class="h1-sm">{esc(name)}</h1>
  <ul class="pick-list">{rows}</ul>
  <p class="notice">GenRank.com의 ‘1위’는 <strong>AI가 추천(언급)한 순위</strong>이며 품질·판매 순위가 아닙니다. 특정 브랜드를 깎아내리려는 의도가 없습니다. <b>출처: GenRank.com</b></p>
  <p class="glinks">
    <a href="{GR}/e/{urllib.parse.quote(name)}" target="_blank" rel="noopener">GenRank.com 브랜드 페이지 →</a>
    <a href="/">AI 취향 쌍둥이 놀이 하기 →</a>
    <a href="/#explore">이번 주 표심 전체</a>
  </p>
</section>
<section class="explore-list">
{''.join(qcards)}
</section>
"""
    out = ROOT / "e" / name / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(shell(title, desc, canonical, og, body), encoding="utf-8")
    og_image(ROOT / "e" / name / "og.png", name, f"{e0[0]} {e0[1]}위 · 측정 주 {WEEK}")
    return canonical


def main():
    urls = [f"{BASE}/"]
    for q in SNAP["questions"]:
        urls.append(question_page(q))
    for key, c in (SNAP.get("category_leaders") or {}).items():
        urls.append(category_page(key, c))
    brands = defaultdict(list)
    for key, c in (SNAP.get("category_leaders") or {}).items():
        for t in (c.get("top3") or []):
            brands[t["name"]].append((c.get("label") or c.get("name") or key, t["rank"], key))
    for name, entries in brands.items():
        urls.append(brand_page(name, entries))
    # sitemap + robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{html.escape(u)}</loc></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://genrank-ai-twin.netlify.app/sitemap.xml\n", encoding="utf-8")
    print(f"pages: {len(SNAP['questions'])} questions + {len(SNAP.get('category_leaders') or {})} categories + {len(brands)} brands = {len(urls)-1} subpages")


if __name__ == "__main__":
    main()
