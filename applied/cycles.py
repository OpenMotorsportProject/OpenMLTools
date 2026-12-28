"""How much kinetic energy does a sparse speed log miss on two EPA schedules?"""

import argparse
from hashlib import sha256
from itertools import pairwise
from math import fsum, isfinite
from pathlib import Path
from sys import float_info
from typing import NamedTuple


# Local files retain both EPA header lines and every data row, with LF endings.
SOURCES = {
    "UDDS": ("uddscol.txt", "4f2971fecc96cbcc840b77c42370c7fb4099d0d5e2902235b920d6cbfdc86f86"),
    "HWFET": ("hwycol.txt", "c88a1c65c53526a8ae67f08e41a6b616d615047c220b68246de6351a036dad2f"),
}
MPH_TO_MPS = 0.44704


class Estimate(NamedTuple):
    miles: float
    positive_wh: float
    samples: int


def load(name):
    """Return the target speed in mph at each whole second, including both endpoints."""
    if name not in SOURCES:
        raise ValueError("choose UDDS or HWFET")
    filename, digest = SOURCES[name]
    raw = (Path(__file__).with_name("data") / filename).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{name} data digest mismatch")
    speeds = []
    for t, row in enumerate(raw.decode("ascii").splitlines()[2:]):
        second, mph = row.split()
        if int(second) != t:
            raise ValueError(f"{name} missing or repeated second {t}")
        speeds.append(float(mph))
    return tuple(speeds)


def measure(speeds, step=1, mass_kg=1500.0, phase=0):
    """Keep the endpoints and each interior time congruent to phase modulo step."""
    if type(step) is not int or step < 1 or type(phase) is not int or not 0 <= phase < step:
        raise ValueError("use integer seconds with step >= 1 and 0 <= phase < step")
    if not isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("mass in kg must be finite and positive")
    if len(speeds) < 2 or not all(isfinite(v) and v >= 0 for v in speeds):
        raise ValueError("expected at least two finite, nonnegative mph samples")
    end = len(speeds)-1
    times = [0, *range(phase or step, end, step), end]
    # Linear speed interpolation between retained times gives trapezoidal distance.
    miles = fsum((speeds[i]+speeds[j])*(j-i) for i, j in pairwise(times)) / 7200
    # Telescoping all changes gives zero on a start-to-stop trace. Sum rises only.
    rises = fsum(max(0.0, (speeds[j]-speeds[i])*(speeds[j]+speeds[i]))
                 for i, j in pairwise(times))
    positive_wh = rises * MPH_TO_MPS**2 * 0.5 * mass_kg / 3600
    if (not isfinite(miles) or not isfinite(positive_wh)
            or (rises > 0 and positive_wh < float_info.min)):
        raise ValueError("result outside floating-point range")
    return Estimate(miles, positive_wh, len(times))


def check(verbose=False):
    def require(ok, what):
        if not ok:
            raise ValueError(f"Cycle check failed: {what}")

    steady = measure((30, 30, 30, 30), 2)
    require(steady == Estimate(.025, 0, 3), "last partial interval")
    pulse = (0, 10, 0)
    require(abs(measure(pulse, 1, 1000).positive_wh - 500*4.4704**2/3600) < 1e-12,
            "10 mph kinetic energy in Wh")
    require(measure(pulse, 2) == Estimate(0, 0, 2), "missed peak")
    require(measure(pulse, 2, phase=1) == measure(pulse), "shifted sample")
    require(measure(pulse, mass_kg=3000).positive_wh == 2*measure(pulse).positive_wh,
            "mass scaling")
    for args in [([0],), ([-1, 2],), ([0, float("nan")],), (pulse, 0), (pulse, 1.5),
                 (pulse, 1, 0), (pulse, 1, float("inf")), (pulse, 2, 1500, 2)]:
        try:
            measure(*args)
        except ValueError:
            continue
        raise ValueError(f"Invalid arguments accepted: {args}")

    lines = []
    losses = []
    for name, duration, miles, recorded in (("UDDS", 1369, 7.45, 761.225351),
                                           ("HWFET", 765, 10.26, 373.602704)):
        speeds = load(name)
        ref = measure(speeds)
        require(ref.samples == duration+1 and speeds[0] == speeds[-1] == 0, "endpoints")
        require(abs(ref.miles-miles) < .005, "published distance")
        # With identical endpoints, rises equal half the total absolute variation.
        # Recompute in integer tenths of mph and use the metre definition of a mile.
        tenths = [round(10*v) for v in speeds]
        variation = sum(abs(y*y-x*x) for x, y in pairwise(tenths))
        exact_wh = 1500*variation*(1609.344/36000)**2 / (4*3600)
        require(abs(ref.positive_wh-exact_wh) < 1e-9, "integer energy control")
        require(abs(ref.miles-sum(tenths)/36000) < 1e-12, "integer distance control")
        coarse = [measure(speeds, 10, phase=p) for p in range(10)]
        require(abs(coarse[0].positive_wh-recorded) < 5.1e-7, "10 s regression")
        missed = [100*(1-r.positive_wh/ref.positive_wh) for r in coarse]
        require(min(missed) > 0 and max(missed) < 100, "coarse sampling loss")
        losses.append(missed[0])
        lines.append(f"{name} 1 s, {ref.miles:.6f} mi, {ref.positive_wh:.6f} Wh. "
                     f"10 s, {coarse[0].miles:.6f} mi, {coarse[0].positive_wh:.6f} Wh. "
                     f"All ten offsets miss {min(missed):.2f} to {max(missed):.2f}%.")
    if verbose:
        return "\n".join(lines)
    return (f"EPA cycles   Positive kinetic energy missed at 10 s intervals from time zero"
            f"   UDDS {losses[0]:.2f}%, HWFET {losses[1]:.2f}%")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", type=int, default=10, help="sampling interval in seconds")
    parser.add_argument("--phase", type=int, default=0, help="offset within one interval in seconds")
    parser.add_argument("--mass-kg", type=float, default=1500, help="illustrative mass in kg")
    args = parser.parse_args()
    check()
    lines = [f"Selected {args.mass_kg:g} kg, step {args.step} s, phase {args.phase} s, both endpoints",
             "Cycle   Samples    Miles    Distance change    Positive KE (Wh)    KE missed"]
    for name in SOURCES:
        speeds = load(name)
        try:
            ref = measure(speeds, mass_kg=args.mass_kg)
            result = measure(speeds, args.step, args.mass_kg, args.phase)
        except ValueError as error:
            parser.error(str(error))
        lines.append(f"{name:<6} {result.samples:>8} {result.miles:>9.5f}"
                     f" {result.miles/ref.miles-1:>17.3%} {result.positive_wh:>19.6g}"
                     f" {1-result.positive_wh/ref.positive_wh:>12.2%}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
