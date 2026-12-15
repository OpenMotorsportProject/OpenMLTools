"""Check a published error table, hide EPA torque levels and optionally train on Bosch data."""

import argparse
import sys
from math import isclose, isfinite, pi
from pathlib import Path
from statistics import fmean, median
from typing import NamedTuple

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from applied import engine, transfer
from engine_physics.ml.fuel import bosch


def near(a, b, tol=1e-10):
    if not isclose(a, b, rel_tol=tol, abs_tol=tol):
        raise ValueError(f"Fuel study expected {b}, obtained {a}")


def lou():
    """Lou et al. (2021), Table 4, first three error bands in tenths of a percent."""
    traditional = (331, 322, 157)
    shared = (339, 348, 183)
    totals = tuple(sum(row)/10 for row in (traditional, shared))
    # Test whether N = 115 equally weighted cases can generate the printed cells
    # by rounding each exact percentage to the nearest tenth independently.
    count = 62 + 24 + 29
    inconsistent = [p for p in (*traditional, *shared)
                    if all(2*abs(1000*k - count*p) > count for k in range(count+1))]
    if totals != (81., 87.) or inconsistent != [331]:
        raise ValueError("Review the reported Lou percentages and denominators")
    return traditional, shared


def mix(w, left, right):
    return left + w*(right-left)


class Gap(NamedTuple):
    rpm: float
    torque: float
    flow: float
    actual: float
    direct: float
    via_flow: float


def predict(n, t, a, b, qa, qb):
    """Use a known speed n and only the two neighboring loads a,b at that speed."""
    if not all(isfinite(v) for v in (n, t, a, b, qa, qb)) or not 0 < a < t < b:
        raise ValueError("Need a positive interior torque and finite data")
    w = (t-a)/(b-a)
    ba, bb = engine.bsfc(n, a, qa), engine.bsfc(n, b, qb)
    direct = mix(w, ba, bb)
    via_flow = engine.bsfc(n, t, mix(w, qa, qb))
    # A second calculation uses the torque-weighted endpoint specific rates.
    near(via_flow, ((1-w)*a*ba + w*b*bb)/t)
    return direct, via_flow


def gaps(data):
    for n, row in sorted(data.items()):
        torques = sorted(row)
        for a, t, b in zip(torques, torques[1:], torques[2:]):
            estimates = predict(n, t, a, b, row[a], row[b])
            yield Gap(n, t, row[t], engine.bsfc(n, t, row[t]), *estimates)


def maps():
    yield "Toyota", engine.load()[2]
    yield "Mazda", engine.load(transfer.SOURCE, transfer.HASH, (322, 17, 9))[2]


def errors(checks):
    pairs = [(abs(g.actual-g.direct), abs(g.actual-g.via_flow)) for g in checks]
    direct, via = zip(*pairs)
    return (fmean(direct), fmean(via), median(direct), median(via),
            sum(v < d for d, v in pairs))


def probes():
    """Exercise Fuel.lean with example rows from both maps and the frozen readout."""
    from engine_physics.proofs import call
    items = [(sum(row)/10, call("Fuel.share", *row)) for row in lou()]
    for _, data in maps():
        n = min(data, key=lambda speed: abs(speed-3000))
        row = data[n]
        a, t, b = sorted(row)[3:6]
        for torque in (a, t, b):
            items.append((engine.bsfc(n, torque, row[torque]),
                          call("Fuel.bsfc", pi, n, torque, row[torque])))
        w = (t-a)/(b-a)
        items.append((mix(w, row[a], row[b]), call("Fuel.mix", w, row[a], row[b])))
    d, beta = 0.25, -0.5
    loss = sum((e+d*h)**2 for e, h in ((1, 2), (-2, 3))) + (beta+d)**2/10
    items.append((loss, "Fuel.loss [(1,2),(-2,3)] (-1/2) (1/4)"))
    return items


def controls():
    # Fuel rate affine in torque, so its interpolation must recover the exact value.
    direct, via = predict(3000, 30, 10, 60, 0.2, 0.7)
    near(via, engine.bsfc(3000, 30, 0.4))
    if direct <= via:
        raise ValueError("Expected a strict BSFC curvature penalty with a positive intercept")
    # At constant specific consumption, both must recover the same value.
    left, right = predict(3000, 30, 10, 60, 0.1, 0.6)
    near(left, right)
    for speed, torque in ((0, 30), (3000, 0), (3000, 60), (3000, 90)):
        try:
            predict(speed, torque, 10, 60, 0.2, 0.7)
        except ValueError:
            continue
        raise ValueError("Accepted invalid power or unbracketed torque")
    bosch.controls()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bosch", action="store_true", help="train on the two local Bosch workbooks")
    parser.add_argument("--fetch", action="store_true", help="with --bosch, get missing pinned files")
    args = parser.parse_args()
    if args.fetch and not args.bosch:
        parser.error("--fetch requires --bosch")
    controls()
    traditional, shared = lou()
    print(f"Lou et al. first three bands    {sum(traditional)/10:.1f}% → {sum(shared)/10:.1f}%"
          "    first reported 33.1% incompatible with simple rounding at n=115")
    reference = {"Toyota": (239, 74.2908297634, 1.2644237741, 191),
                 "Mazda": (288, 7.0128354284, 0.7313849686, 215)}
    for name, data in maps():
        checks = list(gaps(data))
        direct, via, md, mv, wins = errors(checks)
        for a, b in zip((len(checks), direct, via, wins), reference[name], strict=True):
            near(a, b)
        print(f"{name}    {len(checks)} gaps    MAE g/kWh    direct {direct:.6f}    "
              f"via flow {via:.6f}    flow wins {wins}")
        print(f"  Median absolute errors in g/kWh    direct {md:.6f}    via flow {mv:.6f}")
        above = [g for g in checks if g.torque > 20]
        if len(above) != len(checks):
            d, v = errors(above)[:2]
            print(f"  Above 20 N·m    {len(above)} gaps    MAE g/kWh    direct {d:.6f}    "
                  f"via flow {v:.6f}")
        sample = min(checks, key=lambda g: (abs(g.rpm-3000), abs(g.torque-46)))
        print(f"  {sample.rpm:.1f} rpm, {sample.torque:.3f} N·m    "
              f"actual {sample.actual:.4f}    direct {sample.direct:.4f}    "
              f"via flow {sample.via_flow:.4f}")
    if args.bosch:
        bosch.study(args.fetch)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"Fuel study stopped. {error}")
