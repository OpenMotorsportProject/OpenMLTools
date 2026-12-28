"""Transfer a frozen feature layer across two normalized Bosch operating conditions."""

from hashlib import sha256
from io import BytesIO
from math import fsum, isfinite, sqrt, tanh
from pathlib import Path
from random import Random
from statistics import fmean
from typing import NamedTuple
from xml.etree import ElementTree
from zipfile import ZipFile

from applied.math_tools import dot, qr_fit


FOLDER = Path(__file__).resolve().parents[2] / "local" / "fuel"
REVISION = "16d1bae048f5aa9459a5d1f98c695a05ba63c032"
BASE = f"https://raw.githubusercontent.com/boschresearch/Bosch-Engine-Datasets/{REVISION}/"
HASHES = {
    "LICENSE.txt": "3b2890eacd851373001c4a14623458e3adaf1b1967939aa9c38a318e28d61c00",
    "README.md": "4a09772d3e96be9b132047ad07b18eaaba193916ba6bcbfc45c1fbb01f91bce6",
    "pengines/engine1_normalized.xlsx": "15731fdf473ca3a04f3150a1ac229c6eb7ce9b94503d138fa51332e50262bbac",
    "pengines/engine2_normalized.xlsx": "85bd5b1b9f0da361d931adb59450834036c3b637482991da92bd61744a172692",
}
FIELDS = ("engine_speed", "engine_load", "intake_valve_opening", "air_fuel_ratio",
          "specific_fuel_consumption")


def original(file, fetch):
    """Only hash-pinned files reach the parser. Keep the notices with the data."""
    path = FOLDER / Path(file).name
    if path.exists():
        content = path.read_bytes()
    elif fetch:
        from urllib.request import urlopen
        with urlopen(BASE + file, timeout=30) as response:
            content = response.read(200_000)
    else:
        raise ValueError(f"Missing {path}. See the study's --bosch --fetch option.")
    if sha256(content).hexdigest() != HASHES[file]:
        raise ValueError(f"Unexpected Bosch digest for {file}")
    if not path.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(content)
    return content


def points(data, expected):
    """Extract sheet1 B:E → F. Skip the row ID and all auxiliary outputs."""
    with ZipFile(BytesIO(data)) as source:
        def xml(name):
            return ElementTree.fromstring(source.read("xl/" + name + ".xml"))
        strings = [s.text for s in xml("sharedStrings").findall(".//{*}t")]
        sheet = xml("worksheets/sheet1").findall(".//{*}row")
    rows = []
    for i, row in enumerate(sheet):
        cells = {c.get("r"): c.findtext("{*}v") for c in row}
        values = [cells[name + row.get("r")] for name in "BCDEF"]
        if i == 0:
            if tuple(strings[int(v)] for v in values) != FIELDS:
                raise ValueError("Bosch field order changed")
            continue
        *x, y = map(float, values)
        if not all(map(isfinite, (*x, y))):
            raise ValueError("Nonfinite engine observation")
        rows.append((tuple(x), y))
    if len(rows) != expected or len(set(x for x, _ in rows)) != expected:
        raise ValueError("Bosch row count or uniqueness changed")
    return rows


def load(fetch=False):
    files = [original(file, fetch) for file in HASHES]
    a, b = points(files[2], 795), points(files[3], 785)
    if set(x for x, _ in a).intersection(x for x, _ in b):
        raise ValueError("Identical normalized inputs in separate conditions")
    return a, b


def hidden(trunk, x):
    return tuple(tanh(dot(w, (1., *x))) for w in trunk)


def initialize(seed):
    rng = Random(seed)
    return tuple(tuple(rng.random() - 0.5 for _ in range(5)) for _ in range(8))


def update(trunk, beta, x, y, rate):
    """One simultaneous SGD step. Mutates only the training copies of the weights."""
    h = hidden(trunk, x)
    features = (1., *x, *h)
    step = rate * (dot(beta, features) - y)
    # All gradients use the pre-update readout.
    for w, activation, coef in zip(trunk, h, beta[5:], strict=True):
        delta = step * coef * (1 - activation**2)
        for j, value in enumerate(features[:5]):
            w[j] -= delta * value
    for j, value in enumerate(features):
        beta[j] -= step * value


def train(source, initial, updates_per_epoch=None):
    """One hidden layer, linear skip connection, half squared error on source."""
    trunk = [list(w) for w in initial]
    beta = [0.] * (5 + len(trunk))
    steps = updates_per_epoch or len(source)
    for epoch in range(20):
        rate = 0.02 / (1 + epoch / 10)
        for j in range(steps):
            x, y = source[(epoch*steps + j) % len(source)]
            update(trunk, beta, x, y, rate)
    if not all(isfinite(v) for w in [*trunk, beta] for v in w):
        raise ValueError("Nonfinite source network")
    return tuple(map(tuple, trunk)), tuple(beta)


def head(rows, features):
    """Minimize sum of squared errors + 0.1 times squared non-intercept weights."""
    design = [features(x) for x, _ in rows]
    target = [y for _, y in rows]
    width = len(design[0])
    for i in range(1, width):
        design.append(tuple(sqrt(0.1) if j == i else 0. for j in range(width)))
        target.append(0.)
    columns = list(zip(*design, strict=True))
    beta = qr_fit(columns, target)
    residuals = [dot(row, beta) - y for row, y in zip(design, target, strict=True)]
    if max(abs(dot(column, residuals)) for column in columns) > 1e-8:
        raise ValueError("Augmented QR residual is not orthogonal")
    return beta


def quadratic(x):
    return (1., *x, *(a*b for i, a in enumerate(x) for b in x[i:]))


class Score(NamedTuple):
    mae: float
    rmse: float
    r2: float


def score(truth, prediction):
    errors = [a-b for a, b in zip(truth, prediction, strict=True)]
    mean = fmean(truth)
    sse = fsum(e*e for e in errors)
    sst = fsum((a-mean)**2 for a in truth)
    if not isfinite(sse) or not isfinite(sst) or sst == 0:
        raise ValueError("Invalid squared error or constant target")
    return Score(fmean(map(abs, errors)), sqrt(sse/len(errors)), 1-sse/sst)


def split(target, phase=2):
    """Every fifth point in load order supplies the target labels for adaptation."""
    if phase not in range(5):
        raise ValueError("Invalid support phase")
    support, test = [], []
    order = sorted(range(len(target)), key=lambda i: target[i][0][1])
    labeled = set(order[phase::5])
    for i, row in enumerate(target):
        (support if i in labeled else test).append(row)
    if set(x for x, _ in support).intersection(x for x, _ in test):
        raise ValueError("Repeated input across calibration and test")
    return support, test


def evaluate(support, test, initial, network, steps):
    trunk, source_beta = network
    truth = [y for _, y in test]
    answers = {}

    def add(name, features, beta=None):
        if beta is None:
            beta = head(support, features)
        answers[name] = score(truth, [dot(beta, features(x)) for x, _ in test])

    def frozen(x):
        return (1., *x, *hidden(trunk, x))

    add("mean", lambda x: (1.,))
    add("linear", lambda x: (1., *x))
    add("quadratic", quadratic)
    add("random features", lambda x: (1., *x, *hidden(initial, x)))
    # Match the source SGD budget by cycling through just the target support.
    local, _ = train(support, initial, steps)
    add("target only", lambda x: (1., *x, *hidden(local, x)))
    add("source unchanged", frozen, source_beta)
    add("frozen transfer", frozen)
    return answers


def controls():
    """Offline checks on constructed rows. These require no Bosch files."""
    x, y = (0.3, -0.4, 0.1, 0.6), -0.25
    initial = initialize(17)
    beta = [0.12*(-1)**i for i in range(5+len(initial))]
    weights = [list(w) for w in initial]
    step = 0.01
    new_weights, new_beta = [w.copy() for w in weights], beta.copy()
    update(new_weights, new_beta, x, y, step)

    def loss():
        return (dot(beta, (1., *x, *hidden(weights, x))) - y)**2/2

    eps = 1e-5
    for old, new in zip([*weights, beta], [*new_weights, new_beta], strict=True):
        for i, value in enumerate(old):
            old[i] = value+eps
            plus = loss()
            old[i] = value-eps
            minus = loss()
            old[i] = value
            if abs((value-new[i])/step - (plus-minus)/(2*eps)) > 1e-8:
                raise ValueError("Incorrect neural gradient")
    # Known two-point ridge solution with an unpenalized intercept.
    fitted = head([((-1.,), -1.), ((1.,), 5.)], lambda x: (1., *x))
    if abs(fitted[0]-2) > 1e-12 or abs(fitted[1]-6/2.1) > 1e-12:
        raise ValueError("Incorrect ridge head")
    rows = [((i/40, i/20, i % 2, i % 3), i/40) for i in range(40)]
    support, test = split(rows)
    if support != rows[2::5] or len(test) != 32:
        raise ValueError("Unexpected calibration split")
    try:
        split(rows + [rows[-1]]*5)
    except ValueError:
        pass
    else:
        raise ValueError("Accepted a calibration input in the test set")
    source = [((i/50, i/25, i % 2, i % 3), (i/50)**2) for i in range(50)]
    fit = train(source, initial)
    result = evaluate(support, test, initial, fit, len(source))
    if abs(result["frozen transfer"].mae - 0.00935508413) > 1e-9:
        raise ValueError("Frozen feature control changed")
    ref = score([1., -1.], [0., 0.])
    if ref != Score(1., 1., 0.):
        raise ValueError("Incorrect score baseline")


def study(fetch):
    a, b = load(fetch)
    checkpoints = {"1 → 2": (0.186160, 0.177305, 0.162248),
                   "2 → 1": (0.185687, 0.180826, 0.183438)}
    for name, source, target in (("1 → 2", a, b), ("2 → 1", b, a)):
        support, test = split(target)
        print(f"Bosch {name}   source {len(source)}   adapt {len(support)}   "
              f"test {len(test)}   standardized SFC")
        print(f"{'Method':20} {'MAE':>10} {'RMSE':>10} {'R²':>10}")
        initial = initialize(17)
        network = train(source, initial)
        scores = evaluate(support, test, initial, network, len(source))
        names = ("quadratic", "target only", "frozen transfer")
        for method, checkpoint in zip(names, checkpoints[name], strict=True):
            if abs(scores[method].mae - checkpoint) > 1e-6:
                raise ValueError(f"Bosch {name} {method} reference MAE changed")
        for method, values in scores.items():
            print(f"{method:20} " + " ".join(f"{v:10.6f}" for v in values))
        # Vary the support locations while reusing exactly the same source model.
        by_phase = [evaluate(*split(target, i), initial, network, len(source)) if i != 2 else scores
                    for i in range(5)]
        for method in names:
            print(f"{method:20} MAE by support phase " +
                  " ".join(f"{s[method].mae:.6f}" for s in by_phase))
        by_seed = [scores]
        for seed in range(18, 22):
            init = initialize(seed)
            by_seed.append(evaluate(support, test, init, train(source, init), len(source)))
        for method in ("target only", "frozen transfer"):
            print(f"{method:20} MAE by seed 17–21   " +
                  " ".join(f"{s[method].mae:.6f}" for s in by_seed))
        wins = tuple(sum(row["frozen transfer"].mae < row["target only"].mae
                         for row in sweep) for sweep in (by_phase, by_seed))
        if wins != {"1 → 2": (5, 3), "2 → 1": (3, 1)}[name]:
            raise ValueError(f"Bosch {name} transfer sensitivity changed")
        print(f"Lower transfer MAE for {wins[0]}/5 support phases and {wins[1]}/5 seeds")
        bounds = [(min(v), max(v)) for v in zip(*(x for x, _ in source))]
        inside = sum(all(a <= v <= b for (a, b), v in zip(bounds, x, strict=True))
                     for x, _ in test)
        print(f"{inside}/{len(test)} test inputs inside the four source marginal ranges")
