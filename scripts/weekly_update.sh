#!/usr/bin/env bash
# GenRank.com 주간 스냅샷 갱신 — 매주 월요일 05:00 KST (schedule/crontab.txt, schedule/update-data.yml)
# 환경변수: GENRANK_API_KEY (필수), NETLIFY_AUTH_TOKEN (배포까지 할 때)
set -euo pipefail
cd "$(dirname "$0")/.."

python3 scripts/fetch_snapshot.py --fresh
python3 scripts/prerender.py
python3 scripts/prerender_pages.py

git add data/snapshot.json data/snapshot.js index.html q c e sitemap.xml
if ! git diff --cached --quiet; then
  git commit -m "data: weekly GenRank.com snapshot $(date -u +%F)"
  git push origin main
fi

if [ -n "${NETLIFY_AUTH_TOKEN:-}" ]; then
  python3 scripts/deploy_netlify.py
fi
