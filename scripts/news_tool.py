#!/usr/bin/env python3
"""Helper for the hourly cybersecurity news collection.

Commands
  now                     Print current Asia/Amman time, today's file path and the
                          start of the overlapping discovery window.
  find TERM [TERM ...]    Search every daily file (and the legacy attacks.md) for
                          URLs, CVE IDs or keywords, to deduplicate before adding.
  new-file [YYYY-MM-DD]   Create news/YYYY-MM-DD.md with header + empty table
                          (only when the first item of that day is being added).
  stats [FILE ...]        Recalculate the Daily Statistics block from the table rows
                          (default: every file in news/).
  validate [FILE ...]     Check table shape, categories, URLs, exploit-status values
                          and duplicate URLs/CVEs across all days. Exit 1 on errors.

Only the Python standard library is used.
"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
NEWS = ROOT / "news"
LEGACY = ROOT / "attacks.md"
TZ = ZoneInfo("Asia/Amman")

HEADER = ("| Time Added | Category | News Title | Summary | Source | "
          "Original Publication Date | Article URL | Public Exploit / PoC Availability |")
SEP = "|---|---|---|---|---|---|---|---|"
NCOLS = 8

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
EXPLOIT_STATUSES = [
    "YES - Public Exploit Available", "YES - Public PoC Available",
    "YES - Exploit and PoC Available", "NO - Not Found",
    "UNKNOWN - Insufficient Evidence", "N/A - Not Applicable",
]
STATS_START, STATS_END = "<!-- STATS:START -->", "<!-- STATS:END -->"
URL_RE = re.compile(r"https?://[^\s)\]<>|]+")
CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)


def split_row(line):
    cells = line.strip()
    if not (cells.startswith("|") and cells.endswith("|")):
        return None
    return [c.strip() for c in cells[1:-1].split(" | ")]


def rows(path):
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("| 20"):
            out.append((i, line, split_row(line)))
    return out


def daily_files():
    return sorted(NEWS.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].md"))


def cmd_now(_args):
    now = datetime.now(TZ)
    print("Amman time     :", now.strftime("%Y-%m-%d %H:%M %Z"))
    print("Today's file   :", NEWS / f"{now:%Y-%m-%d}.md")
    print("Window (>=3h)  :", (now - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M"), "->", now.strftime("%H:%M"))
    print("Day period     :", f"{now:%Y-%m-%d} 00:00:00 -> 23:59:59 Asia/Amman")
    print("Commit message :", f"Hourly cybersecurity news update - {now:%Y-%m-%d %H:%M} Asia/Amman")


def cmd_find(terms):
    files = daily_files() + ([LEGACY] if LEGACY.exists() else [])
    hits = 0
    for f in files:
        for ln, line, _ in rows(f):
            low = line.lower()
            if any(t.lower() in low for t in terms):
                cells = split_row(line) or []
                title = cells[1] if len(cells) == 4 else cells[2] if len(cells) > 2 else line[:80]
                print(f"{f.relative_to(ROOT)}:{ln}: {title}")
                hits += 1
    print(f"{hits} matching record(s)")


def cmd_new_file(args):
    day = args[0] if args else datetime.now(TZ).strftime("%Y-%m-%d")
    path = NEWS / f"{day}.md"
    if path.exists():
        print("exists:", path)
        return
    NEWS.mkdir(exist_ok=True)
    path.write_text(
        f"# Cybersecurity News - {day}\n\n"
        f"Collection period: {day} 00:00:00 to 23:59:59 (Asia/Amman). Newest items first.\n\n"
        f"## Daily Statistics\n\n{STATS_START}\n{STATS_END}\n\n"
        f"## News\n\n{HEADER}\n{SEP}\n", encoding="utf-8")
    cmd_stats([str(path)])
    print("created:", path)


def stats_block(path):
    cats = [r[2][1] for r in rows(path) if r[2] and len(r[2]) == NCOLS]
    total = len(cats)
    lines = ["| Metric | Count |", "|---|---|", f"| **Total Cybersecurity News** | **{total}** |"]
    for g, members in GROUPS.items():
        lines.append(f"| {g} | {sum(c in members for c in cats)} |")
    expl = [r[2][7] for r in rows(path) if r[2] and len(r[2]) == NCOLS]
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
    files = [Path(a) for a in args] if args else daily_files()
    for f in files:
        text = f.read_text(encoding="utf-8")
        if STATS_START not in text:
            print("no stats markers:", f)
            continue
        pre, rest = text.split(STATS_START, 1)
        _, post = rest.split(STATS_END, 1)
        f.write_text(pre + STATS_START + "\n" + stats_block(f) + "\n" + STATS_END + post, encoding="utf-8")
        print("stats updated:", f.relative_to(ROOT))


def cmd_validate(args):
    files = [Path(a) for a in args] if args else daily_files()
    errors, warns = [], []
    url_seen, cve_seen = {}, {}
    for f in daily_files():  # duplicates are checked across ALL days
        for ln, line, cells in rows(f):
            if not cells or len(cells) != NCOLS:
                continue
            for u in URL_RE.findall(cells[6]):
                u = u.rstrip(".,").split("?")[0].rstrip("/")
                if u in url_seen and url_seen[u] != (f, ln):
                    errors.append(f"{f.name}:{ln}: duplicate article URL also at {url_seen[u][0].name}:{url_seen[u][1]}: {u}")
                url_seen.setdefault(u, (f, ln))
            for c in set(x.upper() for x in CVE_RE.findall(cells[2] + " " + cells[3])):
                if c in cve_seen and cve_seen[c] != (f, ln):
                    warns.append(f"{f.name}:{ln}: {c} also recorded at {cve_seen[c][0].name}:{cve_seen[c][1]} (merge unless genuinely new development)")
                cve_seen.setdefault(c, (f, ln))
    for f in files:
        text = f.read_text(encoding="utf-8")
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
            if not re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", cells[0]):
                errors.append(f"{f.name}:{ln}: Time Added must be 'YYYY-MM-DD HH:MM' (Amman)")
            if cells[1] not in CATEGORIES:
                errors.append(f"{f.name}:{ln}: unknown category '{cells[1]}'")
            if not URL_RE.search(cells[6]):
                errors.append(f"{f.name}:{ln}: no article URL")
            for u in URL_RE.findall(cells[6] + " " + cells[7]):
                if not u.startswith("https://"):
                    warns.append(f"{f.name}:{ln}: non-https URL {u}")
            st = cells[7].replace("**", "")
            if not any(st.startswith(s) for s in EXPLOIT_STATUSES):
                errors.append(f"{f.name}:{ln}: exploit column must start with one of {EXPLOIT_STATUSES}")
            if st.startswith("YES") and "Link:" not in st:
                errors.append(f"{f.name}:{ln}: YES status needs a 'Link:' to the verified exploit/PoC")
            if not cells[5].startswith(day[:4]) and not cells[5].startswith("20"):
                warns.append(f"{f.name}:{ln}: odd publication date '{cells[5]}'")
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"validated {len(files)} file(s): {len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    cmds = {"now": cmd_now, "find": cmd_find, "new-file": cmd_new_file,
            "stats": cmd_stats, "validate": cmd_validate}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]](sys.argv[2:])
