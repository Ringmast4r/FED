"""Counts what is in the two lists, so the numbers on the pages are counted and not guessed.

  py -3.13 -B tools/list_stats.py            prints the counts and checks the tables of contents; exits 1 if a link leads nowhere
  py -3.13 -B tools/list_stats.py --json     the counts alone, as JSON (tools/readme/capture_tiles.py reads this)
  py -3.13 -B tools/list_stats.py --write    also writes the counts into the top of both lists: the line of facts, the badges and,
                                             in spy-vs-spy.md, the Quick Stats table. It changes only what stands between the
                                             "counted:" comment lines. The numbers in README.md are changed by hand.

spy-vs-spy.md: a country is a "## " section between the table of contents and "## Five Eyes Alliance"; everything from there on
is a topic. An entry is a top-level list line that names something ("- **NAME** ..."); lines under it are its notes.
cultural-centers.md: a country is a "## " section between the table of contents and "## Conclusion"; an entry is a top-level
list line in one of them.
"""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_TOPIC = "Five Eyes Alliance"
TOPICS_IN_TABLE = ("Surveillance Programs (Disclosed)", "Private Intelligence Firms & Contractors", "Tech Companies & Surveillance",
                   "Counter-Terrorism Units Worldwide", "International Organizations")
ACCENT = "85791F"                                           # the colour of this repository


def slug(heading):
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def sections(text):
    """[(heading, [lines])] for every "## " heading."""
    out = []
    for line in text.splitlines():
        if m := re.match(r"^## (.+)$", line):
            out.append((m.group(1).strip(), []))
        elif out:
            out[-1][1].append(line)
    return out


def dead_links(text, heads):
    anchors = {slug(h) for h in heads}
    return [f"{name} -> #{a}" for name, a in re.findall(r"^- \[([^\]]+)\]\(#([^)]+)\)", text, flags=re.M) if a not in anchors]


def first_names(lines, n=5):
    return [m.group(1).strip() for l in lines if (m := re.match(r"^- \*\*(.+?)\*\*", l))][:n]


def spies():
    text = (ROOT / "spy-vs-spy.md").read_text(encoding="utf-8")
    secs = sections(text)
    names = [h for h, _ in secs]
    a, b = names.index("Table of Contents") + 1, names.index(FIRST_TOPIC)
    entry = lambda lines: sum(1 for l in lines if re.match(r"^- \*\*", l))
    countries = {h: entry(lines) for h, lines in secs[a:b]}
    topics = {h: entry(lines) for h, lines in secs[b:] if h != "Notes"}
    linked = set(re.findall(r"^- \[[^\]]+\]\(#([^)]+)\)", text, flags=re.M))
    return {
        "countries": len(countries),
        "entries": sum(countries.values()) + sum(topics.values()),
        "entries_in_countries": sum(countries.values()),
        "entries_in_topics": sum(topics.values()),
        "topics": len(topics),
        "topic_entries": topics,
        "websites": len(re.findall(r"^  - https?://", text, flags=re.M)),
        "largest": sorted(countries.items(), key=lambda kv: -kv[1])[:10],
        "starts_with": {h: first_names(lines) for h, lines in secs[a:]},
        "dead_links": dead_links(text, names),
        "countries_missing_from_contents": [h for h in countries if slug(h) not in linked],
    }


def centres():
    text = (ROOT / "cultural-centers.md").read_text(encoding="utf-8")
    secs = sections(text)
    names = [h for h, _ in secs]
    a, b = names.index("Table of Contents") + 1, names.index("Conclusion")
    entry = lambda lines: sum(1 for l in lines if re.match(r"^- ", l))
    countries = {h: entry(lines) for h, lines in secs[a:b]}
    linked = set(re.findall(r"^- \[[^\]]+\]\(#([^)]+)\)", text, flags=re.M))
    return {
        "countries": len(countries),
        "entries": sum(countries.values()),
        "websites": len(re.findall(r"^\s+- https?://", text, flags=re.M)),
        "largest": sorted(countries.items(), key=lambda kv: -kv[1])[:10],
        "dead_links": dead_links(text, names),
        "countries_missing_from_contents": [h for h in countries if slug(h) not in linked],
    }


# ---------- --write: the counted lines at the top of the two lists ----------
def badge(label, value, colour, link, alt):
    part = lambda s: s.replace("-", "--").replace("_", "__").replace(" ", "_").replace(",", "%2C")
    return f'<a href="{link}"><img src="https://img.shields.io/badge/{part(label)}-{part(value)}-{colour}?style=for-the-badge&labelColor=000000" alt="{alt}"></a>'


def head(name, facts, badges):
    dot = "&nbsp;&nbsp;·&nbsp;&nbsp;"
    today = datetime.date.today()
    line = dot.join(["<b>FED</b>", name, facts, f"COUNTED {today:%B} {today.day}, {today.year}".upper()])
    return [f'<p align="center">{line}</p>', "", '<p align="center">', *badges, "</p>"]


def spy_head(s):
    n, c, w = f"{s['entries']:,}", str(s["countries"]), str(s["websites"])
    return head("SPY VS SPY", f"{n} ENTRIES IN {c} COUNTRIES AND REGIONS", [
        badge("Entries", n, ACCENT, "#table-of-contents", f"{n} entries"),
        badge("Countries and regions", c, ACCENT, "#table-of-contents", f"{c} countries and regions"),
        badge("Official sites", w, "000000", "#-quick-stats", f"{w} official sites"),
        badge("Second list", "Culture as Cover", "000000", "cultural-centers.md", "The second list: Culture as Cover"),
        badge("Back to", "FED", "000000", "README.md", "Back to FED"),
    ])


def spy_table(s):
    rows = ["Counted from this file by `tools/list_stats.py`, not estimated.", "", "| Section | Entries | Starts with |", "|----------|-------|----------------------|"]
    rows += [f"| **{h}** | {n} | {', '.join(s['starts_with'][h])} |" for h, n in s["largest"]]
    rows += [f"| **{h}** | {s['topic_entries'][h]} | {', '.join(s['starts_with'][h])} |" for h in TOPICS_IN_TABLE]
    rows.append(f"| **Countries and regions** | {s['countries']} | Afghanistan to Zimbabwe |")
    rows.append(f"| **Total entries** | {s['entries']:,} | {s['entries_in_countries']:,} under countries, {s['entries_in_topics']:,} under topics |")
    return rows + [""]                                      # an empty line ends the table before the closing comment line


def culture_head(c):
    n, k, w = f"{c['entries']:,}", str(c["countries"]), str(c["websites"])
    return head("CULTURE AS COVER", f"{n} ENTRIES IN {k} COUNTRIES", [
        badge("Entries", n, ACCENT, "#table-of-contents", f"{n} entries"),
        badge("Countries", k, ACCENT, "#table-of-contents", f"{k} countries"),
        badge("Links", w, "000000", "#table-of-contents", f"{w} links"),
        badge("First list", "Spy vs Spy", "000000", "spy-vs-spy.md", "The first list: Spy vs Spy"),
        badge("Back to", "FED", "000000", "README.md", "Back to FED"),
    ])


def put(path, blocks):
    """Replaces what stands between <!-- counted:NAME ... --> and <!-- /counted:NAME --> with the lines given."""
    raw = path.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for name, lines in blocks.items():
        pattern = re.compile(rf"(<!-- counted:{name}\b[^>]*-->\n).*?(<!-- /counted:{name} -->)", re.S)
        if len(pattern.findall(text)) != 1:
            sys.exit(f"{path.name}: the pair of counted:{name} comment lines is missing or there is more than one")
        text = pattern.sub(lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2), text)
    new = text.replace("\n", nl).encode("utf-8")
    if new != raw:
        path.write_bytes(new)
        print(f"   wrote the counts into {path.name}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    stats = {"spy_vs_spy": spies(), "cultural_centers": centres()}
    if "--json" in sys.argv:
        print(json.dumps(stats, ensure_ascii=False))
        return
    bad = 0
    for name, s in stats.items():
        print(f"{name}: {s['entries']} entries in {s['countries']} countries and regions, {s['websites']} website lines")
        print("   most entries:", ", ".join(f"{h} {n}" for h, n in s["largest"][:8]))
        for key in ("dead_links", "countries_missing_from_contents"):
            if s[key]:
                bad = 1
                print(f"   {key.replace('_', ' ')}: {s[key]}")
    if "--write" in sys.argv:
        put(ROOT / "spy-vs-spy.md", {"head": spy_head(stats["spy_vs_spy"]), "stats": spy_table(stats["spy_vs_spy"])})
        put(ROOT / "cultural-centers.md", {"head": culture_head(stats["cultural_centers"])})
    sys.exit(bad)


if __name__ == "__main__":
    main()
