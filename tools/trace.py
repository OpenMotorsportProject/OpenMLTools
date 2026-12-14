"""Trace one pair through a classifier, its integer reduction and a saved listing."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.models import evaluate


def byte(value):
    number = int(value)
    if not -128 <= number <= 127:
        raise argparse.ArgumentTypeError("expected a signed byte from -128 through 127")
    return number


def trace(x, y, name, record):
    d0 = (x+4)**2 + (y-1)**2
    d1 = (x-2)**2 + (y+3)**2
    margin = 3*x - 2*y + 1
    result = evaluate(x, y, 0)["centroid"]
    if result != int(d1 < d0) or 4*margin != d0-d1:
        raise ValueError("model and distance rule disagree")
    listing = ROOT / "embedded" / record["assembly"]
    if hashlib.sha256(listing.read_bytes()).hexdigest() != record["assembly_sha256"]:
        raise ValueError("listing changed, run python3 -B embedded/matrix.py check")
    body = listing.read_text().split("classify:", 1)[1].splitlines()[1:]
    print(f"OpenMLTools    /    nearest centroid    /    ({x}, {y})")
    print(f"\n  class 0   (-4,  1)    squared distance   {d0:6d}")
    print(f"  class 1   ( 2, -3)    squared distance   {d1:6d}")
    print(f"  margin    3x - 2y + 1 = {margin}    →    class {result}" +
          ("  (tie)" if d0 == d1 else ""))
    print(f"\n{name}    /    {record['function_bytes']} bytes    /    saved assembly")
    print(f"{listing.relative_to(ROOT)}\n")
    for line in body:
        if line.lstrip().startswith((".size", ".Lfunc_end")):
            break
        line = line.split("@", 1)[0].strip()
        if line and not line.startswith(("#", ".fnstart", ".save", ".setfp")):
            print("  " + line.expandtabs(9))
    print(f"\nRecorded emulation    {record['outputs']['calls']:,} input pairs")
    print("This command runs Python and reads the saved listing.")


def main():
    records = json.loads((ROOT / "embedded/matrix.json").read_text())["builds"]
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="Try the tie with python3 -B tools/trace.py -1 -1")
    parser.add_argument("x", type=byte, help="first signed byte")
    parser.add_argument("y", type=byte, help="second signed byte")
    parser.add_argument("--build", choices=list(records), default="ESP32-C3/rustc",
                        help="device/compiler, default ESP32-C3/rustc")
    args = parser.parse_args()
    trace(args.x, args.y, args.build, records[args.build])


if __name__ == "__main__":
    main()
