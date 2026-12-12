#!/usr/bin/env python3
"""Collect online giveaway events into events.json and EVENTS.md.

Sources:
- Naver blog RSS (sorrjj)
- Omamo web version of the koreagift cafe (korissue.mycafe24.com)

Events are tagged by entry method (참여 방식) via keyword matching.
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

ENTRY_TYPES = [
    ("댓글", ["댓글"]),
    ("구독·팔로우", ["구독", "팔로우", "이웃추가", "채널추가", "친구추가"]),
    ("설문·폼 제출", ["설문", "만족도", "응모폼", "구글폼", "네이버폼"]),
    ("퀴즈", ["퀴즈", "정답", "단어찾기", "초성", "빈칸"]),
    ("인증 캡처", ["인증", "캡처", "캡쳐"]),
    ("소문내기·공유", ["소문", "공유", "리그램", "스크랩"]),
]


def classify(title):
    tags = [name for name, kws in ENTRY_TYPES
            if any(kw in title for kw in kws)]
    return tags or ["기타"]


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
        title = text("title")
        items.append({
            "source": "blog:sorrjj",
            "title": title,
            "link": text("link"),
            "published": text("pubDate"),
            "entry_types": classify(title),
        })
    return items


def collect_omamo():
    html = fetch(OMAMO)
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html,
                  flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    dated = [ln for ln in lines if re.search(r"\d{2,4}[./-]\d{1,2}[./-]\d{1,2}", ln)]
    return [{"source": "omamo", "title": ln, "link": OMAMO,
             "entry_types": classify(ln)} for ln in dated]


def write_events_md(result):
    lines = [f"# 이벤트 목록 (참여 방식별)",
             "",
             f"갱신: {result['updated_at']}",
             ""]
    groups = {}
    for ev in result["events"]:
        for tag in ev["entry_types"]:
            groups.setdefault(tag, []).append(ev)
    order = [name for name, _ in ENTRY_TYPES] + ["기타"]
    for tag in order:
        evs = groups.get(tag, [])
        if not evs:
            continue
        lines.append(f"## {tag} ({len(evs)}건)")
        lines.append("")
        for ev in evs:
            lines.append(f"- [{ev['title']}]({ev['link']})")
        lines.append("")
    if result["errors"]:
        lines.append("## 수집 오류")
        lines.append("")
        for src, err in result["errors"].items():
            lines.append(f"- {src}: {err}")
        lines.append("")
    with open("EVENTS.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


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
    write_events_md(result)
    print(f"events={len(result['events'])} errors={result['errors']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
