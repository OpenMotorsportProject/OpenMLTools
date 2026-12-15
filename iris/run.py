"""Replay held-out Iris predictions in six languages and check tie rules."""

import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

from classify import fit


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from fortran import compile_fortran

DATA = HERE.parent / "experiments"
LABELS = ("Iris-setosa", "Iris-versicolor", "Iris-virginica")
RULES = ("centroid", "1nn", "3nn")


def read_csv(path, digest):
    text = (DATA / path).read_text(encoding="ascii")
    if hashlib.sha256(text.encode("ascii")).hexdigest() != digest:
        raise ValueError(f"{path} changed. Review the independent experiment before use.")
    return list(csv.DictReader(text.splitlines()))


def iris_folds():
    rows = read_csv("data/iris.csv", "7866a81bd4601f74577a9cd0a7f03b35dcb0c361cf1e578a3930697524b0edeb")
    reference = read_csv("predictions.csv", "dbde9ff7333cea94f831944c06bf1cfbaa12fa68f5c3b4cdab4743f7cdab0af6")
    if len(rows) != 150 or len(reference) != 150:
        raise ValueError("Expected 150 measurements and predictions")

    points, labels, folds, answers = [], [], [], []
    for i, (row, ref) in enumerate(zip(rows, reference), 1):
        if int(ref["row"]) != i or row["species"] != ref["true"]:
            raise ValueError(f"Unaligned reference row {i}")
        x = [Fraction(row[k]) * 10 for k in row if k.endswith("_cm")]
        if len(x) != 4 or any(v.denominator != 1 or not 0 <= v <= 255 for v in x):
            raise ValueError(f"Invalid measurements at row {i}")
        points.append(tuple(map(int, x)))
        labels.append(LABELS.index(row["species"]))
        folds.append(int(ref["fold"]))
        answers.append(tuple(LABELS.index(ref["grouped_" + name]) for name in RULES))

    if set(folds) != set(range(5)):
        raise ValueError("Expected five folds")
    for fold in range(5):
        train = [(x, y) for x, y, f in zip(points, labels, folds) if f != fold]
        test = [i for i, f in enumerate(folds) if f == fold]
        if not {x for x, _ in train}.isdisjoint(points[i] for i in test):
            raise ValueError(f"Repeated features straddle fold {fold}")
        yield train, [(points[i], answers[i], i + 1, labels[i]) for i in test]


def controls():
    # Short one-dimensional examples use zero padding. Each expected triple
    # is (nearest centroid, closest sample, majority of closest three).
    for train, q, answer in [
        ([(4, 2), (6, 1), (9, 0)], 5, (1, 2, 0)),  # Three distinct tie rules.
        ([(1, 0), (11, 0), (3, 1), (4, 1), (20, 2)], 0, (1, 0, 1)),
        ([(0, 0), (5, 0), (2, 1), (10, 2)], 1, (1, 0, 0)),  # Mean 2.5 vs 2.
        ([(2, 0)] * 4 + [(3, 1), (20, 2)], 0, (0, 0, 0)),  # Normalize unequal counts.
    ]:
        yield [((x, 0, 0, 0), y) for x, y in train], [((q, 0, 0, 0), answer, None, None)]
    yield [((y,) * 4, y) for y in range(3) for _ in range(50)], [
        ((255,) * 4, (2, 2, 2), None, None)
    ]


def encode(batches):
    lines = []
    for train, test in batches:
        lines.append(f"{len(train)} {len(test)}")
        lines.extend(" ".join(map(str, (*x, y))) for x, y in train)
        # The harness never sends test labels, source row numbers or predictions.
        lines.extend(" ".join(map(str, x)) for x, _, _, _ in test)
    return "\n".join(lines) + "\n"


def check(name, actual, expected):
    if len(actual) != len(expected):
        raise ValueError(f"{name} produced {len(actual)} rows, expected {len(expected)}")
    counts = [0] * 3
    for index, (got, (_, want, row_id, true)) in enumerate(zip(actual, expected), 1):
        if got != want:
            case = f"Iris row {row_id}" if row_id else f"control at position {index}"
            raise ValueError(f"{name}, {case}: expected {want}, got {got}")
        if row_id:
            for i, label in enumerate(got):
                counts[i] += label == true
    if counts != [138, 143, 143]:
        raise ValueError(f"{name} scored unexpected totals {counts}")
    print(f"{name:7} 450 held-out labels matched, 5 controls passed")


def ports(build):
    for name, compiler, flags in [
        ("C", os.getenv("CC", "cc"), ["-std=c11", "-Wall", "-Werror", "classify.c"]),
        ("C++", os.getenv("CXX", "c++"), ["-std=c++17", "-Wall", "-Werror", "classify.cpp"]),
        ("Rust", os.getenv("RUSTC", "rustc"), ["--edition=2021", "classify.rs"]),
    ]:
        path = build / name
        subprocess.run([compiler, *flags, "-o", path], cwd=HERE, check=True, timeout=120)
        yield name, [path]
    path = build / "Fortran"
    compile_fortran(HERE / "classify.f90", path)
    yield "Fortran", [path]
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    yield "Lean", [lean, "-DwarningAsError=true", "--run", "Classify.lean"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="skip compiled ports")
    args = parser.parse_args()
    batches = list(iris_folds()) + list(controls())
    expected = [row for _, test in batches for row in test]
    ids = [i for _, _, i, _ in expected if i is not None]
    if sorted(ids) != list(range(1, 151)) or len(expected) != 155:
        raise ValueError("Expected each Iris row once and five controls")
    results = []
    for training, test in batches:
        predict = fit(training)
        results.extend(predict(x) for x, _, _, _ in test)
    check("Python", results, expected)
    if not args.python_only:
        data = encode(batches)
        with tempfile.TemporaryDirectory(prefix="iris-") as directory:
            for name, command in ports(Path(directory)):
                p = subprocess.run(command, input=data, text=True, stdout=subprocess.PIPE,
                                   cwd=HERE, check=True, timeout=120)
                check(name, [tuple(map(int, line.split())) for line in p.stdout.splitlines()], expected)
    print("Correct / 150    centroid 138    1-NN 143    3-NN 143")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Iris replay failed: {error}")
