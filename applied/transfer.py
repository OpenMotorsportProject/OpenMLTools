"""Apply the Toyota interpolation protocol to EPA's Mazda ALPHA fuel map."""

import argparse
from math import fsum, isclose, prod
from pathlib import Path

if __package__:
    from .engine import Trial, errors, estimate, load
else:
    from engine import Trial, errors, estimate, load

SOURCE = Path(__file__).with_name("data") / "mazda-tier2.csv"
HASH = "2e79ba3ac759742e4c59599138d418cb79a62ec373ce8af4970edb816d1862ee"


def trials():
    speeds, torques, data = load(SOURCE, HASH, (322, 17, 9))
    for rpm in speeds[1:-1]:
        for torque in torques:
            training = {s: data[s][torque] for s in speeds if s != rpm}
            yield Trial(torque, rpm, data[rpm][torque], *estimate(training, rpm))


def reference(speeds, data, rpm, torque):
    """Use direct Lagrange weights and adjacent indices, independent of the QR fit."""
    i = speeds.index(rpm)
    a, b = speeds[i - 1], speeds[i + 1]
    candidates = [speeds[j] for j in (i - 2, i + 2) if 0 <= j < len(speeds)]
    third = min(candidates, key=lambda s: abs(s - rpm))  # lower speed first on ties

    def interpolate(nodes):
        return fsum(data[s][torque] * prod((rpm - z) / (s - z) for z in nodes if z != s)
                    for s in nodes)

    closest = min((a, b), key=lambda s: abs(s - rpm))
    return data[closest][torque], interpolate((a, b)), interpolate((a, b, third))


def groups(rows):
    yield "Below 2000", [r for r in rows if r.rpm < 2000]
    yield "2000 to <4000", [r for r in rows if 2000 <= r.rpm < 4000]
    yield "4000 and up", [r for r in rows if r.rpm >= 4000]
    yield "All speeds", rows


def quadratic_wins(rows):
    return sum(abs(r.quadratic - r.actual) < abs(r.linear - r.actual) for r in rows)


def check():
    rows = list(trials())
    speeds, torques, data = load(SOURCE, HASH, (322, 17, 9))
    expected = {(s, t) for s in speeds[1:-1] for t in torques}
    if len(rows) != 135 or {(r.rpm, r.torque) for r in rows} != expected:
        raise ValueError("incomplete Mazda holdouts")
    for r in rows:
        if r.actual != data[r.rpm][r.torque]:
            raise ValueError("wrong withheld fuel rate")
        oracle = reference(speeds, data, r.rpm, r.torque)
        if not all(isclose(y, z, rel_tol=1e-12, abs_tol=1e-13)
                   for y, z in zip(r[3:], oracle, strict=True)):
            raise ValueError("Mazda predictions disagree with direct interpolation")
        if not abs(r.linear - r.actual) < abs(r.nearest - r.actual):
            raise ValueError("unexpected nearest versus linear error")
    # A complete slice containing the test value must never be accepted as training.
    try:
        estimate({s: data[s][torques[0]] for s in speeds}, speeds[1])
    except ValueError:
        pass
    else:
        raise ValueError("Mazda holdout leaked into training")

    benchmarks = [
        (54, 33, (.085780625, .000575024, .000401255)),
        (63, 50, (.167139003, .004437731, .002235959)),
        (18, 9, (.347939292, .003825987, .003832081)),
        (135, 92, (.158702357, .002811082, .001714894)),
    ]
    for (label, group), (count, wins, maes) in zip(groups(rows), benchmarks, strict=True):
        if (len(group), quadratic_wins(group)) != (count, wins) or not all(
                abs(v - ref) <= 5.1e-10 for v, ref in zip(errors(group), maes, strict=True)):
            raise ValueError(f"Mazda results changed for {label}")
    return ("Mazda   322 BSFC checks · 135 gaps · nearest / linear / quadratic MAE "
            + " / ".join(f"{x:.6f}" for x in errors(rows)) + " g/s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", action="store_true", help="print the 135 holdouts as CSV")
    args = parser.parse_args()
    summary = check()
    points = list(trials())
    if args.points:
        print("rpm,Nm,map_g_s,nearest_g_s,linear_g_s,quadratic_g_s")
        for row in points:
            print(",".join(map(str, (row.rpm, row.torque, *row[2:]))))
    else:
        print(summary)
        print("RPM                n     Nearest      Linear   Quadratic   Quadratic wins")
        for name, group in groups(points):
            values = "".join(f"{x:12.9f}" for x in errors(group))
            print(f"{name:15} {len(group):4}{values}   {quadratic_wins(group):3}")
