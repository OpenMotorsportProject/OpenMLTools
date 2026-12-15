"""Recompute the reference studies in Python and optionally compare Fortran."""

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import tempfile
import urllib.request
from fractions import Fraction
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from fortran import compile_fortran

DIGESTS = {
    "iris.csv": "7866a81bd4601f74577a9cd0a7f03b35dcb0c361cf1e578a3930697524b0edeb",
}
NORRIS_URL = "https://www.itl.nist.gov/div898/strd/lls/data/LINKS/DATA/Norris.dat"
NORRIS_SHA256 = "5ab6906c68a9c4b2eb1661c0cd7d2a09f5a469a6d4e05b6b691f190f5f7b944f"
# Six sufficient statistics derived from the observations after multiplying by 10.
NORRIS_SUMS = (36, 150904, 151129, 1056355336, 1058195592, 1060041815)
SPECIES = ("Iris-setosa", "Iris-versicolor", "Iris-virginica")
DIMS = range(4)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(name):
    text = (HERE / "data" / name).read_text(encoding="ascii")
    require(hashlib.sha256(text.encode("ascii")).hexdigest() == DIGESTS[name],
            f"Unexpected {name} digest. Check the source and line endings.")
    return list(csv.reader(text.splitlines()))[1:]


def norris():
    """Simple regression with intercept. Center the exact integer sums first."""
    n, sx, sy, xx, xy, yy = NORRIS_SUMS
    xbar, ybar = sx / (10 * n), sy / (10 * n)
    sxx = (n * xx - sx * sx) / (100 * n)
    sxy = (n * xy - sx * sy) / (100 * n)
    slope = sxy / sxx
    intercept = ybar - slope * xbar
    # Avoid cancellation in Syy - Sxy²/Sxx by delaying conversion to float.
    sse = ((n * yy - sy * sy) * (n * xx - sx * sx) - (n * xy - sx * sy) ** 2) / (
        100 * n * (n * xx - sx * sx))
    ssr = slope * sxy
    mse = sse / (n - 2)
    return {
        "intercept": intercept,
        "slope": slope,
        "intercept_se": math.sqrt(mse * (1 / n + xbar**2 / sxx)),
        "slope_se": math.sqrt(mse / sxx),
        "residual_sd": math.sqrt(mse),
        "r_squared": 1 - sse / (ssr + sse),
        "regression_ss": ssr,
        "residual_ss": sse,
        "residual_ms": mse,
        "f_statistic": ssr / mse,
    }


def check_nist(results):
    """Confirm sufficient statistics and all ten estimates against the source in memory."""
    request = urllib.request.Request(NORRIS_URL, headers={
        "User-Agent": "OpenMLTools/1.0 reproducibility (+https://github.com/OpenMotorsportProject/OpenMLTools)"
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read(65536)
    require(hashlib.sha256(raw).hexdigest() == NORRIS_SHA256, "Unexpected NIST source digest")
    # One-based line numbers follow the StRD file header. The columns are y, x.
    lines = [[]] + [line.split() for line in raw.decode("ascii").splitlines()]
    y, x = zip(*(tuple(Fraction(v) * 10 for v in row) for row in lines[61:97]))
    sums = (len(x), sum(x), sum(y), sum(a*a for a in x),
            sum(a*b for a, b in zip(x, y)), sum(b*b for b in y))
    require(sums == NORRIS_SUMS, "Norris sufficient statistics differ from source")
    cells = {"intercept": (31, 1), "slope": (32, 1),
             "intercept_se": (31, 2), "slope_se": (32, 2),
             "residual_sd": (35, 2), "r_squared": (37, 1),
             "regression_ss": (45, 2), "residual_ss": (46, 2),
             "residual_ms": (46, 3), "f_statistic": (45, 4)}
    require(cells.keys() == results.keys(), "Norris statistic list changed")
    for key, (line, column) in cells.items():
        actual = results[key]
        target = float(lines[line][column])
        require(math.isclose(actual, target, rel_tol=1e-11),
                f"Norris {key}: observed {actual}, NIST {target}")


def cholesky(matrix):
    """Return L with L Lᵀ = matrix for positive definite 4-by-4 inputs."""
    lower = [[0.0] * 4 for _ in DIMS]
    for i in DIMS:
        for j in range(i + 1):
            s = matrix[i][j] - math.fsum(lower[i][k] * lower[j][k] for k in range(j))
            if i == j:
                require(s > 0, "Covariance must be positive definite")
                lower[i][j] = math.sqrt(s)
            else:
                lower[i][j] = s / lower[j][j]
    return lower


def forward(lower, rhs):
    """Solve L x = rhs by forward substitution."""
    x = []
    for i in DIMS:
        x.append((rhs[i] - math.fsum(lower[i][k] * x[k] for k in range(i))) / lower[i][i])
    return x


def moments(points):
    mu = [math.fsum(col) / len(points) for col in zip(*points)]
    scatter = [[math.fsum((x[i] - mu[i]) * (x[j] - mu[j]) for x in points)
                for j in DIMS] for i in DIMS]
    return mu, scatter


def pool(scatters, divisor):
    return [[math.fsum(s[i][j] for s in scatters) / divisor for j in DIMS] for i in DIMS]


def fisher(rows):
    """Two species, in centimetres. Solve S w = mean_versicolor - mean_setosa."""
    means, scatters = zip(*(moments([[v / 10 for v in x] for x, y in rows if y == label])
                            for label in SPECIES[:2]))
    scatter = pool(scatters, 1)
    lower = cholesky(scatter)
    delta = [b - a for a, b in zip(*means)]
    z = forward(lower, delta)
    w = [0.0] * 4
    for i in reversed(DIMS):
        w[i] = (z[i] - math.fsum(lower[k][i] * w[k] for k in range(i + 1, 4))) / lower[i][i]
    w = [v / w[0] for v in w]
    table_ii = [[5.006, 3.428, 1.462, 0.246], [5.936, 2.770, 4.260, 1.326]]
    table_iii = [[19.1434, 9.0356, 9.7634, 3.2394],
                 [9.0356, 11.8658, 4.6232, 2.4746],
                 [9.7634, 4.6232, 12.2978, 3.8794],
                 [3.2394, 2.4746, 3.8794, 2.4604]]
    printed = [1, 5.9037, -7.1299, -10.1036]
    for matrix, expected in ((means, table_ii), (scatter, table_iii)):
        require(all(abs(a - b) < 1e-12 for xs, ys in zip(matrix, expected)
                    for a, b in zip(xs, ys)), f"Fisher table mismatch: {matrix}")
    gap = max(abs(a - b) for a, b in zip(w, printed))
    require(gap < 0.0002, f"Fisher normalized direction differs by {gap}")
    return {"class_means_cm": [[round(v, 3) for v in m] for m in means],
            "scatter_cm2": [[round(v, 4) for v in s] for s in scatter],
            "computed_direction": [round(v, 8) for v in w],
            "printed_direction": printed, "max_absolute_gap": round(gap, 8)}


def distance_squared(x, z):
    return sum((a - b) ** 2 for a, b in zip(x, z))


def fit(train):
    """Fit all classifiers on a single fold. Positions follow source order."""
    groups = {c: [x for x, y in train if y == c] for c in SPECIES}
    require(all(len(group) >= 2 for group in groups.values()), "Insufficient class data")
    stats = {c: moments(xs) for c, xs in groups.items()}
    sizes = {c: len(xs) for c, xs in groups.items()}
    means = {c: stats[c][0] for c in SPECIES}
    pooled = pool([s for _, s in stats.values()], len(train) - len(SPECIES))
    lda = cholesky(pooled)
    qda = {c: cholesky(pool([stats[c][1]], sizes[c] - 1)) for c in SPECIES}
    # Diagonal class covariance, estimated by maximum likelihood.
    nb = {c: [stats[c][1][i][i] / sizes[c] for i in DIMS] for c in SPECIES}

    def predict(x):
        # Stable sort resolves distance ties by the earlier source observation.
        near = sorted(train, key=lambda row: distance_squared(x, row[0]))[:3]
        votes = [label for _, label in near]
        diff = {c: [x[i] - means[c][i] for i in DIMS] for c in SPECIES}

        def gaussian_cost(c, lower):
            whitened = forward(lower, diff[c])
            log_det = 2 * math.fsum(math.log(lower[i][i]) for i in DIMS)
            return math.fsum(z * z for z in whitened) + log_det

        def nb_cost(c):
            return math.fsum(math.log(v) + d * d / v for d, v in zip(diff[c], nb[c]))

        return {
            "majority": max(SPECIES, key=sizes.get),
            "centroid": min(SPECIES, key=lambda c: distance_squared(x, means[c])),
            "1nn": votes[0],
            "3nn": max(SPECIES, key=votes.count),
            "gaussian_nb": min(SPECIES, key=nb_cost),
            "lda": min(SPECIES, key=lambda c: gaussian_cost(c, lda)),
            "qda": min(SPECIES, key=lambda c: gaussian_cost(c, qda[c])),
        }

    return predict


def grouped_folds(rows):
    """Stratify by class. Keep exact feature matches on the same side."""
    assignment = {}
    for c in SPECIES:
        points = {x for x, label in rows if label == c}
        require(points.isdisjoint(assignment), "Feature match across classes")
        for i, x in enumerate(sorted(points, key=lambda p: hashlib.sha256(bytes(p)).digest())):
            assignment[x] = i % 5
    return [assignment[x] for x, _ in rows]


def cross_validate(rows, folds, grouped):
    predictions = [None] * len(rows)
    for fold in sorted(set(folds)):
        train = [r for r, f in zip(rows, folds) if f != fold]
        test = [i for i, f in enumerate(folds) if f == fold]
        require(len(train) + len(test) == len(rows), "Fold size mismatch")
        if grouped:
            require({x for x, _ in train}.isdisjoint(rows[i][0] for i in test),
                    "Feature overlap in grouped evaluation")
        predict = fit(train)
        for i in test:
            require(predictions[i] is None, "Repeated test case")
            predictions[i] = predict(rows[i][0])
    require(all(predictions), "Missing prediction")
    return predictions


def summarize(rows, predictions, methods):
    report = {}
    for name in methods:
        confusion = [[0] * 3 for _ in SPECIES]
        for (_, true), prediction in zip(rows, predictions):
            confusion[SPECIES.index(true)][SPECIES.index(prediction[name])] += 1
        correct = sum(row[i] for i, row in enumerate(confusion))
        require([sum(row) for row in confusion] == [50] * 3, "Incomplete scoring")
        report[name] = {"correct": correct, "errors": len(rows) - correct, "confusion": confusion}
    return report


def check_controls():
    # The two k-NN rules agree on every grouped Iris row. Make the difference observable.
    train = []
    for c, origin, step in zip(SPECIES, (0, 1, 20), (10, 1, 2)):
        train.append(((origin,) * 4, c))
        for axis in DIMS:
            train.append((tuple(origin + step * (i == axis) for i in DIMS), c))
    prediction = fit(train)((0, 0, 0, 0))
    require(prediction["1nn"] == SPECIES[0] and prediction["3nn"] == SPECIES[1],
            "A nearest point and a majority of three must be able to disagree")

    # An exact feature match must never straddle a grouped train/test boundary.
    try:
        cross_validate([train[0], train[0]], [0, 1], grouped=True)
    except ValueError as error:
        require("Feature overlap" in str(error), "Overlap was not detected before fitting")
    else:
        raise ValueError("Split accepted the same observation on both sides")


def check_fortran(rows, folds, estimates, fisher_report, apparent, loo, grouped):
    """Send only inputs, then compare raw statistics and per-observation classes."""
    lines = [" ".join(map(str, NORRIS_SUMS))]
    codes = {c: i for i, c in enumerate(SPECIES, 1)}
    for (x, label), fold in zip(rows, folds):
        lines.append(" ".join(map(str, (*x, codes[label], fold))))
    with tempfile.TemporaryDirectory(prefix="historical-") as tmp:
        binary = Path(tmp) / "reference"
        compile_fortran(HERE / "reference.f90", binary)
        output = subprocess.check_output(
            [binary], cwd=tmp, input="\n".join(lines)+"\n", text=True, timeout=120
        ).splitlines()
    require(len(output) == 8 + len(rows), "Fortran reference row count mismatch")
    numbers = list(map(float, output[0].split()))
    require(len(numbers) == len(estimates) == 10, "Fortran Norris statistic count")
    for (name, expected), actual in zip(estimates.items(), numbers):
        require(math.isclose(actual, expected, rel_tol=1e-11),
                f"Fortran Norris {name} got {actual}, expected {expected}")
    # The direction in the report is rounded to eight decimal places.
    table = [*fisher_report["class_means_cm"], *fisher_report["scatter_cm2"],
             fisher_report["computed_direction"]]
    for i, expected in enumerate(table, 1):
        observed = list(map(float, output[i].split()))
        tol = 5.1e-9 if i == 7 else 1e-12
        require(len(observed) == 4 and all(abs(x-y) <= tol for x, y in zip(observed, expected)),
                f"Fortran Fisher row {i} got {observed}, expected {expected}")
    for i, line in enumerate(output[8:]):
        historical = [codes[protocol[i][key]] for protocol in (apparent, loo)
                      for key in ("1nn", "lda", "qda")]
        expected = historical + [codes[label] for label in grouped[i].values()]
        observed = list(map(int, line.split()))
        require(observed == expected, f"Fortran Iris row {i+1} got {observed}, expected {expected}")
    print("Fortran  10 Norris statistics, 28 Fisher entries and 1,950 classifications matched")


def run(fetch_norris, fortran=False):
    check_controls()
    # Integer millimetres preserve exact ties when comparing squared distances.
    rows = [(tuple(round(float(v) * 10) for v in x), y) for *x, y in load("iris.csv")]
    require(len(rows) == 150 and len({x for x, _ in rows}) == 149, "Unexpected Iris groups")
    estimates = norris()
    if fetch_norris:
        check_nist(estimates)
    report = {"input_sha256_lf": DIGESTS, "norris_source_sha256": NORRIS_SHA256,
              "norris": {k: float(f"{v:.11g}") for k, v in estimates.items()},
              "fisher": fisher(rows)}
    predict = fit(rows)
    apparent = [predict(x) for x, _ in rows]
    loo = cross_validate(rows, list(range(len(rows))), grouped=False)
    methods = ("1nn", "lda", "qda")
    historical = {
        "apparent": summarize(rows, apparent, methods),
        "leave_one_out": summarize(rows, loo, methods),
    }
    # Compare to the printed error rates in Weiss & Kapouleas, IJCAI 1989, Fig. 3.
    for protocol, rates in (("apparent", (0.000, 0.020, 0.020)),
                            ("leave_one_out", (0.040, 0.020, 0.027))):
        for method, rate in zip(methods, rates):
            actual = historical[protocol][method]["errors"] / len(rows)
            require(round(actual, 3) == rate, f"{protocol} {method} got {actual}, expected {rate}")
    report["weiss_kapouleas"] = historical
    folds = grouped_folds(rows)
    require(set(folds) == set(range(5)), "Expected five folds")
    grouped = cross_validate(rows, folds, grouped=True)
    report["grouped"] = summarize(rows, grouped, grouped[0])
    if fortran:
        check_fortran(rows, folds, estimates, report["fisher"], apparent, loo, grouped)

    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["row", "true", "fold", *("loo_" + m for m in methods),
                     *("grouped_" + m for m in grouped[0])])
    for i, (_, true) in enumerate(rows):
        writer.writerow([i + 1, true, folds[i], *(loo[i][m] for m in methods), *grouped[i].values()])
    return report, output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-norris", action="store_true", help="also verify the NIST source online")
    parser.add_argument("--fortran", action="store_true", help="compare an independent Fortran replay")
    parser.add_argument("--write", action="store_true", help="replace retained outputs after checks")
    args = parser.parse_args()
    if args.write and not args.fetch_norris:
        parser.error("Use --fetch-norris with --write to confirm the NIST reference")
    report, predictions = run(args.fetch_norris, args.fortran)
    outputs = {"results.json": json.dumps(report, indent=2, allow_nan=False) + "\n",
               "predictions.csv": predictions}
    for name, text in outputs.items():
        if args.write:
            (HERE / name).write_text(text, encoding="ascii")
        else:
            require((HERE / name).read_text(encoding="ascii") == text,
                    f"Drift in {name}. Inspect inputs and computations before regenerating.")
    print("Norris 10 statistics", "(NIST source checked)" if args.fetch_norris else "(offline aggregate replay)")
    print("Fisher tables II–III and discriminant | IJCAI 1989 Fig. 3, six error rates")
    print("Iris grouped 5-fold, correct / 150")
    for name, result in report["grouped"].items():
        print(f"  {name:12} {result['correct']:3}")


if __name__ == "__main__":
    main()
