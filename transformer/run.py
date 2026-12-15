"""Retrain and compare six implementations. Only --record updates evidence."""

import argparse
from hashlib import sha256
import json
from math import isfinite, log
import os
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile

from model import EPOCHS, SCALE, examples, forward, initial, loss_gradient, predict, train

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from fortran import compile_fortran

REPORT = HERE / "results.json"
TOLERANCE = 1e-6


def require(condition, why):
    if not condition:
        raise ValueError(why)


def check_attention():
    """Vaswani et al., Eq. 1. A constant offset stresses softmax stability."""
    w = [0.0] * 32
    w[:4] = [2000, 2000, 2000 + 2 * log(3), 2000]
    events = ((2, 1), (1, -1), (0, 1), (3, -1))
    logit, alpha, _, _ = forward(w, 0, events)
    # Subtract 1000 after scaling. The exponentials become [3, 1, 1, 1].
    target = [1/2, 1/6, 1/6, 1/6]
    require(len(alpha) == 4 and all(abs(a - b) < 1e-12 for a, b in zip(alpha, target))
            and abs(logit - 1/3) < 1e-12, "scaled attention equation")


def check_gradient(training):
    """Central differences on all training cases, away from ReLU kinks."""
    w = initial()
    step = 1e-6
    for row in training:
        _, analytic = loss_gradient(w, *row)
        for j, x in enumerate(w):
            w[j] = x + step
            hi, _ = loss_gradient(w, *row)
            w[j] = x - step
            lo, _ = loss_gradient(w, *row)
            w[j] = x
            slope = (hi - lo) / (2 * step)
            require(abs(slope - analytic[j]) < 1e-7, f"gradient {j} on {row}")


def commands(build):
    """Build into a disposable directory. Check an allocator-free Rust build too."""
    rustc = [os.getenv("RUSTC", "rustc"), "--edition=2021", "predict.rs"]
    lean = os.getenv("LEAN") or which("lean") or str(Path.home() / ".elan/bin/lean")
    ports = {
        "C": [os.getenv("CC", "cc"), "-std=c11", "predict.c", "-lm"],
        "C++": [os.getenv("CXX", "c++"), "-std=c++17", "predict.cpp"],
        "Rust": rustc,
    }
    subprocess.run(rustc + ["--cfg", "bare", "--crate-type", "lib", "-o",
                            build / "predict.rlib"], cwd=HERE, check=True, timeout=120)
    for name, compiler in ports.items():
        path = build / name
        subprocess.run(compiler + ["-o", path], cwd=HERE, check=True, timeout=120)
        yield name, [path]
    path = build / "Fortran"
    compile_fortran(HERE / "predict.f90", path)
    yield "Fortran", [path]
    yield "Lean", [lean, "--run", "Predict.lean"]


def input_row(row):
    q, events, _ = row  # Never send the answer to a port.
    return f"{q} " + " ".join(f"{k} {v}" for k, v in events)


def compare(cmd, data, reference):
    out = subprocess.run(cmd, input=data, text=True, stdout=subprocess.PIPE,
                         cwd=HERE, check=True, timeout=120).stdout
    actual = out.splitlines()
    require(len(actual) == len(reference), f"got {len(actual)} output rows")
    errors = []
    for i, (raw, expected) in enumerate(zip(actual, reference)):
        value = float(raw)
        error = abs(value - expected)
        require(isfinite(value) and error <= TOLERANCE and (value >= 0) == (expected >= 0),
                f"logit {i} disagrees, got {value}, expected {expected}")
        errors.append(error)
    return max(errors)


def experiment():
    training = list(examples(False))
    require(len({(q, tuple(sorted(e))) for q, e, _ in training}) == len(training) == 32,
            "duplicate or missing training query")
    require(all([k for k, _ in e] == [0, 1, 2, 3] and
                all(v in (-1, 1) for _, v in e) and sum(v == 1 for _, v in e) % 2 == 0 and
                q in range(4) and dict(e)[q] == y for q, e, y in training),
            "invalid training events, parity or label")
    check_attention()
    check_gradient(training)
    packed = train()
    w = [x / SCALE for x in packed]
    test = list(examples(True))
    domain = list(examples(False, all_orders=True)) + test

    def assignments(rows):
        return {tuple(sorted(events)) for _, events, _ in rows}

    require(len(test) == 768, "invalid test size")
    require(len(assignments(training)) == len(assignments(test)) == 8 and
            assignments(training).isdisjoint(assignments(test)), "assignment overlap")
    require(len(domain) == len(set(map(input_row, domain))) == 1536, "domain coverage")
    require(all(sorted(k for k, _ in e) == [0, 1, 2, 3] and
                all(v in (-1, 1) for _, v in e) and dict(e)[q] == y
                for q, e, y in domain), "invalid events or labels")

    logits = [predict(w, q, e) for q, e, _ in domain]
    require(all(isfinite(x) for x in logits), "nonfinite prediction")
    ablation = [0.0] * 16 + w[16:]
    results = {
        "transformer": sum((s >= 0) == (y == 1)
                           for s, (_, _, y) in zip(logits[-len(test):], test)),
        "uniform_attention": sum((predict(ablation, q, e) >= 0) == (y == 1)
                                 for q, e, y in test),
        "last_event": sum(e[-1][1] == y for _, e, y in test),
        "majority": sum((sum(v for _, v in e) > 0) == (y == 1) for _, e, y in test),
        "exact_lookup": sum(dict(e)[q] == y for q, e, y in test),
    }
    require(results["transformer"] == len(test) and
            results["uniform_attention"] < len(test), "expected recall advantage lost")

    data = " ".join(map(str, packed)) + "\n" + "".join(input_row(r) + "\n" for r in domain)
    languages = ["Python"]
    with tempfile.TemporaryDirectory(prefix="recall-") as tmp:
        for name, cmd in commands(Path(tmp)):
            error = compare(cmd, data, logits)
            print(f"{name:5} · {len(domain)} logits · maximum absolute difference {error:.3g}")
            languages.append(name)

    def nll(rows):
        return round(sum(loss_gradient(w, *r)[0] for r in rows) / len(rows), 8)

    return {
        "task": "four-channel synthetic associative recall",
        "training_examples": len(training),
        "epochs": EPOCHS,
        "weights_scale": SCALE,
        "weights": packed,
        "train_mean_log_loss": nll(training),
        "held_out_mean_log_loss": nll(test),
        "held_out_queries": len(test),
        "held_out_correct": results,
        "inference_languages": languages,
        "logit_rows_per_language": len(domain),
        "max_allowed_absolute_logit_difference": TOLERANCE,
        "input_stream_sha256": sha256(data.encode("ascii")).hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true",
                        help="replace results.json after a successful full replay")
    args = parser.parse_args()
    report = experiment()
    if args.record:
        REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    else:
        require(report == json.loads(REPORT.read_text(encoding="utf-8")),
                "retrained model or scores differ from results.json")
    scores = report["held_out_correct"]
    print(f"Held out · {report['held_out_queries']} queries · {scores}")
