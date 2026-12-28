"""Run offline checks from a clone, with an optional machine-code replay."""

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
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
    required.update((ROOT / "engine_physics/ml").rglob("*.md"))
    required.update((ROOT / "engine_physics/hardware").glob("*.md"))
    required.update((ROOT / "engine_physics/rust").glob("*.md"))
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
    needed.extend([os.getenv("FC") or "gfortran", "cargo"])
    missing = [tool for tool in needed if not shutil.which(tool)]
    if missing:
        raise ValueError(f"Missing {', '.join(missing)}. See README.md or use --quick.")


def swarm_head():
    """Only an opted-in, clean checkout can produce a dashboard receipt."""
    if sys.platform != "darwin" or not (ROOT / ".git").exists():
        return None
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")

    def git(*args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=ROOT, env=env, stderr=subprocess.DEVNULL, timeout=15, text=True).strip()

    try:
        if git("config", "--local", "--bool", "--get", "openml.swarmChecks") != "true":
            return None
        if Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT:
            return None
        sha = git("rev-parse", "--verify", "HEAD^{commit}")
        if not git("status", "--porcelain", "--untracked-files=normal"):
            return sha
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def publish_check(sha, passed, emulate):
    """Match Swarm's local receipt format. Reporting cannot change the test result."""
    if not sha:
        return
    if swarm_head() != sha:
        print("Skipped dashboard result because the checkout changed.", file=sys.stderr)
        return
    key = hashlib.sha256(str(ROOT).encode()).hexdigest()
    folder = Path.home() / "Library/Application Support/Swarm Dashboard/Checks" / key
    summary = "OpenMLTools offline verification including Python and Rust engine checks, hardware sweeps, ML and Lean"
    if emulate:
        summary += " and instruction replay"
    result = dict(sha=sha, summary=summary, outcome="passed" if passed else "failed",
                  recorded=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    staging = folder / (uuid.uuid4().hex + ".new")
    try:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            with staging.open("x", encoding="utf8") as output:
                json.dump(result, output)
            os.replace(staging, folder / (sha + ".json"))
        finally:
            staging.unlink(missing_ok=True)
        print(f"Swarm local check {result['outcome']} for {sha[:12]}")
    except OSError as exc:
        print(f"Could not save the local Swarm result. {exc}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="For a first example, try python3 -B tools/trace.py -1 -1")
    parser.add_argument("--quick", action="store_true",
                        help="Python, study and archive checks without host compilation")
    parser.add_argument("--emulate", action="store_true",
                        help="also replay all target code with Unicorn 2.1.4")
    args = parser.parse_args()
    sha = None if args.quick else swarm_head()
    try:
        run_suites(args)
    except Exception:
        publish_check(sha, False, args.emulate)
        raise
    publish_check(sha, True, args.emulate)


def run_suites(args):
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
            ("Engine learning studies", "engine_physics/ml/run.py", *flags),
            ("Hardware and Rust cross-check", "engine_physics/hardware/run.py", *flags),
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
