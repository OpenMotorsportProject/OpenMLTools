"""Small floating-point summaries and causal features. Inputs are finite readings."""

from cmath import exp
from collections import deque
from math import floor, pi, sqrt
from statistics import median


def moments(pairs):
    """Online population variance of x and population covariance of x with y."""
    mx = my = m2 = cross = 0.0
    n = 0
    for x, y in pairs:
        n += 1
        dx = x - mx
        mx += dx / n
        my += (y - my) / n
        m2 += dx * (x - mx)
        cross += dx * (y - my)
    if not n:
        raise ValueError("at least one pair required")
    return mx, m2 / n, cross / n


def compensated(samples):
    """Neumaier summation with a correction for either ordering of magnitudes."""
    total = correction = 0.0
    for x in samples:
        new = total + x
        if abs(total) >= abs(x):
            correction += (total - new) + x
        else:
            correction += (x - new) + total
        total = new
    return total + correction


def median_mad(samples):
    center = median(samples)
    return center, median(abs(x - center) for x in samples)


def extrema(samples, width):
    """Two monotone deques. Only complete trailing windows produce outputs."""
    if width < 1:
        raise ValueError("nonpositive window")
    lo, hi = deque(), deque()
    for i, x in enumerate(samples):
        for q, sign in ((lo, 1), (hi, -1)):
            while q and q[0][0] <= i-width:
                q.popleft()
            while q and sign*q[-1][1] >= sign*x:
                q.pop()
            q.append((i, x))
        if i+1 >= width:
            yield lo[0][1], hi[0][1]


def histogram(samples, bins):
    """Unit bins on [0, bins), indexed by floor."""
    if bins <= 0:
        raise ValueError("positive bin count required")
    counts = [0] * bins
    for x in samples:
        if not 0 <= x < bins:
            raise ValueError("reading outside histogram")
        counts[floor(x)] += 1
    return counts


def frequency(samples, query):
    """Two-row count-min sketch with tiny deterministic hashes for illustration."""
    counts = [[0]*3, [0]*3]
    for x in samples:
        counts[0][x % 3] += 1
        counts[1][(x // 3) % 3] += 1
    return min(counts[0][query % 3], counts[1][(query // 3) % 3])


def one_hot(category, vocabulary):
    if len(set(vocabulary)) != len(vocabulary) or category not in vocabulary:
        raise ValueError("expected a unique vocabulary and known category")
    return [int(category == slot) for slot in vocabulary]


def encode(readings, training):
    """Impute with the training mean, scale by its training range, retain a mask."""
    valid = [x for x in training if x is not None]
    if not valid or min(valid) == max(valid):
        raise ValueError("training range is undefined or zero")
    mean = sum(valid) / len(valid)
    return [(((mean if x is None else x)-min(valid)) / (max(valid)-min(valid)),
             int(x is None)) for x in readings]


def lags(records, width):
    """Produce past values and the last backward difference before each target."""
    if width < 2:
        raise ValueError("need two previous samples for a backward difference")
    history = {}
    for entity, t, x in records:
        q = history.setdefault(entity, deque(maxlen=width))
        if q and t <= q[-1][0]:
            raise ValueError("timestamps must increase within each entity")
        if len(q) == width:
            yield entity, t, tuple(v for _, v in q), q[-1][1]-q[-2][1]
        q.append((t, x))


def fft(samples):
    """Radix-2 FFT, negative sign, forward transform with no normalization."""
    n = len(samples)
    if not n or n & (n-1):
        raise ValueError("nonempty power of two required")
    if n == 1:
        return [complex(samples[0])]
    even, odd = fft(samples[::2]), fft(samples[1::2])
    twisted = [exp(-2j*pi*k/n) * value for k, value in enumerate(odd)]
    return [a + sign*b for sign in (1, -1) for a, b in zip(even, twisted)]


def bank(samples):
    """Orthonormal two-channel Haar analysis with decimation by two."""
    if not samples or len(samples) % 2:
        raise ValueError("even nonzero length required")
    pairs = list(zip(samples[::2], samples[1::2]))
    return ([(a+b)/sqrt(2) for a, b in pairs], [(a-b)/sqrt(2) for a, b in pairs])


def haar(samples):
    if not samples:
        raise ValueError("empty signal")
    detail = []
    while len(samples) > 1:
        samples, high = bank(samples)
        detail = high + detail
    return list(samples) + detail
