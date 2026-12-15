"""Resampling and scoring with explicit conventions for groups, ties and ranks."""

from itertools import combinations, product
from math import ceil, isfinite
from statistics import fmean, pvariance


def grouped(groups):
    """Leave out all observations of one group, in first-seen group order."""
    if len(set(groups)) < 2:
        raise ValueError("need distinct groups")
    for g in dict.fromkeys(groups):
        yield ([i for i, other in enumerate(groups) if other != g],
               [i for i, other in enumerate(groups) if other == g])


def nested(values, groups):
    """Choose the fitted mean or fixed zero using inner absolute errors."""
    if len(values) != len(groups) or len(set(groups)) < 3:
        raise ValueError("at least three aligned groups required")
    for train, test in grouped(groups):
        losses = [0, 0]
        for fit, validate in grouped([groups[i] for i in train]):
            mean = fmean(values[train[i]] for i in fit)
            for j in validate:
                value = values[train[j]]
                losses[0] += abs(value)
                losses[1] += abs(value-mean)
        estimate = fmean(values[i] for i in train) if losses[1] < losses[0] else 0
        yield test, estimate


def rolling(series, start):
    if not 0 < start < len(series):
        raise ValueError("invalid first forecast origin")
    for i in range(start, len(series)):
        yield series[:i], series[i]


def bootstrap(values):
    """Exact variance of the empirical bootstrap distribution of the mean."""
    if not 1 <= len(values) <= 6:
        raise ValueError("exhaustive resampling restricted to 1–6 observations")
    return pvariance(fmean(r) for r in product(values, repeat=len(values)))


def permutation(values):
    """Two-sided exact randomization p for equal-sized group means."""
    n = len(values)
    if not 2 <= n <= 12 or n % 2:
        raise ValueError("need two equal groups of 1–6 observations")
    total, half = sum(values), n//2
    observed = abs(2*sum(values[:half]) - total)
    ranks = [abs(2*sum(group)-total) for group in combinations(values, half)]
    return sum(v >= observed for v in ranks) / len(ranks)


def confusion(pairs, threshold):
    counts = [0]*4
    for score, label in pairs:
        if label not in (0, 1) or not isfinite(score):
            raise ValueError("binary label and finite score required")
        counts[2*label + int(score >= threshold)] += 1
    return tuple(counts)  # TN, FP, FN, TP


def curves(pairs):
    """Return PR and ROC points, average precision and trapezoidal ROC area."""
    if any(label not in (0, 1) or not isfinite(score) for score, label in pairs):
        raise ValueError("binary labels and finite scores required")
    p = sum(label for _, label in pairs)
    n = len(pairs)-p
    if not n or not p:
        raise ValueError("both classes required")
    pr, roc = [(0.0, 1.0)], [(0.0, 0.0)]
    ap = auc = 0.0
    for threshold in sorted({s for s, _ in pairs}, reverse=True):
        _, fp, _, tp = confusion(pairs, threshold)
        precision, recall, fpr = tp/(tp+fp), tp/p, fp/n
        ap += (recall-pr[-1][0])*precision
        auc += (fpr-roc[-1][0])*(recall+roc[-1][1])/2
        pr.append((recall, precision))
        roc.append((fpr, recall))
    return pr, roc, ap, auc


def calibration(pairs, bins):
    if not pairs or bins < 1:
        raise ValueError("nonempty calibration sample and positive bin count required")
    buckets = [[] for _ in range(bins)]
    for score, label in pairs:
        if not 0 <= score <= 1 or label not in (0, 1):
            raise ValueError("expected probability and binary label")
        buckets[min(int(score*bins), bins-1)].append((score, label))
    return [(len(b), fmean(x for x, _ in b), fmean(y for _, y in b))
            for b in buckets if b]


def interval(residuals, estimate, alpha):
    """Finite split-conformal interval, with a model fixed before calibration."""
    if not 0 < alpha < 1 or not residuals:
        raise ValueError("invalid calibration sample or alpha")
    k = ceil((len(residuals)+1)*(1-alpha))
    if k > len(residuals):
        raise ValueError("not enough calibration rows for a finite interval")
    radius = sorted(map(abs, residuals))[k-1]
    return estimate-radius, estimate+radius
