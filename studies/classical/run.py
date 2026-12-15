"""Check 36 classical studies, then replay scalar examples in six languages."""

import argparse
import csv
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path
import shutil
from statistics import fmean
import struct
import subprocess
import sys
import tempfile

import clusters
import examples
import geometry
import linear
import probability
import tree
from algebra import dot, near, rejects, require


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "experiments"
CASES = list(product(range(-2, 3), repeat=3))
EXAMPLE_SHA256 = "d0d30e066f18df44988de4faf4e7913deb0de75c20cff68083089d79f1a9e284"


def read_data(name, digest):
    text = (DATA / name).read_text(encoding="ascii")
    require(hashlib.sha256(text.encode("ascii")).hexdigest() == digest, f"{name} changed")
    return list(csv.DictReader(text.splitlines()))


def split():
    raw = read_data("data/iris.csv", "7866a81bd4601f74577a9cd0a7f03b35dcb0c361cf1e578a3930697524b0edeb")
    folds = read_data("predictions.csv", "dbde9ff7333cea94f831944c06bf1cfbaa12fa68f5c3b4cdab4743f7cdab0af6")
    labels = ["Iris-setosa", "Iris-versicolor", "Iris-virginica"]
    rows = []
    for i, (original, ref) in enumerate(zip(raw, folds), 1):
        require(int(ref["row"]) == i and ref["true"] == original["species"], "row mismatch")
        point = tuple(float(v) for k, v in original.items() if k.endswith("_cm"))
        rows.append((point, labels.index(ref["true"]), int(ref["fold"])))
    require(len(rows) == 150, "missing rows")
    # Independent check against Fisher Tables II–III. No full-sample
    # statistics pass into the held-out fits.
    table = [[5.006, 3.428, 1.462, 0.246], [5.936, 2.770, 4.260, 1.326]]
    for c, expected in enumerate(table):
        columns = zip(*(p for p, y, _ in rows if y == c))
        for actual, value in zip(map(fmean, columns), expected):
            near(actual, value, 1e-12)
    centered = [(p[2]-table[c][2], p[3]-table[c][3]) for p, c, _ in rows if c < 2]
    for fit in (linear.qr, linear.svd):
        a, b = fit(*zip(*centered))
        near(a, 0, 1e-12)
        near(b, 3.8794/12.2978, 1e-12)
    _, axes, sigma = geometry.pca(centered)
    for axis, sd in zip(axes, sigma):
        # Recovered principal axes must diagonalize the printed petal scatter.
        for coeff, row in zip(axis, [[12.2978, 3.8794], [3.8794, 2.4604]]):
            near(dot(axis, row), len(centered)*sd**2*coeff, 1e-12)
    require({f for _, _, f in rows} == set(range(5)), "missing fold")
    for c in range(3):
        require(sum(f == 0 and y == c for _, y, f in rows) == 10, "unbalanced outer test")
    train = [row for row in rows if row[2] != 0]
    test = [row for row in rows if row[2] == 0]
    require({p for p, _, _ in train}.isdisjoint(p for p, _, _ in test), "feature leakage")
    return train, test


def commands(build):
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    from fortran import compile_fortran

    binary = build / "Fortran"
    compile_fortran(HERE / "ports.f90", binary)
    for bad in ("3 0 0", "-3 0 0", "1 2", "1 2 1 0", "1 / 2", "3*1  ",
                "1.0 0 1", "1 2 0" + " "*32):
        test = subprocess.run([binary], cwd=HERE, input=bad+"\n", text=True,
                              capture_output=True, timeout=10)
        require(test.returncode > 0 and not test.stdout, f"Fortran accepted {bad!r} or crashed")
    yield "Fortran", [binary]
    for name, compiler, flags in [
        ("C", os.getenv("CC", "cc"), ["-std=c11", "-Wall", "-Werror", "ports.c", "-lm"]),
        ("C++", os.getenv("CXX", "c++"), ["-std=c++17", "-Wall", "-Werror", "ports.cpp"]),
        ("Rust", os.getenv("RUSTC", "rustc"), ["--edition=2021", "-Dwarnings", "ports.rs"]),
    ]:
        path = build / name
        subprocess.run([compiler, *flags, "-o", path], cwd=HERE, check=True, timeout=120)
        yield name, [path]
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    yield "Lean", [lean, "-DwarningAsError=true", "--run", "Ports.lean"]


def compare(scores, reference):
    require(len(scores) == len(reference), "wrong number of cases")
    for case, actual, expected in zip(CASES, scores, reference):
        require(len(actual) == len(expected), "wrong number of examples")
        for value, (key, want) in zip(actual, expected.items()):
            require(math.isfinite(value) and math.isclose(value, want, rel_tol=1e-11, abs_tol=1e-12),
                    f"{case} {key} got {value}, expected {want}")


def check_ports(reference):
    data = "".join(" ".join(map(str, t))+"\n" for t in CASES)

    def bits(raw):
        return struct.unpack(">d", int(raw).to_bytes(8, "big"))[0]

    with tempfile.TemporaryDirectory(prefix="classical-") as directory:
        for name, command in commands(Path(directory)):
            p = subprocess.run(command, cwd=HERE, input=data, check=True, text=True,
                               stdout=subprocess.PIPE, timeout=120)
            scores = [list(map(bits if name == "Lean" else float, row.split()))
                      for row in p.stdout.splitlines()]
            compare(scores, reference)
            print(f"{name} matched {len(CASES)} cases × {len(reference[0])} scalar examples")


def check_snapshot(current, expected):
    require(set(current) == set(expected), "snapshot study mismatch")
    for name, metrics in current.items():
        require(set(metrics) == set(expected[name]), f"{name} metric mismatch")
        for key, actual in metrics.items():
            value = expected[name][key]
            require(math.isfinite(actual) and abs(actual-value) <= 1e-8,
                    f"{name}.{key} got {actual}, expected {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="skip the five compiled ports")
    parser.add_argument("--record", action="store_true", help="regenerate measured Python results")
    args = parser.parse_args()
    index = json.loads((HERE / "index.json").read_text())
    train, test = split()
    metrics = {}
    for module in (linear, probability, tree, geometry, clusters):
        outputs = module.study(train, test)
        require(all(k not in metrics and index[k]["source"] == module.__name__+".py" for k in outputs),
                "duplicate or misattributed study")
        metrics.update(outputs)
        print(module.__name__, " ".join(outputs))
    reference = [examples.evaluate(*t) for t in CASES]
    require(len(metrics) == 36 and set(metrics) == set(index), "missing study")
    require(all(list(row) == list(reference[0]) for row in reference)
            and set(reference[0]) == set(index), "example mismatch")
    for key in index:
        values = [row[key] for row in reference]
        require(all(map(math.isfinite, values)) and max(values) > min(values), f"bad {key} example")
    packed = " ".join(str(round(x*10**7)) for row in reference for x in row.values())
    require(hashlib.sha256(packed.encode("ascii")).hexdigest() == EXAMPLE_SHA256,
            "Python examples changed against the all-language replay")
    for corrupt in ([], [0]*36, [math.nan]+list(reference[0].values())[1:]):
        rejects(compare, [corrupt], reference[:1])
    if not args.python_only:
        check_ports(reference)
    path = HERE / "results.json"
    if args.record:
        rounded = {name: {k: round(v, 9) for k, v in metrics[name].items()} for name in index}
        path.write_text(json.dumps(rounded, allow_nan=False, indent=2)+"\n")
    check_snapshot(metrics, json.loads(path.read_text()))
    print(f"{len(metrics)} classical studies passed including Fisher Tables II and III checks")


if __name__ == "__main__":
    main()
