"""Run offline checks from a clone, with an optional machine-code replay."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-B"]


def check_links():
    seen = set()
    stack = [ROOT / "README.md"]
    while stack:
        path = stack.pop()
        if path in seen:
            continue
        seen.add(path)
        for href in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
            url = urlsplit(href)
            if url.scheme or not url.path:
                continue
            target = (path.parent / unquote(url.path)).resolve()
            if ROOT not in target.parents or not target.is_file():
                raise ValueError(f"Broken local link in {path.name}: {href}")
            if target.suffix == ".md":
                stack.append(target)
    required = {ROOT / d / "README.md" for d in ("core", "iris", "experiments",
                                                    "embedded", "transformer", "verify")}
    required.update((ROOT / "Vault").glob("*.md"))
    required.update((ROOT / "engine_physics").glob("*.md"))
    required.update((ROOT / "applied").glob("*.md"))
    required.update(ROOT / "studies" / name / "README.md"
                    for name in ("signals", "classical", "neural", "edge"))
    if missing := required - seen:
        raise ValueError(f"Unreachable notes: {sorted(p.name for p in missing)}")
    print(f"Library   {len(seen)} linked notes checked")


def check_trace():
    matrix = json.loads((ROOT / "embedded/matrix.json").read_text())
    required = {"unicorn", "pyelftools", "rustc", "clang",
                "arm-none-eabi-gcc", "riscv32-esp-elf-gcc"}
    if set(matrix["versions"]) != required or not all(
        isinstance(v, str) and v.strip() for v in matrix["versions"].values()
    ):
        raise ValueError("Incomplete tool version records")
    for name in matrix["builds"]:
        cmd = [*PY, "tools/trace.py", "-1", "-1", "--build", name]
        out = subprocess.check_output(cmd, cwd=ROOT, text=True, timeout=15)
        if "class 0  (tie)" not in out or "65,536 input pairs" not in out:
            raise ValueError(f"Trace failed for {name}")
        if "blo" in out and (".LBB0_2:" not in out or ".LCPI0_0:" not in out):
            raise ValueError(f"Trace dropped a branch destination for {name}")
    for pair in [("-129", "0"), ("0", "128"), ("3.5", "1")]:
        invalid = subprocess.run([*PY, "tools/trace.py", *pair], cwd=ROOT,
                                 capture_output=True, timeout=15)
        if invalid.returncode != 2:
            raise ValueError(f"Trace should reject {pair}")
    print("Trace     15 saved listings and three invalid inputs checked")


def preflight():
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    needed = [os.getenv("CC", "cc"), os.getenv("CXX", "c++"), os.getenv("RUSTC", "rustc"), lean]
    needed.append(os.getenv("FC") or "gfortran")
    missing = [tool for tool in needed if not shutil.which(tool)]
    if missing:
        raise ValueError(f"Missing {', '.join(missing)}. See README.md or use --quick.")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="For a first example, try python3 -B tools/trace.py -1 -1")
    parser.add_argument("--quick", action="store_true",
                        help="Python, study and archive checks without host compilation")
    parser.add_argument("--emulate", action="store_true",
                        help="also replay all target code with Unicorn 2.1.4")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        raise ValueError("Use Python 3.10+ for statistics.linear_regression.")
    if not args.quick:
        preflight()
    check_trace()
    check_links()
    flags = ["--python-only"] if args.quick else []
    jobs = [("Numerical examples", "core/check.py", *flags),
            ("Reference studies", "experiments/validate.py", *([] if args.quick else ["--fortran"])),
            ("Iris models", "iris/run.py", *flags),
            ("Target archives", "embedded/matrix.py", "check"),
            ("Catalog studies", "studies/run.py", *flags),
            ("Applied examples", "applied/run.py"),
            ("Engine physics", "engine_physics/run.py", *flags),
            ("Desktop fixtures", "desktop/tests/oracle.py")]
    if not args.quick:
        jobs.append(("Transformer", "transformer/run.py"))
        jobs.append(("Fortran host classifier", "embedded/check_fortran.py"))
    if args.emulate:
        jobs.append(("Machine-code replay", "embedded/matrix.py", "replay"))
        jobs.append(("Four-input replay", "studies/edge/targets.py", "replay"))
    for title, *command in jobs:
        print(f"\n{title}    /    {' '.join(command)}", flush=True)
        subprocess.run([*PY, *command], check=True, cwd=ROOT, timeout=600)
    print(f"\nPassed {len(jobs)} suites. " +
          ("Emulated code, no physical boards." if args.emulate else
           "Target evidence checked offline. No machine code executed by the target checks."))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Validation stopped. {error}")
