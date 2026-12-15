"""Hide one engine speed at a time in EPA's Toyota ALPHA map."""

import argparse
import csv
from hashlib import sha256
from math import isclose, isfinite, pi
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

if __package__:
    from .math_tools import qr_fit
else:
    from math_tools import qr_fit

SOURCE = Path(__file__).with_name("data") / "toyota-tier2.csv"
HASH = "dc92a8119c26c6c04c9391391f171867c9eceb858d622dcedd5a0238f4527b79"


def bsfc(rpm, torque, flow):
    """g/kWh for positive shaft power (rpm, N·m, g/s)."""
    if not all(isfinite(v) and v > 0 for v in (rpm, torque, flow)):
        raise ValueError("expected positive finite speed, torque and mass flow")
    power_kw = torque * (2*pi*rpm/60) / 1000
    return 3600*flow/power_kw


def load(source=SOURCE, digest=HASH, expected=(269, 15, 8)):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("EPA fuel map digest mismatch")
    data = {}
    for row in csv.DictReader(raw.decode("ascii").splitlines()):
        rpm, torque, flow, printed = map(float, row.values())
        if not isclose(bsfc(rpm, torque, flow), printed, rel_tol=1e-12):
            raise ValueError("EPA brake-specific fuel consumption mismatch")
        if torque in data.setdefault(rpm, {}):
            raise ValueError("duplicate map point")
        data[rpm][torque] = flow
    speeds = sorted(data)
    torques = sorted(set.intersection(*(set(r) for r in data.values())))
    if (sum(map(len, data.values())), len(speeds), len(torques)) != expected:
        raise ValueError("unexpected map coverage")
    return speeds, torques, data


class Trial(NamedTuple):
    torque: float
    rpm: float
    actual: float
    nearest: float
    linear: float
    quadratic: float


def estimate(training, rpm):
    """Interpolate inside a gap using a bracket and optionally a third point."""
    left = [s for s in training if s < rpm]
    right = [s for s in training if s > rpm]
    if not left or not right or rpm in training or len(training) < 3:
        raise ValueError("expected a missing interior speed and three known points")
    a, b = max(left), min(right)
    neighbor = a if rpm-a <= b-rpm else b
    linear = training[a]+(training[b]-training[a])*(rpm-a)/(b-a)
    third = min((s for s in training if s not in (a, b)), key=lambda s: (abs(s-rpm), s))
    # Centered local polynomial evaluated at zero, speeds in thousands of rpm.
    nodes = [a, b, third]
    u = [(s-rpm)/1000 for s in nodes]
    beta = qr_fit([[v**i for v in u] for i in range(3)], [training[s] for s in nodes])
    return training[neighbor], linear, beta[0]


def trials():
    speeds, torques, data = load()
    for torque in torques:
        for rpm in speeds[1:-1]:
            training = {s: data[s][torque] for s in speeds if s != rpm}
            yield Trial(torque, rpm, data[rpm][torque], *estimate(training, rpm))


def errors(results):
    return tuple(fmean(abs(r[i] - r.actual) for r in results) for i in (3, 4, 5))


def check():
    points = list(trials())
    if len({(r.rpm, r.torque) for r in points}) != 104:
        raise ValueError("incomplete speed holdouts")
    for a,b in zip(errors(points), (.182693, .007161, .003862), strict=True):
        if abs(a-b) > 5.1e-7:
            raise ValueError("changed engine map error")
    for t in points:
        if abs(t.linear-t.actual) >= abs(t.nearest-t.actual):
            raise ValueError("unexpected ordering on shared torque slices")
    if not isclose(bsfc(3000, 100, 2), 720/pi, rel_tol=1e-13):
        raise ValueError("shaft power conversion")
    # A tie selects the lower rpm. Interpolate x² at x=2 using 1, 3 and 4.
    got = estimate({1000:1, 3000:9, 4000:16}, 2000)
    if any(abs(a-b)>1e-12 for a,b in zip(got, (1, 5, 4), strict=True)):
        raise ValueError("quadratic control")
    for rpm in (500, 1000, 5000):
        try:
            estimate({1000:1, 3000:9, 4000:16}, rpm)
        except ValueError:
            continue
        raise ValueError("invalid holdout accepted")
    return "Toyota   269 BSFC values · 104 gaps · nearest / linear / quadratic MAE 0.182693 / 0.007161 / 0.003862 g/s"


def report(all_rows=False):
    results = list(trials())
    if all_rows:
        print("rpm,Nm,map_g_s,nearest_g_s,linear_g_s,quadratic_g_s")
        for r in results:
            print(",".join(map(str, (r.rpm, r.torque, *r[2:]))))
        return
    print("EPA Toyota ALPHA map   ·   One interior speed withheld at a time")
    print("Mean absolute error (g/s)          Nearest     Linear  Quadratic")
    for torque in sorted({r.torque for r in results}):
        group = [r for r in results if r.torque == torque]
        print(f"{torque:7.3f} N·m    13 omitted speeds  " + "  ".join(f"{v:9.6f}" for v in errors(group)))
    print("All 104 points    mean absolute   " + "  ".join(f"{v:9.6f}" for v in errors(results)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", action="store_true", help="print all 104 point predictions as CSV")
    args = parser.parse_args()
    check()
    report(args.points)
