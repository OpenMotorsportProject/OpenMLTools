"""Four-stroke accounting in the units of the printed tables. See Equations.md."""

from dataclasses import dataclass
from math import isfinite, pi

# 33,000 ft·lbf per minute per mechanical hp, 12 in/ft, two turns per cycle.
HP_FACTOR = 33_000 * 12 * 2
HP_HOUR_BTU = (550 * 0.3048 * 0.45359237 * 9.80665) * 3600 / 1055.05585262


@dataclass(frozen=True)
class Band:
    """Printed center and half-last-place limits, with interval arithmetic."""
    mid: float
    lo: float
    hi: float

    def __post_init__(self):
        if not (isfinite(self.lo) and self.lo <= self.mid <= self.hi and isfinite(self.hi)):
            raise ValueError("invalid display interval")

    def overlaps(self, other):
        return self.lo <= other.hi and other.lo <= self.hi

    def __add__(self, other):
        other = exact(other)
        return Band(self.mid + other.mid, self.lo + other.lo, self.hi + other.hi)

    __radd__ = __add__

    def __sub__(self, other):
        other = exact(other)
        return Band(self.mid - other.mid, self.lo - other.hi, self.hi - other.lo)

    def __mul__(self, other):
        other = exact(other)
        ends = [a*b for a in (self.lo, self.hi) for b in (other.lo, other.hi)]
        return Band(self.mid * other.mid, min(ends), max(ends))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = exact(other)
        if other.lo <= 0 <= other.hi:
            raise ValueError("denominator interval contains zero")
        return self * Band(1/other.mid, 1/other.hi, 1/other.lo)


def exact(x):
    return x if isinstance(x, Band) else Band(x, x, x)


def printed(x, places=1):
    half = 0.5 * 10**(-places)
    return Band(x, x - half, x + half)


def geometry(spec):
    b, s, rod, z, cr = (spec[k] for k in ("bore", "stroke", "rod", "cylinders", "compression"))
    if (not all(isfinite(v) and v > 0 for v in (b, s, rod, z, cr)) or
            int(z) != z or cr <= 1 or rod <= s/2 or spec["offset"] != 0):
        raise ValueError("require positive centered geometry, integer cylinder count and CR > 1")
    area = pi * b**2 / 4
    swept_cc = area * s * 2.54**3
    clearance_cc = swept_cc / (cr - 1)
    return area, area * s * z, clearance_cc, swept_cc + clearance_cc


def shaft_hp(torque_lbft, rpm):
    return torque_lbft * rpm * (2 * pi / 33_000)


def mep_psi(power_hp, displacement_in3, rpm):
    if displacement_in3 <= 0 or rpm <= 0:
        raise ValueError("MEP conversion needs positive volume and rpm")
    return power_hp * HP_FACTOR / (displacement_in3 * rpm)


def base_brake(force_lbf, stroke_in, cylinders, rpm, friction_hp, pumping_hp):
    """Hypothesis only. Treat BASE force as a mean indicated force on one piston."""
    return force_lbf * stroke_in * cylinders * rpm / HP_FACTOR - friction_hp - pumping_hp


def comparisons(spec, r):
    """Each entry is (reported interval, computed interval). Never substitute a missing cell."""
    area, disp, _, _ = geometry(spec)
    rpm = r.rpm
    b, t, i, f, p = map(printed, (r.brake, r.torque, r.indicated, r.friction, r.pumping))
    fuel, mass, bsfc = printed(r.fuel), printed(r.retained, 3), printed(r.bsfc, 3)
    charge = printed(spec["density"], 5) * disp * rpm / 3456
    alt = base_brake(printed(r.force, 0), spec["stroke"], spec["cylinders"], rpm, f, p)
    tests = {
        "brake from torque (hp)": (b, shaft_hp(t, rpm)),
        "brake from losses (hp)": (b, i - f - p),
        "mechanical efficiency (%)": (printed(r.mechanical), b * 100 / i),
        "piston speed (ft/min)": (printed(r.speed, 0), exact(2 * spec["stroke"] * rpm / 12)),
        "IMEP (psi)": (printed(r.imep), mep_psi(i, disp, rpm)),
        "BMEP (psi)": (printed(r.bmep), mep_psi(b, disp, rpm)),
        "FMEP (psi)": (printed(r.fmep), mep_psi(f, disp, rpm)),
        "PMEP (psi)": (printed(r.pmep), mep_psi(p, disp, rpm)),
        "BMEP from losses (psi)": (printed(r.bmep), printed(r.imep) - printed(r.fmep) - printed(r.pmep)),
        "VE from retained (%)": (printed(r.ve), mass * 100 / charge),
        "BASE as IMEP × area (lbf)": (printed(r.force, 0), printed(r.imep) * area),
        "BSFC from brake (lb/hp·h)": (bsfc, fuel / b),
        "BSFC via BASE (lb/hp·h)": (bsfc, fuel / alt),
        "flow at ambient (lb/min)": (mass, printed(r.cfm) * printed(spec["density"], 5)),
        "fuel via listed AFR (lb/h)": (fuel, mass * 60 / spec["afr"]),
        "grains via fuel proxy": (
            printed(r.grains, 3),
            fuel * (spec["afr"] / 60) * (14000 / (rpm * spec["cylinders"]))
            * (printed(r.loss, 2) / 100) * (exact(1) + printed(r.loss, 2) / 100),
        ),
        "grains if loss is share": (
            printed(r.grains, 3),
            mass * (14000 / (rpm * spec["cylinders"])) * printed(r.loss, 2) / (exact(100) - printed(r.loss, 2)),
        ),
    }
    if r.exhaust is not None:
        tests["loss partition (%)"] = (printed(r.loss, 2), printed(r.reversion, 2) + printed(r.exhaust, 2))
    if spec["nitrous"] == 0:
        for label, before, after, main in (
            ("hp", r.base_hp, r.nitrous_hp, r.brake), ("lb·ft", r.base_torque, r.nitrous_torque, r.torque)
        ):
            tests[f"baseline matches ({label})"] = (exact(before), exact(main))
            tests[f"zero request ({label})"] = (exact(after), exact(before))
    return tests


def implied(r):
    """Ratios inferred from two columns, not independently measured fuel or gas properties."""
    mass, fuel = printed(r.retained, 3), printed(r.fuel)
    return {
        "retained / airflow (lb/ft³)": mass / printed(r.cfm),
        "retained / fuel (lb/lb)": mass * 60 / fuel,
        "effective heating value (Btu/lb)": exact(100 * HP_HOUR_BTU) / printed(r.bsfc, 3) / printed(r.efficiency),
    }


def rows_summary(spec, rows):
    grouped = {}
    for r in rows:
        for label, (observed, computed) in comparisons(spec, r).items():
            grouped.setdefault(label, []).append((r.rpm, observed.overlaps(computed), computed.mid - observed.mid))
    return grouped


def check():
    from math import isclose
    spec = dict(bore=4, stroke=3, cylinders=6, rod=6, offset=0, compression=9)
    area, disp, vc, vb = geometry(spec)
    assert isclose(area, 4*pi) and isclose(disp, 72*pi) and isclose(vb/vc, 9)
    # A 100 lbf·ft shaft completes 3000 revolutions in one minute.
    b = shaft_hp(100, 3000)
    assert isclose(b * 33_000, 600_000*pi)
    assert isclose(mep_psi(b, disp, 3000), 100 * 48 * pi / disp)
    assert isclose(base_brake(100, 3, 6, 4400, 1, 2), 7)
    assert not printed(7).overlaps(exact(base_brake(100, 3, 6, 4400, 1, 0)))
    assert isclose(HP_HOUR_BTU, 2544.43358, abs_tol=1e-5)
    assert (printed(3) - printed(2)).overlaps(printed(1.1))
    assert not (printed(3) - printed(2)).overlaps(printed(1.2))
    assert (printed(-2) * printed(3)).lo < -6.2
    for bad in (lambda: geometry(dict(spec, compression=1)), lambda: geometry(dict(spec, offset=1)),
                lambda: geometry(dict(spec, cylinders=3.5)), lambda: mep_psi(10, 100, 0),
                lambda: exact(1) / printed(0), lambda: exact(float("nan"))):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("invalid mechanics case accepted")
