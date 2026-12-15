"""Small forecast, inference, segmentation and alignment examples."""

from math import inf
from random import Random
from statistics import fmean


def ar(s):
    """Fit AR(1) with intercept to consecutive pairs. Predict one point."""
    if len(s) < 3:
        raise ValueError("need two transitions")
    x, y = s[:-1], s[1:]
    mx, my = fmean(x), fmean(y)
    xx = sum((a-mx)**2 for a in x)
    # A constant predictor cannot identify a slope. Use the intercept alone.
    slope = sum((a-mx)*(b-my) for a, b in zip(x, y))/xx if xx else 0.0
    return my + slope*(s[-1]-mx)


def arima(s, theta=0.5):
    """ARIMA(0,1,1) with fixed MA coefficient and zero initial innovation."""
    if len(s) < 2 or abs(theta) >= 1:
        raise ValueError("need differences and an invertible MA")
    residual = 0.0
    for a, b in zip(s, s[1:]):
        residual = b-a-theta*residual
    return s[-1]+theta*residual


def holt_winters(s, m):
    """Additive seasonality. Fix all three gains at one half."""
    if m < 2 or len(s) < 2*m:
        raise ValueError("need two seasons")
    level, trend = fmean(s[:m]), 0.0
    season = [x-level for x in s[:m]]
    for i, x in enumerate(s[m:]):
        k = i % m
        old = level
        level = (x-season[k]+old+trend)/2
        trend = (level-old+trend)/2
        season[k] = (x-level+season[k])/2
    return level+trend+season[len(s) % m]


def kalman(s):
    """Random-walk state and direct observation. Q = R = P0 = 1."""
    if not s:
        raise ValueError("need an initial state")
    state, p = s[0], 1.0
    for y in s[1:]:
        prior = p+1
        gain = prior/(prior+1)
        state += gain*(y-state)
        p = (1-gain)*prior
    return state


def posterior(particles, y):
    """Condition an equally weighted population on a unit-scale Cauchy reading."""
    if not particles:
        raise ValueError("empty particle population")
    weights = [1/(1+(x-y)**2) for x in particles]
    return sum(x*w for x, w in zip(particles, weights))/sum(weights), weights


def particle_filter(s, n=128, seed=19):
    """Bootstrap filter. Resample, diffuse, reweight at each observation."""
    if not s or n < 1:
        raise ValueError("need observations and particles")
    rng = Random(seed)
    points = [s[0]]*n
    estimate, weights = posterior(points, s[0])
    for y in s[1:]:
        ancestors = rng.choices(points, weights=weights, k=n)
        points = [x+rng.gauss(0, 1) for x in ancestors]
        estimate, weights = posterior(points, y)
    return estimate


def hmm(observations):
    """Two hidden states. Probability of staying and of a matching bit are 3/4."""
    high = 0.5
    for bit in observations:
        if bit not in (0, 1):
            raise ValueError("nonbinary observation")
        prior = 0.25+0.5*high
        yes = prior*(3 if bit else 1)
        no = (1-prior)*(1 if bit else 3)
        high = yes/(yes+no)
    return high


def change(s):
    """Find one least-squares change via between-segment sums of squares."""
    n = len(s)
    if n < 2:
        raise ValueError("need two nonempty segments")
    best, split = -inf, None
    total, left = sum(s), 0
    for k, x in enumerate(s[:-1], 1):
        left += x
        score = (n*left-k*total)**2/(k*(n-k))
        if score > best:
            best, split = score, k
    return split


def dtw(x, y):
    """Absolute local cost. Both endpoints fixed, no warping band."""
    if not x or not y:
        raise ValueError("need two nonempty series")
    costs = [0]+[inf]*len(y)
    for a in x:
        row = [inf]
        for j, b in enumerate(y):
            row.append(abs(a-b)+min(row[-1], costs[j], costs[j+1]))
        costs = row
    return costs[-1]
