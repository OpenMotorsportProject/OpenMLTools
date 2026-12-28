"""Two combustion surrogate studies and one independent measured phasing check."""
import argparse
import csv
from dataclasses import replace
import hashlib
import io
import math
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from applied.math_tools import qr_fit
from engine_physics import cycle
from engine_physics.ml.burn.model import dot, fit, solve, factor, gaussian


HERE = Path(__file__).resolve().parent
DATA_SHA = "297efd3a3e56330541184661b3bbff3ab9f37a5d0d427dc98a082b4065c6c11e"
TIMINGS = (-34, -30, -26, -22, -18, -14, -10, -6)
SPEEDS = (1500, 2000, 2500, 3000, 3500, 4000, 4500)
MIXTURES = (1.0, 1.2, 1.4, 1.6)


def close(value, expected, tol=1e-8):
    if not math.isclose(value, expected, abs_tol=tol, rel_tol=tol):
        raise AssertionError(f"expected {expected}, got {value}")


def rmse(x, y):
    return math.sqrt(math.fsum((a-b)**2 for a, b in zip(x, y, strict=True)) / len(x))


def advance(p, q, a, b):
    """Pressure form of the cycle energy equation, with a, b in m³ and q in J."""
    if min(p, a, b) <= 0 or not all(map(math.isfinite, (p, q, a, b))):
        raise ValueError("invalid pressure step")
    result = (a*p + q) / b
    if not math.isfinite(result) or result <= 0:
        raise ValueError("nonpositive or nonfinite pressure")
    return result


def integrate(volume, gamma, p0, heat):
    """Initial pressure and geometry alone suffice if each step heat is known."""
    pressure = [p0]
    for v, w, q in zip(volume[:-1], volume[1:], heat, strict=True):
        d = (w-v)/2
        pressure.append(advance(pressure[-1], q, v/(gamma-1)-d, w/(gamma-1)+d))
    return pressure


def gross_imep(volume, pressure, swept):
    work = math.fsum((p+r)*(w-v)/2 for p, r, v, w in
                     zip(pressure[:-1], pressure[1:], volume[:-1], volume[1:], strict=True))
    return work / swept


def conserve(heat, total):
    """Enforce the nonnegative heat-in convention of this synthetic cycle."""
    if not math.isfinite(total) or total <= 0 or not all(map(math.isfinite, heat)):
        raise ValueError("need finite heat and a positive target budget")
    clipped = [max(q, 0.0) for q in heat]
    positive = math.fsum(clipped)
    if positive == 0:
        raise ValueError("predicted no positive heat")
    return tuple(q*total/positive for q in clipped)


def timing_study(test=-22):
    """Leave an entire ignition timing out. The first cycle supplies fixed geometry."""
    if test not in TIMINGS:
        raise ValueError("unknown spark timing")
    spec = cycle.Spec(bore_m=0.072, stroke_m=0.0552, compression_ratio=11.5,
                      cylinders=3, rpm=8000, steps_per_stroke=180)

    def trace(sa):
        return cycle.simulate(replace(spec, burn_start_deg=sa+8))

    train = [sa for sa in TIMINGS if sa != test]
    runs = [trace(sa) for sa in train]
    volume = [p.volume_m3 for p in runs[0].trace]
    p0 = runs[0].trace[0].pressure_pa
    budget = runs[0].released_j
    x = [(angle/8,) for angle in train]
    pressures = [[p.pressure_pa for p in case.trace] for case in runs]
    heats = [[p.step_heat_j for p in case.trace[1:]] for case in runs]
    direct = fit(x, pressures, 1e-4, network=True)((test/8,))
    heat = fit(x, heats, 1e-4, network=True)((test/8,))
    raw = integrate(volume, spec.gamma, p0, heat)
    adjusted = conserve(heat, budget)
    corrected = integrate(volume, spec.gamma, p0, adjusted)
    nearest = pressures[min(range(len(train)), key=lambda i: abs(train[i]-test))]

    # Only now generate the held-out reference. No test cycle enters the fits.
    truth = trace(test)
    target = [p.pressure_pa for p in truth.trace]
    target_heat = [p.step_heat_j for p in truth.trace[1:]]
    oracle = integrate(volume, spec.gamma, p0, target_heat)
    close(max(abs(a-b) for a, b in zip(target, oracle, strict=True)), 0, 1e-5)
    close(gross_imep(volume, target, truth.swept_m3), truth.gross_work_j/truth.swept_m3)
    # Identical linear readouts commute with the affine pressure recurrence.
    close(max(abs(a-b) for a, b in zip(direct, raw, strict=True)), 0, 1e-4)
    close(math.fsum(adjusted), budget)
    close(math.fsum(heat), budget)
    if min(adjusted) < 0:
        raise AssertionError("heat constraint failed")
    result = []
    for prediction in (nearest, direct, raw, corrected):
        imep = gross_imep(volume, prediction, truth.swept_m3)
        result.append((rmse(prediction, target)/1e5, (imep-truth.gross_work_j/truth.swept_m3)/1e5))
    return result, -math.fsum(min(q, 0) for q in heat), rmse(heat, target_heat)


def crossing(t, left, right):
    """Linear crossing of one half between samples ten crank degrees apart."""
    if not 0 <= left < 0.5 <= right <= 1:
        raise ValueError("missing Q50 bracket")
    return t + 10*(0.5-left)/(right-left)


def q50(fractions):
    if any(not 0 <= a <= b <= 1 for a, b in zip((0.0, *fractions[:-1]), fractions, strict=True)):
        raise ValueError("invalid cumulative release")
    for i, (left, right) in enumerate(zip((0.0, *fractions[:-1]), fractions, strict=True)):
        if right >= 0.5:
            return crossing(-15 + 10*i, left, right)
    raise ValueError("no half-release point")


def monotone(fractions):
    """Pool adjacent decreasing blocks with equal per-sample weights, then bound."""
    blocks = []
    for value in fractions:
        if not math.isfinite(value):
            raise ValueError("nonfinite predicted release")
        blocks.append((value, 1))
        while len(blocks) >= 2 and blocks[-2][0] > blocks[-1][0]:
            b, j = blocks.pop()
            a, i = blocks.pop()
            blocks.append(((i*a + j*b)/(i+j), i+j))
    return tuple(min(1.0, max(0.0, v)) for v, size in blocks for _ in range(size))


def sample(rpm, lam):
    """Synthetic conditional experiment. Speed and mixture prescribe the shape."""
    n = (rpm-3000)/1500
    start = -15 + 5 + 3*n + 4*(lam-1)
    duration = 42 + 4*n + 40*(lam-1)
    spec = cycle.Spec(rpm=rpm, afr=14.7*lam, burn_start_deg=start,
                      burn_duration_deg=duration, steps_per_stroke=180)
    output = cycle.simulate(spec)
    return tuple(output.trace[180-15+i].burned for i in range(10, 61, 10)), start+duration/2


def fraction_study():
    """Hold out 3,000 rpm at every mixture and score six samples per profile."""
    train = [(n, lam) for n in SPEEDS if n != 3000 for lam in MIXTURES]
    features = [(n/1500, lam/0.4) for n, lam in train]
    curves = [sample(n, lam)[0] for n, lam in train]
    model = fit(features, curves, 1e-5)
    estimates = [model((3000/1500, lam/0.4)) for lam in MIXTURES]
    baseline = [tuple((a+b)/2 for a, b in zip(curves[train.index((2500, lam))],
                                                curves[train.index((3500, lam))], strict=True))
                for lam in MIXTURES]
    truth = [sample(3000, lam) for lam in MIXTURES]

    def score(predictions):
        errors = [rmse(x, y) for x, (y, _) in zip(predictions, truth, strict=True)]
        phase = [q50(x)-angle for x, (_, angle) in zip(predictions, truth, strict=True)]
        return math.sqrt(dot(errors, errors)/len(errors)), math.sqrt(dot(phase, phase)/len(phase))
    constrained = [monotone(x) for x in estimates]
    correction = max(abs(a-b) for row, adjusted in zip(estimates, constrained, strict=True)
                     for a, b in zip(row, adjusted, strict=True))
    return score(baseline), score(constrained), correction


def bench_predictions():
    """ETRF phasing. Hold the entire 2,000 rpm band out of training."""
    data = (HERE / "etrf.csv").read_bytes()
    if hashlib.sha256(data).hexdigest() != DATA_SHA:
        raise ValueError("ETRF extract hash changed")
    seen, train, test = set(), [], []
    for row in csv.DictReader(io.StringIO(data.decode("utf8"))):
        key = row["fuel"], row["file"], row["row"]
        if key in seen:
            raise ValueError("repeated source row")
        seen.add(key)
        speed, runner, spark, angle = (float(row[k]) for k in
                                      ("rpm", "runner_bar", "spark_btdc_deg", "q50_atdc_deg"))
        nominal = round(speed/500)*500
        if nominal not in (1000, 1500, 2000, 3000) or abs(speed-nominal) > 5:
            raise ValueError("unexpected speed band")
        features = (speed/1000, runner/0.7, spark/10)
        (test if nominal == 2000 else train).append((features, angle, key))
    if (len(train), len(test)) != (428, 156) or {k[1] for _, _, k in train} & {k[1] for _, _, k in test}:
        raise AssertionError("wrong ETRF split")
    x, y, _ = zip(*train)
    affine = qr_fit([(1,)*len(x), *zip(*x, strict=True)], y)
    gp = fit(x, [(v,) for v in y], 0.03)
    mean = math.fsum(y)/len(y)
    return [(key, label, mean, dot(affine, (1, *point)), gp(point)[0]) for point, label, key in test]


def bench_study(predictions):
    scores = []
    for col in (2, 3, 4):
        errors = [abs(row[col]-row[1]) for row in predictions]
        scores.append((math.fsum(errors)/len(errors), math.sqrt(dot(errors, errors)/len(errors))))
    return scores


def probes():
    """Live Python values and exact conditional evaluations for the Lean runner."""
    from engine_physics.proofs import call
    spec = cycle.Spec()
    output = cycle.simulate(spec)
    left, right = output.trace[spec.steps_per_stroke:spec.steps_per_stroke+2]
    d = (right.volume_m3 - left.volume_m3)/2
    a = left.volume_m3/(spec.gamma-1) - d
    b = right.volume_m3/(spec.gamma-1) + d
    x, y, u = (0.0,), (1.0,), (0.25,)
    gp = fit([x, y], [(7.0,), (12.0,)], 0.03)
    return [
        (right.pressure_pa, call("Burn.advance", left.pressure_pa, right.step_heat_j, a, b)),
        (conserve([-2.0, 3.0, 7.0], 500)[1], call("Burn.rescale", 3, 500, 10)),
        (crossing(5, 0.32, 0.62), call("Burn.crossing", 5, 0.32, 0.62)),
        (monotone([0.73, 0.58])[0], call("Burn.pool", 0.73, 0.58)),
        (gp(u)[0], call("Burn.prediction", 7, 12, gaussian(x, y), 0.03,
                         gaussian(x, u), gaussian(y, u))),
    ]


def controls():
    """Reject malformed states and verify analytic benchmarks independent of fitting."""
    x, y = solve(factor([[4, 2], [2, 5]]), [6, 7])
    close(x, 1)
    close(y, 1)
    constant = fit([(0,), (1,), (2,)], [(7,), (7,), (7,)], 0.1)
    close(constant((9,))[0], 7)
    close(advance(10, 0, 5, 5), 10)
    close(crossing(0, 0.4, 0.8), 2.5)
    close(q50([0.1, 0.5, 0.6]), 5)
    if monotone([-0.4, 0.75, 0.25, 1.2]) != (0.0, 0.5, 0.5, 1.0):
        raise AssertionError("failed bounded monotone projection")
    for bad in (lambda: advance(1, 2, 3, 0), lambda: advance(1, -10, 1, 1),
                lambda: conserve([-2, -1], 1), lambda: q50([0.7, 0.4]),
                lambda: q50([0.2]), lambda: factor([[1, 2], [2, 1]]),
                lambda: fit([(1,)], [(math.inf,)], 1)):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("bad input accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--timing", type=int, choices=TIMINGS, default=-22)
    options.add_argument("--sweep", action="store_true",
                         help="repeat the synthetic timing test with each timing held out")
    options.add_argument("--bench-predictions", action="store_true",
                         help="print only the 156 held-out measured targets and estimates in crank degrees ATDC")
    args = parser.parse_args()
    controls()
    if args.sweep:
        print("Held out (°)  pressure RMSE (bar)    constrained RMSE (bar)    negative heat (J)")
        for timing in TIMINGS:
            rows, negative, _ = timing_study(timing)
            print(f"{timing:12}   {rows[1][0]:18.6f}   {rows[3][0]:23.6f}    {negative:17.6f}")
        return
    predictions = bench_predictions()
    if args.bench_predictions:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("fuel", "file", "row", "q50_atdc_deg", "mean_deg", "affine_deg", "gp_deg"))
        for key, *readings in predictions:
            writer.writerow((*key, *readings))
        return
    rows, negative, heat_error = timing_study(args.timing)
    if args.timing == -22:
        close(rows[1][0], 0.22021082, 1e-6)
        close(rows[3][1], -0.045996, 1e-6)
    print(f"Synthetic timing {args.timing}° relative to TDC   pressure RMSE (bar)   gross IMEP bias (bar)")
    for label, (pressure, work) in zip(("Nearest", "RBF pressure", "RBF heat", "RBF heat constrained"),
                                       rows, strict=True):
        print(f"{label:26}        {pressure:12.6f}           {work:+12.6f}")
    print(f"Raw heat RMSE {heat_error:.6f} J/step    negative heat magnitude {negative:.6f} J")
    print("Synthetic fraction at 3000 rpm   fraction RMSE     Q50 RMSE (°)")
    linear, gp, correction = fraction_study()
    close(gp[0], 0.000124, 1e-6)
    close(gp[1], 0.026564, 1e-6)
    close(correction, 0.00001732, 1e-7)
    for label, (fraction, phase) in zip(("Linear in rpm", "GP + monotone fit"), (linear, gp), strict=True):
        print(f"{label:26}        {fraction:12.6f}      {phase:12.6f}")
    print(f"Largest absolute fraction correction {correction:.8f}")
    print("ETRF measured phasing at 2000 rpm    MAE (°)       RMSE (°)   428 train, 156 test")
    bench = bench_study(predictions)
    for actual, expected in zip(bench, (8.498327, 1.526814, 1.052784), strict=True):
        close(actual[0], expected, 1e-6)
    close(bench[2][1], 1.255124, 1e-6)
    for label, (mae, rms) in zip(("Mean", "Affine", "Gaussian process"), bench, strict=True):
        print(f"{label:26}        {mae:12.6f}   {rms:12.6f}")
    (fuel, file, row), target, _, _, gp_angle = max(predictions, key=lambda r: abs(r[1]-r[4]))
    print(f"Largest GP error    {fuel} {file} row {row}    measured {target:.4f}°    estimate {gp_angle:.4f}° ATDC")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    main()
