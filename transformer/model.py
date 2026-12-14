"""One sparse transformer block. Only the final (query) token is read out."""

from itertools import permutations, product
from math import exp, log1p
from random import Random

CHANNELS = range(4)
SCALE = 1_000_000
EPOCHS = 200


def examples(held_out, *, all_orders=False):
    """Keep all permutations and queries for one assignment on the same side."""
    for bits in product((-1, 1), repeat=4):
        if bits.count(1) % 2 != int(held_out):
            continue
        # The block is permutation-invariant, so train once per assignment.
        orders = permutations(CHANNELS) if held_out or all_orders else [CHANNELS]
        for order in orders:
            events = tuple((i, bits[i]) for i in order)
            for q in CHANNELS:
                yield q, events, bits[q]


def forward(w, q, events):
    """Return logit and the intermediates needed for backpropagation."""
    # Fixed one-hot keys reduce scaled dot products to indexed reads.
    scores = [w[4*q + k] / 2 for k, _ in events]
    peak = max(scores)
    unscaled = [exp(s - peak) for s in scores]
    denom = sum(unscaled)
    alpha = [a / denom for a in unscaled]
    context = sum(a * v for a, (_, v) in zip(alpha, events))

    # Last coordinate of the query embedding has a learned residual.
    z = context + w[16 + q]
    logit = z
    for j in (20, 26):
        hidden = max(0.0, w[j + q] + w[j + 4] * z)
        logit += w[j + 5] * hidden
    return logit, alpha, context, z


def predict(w, q, events):
    return forward(w, q, events)[0]


def loss_gradient(w, q, events, label):
    logit, alpha, context, z = forward(w, q, events)
    g = [0.0] * len(w)
    # Logistic loss with signed labels. Backpropagate through both residuals.
    dlogit = -label / (1 + exp(label * logit))
    dz = dlogit
    for j in (20, 26):
        pre = w[j + q] + w[j + 4] * z
        if pre > 0:
            g[j + 5] = dlogit * pre
            g[j + q] = dlogit * w[j + 5]
            g[j + 4] = g[j + q] * z
            dz += g[j + q] * w[j + 4]
    g[16 + q] = dz
    for a, (k, value) in zip(alpha, events):
        g[4*q + k] = dz * a * (value - context) / 2
    return log1p(exp(-label * logit)), g


def initial():
    rng = Random(17)
    return [rng.uniform(-0.4, 0.4) for _ in range(32)]


def train():
    """Fixed order and step count. No holdout inputs or early stopping."""
    w = initial()
    train_set = list(examples(held_out=False))
    for _ in range(EPOCHS):
        for row in train_set:
            _, grad = loss_gradient(w, *row)
            w = [x - 0.05 * dx for x, dx in zip(w, grad)]
    return [round(x * SCALE) for x in w]
