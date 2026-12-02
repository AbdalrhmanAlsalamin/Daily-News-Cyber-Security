#!/usr/bin/env python3
"""Helper for the hourly cybersecurity news collection.

Commands
  now                     Print current Asia/Amman time, today's file path and the
                          collection window, which starts at the last saved run
                          (last_run.json) minus a 30-minute safety overlap.
  finish NEW UPDATED      Save this run's time and counts to last_run.json
                          (run at the end of every hourly run, even with 0 new).
  usage IN CW CR OUT [REQ] Add this run's measured tokens (input, cache write,
                          cache read, output, requests) to the "Tokens used today"
                          line at the top of today's file. Use only measured
                          numbers; run `usage unavailable` if they could not be read.
  find TERM [TERM ...]    Search every daily file (and the legacy attacks.md) for
                          URLs, CVE IDs or keywords, to deduplicate before adding.
  new-file [YYYY-MM-DD]   Create news/YYYY-MM-DD.md with header + empty table.
                          'now' does this automatically for today's date.
  stats [FILE ...]        Recalculate the Daily Statistics block from the table rows
                          (default: every file in news/).
  feeds [SINCE] [--desc]  List items from feeds/items.json (mirrored hourly from the
                          core RSS feeds by the GitHub Action) published since SINCE
                          ('YYYY-MM-DD HH:MM' Amman, 'today', or default: the collect
                          window start), with Amman times and whether each URL is
                          already in a daily file.
  validate [FILE ...]     Check table shape, categories, URLs, exploit-status values
                          and duplicate URLs/CVEs across all days. Exit 1 on errors.

Only the Python standard library is used.
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
NEWS = ROOT / "news"
LEGACY = ROOT / "attacks.md"
STATE = ROOT / "last_run.json"
OVERLAP = timedelta(minutes=30)   # safety margin for late/backdated articles
MAX_WINDOW = timedelta(hours=48)
LAST_RE = re.compile(r"^\*\*Last updated:\*\* .*$", re.M)
USAGE_RE = re.compile(r"^\*\*Tokens used today:\*\* .*$\n?(<!-- USAGE .*? -->\n?)?", re.M)
USAGE_DATA_RE = re.compile(r"<!-- USAGE (.*?) -->")
TZ = ZoneInfo("Asia/Amman")

HEADER = "| Category | News Title | Summary | Published (Amman) | Source | Exploit / PoC |"
SEP = "|---|---|---|---|---|---|"
NCOLS = 6
LEGEND = ("Exploit / PoC: **YES** = public exploit or PoC code verified (link given) · **NO** = none found · "
          "**UNKNOWN** = not enough evidence · **N/A** = not a vulnerability. Checked on public exploit sources "
          "(GitHub, Nuclei, Metasploit and others); being exploited in the wild alone is not counted as a public exploit.")
# column index
C_CAT, C_TITLE, C_SUM, C_PUB, C_SRC, C_EXP = range(6)

CATEGORIES = [
    "Cyber Attack", "Data Breach", "Ransomware", "Malware", "Phishing",
    "Threat Intelligence", "Vulnerability", "Security Advisory",
    "Exploitation / Zero-Day", "APT / Threat Actor", "Security Research",
    "Security Incident", "Other Cybersecurity News",
]
# Statistics groups (each category belongs to exactly one group)
GROUPS = {
    "Confirmed Cyber Attacks": ["Cyber Attack", "Data Breach", "Ransomware",
                                "Security Incident", "Phishing"],
    "Vulnerability & Security Advisories": ["Vulnerability", "Security Advisory",
                                            "Exploitation / Zero-Day"],
    "Threat Intelligence & Malware Research": ["Malware", "Threat Intelligence",
                                               "APT / Threat Actor", "Security Research"],
    "Other Cybersecurity News": ["Other Cybersecurity News"],
}
EXPLOIT_STATUSES = ["YES – Exploit + PoC", "YES – Exploit", "YES – PoC", "NO", "UNKNOWN", "N/A"]
STATS_START, STATS_END = "<!-- STATS:START -->", "<!-- STATS:END -->"
URL_RE = re.compile(r"https?://[^\s)\]<>|]+")
CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)


def split_row(line):
    cells = line.strip()
    if not (cells.startswith("|") and cells.endswith("|")):
        return None
    return [c.strip() for c in cells[1:-1].split(" | ")]


def rows(path):
    """Data rows of the news table (legacy attacks.md: rows starting with a date)."""
    out, in_table = [], path.name == LEGACY.name
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if path.name == LEGACY.name:
            if line.startswith("| 20"):
                out.append((i, line, split_row(line)))
            continue
        if line.strip() == HEADER:
            in_table = True
            continue
        if in_table and line.startswith("|") and line.strip() != SEP:
            out.append((i, line, split_row(line)))
    return out


def daily_files():
    return sorted(NEWS.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].md"))


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def window_start(now):
    st = load_state().get("last_run")
    start = datetime.fromisoformat(st) - OVERLAP if st else now - timedelta(hours=3)
    return max(start, now - MAX_WINDOW)


def cmd_now(_args):
    now = datetime.now(TZ)
    if not (NEWS / f"{now:%Y-%m-%d}.md").exists():   # new day -> new file, even before the first item
        cmd_new_file([f"{now:%Y-%m-%d}"])
    st = load_state()
    start = window_start(now)
    print("Amman time     :", now.strftime("%Y-%m-%d %H:%M %Z"))
    print("Today's file   :", NEWS / f"{now:%Y-%m-%d}.md")
    print("Last run       :", st.get("last_run", "none saved (using last 3h)"))
    print("Collect window :", start.strftime("%Y-%m-%d %H:%M"), "->", now.strftime("%Y-%m-%d %H:%M"),
          f"Asia/Amman  ({start.astimezone(ZoneInfo('UTC')):%Y-%m-%d %H:%M} -> {now.astimezone(ZoneInfo('UTC')):%H:%M} UTC)")
    print("Day period     :", f"{now:%Y-%m-%d} 00:00:00 -> 23:59:59 Asia/Amman")
    print("Commit message :", f"Hourly cybersecurity news update - {now:%Y-%m-%d %H:%M} Asia/Amman")


def cmd_finish(args):
    now = datetime.now(TZ)
    new = int(args[0]) if args else 0
    upd = int(args[1]) if len(args) > 1 else 0
    state = {
        "last_run": now.isoformat(timespec="seconds"),
        "window_start": window_start(now).isoformat(timespec="seconds"),
        "new_items": new,
        "updated_items": upd,
        "timezone": "Asia/Amman",
    }
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print("saved", STATE.name, state)


def cmd_find(terms):
    files = daily_files() + ([LEGACY] if LEGACY.exists() else [])
    hits = 0
    for f in files:
        for ln, line, _ in rows(f):
            low = line.lower()
            if any(t.lower() in low for t in terms):
                cells = split_row(line) or []
                title = cells[1] if len(cells) > 1 else line[:80]
                print(f"{f.relative_to(ROOT)}:{ln}: {title}")
                hits += 1
    print(f"{hits} matching record(s)")


def cmd_feeds(args):
    now = datetime.now(TZ)
    f = ROOT / "feeds" / "items.json"
    if not f.exists():
        print("feeds/items.json not found: run the 'Fetch news feeds' GitHub Action first.")
        sys.exit(1)
    data = json.loads(f.read_text(encoding="utf-8"))
    desc = "--desc" in args
    args = [a for a in args if a != "--desc"]
    if args and args[0] == "today":
        since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif args:
        since = datetime.strptime(" ".join(args)[:16], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    else:
        since = window_start(now)
    fetched = data.get("fetched_utc")
    if fetched:
        age = now - datetime.fromisoformat(fetched)
        print(f"Feeds fetched  : {datetime.fromisoformat(fetched).astimezone(TZ):%Y-%m-%d %H:%M} Amman "
              f"({int(age.total_seconds() // 60)} min ago)")
    for pub, st in data.get("status", {}).items():
        if not st.get("ok"):
            print(f"FEED FAILED    : {pub}: {st.get('error')}")
    known = "\n".join(p.read_text(encoding="utf-8") for p in daily_files())
    print(f"Items since    : {since:%Y-%m-%d %H:%M} Amman\n")
    n = 0
    for it in data.get("items", []):
        if not it.get("published_utc"):
            continue
        t = datetime.fromisoformat(it["published_utc"]).astimezone(TZ)
        if t < since:
            continue
        n += 1
        link = it.get("link", "")
        mark = "IN FILE" if link and link.split("?")[0] in known else "new"
        print(f"{t:%Y-%m-%d %H:%M} | {it['source']} | {mark} | {it.get('title','')} | {link}")
        if desc and it.get("description"):
            print("    " + it["description"])
    print(f"\n{n} item(s)")


def cmd_new_file(args):
    day = args[0] if args else datetime.now(TZ).strftime("%Y-%m-%d")
    path = NEWS / f"{day}.md"
    if path.exists():
        print("exists:", path)
        return
    NEWS.mkdir(exist_ok=True)
    path.write_text(
        f"# Cybersecurity News - {day}\n\n"
        f"**Last updated:** {datetime.now(TZ):%Y-%m-%d %H:%M} (Asia/Amman)\n\n"
        f"Collection period: {day} 00:00:00 to 23:59:59 (Asia/Amman). Newest items first.\n\n"
        f"## Daily Statistics\n\n{STATS_START}\n{STATS_END}\n\n"
        f"## News\n\n{LEGEND}\n\n{HEADER}\n{SEP}\n", encoding="utf-8")
    cmd_stats([str(path)])
    print("created:", path)


def stats_block(path):
    cats = [r[2][C_CAT] for r in rows(path) if r[2] and len(r[2]) == NCOLS]
    total = len(cats)
    lines = ["| Metric | Count |", "|---|---|", f"| **Total Cybersecurity News** | **{total}** |"]
    for g, members in GROUPS.items():
        lines.append(f"| {g} | {sum(c in members for c in cats)} |")
    expl = [r[2][C_EXP] for r in rows(path) if r[2] and len(r[2]) == NCOLS]
    yes = sum(e.replace("**", "").startswith("YES") for e in expl)
    lines.append(f"| Items with a public exploit / PoC | {yes} |")
    lines.append("")
    lines.append("<details><summary>By category</summary>")
    lines.append("")
    lines.append("| Category | Count |")
    lines.append("|---|---|")
    for c in CATEGORIES:
        n = cats.count(c)
        if n:
            lines.append(f"| {c} | {n} |")
    lines.append("")
    lines.append("</details>")
    lines.append("")
    lines.append(f"_Calculated automatically from the {total} unique rows below "
                 f"(scripts/news_tool.py)._")
    return "\n".join(lines)


def cmd_stats(args):
    """Recalculate statistics; refresh 'Last updated' only if the file's content changed."""
    files = [Path(a).resolve() for a in args] if args else daily_files()
    stamp = f"**Last updated:** {datetime.now(TZ):%Y-%m-%d %H:%M} (Asia/Amman)"
    for f in files:
        text = f.read_text(encoding="utf-8")
        if STATS_START not in text:
            print("no stats markers:", f)
            continue
        pre, rest = text.split(STATS_START, 1)
        _, post = rest.split(STATS_END, 1)
        new = pre + STATS_START + "\n" + stats_block(f) + "\n" + STATS_END + post
        if not LAST_RE.search(new):  # add the line under the title
            new = new.replace("\n\n", "\n\n" + stamp + "\n\n", 1)
        try:  # compare with the committed version, ignoring the timestamp line
            import subprocess
            old = subprocess.run(["git", "show", f"HEAD:{f.relative_to(ROOT).as_posix()}"], cwd=ROOT,
                                 capture_output=True, text=True).stdout
        except OSError:
            old = ""
        if LAST_RE.sub("", USAGE_RE.sub("", old)) != LAST_RE.sub("", USAGE_RE.sub("", new)):
            new = LAST_RE.sub(stamp, new, count=1)
        f.write_text(new, encoding="utf-8")
        print("stats updated:", f.relative_to(ROOT))


def cmd_validate(args):
    files = [Path(a).resolve() for a in args] if args else daily_files()
    errors, warns = [], []
    url_seen, cve_seen = {}, {}
    for f in daily_files():  # duplicates are checked across ALL days
        for ln, line, cells in rows(f):
            if not cells or len(cells) != NCOLS:
                continue
            for u in URL_RE.findall(cells[C_SRC]):
                u = u.rstrip(".,").split("?")[0].rstrip("/")
                if u in url_seen and url_seen[u] != (f, ln):
                    errors.append(f"{f.name}:{ln}: duplicate article URL also at {url_seen[u][0].name}:{url_seen[u][1]}: {u}")
                url_seen.setdefault(u, (f, ln))
            for c in set(x.upper() for x in CVE_RE.findall(cells[C_TITLE] + " " + cells[C_SUM])):
                if c in cve_seen and cve_seen[c] != (f, ln):
                    warns.append(f"{f.name}:{ln}: {c} also recorded at {cve_seen[c][0].name}:{cve_seen[c][1]} (merge unless genuinely new development)")
                cve_seen.setdefault(c, (f, ln))
    for f in files:
        text = f.read_text(encoding="utf-8")
        if not LAST_RE.search(text):
            errors.append(f"{f.name}: '**Last updated:**' line missing - run 'news_tool.py stats'")
        if HEADER not in text:
            errors.append(f"{f.name}: table header missing or changed")
        if STATS_START not in text or STATS_END not in text:
            errors.append(f"{f.name}: stats markers missing")
        elif text.split(STATS_START, 1)[1].split(STATS_END, 1)[0].strip() != stats_block(f).strip():
            errors.append(f"{f.name}: Daily Statistics are out of date - run 'news_tool.py stats'")
        day = f.stem
        for ln, line, cells in rows(f):
            if not cells or len(cells) != NCOLS:
                errors.append(f"{f.name}:{ln}: expected {NCOLS} cells, got {len(cells or [])}")
                continue
            if not re.match(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?", cells[C_PUB]):
                errors.append(f"{f.name}:{ln}: Published must start 'YYYY-MM-DD[ HH:MM]' (Amman)")
            if cells[C_CAT] not in CATEGORIES:
                errors.append(f"{f.name}:{ln}: unknown category '{cells[C_CAT]}'")
            if not re.search(r"\[[^\]]+\]\(https?://", cells[C_SRC]):
                errors.append(f"{f.name}:{ln}: Source must contain [Publisher](article URL) links")
            for u in URL_RE.findall(cells[C_SRC] + " " + cells[C_EXP]):
                if not u.startswith("https://"):
                    warns.append(f"{f.name}:{ln}: non-https URL {u}")
            st = cells[C_EXP].replace("**", "")
            if not any(st == s or st.startswith(s + "<br>") for s in EXPLOIT_STATUSES):
                errors.append(f"{f.name}:{ln}: Exploit / PoC must be one of {EXPLOIT_STATUSES}")
            if st.startswith("YES") and not URL_RE.search(st):
                errors.append(f"{f.name}:{ln}: YES needs a link to the verified exploit/PoC")
            if st.startswith("YES") and "verified" not in st:
                errors.append(f"{f.name}:{ln}: YES needs '<sub>verified YYYY-MM-DD</sub>'")
            if not cells[C_PUB].startswith(day):
                warns.append(f"{f.name}:{ln}: published date '{cells[C_PUB][:16]}' is not this file's day (ok if first report was earlier)")
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"validated {len(files)} file(s): {len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors else 0)


def cmd_usage(args):
    """Accumulate measured token usage of hourly runs into today's file header."""
    now = datetime.now(TZ)
    f = NEWS / f"{now:%Y-%m-%d}.md"
    if not f.exists():
        cmd_new_file([f"{now:%Y-%m-%d}"])
    text = f.read_text(encoding="utf-8")
    m = USAGE_DATA_RE.search(text)
    d = dict(kv.split("=") for kv in m.group(1).split()) if m else {}
    d = {k: int(v) for k, v in d.items()}
    for k in ("runs", "unmeasured", "input", "cw", "cr", "out", "req"):
        d.setdefault(k, 0)
    if args and args[0] == "unavailable":
        d["unmeasured"] += 1
    else:
        vals = [int(str(a).replace(",", "")) for a in args]
        if len(vals) < 4:
            sys.exit("usage: news_tool.py usage INPUT CACHE_WRITE CACHE_READ OUTPUT [REQUESTS]")
        d["runs"] += 1
        d["input"] += vals[0]; d["cw"] += vals[1]; d["cr"] += vals[2]; d["out"] += vals[3]
        d["req"] += vals[4] if len(vals) > 4 else 0
    total = d["input"] + d["cw"] + d["cr"] + d["out"]
    eff = round(d["input"] + 2 * d["cw"] + 0.1 * d["cr"] + 5 * d["out"])
    line = (f"**Tokens used today:** {total:,} tokens (≈ {eff:,} effective) by {d['runs']} measured hourly run(s)"
            + (f", {d['unmeasured']} run(s) not measurable" if d["unmeasured"] else "")
            + f" · output {d['out']:,} · new context {d['cw']:,} · re-read {d['cr']:,}"
            + f" · as of {now:%H:%M}. Final total after the last run of the day.")
    block = line + "\n" + "<!-- USAGE " + " ".join(f"{k}={v}" for k, v in d.items()) + " -->\n"
    if USAGE_RE.search(text):
        text = USAGE_RE.sub(block, text, count=1)
    else:
        text = LAST_RE.sub(lambda mm: mm.group(0) + "  \n" + block.rstrip("\n"), text, count=1)
    f.write_text(text, encoding="utf-8")
    print(line)


if __name__ == "__main__":
    cmds = {"now": cmd_now, "find": cmd_find, "new-file": cmd_new_file,
            "stats": cmd_stats, "validate": cmd_validate, "finish": cmd_finish, "usage": cmd_usage,
            "feeds": cmd_feeds}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]](sys.argv[2:])
