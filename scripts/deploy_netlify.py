#!/usr/bin/env python3
"""Deploy the static site (index.html + q/ c/ e/ pages + data) to Netlify via zip deploy.

Usage:
    NETLIFY_AUTH_TOKEN=... python3 scripts/deploy_netlify.py
"""
import io
import json
import os
import sys
import urllib.request
import zipfile

SITE_ID = os.environ.get("SITE_ID", "c5756bdb-80bd-4970-9d19-016213fc2708")
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.normpath(os.path.join(HERE, ".."))
FILES = ["index.html", "app.js", "style.css", "og.png", "README.md", "sitemap.xml", "robots.txt",
         "data/snapshot.json", "data/snapshot.js"]
TREES = ["q", "c", "e"]


def build_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in FILES:
            p = os.path.join(APP, rel)
            if not os.path.exists(p):
                raise SystemExit(f"missing file: {p}")
            z.write(p, rel)
        for tree in TREES:
            root = os.path.join(APP, tree)
            if not os.path.isdir(root):
                continue
            for dp, _, fns in os.walk(root):
                for fn in fns:
                    full = os.path.join(dp, fn)
                    z.write(full, os.path.relpath(full, APP))
    return buf.getvalue()


def main() -> int:
    token = os.environ.get("NETLIFY_AUTH_TOKEN")
    if not token:
        print("NETLIFY_AUTH_TOKEN is not set", file=sys.stderr)
        return 2
    data = build_zip()
    req = urllib.request.Request(
        f"https://api.netlify.com/api/v1/sites/{SITE_ID}/deploys",
        data=data, method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/zip"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.load(r)
    print(json.dumps({"id": out.get("id"), "state": out.get("state"),
                      "ssl_url": out.get("ssl_url"), "created_at": out.get("created_at")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
