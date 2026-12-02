#!/usr/bin/env python3
"""Download the core news feeds into feeds/ (run by .github/workflows/fetch-feeds.yml).

GitHub's runners can reach any website, while the Claude cloud sessions that write the
daily news files can only reach GitHub. This script runs on GitHub, saves every feed
as raw XML plus one merged feeds/items.json, and `news_tool.py feeds` reads that file.
Only the Python standard library is used.
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "feeds"
FEEDS = {
    "The Hacker News": ("thehackernews.xml", "https://feeds.feedburner.com/TheHackersNews"),
    "BleepingComputer": ("bleepingcomputer.xml", "https://www.bleepingcomputer.com/feed/"),
    "SecurityWeek": ("securityweek.xml", "https://www.securityweek.com/feed/"),
    "Dark Reading": ("darkreading.xml", "https://www.darkreading.com/rss.xml"),
    "Krebs on Security": ("krebsonsecurity.xml", "https://krebsonsecurity.com/feed/"),
}
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36 news-feed-mirror")
ATOM = "{http://www.w3.org/2005/Atom}"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).isoformat()


def clean(text, n=600):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()[:n]


def items(publisher, data):
    root = ET.fromstring(data)
    out = []
    for it in root.iter("item"):
        out.append({"source": publisher,
                    "title": (it.findtext("title") or "").strip(),
                    "link": (it.findtext("link") or "").strip(),
                    "published_utc": parse_date(it.findtext("pubDate")),
                    "description": clean(it.findtext("description")),
                    "categories": [c.text.strip() for c in it.findall("category") if c.text]})
    for it in root.iter(ATOM + "entry"):
        link = it.find(ATOM + "link")
        out.append({"source": publisher,
                    "title": (it.findtext(ATOM + "title") or "").strip(),
                    "link": link.get("href", "") if link is not None else "",
                    "published_utc": parse_date(it.findtext(ATOM + "published") or it.findtext(ATOM + "updated")),
                    "description": clean(it.findtext(ATOM + "summary") or it.findtext(ATOM + "content")),
                    "categories": []})
    return out


def main():
    OUT.mkdir(exist_ok=True)
    old = {}
    try:
        old = json.loads((OUT / "items.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    status, merged = {}, []
    for publisher, (fname, url) in FEEDS.items():
        try:
            data = fetch(url)
            got = items(publisher, data)
            (OUT / fname).write_bytes(data)
            merged += got
            status[publisher] = {"ok": True, "items": len(got)}
        except Exception as e:  # keep the last good copy of this feed
            prev = [i for i in old.get("items", []) if i.get("source") == publisher]
            merged += prev
            status[publisher] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200],
                                 "kept_previous_items": len(prev)}
    merged.sort(key=lambda i: i.get("published_utc") or "", reverse=True)
    payload = {"status": status, "items": merged}
    # 'fetched_utc' changes on every run, so only rewrite when feed content changed
    if old.get("items") != merged or old.get("status") != status:
        payload = {"fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **payload}
        (OUT / "items.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p, s in status.items():
        print(f"{p:20} {'OK ' + str(s['items']) + ' items' if s['ok'] else 'FAILED ' + s['error']}")
    return 0 if any(s["ok"] for s in status.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
