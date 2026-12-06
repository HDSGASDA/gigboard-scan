#!/usr/bin/env python3
"""
gigboard-scan — one digest of fresh paid work across crypto gig boards.

Sources:
  - reddit:   r/slavelabour (RSS, no login needed)
  - bitcointalk: Marketplace→Services + Project Development boards (HTML)
  - superteam:  earn.superteam.fun public listings API (flags agentAccess)

Scores items for payment intent and dedupes against a state file so you
only see what's new. Pure stdlib (uses curl subprocess for TLS-friendliness).

Usage:
  gigboard_scan.py [--json] [--state state.json] [--keywords bounty,hire,...]
"""
import argparse
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
DEFAULT_KEYWORDS = ["bounty", "hire", "hiring", "task", "open", "paid", "need",
                    "looking for", "commission", "reward", "$", "btc", "sats", "usd", "earn"]


def curl(url, timeout=40):
    r = subprocess.run(["curl", "-sL", "-A", UA, "--max-time", str(timeout), url],
                       capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def score(title, keywords):
    t = title.lower()
    return sum(1 for k in keywords if k in t)


def scan_reddit(keywords, limit=25):
    out = []
    xml = curl("https://www.reddit.com/r/slavelabour/new/.rss")
    if not xml.strip():
        return out
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return out
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("a:entry", ns)[:limit]:
        title = (entry.findtext("a:title", "", ns) or "").strip()
        link = ""
        for l in entry.findall("a:link", ns):
            link = l.get("href", "")
        if title:
            out.append({"source": "reddit/r/slavelabour", "title": title, "url": link,
                        "score": score(title, keywords)})
    return out


def scan_bitcointalk(board, label, keywords, limit=25):
    out = []
    html = curl(f"https://bitcointalk.org/index.php?board={board}.0")
    rows = re.findall(r'<a href="([^"]*topic=\d+[^"]*)"[^>]*>([^<]{8,140})</a>', html)
    seen = set()
    for url, title in rows:
        t = title.strip()
        if not t or t in seen:
            continue
        seen.add(t)
        out.append({"source": f"bitcointalk/{label}", "title": t, "url": url,
                    "score": score(t, keywords)})
        if len(out) >= limit:
            break
    return out


def scan_superteam(keywords):
    out = []
    try:
        data = json.loads(curl("https://earn.superteam.fun/api/listings"))
    except Exception:
        return out
    for d in data if isinstance(data, list) else []:
        title = d.get("title", "")
        out.append({
            "source": "superteam",
            "title": title,
            "url": f"https://earn.superteam.fun/listings/{d.get('slug','')}/",
            "score": score(title, keywords),
            "reward": f"{d.get('rewardAmount')} {d.get('token','')}",
            "deadline": d.get("deadline", "")[:10],
            "agentAccess": d.get("agentAccess", "?"),
        })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--state", default="gigboard_state.json")
    ap.add_argument("--keywords", default=",".join(DEFAULT_KEYWORDS))
    ap.add_argument("--no-dedupe", action="store_true")
    args = ap.parse_args()
    keywords = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]

    items = []
    items += scan_reddit(keywords)
    items += scan_bitcointalk(52, "Services", keywords)
    items += scan_bitcointalk(12, "Project Development", keywords)
    items += scan_superteam(keywords)

    # dedupe against state
    try:
        state = set(json.load(open(args.state)))
    except Exception:
        state = set()
    fresh = []
    for it in items:
        key = it["url"] or it["title"]
        if not args.no_dedupe and key in state:
            continue
        fresh.append(it)
        state.add(key)
    if not args.no_dedupe:
        json.dump(sorted(state), open(args.state, "w"))

    fresh.sort(key=lambda x: (-x["score"], x.get("deadline", "9999")))
    if args.json:
        print(json.dumps(fresh, indent=1))
        return
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"# gigboard digest — {now} — {len(fresh)} new item(s)\n")
    for it in fresh:
        extra = ""
        if it.get("reward"):
            extra = f" [{it['reward']} due {it.get('deadline','?')}"
            extra += f" agentAccess={it.get('agentAccess')}" if it.get("agentAccess") else ""
            extra += "]"
        print(f"- ({it['score']}) [{it['source']}] {it['title'][:100]}{extra}")
        if it.get("url"):
            print(f"    {it['url']}")


if __name__ == "__main__":
    main()