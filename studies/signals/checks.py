"""Four-reading examples, independent checks and two external data fixtures."""

import cmath
import math
from itertools import product
from statistics import fmean, pvariance

import evaluation as ev
import stream as st
import temporal as ts


def project(s):
    """Shared contract for the five implementations. See README for each column."""
    a, b, c, d = s
    _, variance, covariance = st.moments(zip(s, range(4)))
    low, high = list(st.extrema(s, 3))[-1]
    masked = st.encode([None if x == 7 else x for x in s], [0, 7])
    training = s[:3] if len(set(s[:3])) > 1 else [0, 7]
    _, _, past, diff = list(st.lags([(0, t, x) for t, x in enumerate(s)], 2))[-1]
    fit, _ = next(ev.grouped("AABB"))
    _, estimate = next(ev.nested(s, "ABCD"))
    pairs = [(score/7, i % 2) for i, score in enumerate(s)]
    tn, _, _, tp = ev.confusion(pairs, 0.5)
    _, _, ap, auc = ev.curves(pairs)
    return {
        "welford": variance,
        "compensated_sum": st.compensated([1e18, *s, -1e18]),
        "median_mad": st.median_mad(s)[1],
        "rolling_extrema": high-low,
        "covariance": covariance,
        "histograms": st.histogram(s, 8)[a],
        "sketches": st.frequency(s, a),
        "missingness": sum(mask for _, mask in masked),
        "one_hot": st.one_hot(a, range(8))[b],
        "scaling": st.encode([d], training)[0][0],
        "lags": past[0]+2*past[1],
        "differences": diff,
        "fft": abs(st.fft(s)[1])**2,
        "wavelets": st.haar(s)[1],
        "filter_banks": st.bank(s)[1][-1],
        "grouped_folds": fmean(s[i] for i in fit),
        "nested_folds": estimate,
        "rolling_origin": fmean(abs(x[-1]-y) for x, y in ev.rolling(s, 2)),
        "bootstrap": ev.bootstrap(s[:2]),
        "permutation": ev.permutation(s),
        "confusion": tn+tp,
        "precision_recall": ap,
        "roc": auc,
        "calibration_curve": sum(n*abs(x-y) for n, x, y in ev.calibration(pairs, 2))/4,
        "conformal": ev.interval(s[:3], d, 0.5)[1],
        "ar": ts.ar(s),
        "arima": ts.arima(s),
        "holt_winters": ts.holt_winters(s, 2),
        "kalman": ts.kalman(s),
        "particle_filter": ts.posterior(s[:3], d)[0],
        "hmm": ts.hmm([x >= 4 for x in s]),
        "change_points": ts.change(s),
        "dtw": ts.dtw(s[:3], s[1:]),
    }


# NOAA GML, Mauna Loa monthly means in ppm, Jan 2016–Dec 2021.
# Source, selection and attribution in README. Preserve attribution when reusing.
CO2 = (
    402.73, 404.25, 405.06, 407.60, 407.90, 406.99, 404.59, 402.45, 401.23, 401.79, 403.72, 404.64,
    406.36, 406.66, 407.54, 409.22, 409.89, 409.08, 407.33, 405.32, 403.57, 403.82, 405.31, 407.00,
    408.15, 408.52, 409.59, 410.45, 411.44, 410.99, 408.90, 407.16, 405.71, 406.19, 408.21, 409.27,
    411.03, 411.96, 412.18, 413.54, 414.86, 414.15, 411.96, 410.17, 408.76, 408.74, 410.47, 411.97,
    413.59, 414.32, 414.72, 416.42, 417.28, 416.58, 414.58, 412.75, 411.50, 411.49, 413.10, 414.23,
    415.49, 416.72, 417.61, 419.01, 419.09, 418.93, 416.90, 414.42, 413.26, 413.90, 414.97, 416.67,
)


def forecasts():
    methods = {
        "persistence": lambda x: x[-1],
        "seasonal_naive": lambda x: x[-12],
        "ar": ts.ar,
        "arima": ts.arima,
        "holt_winters": lambda x: ts.holt_winters(x, 12),
        "kalman": ts.kalman,
        "particle_filter": ts.particle_filter,
    }
    return {name: fmean(abs(fn(x)-y) for x, y in ev.rolling(CO2, 48))
            for name, fn in methods.items()}


def check(condition, name):
    if not condition:
        raise ValueError(name)


def stream_tests():
    x = [1e9+v for v in (1, 3, 3, 4, 5, 90)]
    y = [3, 4, 2, 1, 9, -1]
    mean, var, cov = st.moments(zip(x, y))
    direct = fmean((a-fmean(x))*(b-fmean(y)) for a, b in zip(x, y))
    check(abs(mean-fmean(x)) < 1e-6 and abs(var-pvariance(x)) < 1e-5 and
          abs(cov-direct) < 1e-6, "offset two-pass statistics")
    check(fmean(a*a for a in x)-fmean(x)**2 != pvariance(x), "cancellation control")
    z = [1, 1e18, 3, -1e18, 7]
    check(st.compensated(z) == math.fsum(z) == 11, "loss of low bits")
    check(st.median_mad(x) == (1e9+3.5, 1) and mean > 1e9+10, "robust summary")
    for k in range(1, 7):
        windows = [y[i:i+k] for i in range(7-k)]
        check(list(st.extrema(y, k)) == [(min(w), max(w)) for w in windows], "extrema")
    check(st.histogram([0, 0.999, 1, 2.1, 2.9], 3) == [2, 1, 2], "bin edges")
    check(st.frequency([0, 0, 1, 3], 0) == 3, "count-min collision overcounts by one")
    check(st.encode([None, 20], [2, None, 6]) == [(0.5, 1), (4.5, 0)], "train-only fit")
    check(st.one_hot("a", "cab") == [0, 1, 0], "category ordering")
    records = [("A", 0, 3), ("B", 0, -1), ("A", 1, 6), ("A", 2, 900), ("B", 1, 1)]
    check(list(st.lags(records, 2)) == [("A", 2, (3, 6), 3)], "entity or target leakage")
    signal = CO2[:16]
    direct = [sum(x*cmath.exp(-2j*math.pi*i*k/16) for i, x in enumerate(signal))
              for k in range(16)]
    check(max(abs(u-v) for u, v in zip(direct, st.fft(signal))) < 1e-9, "direct DFT")
    energy = sum(x*x for x in signal)
    check(abs(sum(v*v for v in st.haar(signal))-energy) < 1e-8, "Haar energy")
    low, high = st.bank(signal)
    inverse = [z/math.sqrt(2) for u, v in zip(low, high) for z in (u+v, u-v)]
    check(max(abs(x-y) for x, y in zip(signal, inverse)) < 1e-10, "bank inversion")


def evaluation_tests():
    groups = "aabbccdd"
    splits = list(ev.grouped(groups))
    check(sorted(i for _, test in splits for i in test) == list(range(8)), "group coverage")
    for fit, test in splits:
        check(all(groups[i] != groups[j] for i in fit for j in test), "group overlap")
    check(next(ev.nested([0, 0, 1, 1, 2, 2, 3, 3], groups)) ==
          next(ev.nested([900, 900, 1, 1, 2, 2, 3, 3], groups)) == ([0, 1], 2),
          "outer labels influenced model selection")
    check(list(ev.rolling("abcd", 2)) == [("ab", "c"), ("abc", "d")], "future leakage")
    check(ev.bootstrap([1, 3, 5, 7]) == 1.25, "bootstrap variance")
    check(ev.permutation([1, 2, 3, 4]) == 2/6 and ev.permutation([2]*4) == 1, "ties")
    pairs = [(0.125, 1)] + [(0.125, 0)]*7
    check(ev.curves(pairs)[2:] == (0.125, 0.5), "tied imbalanced sample")
    _, _, ap, auc = ev.curves([(4, 1), (3, 0), (2, 1), (1, 0)])
    check(math.isclose(ap, 5/6) and auc == 0.75, "nontrivial precision and rank wins")
    check(ev.calibration(pairs, 4) == [(8, 0.125, 0.125)], "perfect calibration")
    check(ev.calibration([(1, 0), (0, 1)], 2) == [(1, 0, 1), (1, 1, 0)], "bad calibration")
    # Fawcett (2006), Fig. 3. Only the ordering matters at the sixth rank.
    ranked = list(zip(range(20, 0, -1), map(int, "11011100101010001010")))
    check(ev.confusion(ranked, 15) == (9, 1, 5, 5), "top six confusion matrix")
    check(ev.curves(ranked)[1][6] == (0.1, 0.5), "published operating point")
    check(max(sum(ev.confusion(ranked, t)[::3]) for t in range(1, 22)) == 14,
          "published maximum accuracy")
    # All four possible held-out ranks, with no ties and a fixed zero predictor.
    hits = 0
    for i in range(4):
        residuals = [j for j in range(4) if j != i]
        lo, hi = ev.interval(residuals, 0, 0.25)
        hits += lo <= i <= hi
    check(hits == 3, "conformal finite rank")


def time_tests():
    check(ts.ar([2, 5, 11, 23]) == 47 and ts.ar([2, 2, 2, 3]) == 7/3, "AR fit")
    check(ts.arima([0, 1, 1, 1]) == 1.125, "innovation impulse response")
    check(ts.holt_winters([1, 4, 1, 4, 1], 2) == 4, "stationary seasonal signal")
    check(math.isclose(ts.kalman([0, 3, 6]), 4.5), "Kalman gains 2/3 then 5/8")
    check(math.isclose(ts.posterior([0, 1], 0)[0], 1/3), "Cauchy reweight")
    check(abs(ts.particle_filter([10, 10, 10])-10) < 0.3, "stationary particle mean")
    bits = (0, 1, 0, 1, 1)
    mass = [0, 0]
    for states in product((0, 1), repeat=len(bits)):
        matches = sum(x == y for x, y in zip(bits, states))
        stays = sum(x == y for x, y in zip(states, states[1:]))
        mass[states[-1]] += 3**(matches+stays)
    check(math.isclose(ts.hmm(bits), mass[1]/sum(mass)), "enumerated HMM paths")
    check(ts.change([1, 0, 0, 9, 8]) == 3 and ts.change([1, 1, 1]) == 1, "step and tie")
    check(ts.dtw([0, 1, 1, 2], [0, 0, 1, 2]) == 0 and
          ts.dtw([0, 1, 2], [1]) == 2, "stretch and fixed endpoint")


def rejection_tests():
    invalid = [
        lambda: st.moments([]), lambda: list(st.extrema([], 0)), lambda: st.histogram([3], 3),
        lambda: st.one_hot(1, [0]), lambda: st.encode([1], [2, 2]),
        lambda: list(st.lags([(0, 0, 1)]*2, 2)), lambda: st.fft([0]*3), lambda: st.bank([1]),
        lambda: list(ev.grouped("aaa")), lambda: list(ev.nested([0, 1], "ab")),
        lambda: list(ev.rolling([1], 1)), lambda: ev.bootstrap([]), lambda: ev.permutation([1]),
        lambda: ev.confusion([(1, 2)], 0), lambda: ev.curves([(1, 0)]),
        lambda: ev.calibration([(2, 1)], 1), lambda: ev.interval([1], 0, 0.05),
        lambda: ts.ar([1]), lambda: ts.arima([0, 1], 1), lambda: ts.holt_winters([1, 2], 2),
        lambda: ts.kalman([]), lambda: ts.particle_filter([], 0), lambda: ts.hmm([2]),
        lambda: ts.change([1]), lambda: ts.dtw([], [1]),
    ]
    for i, action in enumerate(invalid):
        try:
            action()
        except ValueError:
            continue
        raise ValueError(f"accepted invalid example {i}")
