"""A tiny two-head causal reader for unknown, repeated and contradictory values."""

from collections import defaultdict
from itertools import permutations, product
from math import exp, log, sin, tanh
from random import Random

SEEDS = (7, 19, 43)
SCALE = 1_000_000
LABELS = (-1, 0, 1)
MODES = ("missing", "repeat", "conflict")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def policy(query, events):
    """A signed event's magnitude is its key, with zero reserved for padding."""
    matches = {1 if e > 0 else -1 for e in events if abs(e) == query}
    return next(iter(matches)) if len(matches) == 1 else 0


def examples(test):
    """Partition *both* the underlying assignments and the omitted channel."""
    for bits in product((-1, 1), repeat=4):
        if bits.count(1) % 2 != int(test):
            continue
        for absent in ((3, 4) if test else (1, 2)):
            sequence = tuple(k*v for k, v in enumerate(bits, 1) if k != absent)
            # Corrupt the key cyclically after the missing one.
            twin = 1 + absent % 4
            for mode, sign in zip(MODES, (0, 1, -1)):
                events = sequence + ((sign*twin*bits[twin-1],) if sign else ())
                # A conflict hides both the omitted bit and the original twin's
                # sign. Choose one representative before generating permutations.
                if sign == -1 and bits[twin-1] < 0:
                    continue
                orders = sorted(set(permutations(events))) if test else [events]
                for order in orders:
                    for q in range(1, 5):
                        expected = 0 if q == absent or (sign == -1 and q == twin) else bits[q-1]
                        require(policy(q, order) == expected, "label policy")
                        yield (bits, absent, mode, q, order, expected)


def head(gain, q, events, sign, null=3.0):
    """Return value and d(value)/d(gain). NULL has zero value."""
    total, numerator, matched, selection = exp(null), 0.0, 0.0, 0.0
    for event in events:
        if not event:
            continue
        hit = abs(event) == q
        weight = exp(gain if hit else 0)
        vote = sign*event > 0
        total += weight
        numerator += weight * vote
        matched += weight * hit
        selection += weight * hit * vote
    mean = numerator / total
    return mean, (selection - mean*matched) / total


def read(weights, q, events, uniform=False):
    """Last query attends to earlier events and an always-visible NULL."""
    gp, gn, bias = weights
    if uniform:
        gp = gn = 0
    null = 0 if uniform else 3.0
    p, dp = head(gp, q, events, 1, null)
    n, dn = head(gn, q, events, -1, null)
    value = 10 * (p - n)
    return (-value, bias, value), (10*dp, -10*dn)


def classify(logits):
    negative, unknown, positive = logits
    if unknown >= max(negative, positive) or negative == positive:
        return 0
    return 1 if positive > negative else -1


def probabilities(logits):
    peak = max(logits)
    e = [exp(x - peak) for x in logits]
    return [v/sum(e) for v in e]


def loss_gradient(weights, query, events, label):
    logits, (dp, dn) = read(weights, query, events)
    p = probabilities(logits)
    slope = (p[2] - p[0]) - label
    return -log(p[label+1]), (slope*dp, slope*dn, p[1] - (label == 0))


def fit(train, seed):
    rng = Random(seed)
    weights = [rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0.1]
    for _ in range(50):
        # Full-batch updates. No stopping rule uses the held-out assignments.
        grads = [loss_gradient(weights, *row[3:])[1] for row in train]
        weights = [x - 2*sum(g)/len(train) for x, g in zip(weights, zip(*grads))]
    return tuple(round(x * SCALE) for x in weights)


def compare_gradients(train):
    w = [0.3, -0.5, 0.7]
    for row in train:
        actual = loss_gradient(w, *row[3:])[1]
        for i, g in enumerate(actual):
            x = w[i]
            w[i] = x + 1e-5
            plus = loss_gradient(w, *row[3:])[0]
            w[i] = x - 1e-5
            minus = loss_gradient(w, *row[3:])[0]
            w[i] = x
            require(abs((plus-minus)/2e-5 - g) < 1e-8, "attention derivative")


def majority(events):
    count = sum(1 if x > 0 else -1 for x in events if x)
    return (count > 0) - (count < 0)


def smoothed(prediction):
    # The rule baselines have no fitted probabilistic interpretation.
    return [0.99 if label == prediction else 0.005 for label in LABELS]


def experiment():
    train, test = list(examples(False)), list(examples(True))
    require((len(train), len(test)) == (160, 1920), "unexpected split size")
    for column in (0, 1):
        require({r[column] for r in train}.isdisjoint(r[column] for r in test), "split leakage")
    require(len(set((q, events) for _, _, _, q, events, _ in test)) == len(test),
            "duplicate query")
    compare_gradients(train)
    for logits in [(0, 0, 0), (-1, 1, 1), (1, 1, -1)]:
        require(classify(logits) == 0, "unknown should win a tie")
    require(read((2, 1, 3), 1, (1, 0)) == read((2, 1, 3), 1, (1,)), "padding leak")
    trials, predictions, cases = {}, [], []
    for seed in SEEDS:
        packed = fit(train, seed)
        w = [v / SCALE for v in packed]
        results = defaultdict(lambda: defaultdict(list))
        for bits, absent, mode, q, e, answer in test:
            logits, _ = read(w, q, e)
            flat, _ = read(w, q, e, uniform=True)
            vote = majority(e)
            lookup = policy(q, e)
            guesses = {
                "lookup": (lookup, smoothed(lookup)),
                "majority": (vote, smoothed(vote)),
                "uniform": (classify(flat), probabilities(flat)),
                "learned": (classify(logits), probabilities(logits)),
            }
            for name, (guess, probs) in guesses.items():
                for group in (mode, "all"):
                    results[name][group].append((int(guess != answer), -log(probs[answer+1])))
            encoded = "".join("+" if b > 0 else "-" for b in bits)
            predictions.append([seed, encoded, absent, mode, q, " ".join(map(str, e)), answer,
                                *(pred for pred, _ in guesses.values())])
            cases.append(((1, *packed, q, *e, *([0] * (4-len(e)))), (*logits, classify(logits))))

        def summary(scores):
            return {"queries": len(scores), "errors": sum(s[0] for s in scores),
                    "log_loss": round(sum(s[1] for s in scores)/len(scores), 7)}

        trials[str(seed)] = {"weights_millionths": packed,
                             "results": {name: {mode: summary(scores) for mode, scores in groups.items()}
                                         for name, groups in results.items()}}
    return trials, predictions, cases


def causal(tokens, cached):
    """One scalar key/value per head and step, with complementary key projections."""
    keys, values, output = [], [], []
    for t, value in enumerate(tokens):
        if cached:
            keys.append(value + sin(t))
            values.append(value)
        else:
            keys = [x + sin(i) for i, x in enumerate(tokens[:t+1])]
            values = list(tokens[:t+1])
        heads = []
        for sign in (1, -1):
            weights = probabilities([sign*value*k for k in keys])
            heads.append(sum(a*b for a, b in zip(weights, values)))
        output.append(tuple(heads))
    return output


def cache_checks():
    sequence = [1, -0.25, 0, 2, -3, 0.75]
    full = causal(sequence, False)
    require(full == causal(sequence, True), "cache mismatch")
    for i in range(1, len(sequence)+1):
        require(full[:i] == causal(sequence[:i] + [100], True)[:i], "future input leak")
    require(all(abs(h-2) < 1e-12 for pair in causal([2, 2, 2], True) for h in pair), "constant V")
    return {"tokens": len(sequence), "heads": 2, "cached_key_evaluations": len(sequence),
            "uncached_key_evaluations": sum(range(1, len(sequence)+1))}


def patches(tokens):
    """Non-overlapping width-two mean projections with a zero pad on the right."""
    values = list(tokens) + [0] * (len(tokens) % 2)
    return [(a+b)/2 for a, b in zip(values[::2], values[1::2])]


def distill_slope(student, teacher, temperature=2.0):
    def prob(logit):
        return 1/(1+exp(-logit/temperature))
    return temperature*(prob(student)-prob(teacher))


def probes(x, y, z):
    values = [x, y, z]
    heads = causal(values, False)
    cached = causal(values, True)
    return (*heads[-1], z+sin(2), heads[1][0], cached[-1][0], *patches(values),
            x + z*tanh(y*x), distill_slope(x, y))


def sensor_student():
    """Distill a two-head teacher to a scalar patch model with a residual adapter."""
    from representation import recording

    def dataset(sessions):
        for session in sessions:
            for a, b, _, clean in recording(session):
                positive, negative = causal([a, b], False)[-1]
                yield patches([a, b])[0], 1.5*(positive+negative), int(clean > 0)

    train, test = list(dataset([0, 1, 2])), list(dataset([3]))
    # Frozen identity and down-projection, one learned up-projection.
    weight = 0.0
    for _ in range(20):
        for value, teacher, _ in train:
            hidden = tanh(value)
            student = value + weight*hidden
            weight -= 0.1 * distill_slope(student, teacher) * hidden

    def nll(output):
        return round(sum(log(1 + exp((1-2*y)*output(x, t))) for x, t, y in test)/len(test), 8)

    require(patches([1, 3, 4]) == [2, 2], "patch stride or padding")
    require(distill_slope(3, 3) == 0 and distill_slope(3, 1) > 0, "distillation gradient")
    require(weight > 0, "adapter did not learn")
    return {"train": len(train), "test": len(test), "adapter_weight": round(weight, 7),
            "teacher_nll": nll(lambda x, t: t), "identity_nll": nll(lambda x, t: x),
            "adapted_nll": nll(lambda x, t: x+weight*tanh(x))}
