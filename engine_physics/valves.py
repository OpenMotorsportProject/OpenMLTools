"""One-valve-per-port bench and four-stroke cam arithmetic. See Valves.md."""

from math import isclose, isfinite, pi, sqrt
from typing import NamedTuple

PA_PER_INH2O = 1000 * 9.80665 * 0.0254
MPS_PER_CFM_IN2 = 0.3048**3 / (60 * 0.0254**2)
CD_HALF_STEP = 0.0005


def _positive(*values):
    if any(not isfinite(x) or x <= 0 for x in values):
        raise ValueError("expected finite positive values")


def lifts(lobe_in, rocker, lash_in):
    """Gross and usable valve lift in inches. Lash is measured at the valve."""
    _positive(rocker)
    if not all(isfinite(x) and x >= 0 for x in (lobe_in, lash_in)):
        raise ValueError("expected finite nonnegative lift and lash")
    gross = lobe_in * rocker
    return gross, max(0.0, gross - lash_in)


class Timing(NamedTuple):
    cycle: tuple[float, float, float, float]
    durations: tuple[float, float]
    centers: tuple[float, float]
    overlap: float
    separation: float


def timing(events):
    """Signed crank offsets (BTDC, ABDC, BBDC, ATDC). See Valves.cycle."""
    io, ic, eo, ec = events
    cycle = 360 - io, 540 + ic, 180 - eo, 360 + ec
    durations = 180 + io + ic, 180 + eo + ec
    if not all(isfinite(x) for x in cycle) or not all(0 < d < 720 for d in durations):
        raise ValueError("invalid event angles or duration")
    centers = (180 + ic - io) / 2, (180 + eo - ec) / 2
    return Timing(cycle, durations, centers, io + ec, sum(centers) / 2)


def bench_cfm(diameter_in, lift_in, cd, drop_inh2o, rho_kg_m3):
    """Steady incompressible estimate assuming actual volumetric flow."""
    _positive(diameter_in, drop_inh2o, rho_kg_m3)
    if not all(isfinite(x) and x >= 0 for x in (lift_in, cd)):
        raise ValueError("invalid bench lift or coefficient")
    speed = sqrt(2 * drop_inh2o * PA_PER_INH2O / rho_kg_m3)
    return cd * pi * diameter_in * lift_in * speed / MPS_PER_CFM_IN2


def interpolate_cfm(points, lift_in):
    """Linear interpolation of Q at the recorded pressure, without extrapolation."""
    if len(points) < 2 or not isfinite(lift_in):
        raise ValueError("need a finite lift and at least two bench points")
    for x, q in points:
        if not all(isfinite(v) and v >= 0 for v in (x, q)):
            raise ValueError("invalid bench point")
    pairs = list(zip(points, points[1:]))
    if any(x1 <= x0 for (x0, _), (x1, _) in pairs):
        raise ValueError("bench lifts must increase strictly")
    for (x0, q0), (x1, q1) in pairs:
        if x0 <= lift_in <= x1:
            return q0 + (lift_in - x0) / (x1 - x0) * (q1 - q0)
    return None


def _bench(spec, bench, lift):
    drop = spec["bench_inh2o"]
    _positive(drop)
    if len(bench) < 2 or any(len(row) != 6 for row in bench):
        raise ValueError("need paired intake and exhaust bench rows")
    lower, upper = 0.0, float("inf")
    flows, samples = [], []
    for start, d in [(0, spec["test_intake_in"]), (3, spec["test_exhaust_in"])]:
        _positive(d)
        points = []
        for row in bench:
            x, q, cd = row[start:start + 3]
            _positive(x, q, cd - CD_HALF_STEP)
            f = q / (pi * d * x)
            lower = max(lower, f / (cd + CD_HALF_STEP))
            upper = min(upper, f / (cd - CD_HALF_STEP))
            points.append((x, q))
            samples.append((f, cd))
        value = interpolate_cfm(points, lift)
        flows.append("outside table" if value is None else f"{value:.2f}")
    result = [f"Bench at {lift:g} in and {drop:g} inH2O differential "
              f"({drop * PA_PER_INH2O:.1f} Pa), interpolated intake/exhaust "
              f"{'/'.join(flows)} CFM."]
    if lower > upper:
        result.append(f"No shared curtain flux fits all {len(samples)} rounded CDs.")
    else:
        mid = (lower + upper) / 2
        err = max(abs(f / mid - cd) for f, cd in samples)
        rho = 2 * drop * PA_PER_INH2O / (mid * MPS_PER_CFM_IN2)**2
        result.append(f"{len(samples)} CDs fit {lower:.5f}–{upper:.5f} CFM/in² "
                      f"(midpoint max |ΔCD| {err:.6f}, equivalent density "
                      f"{rho:.4f} kg/m³ under bench assumptions).")
    return result


def audit(spec, bench) -> list[str]:
    """Compare each printed timing basis separately. Differences are model minus print."""
    gross, net = lifts(spec["lobe_in"], spec["rocker"], spec["lash_in"])
    result = [f"Gross/net valve lift {gross:.4f}/{net:.4f} in "
              f"(print {spec['gross_in']:.3f}/{spec['true_in']:.4f} in, "
              f"Δ {gross-spec['gross_in']:+.4f}/{net-spec['true_in']:+.4f} in)."]

    def fmt(values):
        return "/".join(f"{v:g}" for v in values)

    def delta(a, b):
        return "/".join(f"{x-y:+g}" for x, y in zip(a, b, strict=True))

    for name, target, measured, spans in [
        ("0.006 in valve", "primary", "actual", "durations"),
        ("0.050 in lobe", "secondary", "actual050", "durations050"),
    ]:
        wanted, actual = timing(spec[target]), timing(spec[measured])
        result.append(f"{name} IVO/IVC/EVO/EVC cycle {fmt(wanted.cycle)}° "
                      f"(Δ {delta(wanted.cycle, spec[target+'720'])}°), "
                      f"true minus requested offsets {delta(spec[measured], spec[target])}°.")
        result.append(f"Requested → true duration {fmt(wanted.durations)} → "
                      f"{fmt(actual.durations)}° (print {fmt(spec[spans])}°, "
                      f"true Δ {delta(actual.durations, spec[spans])}°), "
                      f"overlap {wanted.overlap:g} → {actual.overlap:g}°, "
                      f"midpoints {fmt(wanted.centers)} → {fmt(actual.centers)}°, "
                      f"midpoint separation {wanted.separation:g} → {actual.separation:g}° cam.")
    primary = timing(spec["actual"])
    result.append(f"Printed overlap {spec['overlap']:g}°, true centers "
                  f"{fmt(spec['centers'])}°, separation {spec['separation']:g}° cam. "
                  f"True 0.006 in event deltas {primary.overlap-spec['overlap']:+g}°, "
                  f"{delta(primary.centers, spec['centers'])}°, "
                  f"{primary.separation-spec['separation']:+g}° cam.")
    return result + _bench(spec, bench, net)


def check():
    """Synthetic checks only. No PDF, files, or external libraries required."""
    assert lifts(0.25, 1.5, 0.125) == (0.375, 0.25)
    assert lifts(0.1, 1, 0.2) == (0.1, 0)
    event = timing((12, 42, 44, 10))
    assert event == Timing((348, 582, 136, 370), (234, 234), (105, 107), 22, 106)
    assert timing((-8, 20, 30, 4)).overlap == -4
    assert sum(event.durations) / 2 - 2 * event.separation == event.overlap
    points = [(0.1, 100), (0.2, 180), (0.4, 270)]
    assert interpolate_cfm(points, 0.1) == 100
    assert interpolate_cfm(points, 0.4) == 270
    assert isclose(interpolate_cfm(points, 0.3), 225)
    assert interpolate_cfm(points, 0.5) is None
    assert isclose(PA_PER_INH2O, 249.08891)
    assert isclose(MPS_PER_CFM_IN2, 0.73152)
    assert bench_cfm(2, 0, 0.75, 10, 1.2) == 0
    assert isclose(bench_cfm(2, 0.3, 0.75, 40, 1.2), 2 * bench_cfm(2, 0.3, 0.75, 10, 1.2))

    spec = {"test_intake_in": 2, "test_exhaust_in": 1.6, "bench_inh2o": 10}
    rows = [(x, bench_cfm(2, x, 0.75, 10, 1.2), 0.75,
             x, bench_cfm(1.6, x, 0.65, 10, 1.2), 0.65) for x in (0.1, 0.3)]
    assert "4 CDs fit" in _bench(spec, rows, 0.2)[1]
    rows[0] = (*rows[0][:-1], 0.5)
    assert "No shared" in _bench(spec, rows, 0.2)[1]
    for fn, args in [
        (lifts, (1, 0, 0)),
        (lifts, (1, 1, -1)),
        (timing, ((0, -180, 10, 10),)),
        (timing, ((0, 0, float("nan"), 0),)),
        (interpolate_cfm, (points + [points[0]], 0.1)),
        (bench_cfm, (2, 0.2, 0.75, -1, 1.2)),
        (bench_cfm, (2, 0.2, 0.75, 10, 0)),
    ]:
        try:
            fn(*args)
        except ValueError:
            continue
        raise AssertionError(f"{fn.__name__} accepted {args}")


if __name__ == "__main__":
    check()
