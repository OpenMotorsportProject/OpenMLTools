"""Replay the Python steps and the held-out reader predictions in five other languages."""

import os
import sys
from itertools import product
from math import isclose, isfinite
from pathlib import Path
from shutil import which
from struct import unpack
from subprocess import run
from tempfile import TemporaryDirectory

import attention
import layers
import optimize
import representation
from attention import require

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from fortran import compile_fortran


def fixtures():
    for values in product(range(-2, 3), repeat=3):
        x, y, z = map(float, values)
        row = (*optimize.probes(x, y, z), *layers.probes(x, y, z),
               *representation.probes(x, y, z), *attention.probes(x, y, z))
        require(len(row) == 34 and all(map(isfinite, row)), "step count or nonfinite output")
        require(row[7] == row[8] == x*(z*x-y), "derivatives")
        require(row[25] == row[29], "KV cache")
        yield (0, *values), row

    # With one matched key the null and event have the same score, so the
    # winning value logit is exactly 5 and ties the unknown logit.
    for events, bias in [((1, 0, 0, 0), 5), ((0, 0, -1, 0), 5),
                         ((1, -1, 0, 0), 0), ((0, 0, 0, 0), 0)]:
        logits, _ = attention.read((3, 3, bias), 1, events)
        require(logits.count(max(logits)) > 1 and attention.classify(logits) == 0, "tie")
        yield (1, 3000000, 3000000, bias*1000000, 1, *events), (*logits, 0)


def decode(token, lean):
    if lean:
        return unpack(">d", int(token).to_bytes(8, "big"))[0]
    return float(token)


def compare(rows, output, lean=False):
    lines = output.splitlines()
    require(len(lines) == len(rows), "row count")
    largest = 0.0
    for number, ((inputs, expected), line) in enumerate(zip(rows, lines), 1):
        actual = [decode(s, lean) for s in line.split()]
        require(len(actual) == len(expected), f"row {number} width")
        if inputs[0] == 1:
            require(actual[-1] == expected[-1], f"reader label at row {number}")
        for i, (a, b) in enumerate(zip(actual, expected), 1):
            require(isfinite(a) and isclose(a, b, rel_tol=1e-10, abs_tol=1e-10),
                    f"row {number}, column {i}, {a} != {b}")
            largest = max(largest, abs(a-b))
    return largest


def negative_controls():
    rows = [((1,), (0, 0, 0, 0))]
    for corrupt in ["", "0 0 0", "nan 0 0 0", "0 1 0 0", "0 0 0 1e-12"]:
        try:
            compare(rows, corrupt)
        except ValueError:
            continue
        raise ValueError("corrupt replay accepted")


def replay(rows):
    data = "".join(" ".join(map(str, inputs))+"\n" for inputs, _ in rows)
    with TemporaryDirectory() as scratch:
        for name, compiler, args in [
                ("C11", os.getenv("CC", "cc"), ["-std=c11", "ports.c", "-lm"]),
                ("C++17", os.getenv("CXX", "c++"), ["-std=c++17", "ports.cpp"]),
                ("Rust", os.getenv("RUSTC", "rustc"), ["--edition=2021", "ports.rs"]),
                ("Fortran", None, []),
                ("Lean", None, [])]:
            if name == "Fortran":
                binary = Path(scratch)/name
                compile_fortran(HERE / "ports.f90", binary)
                command = [binary]
            elif compiler:
                binary = Path(scratch)/name
                run([compiler, *args, "-o", binary], cwd=HERE, check=True, timeout=180)
                command = [binary]
            else:
                lean = os.getenv("LEAN") or which("lean") or Path.home()/".elan/bin/lean"
                command = [lean, "--run", "Ports.lean"]
            result = run(command, input=data, text=True, capture_output=True, cwd=HERE, timeout=180)
            if result.returncode:
                raise RuntimeError(f"{name} failed\n{result.stdout[-1600:]}\n{result.stderr[-1600:]}")
            error = compare(rows, result.stdout, lean=name=="Lean")
            if name == "Fortran":
                for bad in ["2 0 0 0", "1 1 2 3", "1 1 2 3 1 0 5 0 1", "0 17 1 2",
                            "0 1 2 3 4", "1 1 2 3 1 -2 3 4 1 0", "0 1 2 " + "1"*300]:
                    failure = run(command, input=bad+"\n", text=True, capture_output=True,
                                  cwd=HERE, timeout=15)
                    require(failure.returncode > 0 and not failure.stdout,
                            f"invalid Fortran fixture accepted: {bad}")
            print(f"{name} passed {len(rows)} rows, maximum absolute error {error:.3g}")
