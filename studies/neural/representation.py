"""Learn scalar features from synthetic sensor windows, then freeze them."""

from math import exp, log1p, sin, tanh
from random import Random
from attention import require


def probes(x, y, z):
    feature = tanh(x*y)
    return (log1p(exp(x*(z-y))),             # two-candidate contrastive loss
            ((x+z)/2 - y)**2,                # mask the middle reading
            0.9*x + 0.1*y,                   # teacher after one EMA update
            z - 0.1*(z*feature-x)*feature,    # head step with frozen feature
            (z*(x+y) - x)**2)                # remove additive corruption


def recording(session):
    """Two noisy side readings, noisy masked middle and clean middle."""
    rng = Random(31 + session)
    rows = []
    for i in range(48):
        phase = i*0.26 + session*0.47
        left, middle, right = (sin(phase + d) + rng.uniform(-0.45, 0.45)
                               for d in (-0.26, 0, 0.26))
        rows.append((left, right, middle, sin(phase)))
    return rows


def encode(w, left, right):
    return w[0]*left + w[1]*right


def fit(mode, rows):
    """The head is the identity while learning a one-dimensional encoding."""
    student = teacher = (0.75, -0.25)
    for _ in range(12):
        for a, b, middle, clean in rows:
            p = encode(student, a, b)
            if mode == "masked":
                gradient = p - middle
            elif mode == "denoising":
                gradient = p - clean
            elif mode == "contrastive":
                # Anchor from both side readings. Positive = middle,
                # negative = its polarity reversal, with unit temperature.
                gradient = -2*middle / (1 + exp(2*p*middle))
            elif mode == "self_distillation":
                # No derivative through the previous teacher or its reversed view.
                gradient = p - encode(teacher, b, a)
            else:
                raise ValueError(mode)
            student = tuple(w - 0.03*gradient*x for w, x in zip(student, (a, b)))
            teacher = tuple(0.9*t + 0.1*s for s, t in zip(student, teacher))
    return student


def experiment():
    train = recording(0) + recording(1)
    labels = recording(2)[::3]
    test = recording(3)
    initial = (0.75, -0.25)
    weights = {"untrained": initial, "left_only": (1, 0), "engineered_mean": (0.5, 0.5)}
    for mode in ("masked", "denoising", "contrastive", "self_distillation"):
        weights[mode] = fit(mode, train)
        require(weights[mode] != initial, "frozen during training")
    require(fit("masked", [(a, b, m, 99) for a, b, m, _ in train]) == weights["masked"],
            "masked objective leaked clean target")
    require(probes(1, 1, -1)[0] < probes(1, -1, 1)[0], "wrong positive polarity")
    results = {}
    for name, w in weights.items():
        # Transfer to a nonlinear target with a one-coefficient, no-intercept fit.
        # Only session 2 contributes labels to this fit.
        xs = [encode(w, a, b) for a, b, _, _ in labels]
        scale = sum(x*tanh(row[3]) for x, row in zip(xs, labels)) / sum(x*x for x in xs)
        mse = sum((scale*encode(w, a, b)-tanh(c))**2 for a, b, _, c in test)/len(test)
        results[name] = {"encoder": [round(v, 7) for v in w], "readout": round(scale, 7),
                         "transfer_mse": round(mse, 8)}
    require(results["denoising"]["transfer_mse"] < results["untrained"]["transfer_mse"],
            "no improvement over initialization")
    return {"pretrain": len(train), "labels": len(labels), "test": len(test), "fits": results}
