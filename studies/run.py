"""Browse 117 examples and replay their study groups."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent / "Vault/Tools.md"
SIZES = {"signals": 33, "classical": 36, "neural": 31, "edge": 11, "rl": 6}


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"Duplicate key {key}")
        out[key] = value
    return out


def inventory():
    families = json.loads((HERE / "catalog.json").read_text())
    if len(families) != 16 or len({row[1] for row in families}) != 16:
        raise ValueError("Expected 16 distinct families")
    groups = {g: json.loads((HERE / g / "index.json").read_text(), object_pairs_hook=unique)
              for g in SIZES}
    if {g: len(d) for g, d in groups.items()} != SIZES:
        raise ValueError("Study size mismatch")
    tools = {}
    for group, family, names in families:
        for key in names.split():
            if key in tools or not key.isidentifier() or key not in groups[group]:
                raise ValueError(f"Duplicate or missing tool {key}")
            entry = groups[group].pop(key)
            if set(entry) != {"name", "test", "source", "ports", "reference"} or any(
                    not isinstance(v, str) or not v.strip() or "\n" in v for v in entry.values()):
                raise ValueError(f"Missing evidence description for {key}")
            url = urlsplit(entry["reference"])
            path = (HERE / group / entry["source"]).resolve()
            if (url.scheme != "https" or not url.hostname or path.parent != HERE / group or
                    path.suffix != ".py" or not path.is_file()):
                raise ValueError(f"Invalid reference or source file for {key}")
            tools[key] = (group, family, entry)
    if any(groups.values()) or len(tools) != 117:
        raise ValueError("Unlisted tool")
    return tools


def notebook(tools):
    lines = ["# 117 runnable tools", "",
             "Choose a row to open the Python study. Each family links to its other ports, "
             "experiment design, references and limits. The six-language column names "
             "the calculation shared by Python, C, C++, Rust, Lean and Fortran.", "",
             "Run `python3 -B studies/run.py --tool q_learning` from the repository root. "
             "Substitute any ID below. Each run checks the whole associated group. "
             "Add `--python-only` to skip host compilers.", "",
             "These are selected engineering examples. This work has not been peer reviewed, "
             "is not for submission and does not claim a complete literature review.", "",
             "[Learning path](Catalog.md) · [Board results](Board-measurements.md) · [Home](Home.md)"]
    previous = None
    for key, (g, family, entry) in tools.items():
        if family != previous:
            lines += ["", "## " + family, "", f"[Study and ports](../studies/{g}/README.md)", "",
                      "| Tool and ID | Six-language example | Validation | Reading |",
                      "|---|---|---|---|"]
            previous = family
        item = f"[{entry['name']}](../studies/{g}/{entry['source']}) · `{key}`"
        cells = [item, entry["ports"], entry["test"], f"[Source]({entry['reference']})"]
        lines.append("| " + " | ".join(c.replace("|", "&#124;") for c in cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sel = cli.add_mutually_exclusive_group()
    sel.add_argument("--tool", help="show the named tool and run its whole study group")
    sel.add_argument("--group", choices=SIZES)
    sel.add_argument("--write-index", action="store_true", help="refresh Vault/Tools.md only")
    cli.add_argument("--list", action="store_true", help="list tools without running studies")
    cli.add_argument("--python-only", action="store_true")
    args = cli.parse_args()
    tools = inventory()
    if args.tool and args.tool not in tools:
        cli.error("Unknown tool. Run --list to see IDs.")
    note = notebook(tools)
    if args.write_index:
        VAULT.write_text(note, encoding="utf-8")
        return
    if VAULT.read_text(encoding="utf-8") != note:
        raise ValueError("Stale study index, inspect changes before running --write-index")
    groups = []
    for key, (g, family, entry) in tools.items():
        if (args.tool and key != args.tool) or (args.group and g != args.group):
            continue
        if g not in groups:
            groups.append(g)
        if args.list or args.tool:
            print(f"{key:22} {family} · {entry['name']}   studies/{g}/{entry['source']}")
            if args.tool:
                print(entry["test"], "Six ports:", entry["ports"], entry["reference"], sep="\n")
    print("Verified 117 catalog entries in 16 families.", flush=True)
    if not args.list:
        for group in groups:
            print(f"\n  {group.upper()}", flush=True)
            flags = ["--python-only"] if args.python_only else []
            subprocess.run([sys.executable, "-B", HERE/group/"run.py", *flags],
                           cwd=HERE.parent, check=True, timeout=420)


if __name__ == "__main__":
    main()
