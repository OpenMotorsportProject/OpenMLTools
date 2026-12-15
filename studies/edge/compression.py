"""Train and quantize a two-species nearest-centroid classifier."""
import csv
from fractions import Fraction as F
from itertools import product
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "experiments"
LEVELS = range(-128, 128)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def samples():
    with (DATA / "data/iris.csv").open() as stream, (DATA / "predictions.csv").open() as folds:
        next(stream)
        for i, (obs, record) in enumerate(zip(csv.reader(stream), csv.DictReader(folds),
                                               strict=True), 1):
            require(i == int(record["row"]) and obs[-1] == record["true"], "misaligned folds")
            if obs[-1] == "Iris-setosa":
                continue
            coords = [10 * F(v) - c for v, c in zip(obs, (60, 30, 50, 15))]
            require(all(v.denominator == 1 and int(v) in LEVELS for v in coords), "bad mm")
            yield tuple(map(int, coords)), int(obs[-1] == "Iris-virginica"), int(record["fold"])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def calibrate(w, bias):
    scale = max(map(abs, w)) / 127
    require(scale > 0, "degenerate direction")
    return tuple(round(v / scale) for v in w), round(bias / scale), scale


def fit(rows, fold):
    groups = [[x for x, y, f in rows if f != fold and y == label] for label in (0, 1)]
    left, right = [tuple(F(sum(col), len(group)) for col in zip(*group)) for group in groups]
    w = tuple(y-x for x, y in zip(left, right))
    bias = (dot(left, left) - dot(right, right)) / 2
    return left, right, w, bias, calibrate(w, bias)


def tiled(xs, w, width=3):
    require(width > 0 and len(xs) == len(w), "bad tile")
    return sum(dot(xs[i:i+width], w[i:i+width]) for i in range(0, len(xs), width))


def board_cases():
    # Complete two-dimensional slice, all 4-D corners, then actual fold-zero test rows.
    for z, w in product(LEVELS, repeat=2):
        yield (0, 0, z, w)
    yield from product((-128, 127), repeat=4)
    yield from (x for x, _, f in samples() if f == 0)


def model():
    _, _, _, _, (weights, bias, _) = fit(list(samples()), 0)
    require((*weights, bias) == (65, 27, 127, 75, -161), "deployment requires recalibration")
    return weights, bias


def experiment():
    rows = list(samples())
    require(len(rows) == 100, "species count")
    errors = [0] * 4
    flips, max_error = 0, F(0)
    for fold in range(5):
        left, right, w, bias, (qw, qb, scale) = fit(rows, fold)
        drop = min(range(4), key=lambda i: abs(qw[i]))
        pairs = [(j, v) for j, v in enumerate(qw) if j != drop]
        majority = int(sum(2*y-1 for _, y, f in rows if f != fold) > 0)
        for x, label, f in rows:
            if f != fold:
                continue
            d0, d1 = [sum((v-u)**2 for v, u in zip(x, c)) for c in (left, right)]
            raw = dot(x, w) + bias
            quant = dot(x, qw) + qb
            sparse = sum(x[i]*v for i, v in pairs) + qb
            require(2*raw == d0-d1, "distance expansion")
            require(sparse == quant - x[drop]*qw[drop], "sparse indexing")
            require(tiled(x, qw) + qb == quant, "tile tail")
            require(abs(raw - scale*quant) <= scale*(1+sum(map(abs, x)))/2, "rounding bound")
            max_error = max(max_error, abs(raw - scale*quant))
            flips += (quant > 0) != (raw > 0)
            for i, prediction in enumerate((majority, d1 < d0, quant > 0, sparse > 0)):
                errors[i] += prediction != label
    # Compare using integer numerators. Do not call the embedded formula for the oracle.
    _, _, w, b, (qw, qb, _) = fit(rows, 0)
    exact = [int(3200*v) for v in (*w, b)]
    require(all(F(n, 3200) == v for n, v in zip(exact, (*w, b))), "precision loss")
    changed = []
    for z, t in product(LEVELS, repeat=2):
        a = exact[2]*z + exact[3]*t + exact[4]
        q = qw[2]*z + qw[3]*t + qb
        if (a > 0) != (q > 0):
            changed.append((z, t, a, q))
    require(errors[1:3] == [12, 12] and flips == 0 and changed, "decision regression")
    print(f"Iris errors / 100 (majority, exact, int8, pruned) {errors}, "
          f"max margin error {float(max_error):.6f} mm²")
    print(f"Changed decisions on 65536-point slice {len(changed)}, "
          f"first (z,w,numerator,q) {changed[0]}")
    for action in (lambda: calibrate([F(0)]*4, 1), lambda: tiled([1], [1], 0)):
        try:
            action()
        except ValueError:
            continue
        raise ValueError("missing input control")


if __name__ == "__main__":
    experiment()
