"""Reconstruct two candidate lift histories from the same timing thresholds."""

from dataclasses import dataclass
from math import isclose, isfinite, pi
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine_physics import valves

SEAT_RAMP_DEG = 6.0  # Deliberate assumption, in crank degrees.
INCH_M = 0.0254


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _finite(*values):
    return all(type(v) in (float, int) and isfinite(v) for v in values)


def _blend(left, right, t):
    return left + t * (right - left)


def _curve(left, right, tangent0, tangent1, t):
    """Cubic Hermite. Tangents are slope times segment length in degrees."""
    return (_blend(left, right, t*t*(3-2*t))
            + t*(1-t)*((1-t)*tangent0 - t*tangent1))


def _area(circumference_in, lift_in, cd):
    return circumference_in * lift_in * cd * INCH_M**2


@dataclass(frozen=True)
class Profile:
    """One valve per port. Build with pair()."""
    knots: tuple[tuple[float, float], ...]
    slopes: tuple[float, ...]
    coefficients: tuple[tuple[float, float], ...]
    diameter_in: float
    shape: str

    @property
    def open_deg(self):
        return self.knots[0][0]

    @property
    def close_deg(self):
        return self.knots[-1][0]

    def lift_in(self, deg):
        _require(_finite(deg), "need a finite crank angle")
        x = self.open_deg + (deg - self.open_deg) % 720
        if x <= self.open_deg or x >= self.close_deg:
            return 0.0
        for i in range(6):
            b, right = self.knots[i+1]
            if x <= b:
                a, left = self.knots[i]
                t = (x-a)/(b-a)
                m, n = (b-a)*self.slopes[i], (b-a)*self.slopes[i+1]
                # Evaluate from the nearer endpoint to avoid cancellation at the seat.
                if t > .5:
                    left, right, m, n, t = right, left, -n, -m, (b-x)/(b-a)
                if self.shape == "linear":
                    return _blend(left, right, t)
                return _curve(left, right, m, n, t)
        raise ValueError("crank angle outside the supported interval")

    def area_m2(self, deg):
        """Effective area Cd A in m², including the assumed low-lift continuation."""
        lift = self.lift_in(deg)
        cd = self.coefficients[0][1]
        if lift > self.coefficients[0][0]:
            for i in range(1, len(self.coefficients)):
                b, right = self.coefficients[i]
                if lift <= b:
                    a, left = self.coefficients[i-1]
                    cd = _blend(left, right, (lift-a)/(b-a))
                    break
            else:
                raise ValueError("valve lift above bench range")
        return _area(pi*self.diameter_in, lift, cd)


def pair(spec, bench, *, basis="actual", intake_advance=0., exhaust_advance=0.,
         duration_delta=0., lift_scale=1., shape="smooth", exhaust_diameter="head"):
    """Timing offsets and deltas are crank degrees. Positive advance acts earlier."""
    _require(basis in ("actual", "requested") and shape in ("smooth", "linear"),
             "unknown event basis or profile shape")
    _require(exhaust_diameter in ("head", "block"), "unknown exhaust diameter basis")
    _require(_finite(intake_advance, exhaust_advance, duration_delta, lift_scale,
                     spec["intake_count"], spec["exhaust_count"], spec["lobe_in"],
                     spec["rocker"], spec["lash_in"]), "invalid cam inputs")
    _require(spec["intake_count"] == spec["exhaust_count"] == 1, "one valve per port required")
    _require(len(bench) >= 2 and all(len(row) == 6 and _finite(*row)
             and all(v > 0 for v in row) for row in bench), "invalid paired flow table")
    inner = valves.lifts(.050, spec["rocker"], spec["lash_in"])[1]
    peak = lift_scale * valves.lifts(spec["lobe_in"], spec["rocker"], spec["lash_in"])[1]
    _require(isfinite(peak) and .006 < inner < peak, "timing heights must lie below peak lift")
    low, high = (("actual", "actual050") if basis == "actual" else ("primary", "secondary"))
    primary = valves.timing(spec[low]).cycle
    secondary = valves.timing(spec[high]).cycle

    def one(side, advance, diameter):
        _require(_finite(diameter) and diameter > 0, "invalid running diameter")
        offset = 3*side
        cds = tuple((r[offset], r[offset+2]) for r in bench)
        _require(all(a[0] < b[0] for a, b in zip(cds, cds[1:])), "bench lifts must increase")
        _require(peak <= cds[-1][0], "peak lift above bench range")
        i = 2*side
        a, b = primary[i:i+2]
        c, d = secondary[i:i+2]
        start = a - advance - duration_delta/2
        end = b - advance + duration_delta/2
        knots = ((start-SEAT_RAMP_DEG, 0.), (start, .006),
                 (c-advance-duration_delta/2, inner), ((a+b)/2-advance, peak),
                 (d-advance+duration_delta/2, inner), (end, .006), (end+SEAT_RAMP_DEG, 0.))
        _require(knots[-1][0]-knots[0][0] < 720 and all(a[0] < b[0]
                 for a, b in zip(knots, knots[1:])), "crossed or overlapping lift knots")
        secants = [(b[1]-a[1])/(b[0]-a[0]) for a, b in zip(knots, knots[1:])]
        # Shared minmod slopes on rising and falling branches. No overshoot.
        slopes = (0., min(secants[0:2]), min(secants[1:3]), 0.,
                  max(secants[3:5]), max(secants[4:6]), 0.)
        _require(_finite(*secants), "invalid profile slopes")
        return Profile(knots, slopes, cds, diameter, shape)

    return (one(0, intake_advance, spec["running_intake"]),
            one(1, exhaust_advance, spec["running_exhaust" if exhaust_diameter == "head"
                                         else "exhaust_in"]))


def demo_spec():
    """Synthetic example with independent head and block exhaust diameters."""
    spec = dict(lobe_in=.35, rocker=1.5, lash_in=0., intake_count=1, exhaust_count=1,
                intake_in=2., running_intake=2., exhaust_in=1.57, running_exhaust=1.6,
                test_intake_in=2., test_exhaust_in=1.6, bench_inh2o=28.,
                primary=(24,68,64,24), actual=(26,70,66,26),
                secondary=(4,42,46,2), actual050=(4,42,46,2))
    int_cd = (.80,.79,.74,.68,.60,.54,.49,.45)
    exh_cd = (.85,.82,.76,.67,.58,.51,.46,.42)
    bench = []
    for i, (ci, ce) in enumerate(zip(int_cd, exh_cd, strict=True), 1):
        lift = i/10
        bench.append((lift, valves.bench_cfm(2., lift, ci, 28., 1.2), ci,
                      lift, valves.bench_cfm(1.6, lift, ce, 28., 1.2), ce))
    return spec, bench


def probes():
    s, b = demo_spec()
    inlet, outlet = pair(s, b, intake_advance=4, exhaust_advance=-2, duration_delta=10)
    return [
        (inlet.open_deg, "Profiles.start 334 4 10 6"),
        (inlet.close_deg, "Profiles.finish 610 4 10 6"),
        (outlet.open_deg, "Profiles.start 114 (-2) 10 6"),
        (inlet.knots[2][1], "Profiles.threshold (3/2) 0"),
        (inlet.knots[3][1], "Profiles.scaled (7/20) (3/2) 0 1"),
        (_curve(.1, .6, .25, .125, .25), "Profiles.curve (1/10) (3/5) (1/4) (1/8) (1/4)"),
        (_blend(.1, .6, .25), "Profiles.linear (1/10) (3/5) (1/4)"),
        (_area(6.25, .5, .7), "Profiles.area (25/4) (1/2) (7/10)"),
    ]


def check():
    s, b = demo_spec()
    inlet, exhaust = pair(s, b)
    linear = pair(s, b, shape="linear")[0]
    assert (inlet.open_deg, inlet.close_deg, exhaust.open_deg, exhaust.close_deg) == (328,616,108,392)
    assert pair(s, b, basis="requested")[0].knots[1] == (336, .006)
    assert isclose(inlet.knots[2][1], .075)
    for profile in (inlet, exhaust, linear):
        for angle, height in profile.knots:
            for shift in (0, 720, -720):
                assert isclose(profile.lift_in(angle+shift), height, abs_tol=1e-14)
        for (a, l0), (c, l1) in zip(profile.knots, profile.knots[1:]):
            heights = [profile.lift_in(a+(c-a)*k/32) for k in range(33)]
            assert all((y-x)*(l1-l0) >= 0 for x, y in zip(heights, heights[1:]))
        assert profile.area_m2(profile.close_deg+10) == 0
    assert abs(inlet.lift_in(435)-linear.lift_in(435)) > .06
    assert isclose(inlet.area_m2(334), pi*2*.006*.8*INCH_M**2)
    assert isclose(inlet.area_m2(472), pi*2*.525*.585*INCH_M**2)
    alt = pair(s, b, exhaust_diameter="block")[1]
    assert isclose(alt.area_m2(250)/exhaust.area_m2(250), 1.57/1.6)
    changed = pair(s, b, intake_advance=4, duration_delta=10, lift_scale=1.1)[0]
    assert (changed.open_deg, changed.close_deg) == (319,617)
    assert isclose(changed.lift_in(468), .5775)
    moved = pair(s, b, intake_advance=360)[0]
    assert all(isclose(inlet.lift_in(d), moved.lift_in(d-360)) for d in range(720))
    for opts in (dict(lift_scale=2), dict(lift_scale=.05), dict(intake_advance=float("nan")),
                 dict(duration_delta=500), dict(duration_delta=-270), dict(shape="unknown"),
                 dict(exhaust_diameter="unknown"), dict(basis="unknown")):
        try:
            pair(s, b, **opts)
        except ValueError:
            continue
        raise AssertionError(f"invalid options {opts}")
    for spec, table in ((dict(s,intake_count=2), b), (dict(s,rocker=0), b),
                        (dict(s,lash_in=.1), b), (s,b[::-1]), (s,b[:2]), (s,b+b[-1:])):
        try:
            pair(spec, table)
        except ValueError:
            continue
        raise AssertionError("invalid bench or cam accepted")


if __name__ == "__main__":
    check()
    print("Cam timing, lift and effective area controls passed.")
