"""Check the applied studies offline or search the proposed automotive experiments."""

import argparse
from pathlib import Path
import re
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from applied import attitude, cycles, efficiency, engine, math_tools, search, suspension, transfer

STUDIES = (engine, transfer, efficiency, cycles, attitude, suspension, math_tools, search)
HERE = Path(__file__).resolve().parent


def proposals():
    """Keep the research note as the single source of topic names, links and terms."""
    text = (HERE / "Research.md").read_text(encoding="utf8")
    tools = (HERE.parent / "Vault/Tools.md").read_text(encoding="utf8")
    front, *sections = text.split("\n## ")
    entries = re.findall(r"^\| \[([^]]+)\]\(#([^)]+)\) \| (.+?) \| (.+?) \|$", front, re.M)
    if len(entries) < 10 or len({a for _, a, _, _ in entries}) != len(entries):
        raise ValueError("missing or duplicate research proposals")
    bodies = {s.splitlines()[0].lower().replace(" ", "-"): s for s in sections}
    for title, anchor, math, ids in entries:
        if anchor not in bodies or "https://" not in bodies[anchor]:
            raise ValueError(f"missing source for {title}")
        keys = re.findall(r"`([a-z_0-9]+)`", ids)
        if not keys or any(f"`{key}`" not in tools for key in keys):
            raise ValueError(f"unknown tool for {title}")
        yield (f"{title}   {math}   {', '.join(keys)}", anchor, bodies[anchor])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--study", choices=[m.__name__.split(".")[-1] for m in STUDIES])
    mode.add_argument("--find", metavar="TEXT", help="match a proposed study by topic, tool or Penn section")
    opts = parser.parse_args()
    notes = list(proposals())
    if opts.find is not None:
        matches = [(s, a) for s, a, body in notes if opts.find.casefold() in (s+body).casefold()]
        noun = "experiment" if len(matches) == 1 else "experiments"
        print(f"{len(matches)} proposed {noun} · no results claimed")
        for title, anchor in matches:
            print(title)
            print(f"  applied/Research.md#{anchor}")
        return
    for module in STUDIES:
        if opts.study is None or module.__name__.split(".")[-1] == opts.study:
            print(module.check())
    if opts.study is None:
        print(f"\n{len(STUDIES)} checks passed. Search {len(notes)} proposals with python3 -B applied/run.py --find battery")


if __name__ == "__main__":
    main()
