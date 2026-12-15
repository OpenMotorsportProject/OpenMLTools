"""Offline study runner. Compiled outputs live only in the temporary build."""

import argparse
from itertools import product
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

import checks

HERE = Path(__file__).resolve().parent
MAE = {
    "persistence": 1.164167,
    "seasonal_naive": 2.382500,
    "ar": 1.226214,
    "arima": 0.853661,
    "holt_winters": 0.761880,
    "kalman": 1.621821,
    "particle_filter": 1.927929,
}


def run(args, data=""):
    result = subprocess.run(args, cwd=HERE, input=data, text=True, timeout=120,
                            stdout=subprocess.PIPE, check=True)
    return result.stdout.splitlines()


def ports(build):
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    from fortran import compile_fortran

    binary = build / "Fortran"
    compile_fortran(HERE / "example.f90", binary)
    # Fortran's list-directed input admits repeats and early termination.
    # Bad rows must produce a controlled error, never an output or a crash.
    for bad in ("8 0 0 0", "-1 0 0 0", "1 2 3", "1 2 3 4 5", "1 2 / 4",
                "4*1    ", "1 2 3.5", "1 2 3 4" + " "*32):
        test = subprocess.run([binary], cwd=HERE, input=bad+"\n", text=True,
                              capture_output=True, timeout=10)
        checks.check(test.returncode > 0 and not test.stdout, f"Fortran accepted {bad!r} or crashed")
    yield "Fortran", [binary]
    for name, tool, args in [
        ("C", os.getenv("CC", "cc"), ["-std=c11", "-Wall", "-Werror", "example.c", "-lm"]),
        ("C++", os.getenv("CXX", "c++"), ["-std=c++17", "-Wall", "-Werror", "example.cpp"]),
        ("Rust", os.getenv("RUSTC", "rustc"), ["--edition=2021", "-Dwarnings", "example.rs"]),
    ]:
        binary = build / name
        run([tool, *args, "-o", binary])
        yield name, [binary]
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    yield "Lean", [lean, "-DwarningAsError=true", "--run", "Example.lean"]


def compare(name, case, got, want):
    if len(got) != len(want):
        raise ValueError(f"{name} {case} wrong number of outputs")
    for value, (key, reference) in zip(got, want.items()):
        if not math.isfinite(value) or not math.isclose(
                value, reference, rel_tol=1e-11, abs_tol=1e-11):
            raise ValueError(f"{name} {case} {key} got {value}, expected {reference}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    checks.stream_tests()
    checks.evaluation_tests()
    checks.time_tests()
    checks.rejection_tests()
    mae = checks.forecasts()
    checks.check(len(checks.CO2) == 72 and mae.keys() == MAE.keys(), "forecast coverage")
    for name, value in mae.items():
        checks.check(abs(value-MAE[name]) <= 5.1e-7, f"{name} MAE changed to {value}")
    print("NOAA GML 24 forecasts, MAE in ppm", {k: round(v, 6) for k, v in mae.items()})
    print("Fawcett Fig. 3 top six FPR 0.1 TPR 0.5, maximum accuracy 0.70")

    cases = list(product(range(8), repeat=4))
    expected = [checks.project(row) for row in cases]
    keys = list(expected[0])
    inventory = json.loads((HERE / "index.json").read_text(encoding="utf-8"))
    checks.check(set(keys) == set(inventory), "inventory and worked example disagree")
    checks.check(len(keys) == 33 and all(list(row) == keys for row in expected), "ports")
    checks.check(all(len({row[k] for row in expected}) > 1 for k in keys), "constant output")
    checks.check(all(math.isfinite(v) for row in expected for v in row.values()), "nonfinite")
    for bad in ([], [math.nan]*len(keys), [0]*len(keys)):
        try:
            compare("mutant", cases[-1], bad, expected[-1])
        except ValueError:
            continue
        raise RuntimeError("accepted corrupted output")
    print(f"Python  {len(cases)} cases × {len(keys)} outputs, independent checks and controls")
    if args.python_only:
        return

    data = "".join(" ".join(map(str, row))+"\n" for row in cases)
    with tempfile.TemporaryDirectory() as build:
        for name, command in ports(Path(build)):
            lines = run(command, data)
            checks.check(len(lines) == len(cases), f"{name} wrong number of rows")
            for case, line, want in zip(cases, lines, expected):
                if name == "Lean":
                    got = [struct.unpack(">d", int(s).to_bytes(8, "big"))[0] for s in line.split()]
                else:
                    got = list(map(float, line.split()))
                compare(name, case, got, want)
            print(f"{name:7s} {len(cases)} cases × {len(keys)} outputs matched")


if __name__ == "__main__":
    main()
