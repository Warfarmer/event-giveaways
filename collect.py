#!/usr/bin/env python3
"""Collect online giveaway events into events.json.

Sources:
- Naver blog RSS (sorrjj)
- Omamo web version of the koreagift cafe (korissue.mycafe24.com)

Stdlib only. Each source is best-effort: a failure is recorded in
events.json under "errors" and does not stop the other source.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

BLOG_RSS = "https://rss.blog.naver.com/sorrjj.xml"
OMAMO = "https://korissue.mycafe24.com/"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def collect_blog():
    xml_text = fetch(BLOG_RSS)
    root = ET.fromstring(xml_text)
    items = []
    for item in root.iter("item"):
        def text(tag):
            el = item.find(tag)
            return (el.text or "").strip() if el is not None and el.text else ""
        items.append({
            "source": "blog:sorrjj",
            "title": text("title"),
            "link": text("link"),
            "published": text("pubDate"),
        })
    return items


def collect_omamo():
    html = fetch(OMAMO)
    # Strip tags to plain text lines; keep lines that look like event rows
    # (contain a date). Structure may change; raw text is kept for review.
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html,
                  flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    dated = [ln for ln in lines if re.search(r"\d{2,4}[./-]\d{1,2}[./-]\d{1,2}", ln)]
    return [{"source": "omamo", "title": ln, "link": OMAMO} for ln in dated]


def main():
    result = {
        "updated_at": datetime.now(KST).isoformat(timespec="seconds"),
        "events": [],
        "errors": {},
    }
    for name, fn in (("blog", collect_blog), ("omamo", collect_omamo)):
        try:
            result["events"].extend(fn())
        except Exception as exc:  # best-effort per source
            result["errors"][name] = f"{type(exc).__name__}: {exc}"
    with open("events.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"events={len(result['events'])} errors={result['errors']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
