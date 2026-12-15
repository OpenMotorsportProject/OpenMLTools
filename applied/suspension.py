"""Identify the free response of one simulated suspension mode from two channels."""

from math import cos, cosh, exp, isfinite, sin, sinh, sqrt
from pathlib import Path
from random import Random
from statistics import fmean
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studies.classical.algebra import dot, factor, near, rejects, require, solve

DT = 0.005  # seconds
TRAIN = (0.040, 0.0)  # vertical displacement (m), velocity (m/s)
TEST = (-0.020, 0.20)
STEPS = 400
MARGIN = 8


def reference(t, initial):
    """Exact free motion for x'' + 4 x' + 64 x = 0."""
    x, v = initial
    w = sqrt(60)
    c, s = exp(-2*t)*cos(w*t), exp(-2*t)*sin(w*t)/w
    return x*c + (v+2*x)*s, v*c - (2*v+64*x)*s


def telemetry(noisy):
    rng = Random(19)
    for i in range(STEPS+1):
        x, v = reference(i*DT, TRAIN)
        if noisy:
            x += rng.uniform(-0.0001, 0.0001)
            v += rng.uniform(-0.005, 0.005)
        yield x, v


def library(x, v):
    return 1, x, v, x*x, x*v, v*v


def identify(samples, span, threshold=0.05):
    """Estimate acceleration, then prune and refit. Return SI coefficients and targets."""
    require(type(span) is int and 1 <= span <= MARGIN, "invalid difference span")
    require(isfinite(threshold) and threshold >= 0, "invalid threshold")
    require(len(samples) == STEPS+1 and all(len(row) == 2 and all(map(isfinite, row))
                                          for row in samples), "expected 401 finite pairs")
    centers = range(MARGIN, len(samples)-MARGIN)
    a = [(samples[i+span][1]-samples[i-span][1])/(2*span*DT) for i in centers]
    raw = list(zip(*(library(*samples[i]) for i in centers)))
    scales = [sqrt(fmean(t*t for t in col)) for col in raw]
    require(min(scales) > 0, "unexcited mode")
    columns = [[t/rms for t in col] for col, rms in zip(raw, scales)]
    active = list(range(len(columns)))
    while active:  # Each refit removes at least one term.
        design = [columns[i] for i in active]
        gram = [[dot(u, v) for v in design] for u in design]
        weights = solve(factor(gram), [dot(col, a) for col in design])
        keep = [i for i, w in zip(active, weights) if abs(w) >= threshold]
        if keep == active:
            coeff = [0.0]*len(columns)
            for i, w in zip(active, weights):
                coeff[i] = w/scales[i]
            return coeff, a
        active = keep
    raise ValueError("threshold removed every term")


def roll_out(coeff):
    """Explicit RK4 from the held-out initial condition. No feedback of test values."""
    def rhs(x, v):
        return v, dot(coeff, library(x, v))

    x, v = TEST
    for _ in range(STEPS):
        a, b = rhs(x, v)
        c, d = rhs(x+DT*a/2, v+DT*b/2)
        e, f = rhs(x+DT*c/2, v+DT*d/2)
        g, h = rhs(x+DT*e, v+DT*f)
        x += DT*(a+2*c+2*e+g)/6
        v += DT*(b+2*d+2*f+h)/6
        yield x


def rmse(predicted, truth):
    require(len(predicted) == len(truth) > 0, "length mismatch")
    return sqrt(fmean((p-t)**2 for p, t in zip(predicted, truth)))


def check(verbose=False):
    exact = [reference(i*DT, TEST)[0] for i in range(1, STEPS+1)]
    baseline = 1000*rmse([0.0]*STEPS, exact)
    near(baseline, 6.209443, 1e-7)
    near(rmse([1, 2], [4, 6]), sqrt(12.5))
    require(rmse(list(roll_out([0, -64, -4, 0, 0, 0])), exact) < 1e-9, "integration error")
    truth = [-64*x-4*v for x, v in list(telemetry(False))[MARGIN:-MARGIN]]
    errors = []
    lines = ["Training     span   x (1/s²)    v (1/s)    accel RMSE (m/s²)   test RMSE (mm)"]
    for noisy in (False, True):
        samples = list(telemetry(noisy))
        for span in (1, 4, 8):
            coeff, targets = identify(samples, span)
            bias, spring, damper, xx, xv, vv = coeff
            require(bias == xx == xv == vv == 0, "spurious term")
            require(abs(spring+64) < 1 and abs(damper+4) < 0.13, "mode mismatch")
            if not noisy:
                # Difference the exact velocity at times ±h relative to each center.
                h = span*DT
                z = sqrt(60)*h
                gain = cosh(2*h)*sin(z)/z
                near(spring, -64*gain, 1e-12)
                near(damper, -2*gain - sinh(2*h)*cos(z)/h, 1e-12)
            acc = rmse(targets, truth)
            test = 1000*rmse(list(roll_out(coeff)), exact)
            require(test < baseline/20, "poor held-out displacement")
            errors.append((acc, test))
            name = "noisy" if noisy else "clean"
            lines.append(f"{name:<10} {span:>6}  {spring:>9.4f} {damper:>10.4f}"
                         f"  {acc:>18.6f} {test:>16.6f}")
    require(errors[0][0] < errors[1][0] < errors[2][0], "clean derivative bias")
    require(errors[3][0] > errors[4][0] > errors[5][0], "noise sensitivity")
    require(errors[5][1] > errors[3][1], "expected a forecast trade-off")
    for (_, test), recorded in zip(errors, (0.003083, 0.049559, 0.201377,
                                             0.048817, 0.063891, 0.186863)):
        near(test, recorded, 5.1e-7)
    samples = list(telemetry(True))
    dense, _ = identify(samples, 1, 0)
    require(all(dense), "dense control lost terms")
    dense_error = 1000*rmse(list(roll_out(dense)), exact)
    near(dense_error, 0.290057, 5.1e-7)
    require(dense_error > errors[3][1], "dense control")
    rejects(identify, [(0.0, 0.0)]*(STEPS+1), 1)
    rejects(identify, samples, 0)
    rejects(identify, samples, 9)
    rejects(identify, samples[:-1], 1)
    rejects(identify, [(float("nan"), 0.0)]+samples[1:], 1)
    rejects(identify, samples, 1, 10)
    lines.append(f"Noisy span 1, all six terms {dense_error:.6f} mm. Equilibrium {baseline:.6f} mm.")
    if verbose:
        return "\n".join(lines)
    return (f"Suspension   6 fits, noisy span 1 test RMSE {errors[3][1]:.6f} mm"
            f" vs {dense_error:.6f} mm dense and {baseline:.6f} mm equilibrium")


if __name__ == "__main__":
    print(check(verbose=True))
