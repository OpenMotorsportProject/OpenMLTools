"""Check six implementations on the same inputs, in the order in oracle.py."""

import argparse
import itertools
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from models import evaluate
from oracle import reference

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from fortran import compile_fortran

CASES = list(itertools.product(range(-4, 5), repeat=3)) + [
    (-128, -128, -128), (127, 127, 127), (-128, 127, 0), (127, -128, 1),
    (-128, 127, -128), (127, -128, 127), (-85, -127, 1), (83, 125, -1),
    (0.5, 1, -0.5), (-0.5, -1, 0.5), (1, 0.5, 0.5),
    (-1, -0.5, 1.5), (-0.5, 0, 0), (0.5, 0.5, 0.5),
]
EXACT = {"centroid", "knn", "stump", "tree", "forest", "boost"}
PROBABILITY = {"sigmoid", "logistic", "softmax", "naive_bayes"}


def compare(name, actual, expected, case):
    if len(actual) != len(expected):
        raise ValueError(f"{name} {case}: wrong column count {len(actual)}")
    for got, (key, want) in zip(actual, expected.items()):
        good = got == want if key in EXACT else math.isclose(
            got, want, rel_tol=2e-12, abs_tol=0 if key in PROBABILITY else 2e-13)
        if not math.isfinite(got) or not good:
            raise ValueError(f"{name} {case} {key}: got {got}, expected {want}")


def negative_controls():
    for key, value in (("total", None), ("mean", math.nan), ("mean", math.inf),
                       ("total", 0), ("centroid", 1), ("softmax", 0)):
        case = (-128, 127, -128) if key == "softmax" else (-1, -1, 0)
        row = reference(*case)
        edited = dict(row)
        if value is None:
            del edited[key]
        else:
            edited[key] = value
        try:
            compare("negative control", list(edited.values()), row, case)
        except ValueError:
            continue
        raise RuntimeError(f"Accepted corrupted row {edited}")


def run(command, data=""):
    result = subprocess.run(command, cwd=HERE, check=True, text=True, input=data,
                            stdout=subprocess.PIPE, timeout=120)
    return result.stdout.splitlines()


def ports(build):
    for name, compiler, args in [
        ("C", os.getenv("CC", "cc"), ["-std=c11", "-Wall", "-Werror", "models.c", "-lm"]),
        ("C++", os.getenv("CXX", "c++"), ["-std=c++17", "-Wall", "-Werror", "models.cpp"]),
        ("Rust", os.getenv("RUSTC", "rustc"), ["--edition=2021", "models.rs"]),
    ]:
        binary = build / name
        run([compiler, *args, "-o", binary])
        yield name, [binary]
    binary = build / "Fortran"
    compile_fortran(HERE / "models.f90", binary)
    yield "Fortran", [binary]
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    run([lean, "-DwarningAsError=true", "Centroid.lean"])
    print("Lean     proved the distance identity, decision and tie policy over Int")
    yield "Lean", [lean, "--run", "Models.lean"]


def decode(name, line):
    if name == "Lean":  # Float.toBits preserves precision across the text interface.
        return [struct.unpack(">d", int(s).to_bytes(8, "big"))[0] for s in line.split()]
    return list(map(float, line.split()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="quick reference check")
    args = parser.parse_args()
    if len(CASES) != 743 or len(set(CASES)) != 743 or any(
        not float(2*v).is_integer() for row in CASES for v in row
    ) or not {(-128, 127, -128), (0.5, 1, -0.5), (-1, -1, 0)}.issubset(CASES):
        raise ValueError("incomplete fixture grid or unrepresentable half-unit")
    negative_controls()
    expected = [reference(*row) for row in CASES]
    if len(expected[0]) != 42:
        raise RuntimeError("expected 42 outputs")
    for row, want in zip(CASES, expected):
        actual = evaluate(*row)
        if list(actual) != list(want):
            raise ValueError("missing or reordered operation")
        compare("Python", list(actual.values()), want, row)
    label = f"{len(CASES)} triples × {len(expected[0])} outputs"
    print(f"Python   {label} passed")
    if args.python_only:
        return
    data = "".join(f"{x} {y} {z}\n" for x, y, z in CASES)
    # The Lean input protocol uses integer half-units for lossless decimal input.
    halves = "".join(" ".join(str(int(2*v)) for v in row) + "\n" for row in CASES)
    with tempfile.TemporaryDirectory() as folder:
        for name, cmd in ports(Path(folder)):
            lines = run(cmd, halves if name == "Lean" else data)
            if len(lines) != len(CASES):
                raise ValueError(f"{name} returned {len(lines)} rows, expected {len(CASES)}")
            for row, line, want in zip(CASES, lines, expected):
                compare(name, decode(name, line), want, row)
            print(f"{name:8} {label} passed")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"core check failed: {exc}")
