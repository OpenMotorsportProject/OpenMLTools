"""Synthetic four-stroke cycle. See Cycle.md for assumptions and proof scope."""
import argparse
import csv
from dataclasses import asdict, dataclass, fields, replace
import json
import math
import sys


@dataclass(frozen=True)
class Spec:
    """Illustrative inputs only. Pressures are absolute except the loss MEPs."""
    bore_m: float = 0.086
    stroke_m: float = 0.086
    rod_m: float = 0.143
    compression_ratio: float = 10.0
    cylinders: int = 4
    rpm: float = 3000.0
    reference_pa: float = 100000.0
    reference_k: float = 300.0
    gas_constant_j_kg_k: float = 287.0
    gamma: float = 1.35
    ve: float = 0.90
    afr: float = 14.7
    lhv_j_kg: float = 43e6
    release_fraction: float = 0.85
    fuel_enabled: bool = True
    burn_start_deg: float = -15.0
    burn_duration_deg: float = 50.0
    pumping_loss_pa: float = 30000.0
    friction_loss_pa: float = 100000.0
    steps_per_stroke: int = 360

    def validate(self) -> None:
        for name, value in asdict(self).items():
            if name == "fuel_enabled":
                if type(value) is not bool:
                    raise ValueError("fuel_enabled must be a boolean")
            elif name in ("steps_per_stroke", "cylinders"):
                if type(value) is not int or value < 1:
                    raise ValueError(f"{name} must be a positive integer")
            elif type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            elif name in ("pumping_loss_pa", "friction_loss_pa", "release_fraction"):
                if value < 0:
                    raise ValueError(f"{name} must be nonnegative")
            elif name != "burn_start_deg" and value <= 0:
                raise ValueError(f"{name} must be positive")
        if self.rod_m <= self.stroke_m / 2:
            raise ValueError("rod length must exceed crank radius")
        if self.compression_ratio <= 1 or self.gamma <= 1:
            raise ValueError("compression ratio and gamma must exceed one")
        if self.release_fraction > 1:
            raise ValueError("release fraction must be at most one")
        end = self.burn_start_deg + self.burn_duration_deg
        if not -180 <= self.burn_start_deg < end <= 180:
            raise ValueError("burn must fit inside the closed interval [-180, 180]")


@dataclass(frozen=True)
class Point:
    crank_deg: float
    volume_m3: float
    burned: float
    energy_j: float
    pressure_pa: float
    temperature_k: float
    step_heat_j: float
    step_work_j: float
    gross_work_j: float


@dataclass(frozen=True)
class Result:
    swept_m3: float
    air_kg: float
    fuel_kg: float
    released_j: float
    gross_work_j: float
    pumping_loss_j: float
    friction_loss_j: float
    brake_work_j: float
    brake_power_w: float
    brake_torque_nm: float
    balance_error_j: float
    trace: tuple[Point, ...]


def _burn(s: Spec, angle: float) -> float:
    if angle <= s.burn_start_deg:
        return 0.0
    if angle >= s.burn_start_deg + s.burn_duration_deg:
        return 1.0
    x = (angle - s.burn_start_deg) / s.burn_duration_deg
    return x*x*(3 - 2*x)


def _travel(s: Spec, angle: float) -> float:
    theta = math.radians(angle)
    radius = s.stroke_m / 2
    # Rationalized rod shortening avoids subtracting two nearly equal lengths.
    offset = radius * math.sin(theta)
    shortening = offset * offset / (s.rod_m + math.sqrt((s.rod_m - offset) * (s.rod_m + offset)))
    return radius * (1 - math.cos(theta)) + shortening


def simulate(s: Spec = Spec()) -> Result:
    """One closed BDC-to-BDC trace, followed by whole-cycle loss accounting."""
    s.validate()
    area = math.pi * s.bore_m * s.bore_m / 4
    swept = area * s.stroke_m
    clearance = swept / (s.compression_ratio - 1)
    r, t, k = s.gas_constant_j_kg_k, s.reference_k, s.gamma - 1
    air = s.reference_pa / (r * t) * swept * s.ve
    fuel = air / s.afr if s.fuel_enabled else 0.0
    released = fuel * s.lhv_j_kg * s.release_fraction
    # Air-standard model. Fuel adds energy only.
    u = air * r * t / k
    gross = 0.0
    points: list[Point] = []
    n = s.steps_per_stroke
    for i in range(-n, n + 1):
        angle = 180.0 * i / n
        v = clearance + area * _travel(s, angle)
        burned = _burn(s, angle) if s.fuel_enabled else 0.0
        q = work = 0.0
        if points:
            prev = points[-1]
            d = (v - prev.volume_m3) / 2
            a, b = k / prev.volume_m3 * d, k / v * d
            if not (1 - a > 0 and 1 + b > 0):
                raise ValueError("pressure step is too large, increase steps_per_stroke")
            q = released * (burned - prev.burned)
            u = ((1 - a) * prev.energy_j + q) / (1 + b)
            work = a * prev.energy_j + b * u
            gross += work
        pressure, temperature = k / v * u, k * u / (air * r)
        if not all(math.isfinite(y) and y > 0 for y in (u, v, pressure, temperature)):
            raise ValueError("nonpositive or nonfinite thermodynamic state")
        points.append(Point(angle, v, burned, u, pressure, temperature, q, work, gross))

    pumping = s.pumping_loss_pa * swept
    friction = s.friction_loss_pa * swept
    brake = gross - pumping - friction
    power = brake * s.cylinders * (s.rpm / 120)
    torque = brake * s.cylinders / (4 * math.pi)
    balance_error = u - points[0].energy_j + gross - released
    if not all(map(math.isfinite, (power, torque, balance_error))):
        raise ValueError("nonfinite cycle output")
    return Result(swept, air, fuel, released, gross, pumping, friction, brake,
                  power, torque, balance_error, tuple(points))


def check() -> None:
    """Synthetic controls, independent of any engine report or fitted data."""
    def close(x: float, y: float, rel: float = 1e-11) -> None:
        if not math.isclose(x, y, rel_tol=rel, abs_tol=1e-9):
            raise AssertionError((x, y))

    s = Spec()
    out = simulate(s)
    first, tdc, last = out.trace[0], out.trace[s.steps_per_stroke], out.trace[-1]
    close(first.volume_m3 - tdc.volume_m3, out.swept_m3)
    close(last.volume_m3 / tdc.volume_m3, s.compression_ratio)
    radius = s.stroke_m / 2
    close(_travel(s, 90), radius + s.rod_m - math.sqrt(s.rod_m**2 - radius**2))
    close(first.pressure_pa, s.reference_pa * s.ve * (1 - 1 / s.compression_ratio))
    close(out.fuel_kg * s.afr, out.air_kg)
    close(out.released_j, out.air_kg / s.afr * s.lhv_j_kg * s.release_fraction)
    close(tdc.burned, 0.216)
    close(math.fsum(p.step_heat_j for p in out.trace), out.released_j)
    close(out.balance_error_j, 0)
    for p, q in zip(out.trace, out.trace[1:]):
        if not 0 <= p.burned <= q.burned <= 1:
            raise AssertionError("invalid burn fraction")
        close(q.pressure_pa * q.volume_m3, out.air_kg * s.gas_constant_j_kg_k * q.temperature_k)
        close(q.step_work_j, (p.pressure_pa + q.pressure_pa) * (q.volume_m3 - p.volume_m3) / 2)
        close(q.energy_j - p.energy_j + q.step_work_j, q.step_heat_j)
    close(out.brake_torque_nm * 2 * math.pi * s.rpm / 60, out.brake_power_w)
    single = simulate(replace(s, cylinders=1))
    close(single.brake_power_w * s.cylinders, out.brake_power_w)
    faster = simulate(replace(s, rpm=s.rpm * 2))
    close(faster.brake_power_w, 2 * out.brake_power_w)
    close(faster.brake_torque_nm, out.brake_torque_nm)
    close(simulate(replace(s, ve=s.ve / 2)).gross_work_j, out.gross_work_j / 2)

    motor = simulate(replace(s, fuel_enabled=False))
    close(motor.fuel_kg, 0)
    close(motor.trace[-1].burned, 0)
    close(motor.gross_work_j, 0)
    close(motor.brake_work_j, -(s.pumping_loss_pa + s.friction_loss_pa) * out.swept_m3)
    close(motor.trace[-1].energy_j, first.energy_j)
    close(motor.trace[s.steps_per_stroke].pressure_pa,
          first.pressure_pa * s.compression_ratio**s.gamma, rel=1e-4)
    # A narrow pulse straddling TDC approaches constant-volume heat addition.
    otto = simulate(replace(s, burn_start_deg=-0.01, burn_duration_deg=0.02,
                            pumping_loss_pa=0, friction_loss_pa=0))
    close(otto.brake_work_j / otto.released_j,
          1 - s.compression_ratio**(1 - s.gamma), rel=2e-5)
    coarse = simulate(replace(s, steps_per_stroke=180)).gross_work_j
    fine = simulate(replace(s, steps_per_stroke=720)).gross_work_j
    if not 0 < abs(out.gross_work_j - fine) < abs(coarse - out.gross_work_j) / 3:
        raise AssertionError("expected decreasing work differences under refinement")
    close(out.gross_work_j, fine, rel=1e-4)
    for change in (dict(ve=0), dict(afr=0), dict(rod_m=s.stroke_m/2), dict(gamma=1),
                   dict(compression_ratio=1), dict(release_fraction=1.1), dict(rpm=math.nan),
                   dict(steps_per_stroke=1), dict(steps_per_stroke=0), dict(cylinders=1.5),
                   dict(burn_duration_deg=0), dict(burn_start_deg=140), dict(friction_loss_pa=-1)):
        try:
            simulate(replace(s, **change))
        except ValueError:
            continue
        raise AssertionError(f"accepted invalid input {change}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rpm", type=float, default=Spec.rpm)
    parser.add_argument("--steps", type=int, default=Spec.steps_per_stroke, help="steps per stroke")
    parser.add_argument("--motored", action="store_true", help="disable heat release")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--trace", action="store_true", help="print the closed trace in CSV")
    modes.add_argument("--check", action="store_true", help="run fixed synthetic checks only")
    args = parser.parse_args()
    if args.check:
        check()
        print("Synthetic cycle checks passed")
        return
    spec = Spec(rpm=args.rpm, steps_per_stroke=args.steps,
                fuel_enabled=not args.motored)
    try:
        result = simulate(spec)
    except ValueError as exc:
        parser.error(str(exc))
    if args.trace:
        writer = csv.writer(sys.stdout)
        writer.writerow(f.name for f in fields(Point))
        writer.writerows(vars(point).values() for point in result.trace)
    else:
        summary = {k: v for k, v in vars(result).items() if k != "trace"}
        print(json.dumps({"synthetic_inputs": asdict(spec), "model_outputs": summary}, indent=2))


if __name__ == "__main__":
    main()
