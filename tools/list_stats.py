"""Counts what is in the two lists, so the README's numbers are counted and not guessed.

  py -3.13 -B tools/list_stats.py            prints the counts and checks the tables of contents; exits 1 if a link leads nowhere
  py -3.13 -B tools/list_stats.py --json     the counts alone, as JSON (tools/readme/capture_tiles.py reads this)

spy-vs-spy.md: a country is a "## " section between the table of contents and "## Five Eyes Alliance"; everything from there on
is a topic. An entry is a top-level list line that names something ("- **NAME** ..."); lines under it are its notes.
cultural-centers.md: a country is a "## " section between the table of contents and "## Conclusion"; an entry is a top-level
list line in one of them.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_TOPIC = "Five Eyes Alliance"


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
        "largest": sorted(countries.items(), key=lambda kv: -kv[1])[:8],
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
        "largest": sorted(countries.items(), key=lambda kv: -kv[1])[:8],
        "dead_links": dead_links(text, names),
        "countries_missing_from_contents": [h for h in countries if slug(h) not in linked],
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    stats = {"spy_vs_spy": spies(), "cultural_centers": centres()}
    if "--json" in sys.argv:
        print(json.dumps(stats, ensure_ascii=False))
        return
    bad = 0
    for name, s in stats.items():
        print(f"{name}: {s['entries']} entries in {s['countries']} countries and regions, {s['websites']} website lines")
        print("   most entries:", ", ".join(f"{h} {n}" for h, n in s["largest"]))
        for key in ("dead_links", "countries_missing_from_contents"):
            if s[key]:
                bad = 1
                print(f"   {key.replace('_', ' ')}: {s[key]}")
    sys.exit(bad)


if __name__ == "__main__":
    main()
