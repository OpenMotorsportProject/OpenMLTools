"""Uniform ideal gas, prescribed flows and boundary transfers. See Exchange.md."""
from dataclasses import dataclass
from math import isclose, isfinite

R, CV = 287.0, 718.0  # J/(kg K), constant illustrative properties


@dataclass(frozen=True)
class State:
    mass_kg: float
    energy_j: float
    volume_m3: float

    def __post_init__(self):
        for value in (self.mass_kg, self.energy_j, self.volume_m3):
            if not isfinite(value) or value <= 0:
                raise ValueError("mass, energy and volume must remain finite and positive")
        if not all(isfinite(x) and x > 0 for x in (self.temperature_k, self.pressure_pa)):
            raise ValueError("invalid gas state")

    @property
    def temperature_k(self):
        return self.energy_j / (self.mass_kg * CV)

    @property
    def pressure_pa(self):
        return self.mass_kg * R * self.temperature_k / self.volume_m3


@dataclass(frozen=True)
class Stream:
    rate_kg_s: float = 0.0
    h_j_kg: float = 0.0

    def __post_init__(self):
        if not all(isfinite(x) and x >= 0 for x in (self.rate_kg_s, self.h_j_kg)):
            raise ValueError("expected finite, nonnegative stream quantities")
        if self.rate_kg_s and not self.h_j_kg:
            raise ValueError("flowing gas requires positive enthalpy on this reference")


def step(s: State, dt_s: float, *, inlet: Stream = Stream(), outlet: Stream = Stream(),
         heat_j: float = 0, boundary_work_j: float = 0, end_volume_m3: float | None = None) -> State:
    """Hold rates and enthalpies constant. Heat enters and boundary work leaves."""
    if dt_s <= 0 or not all(map(isfinite, (dt_s, heat_j, boundary_work_j))):
        raise ValueError("expected positive time and finite transfers")
    v = s.volume_m3 if end_volume_m3 is None else end_volume_m3
    if boundary_work_j and (v - s.volume_m3) * boundary_work_j <= 0:
        raise ValueError("for a monotone stroke, boundary work must follow volume change")
    incoming, outgoing = inlet.rate_kg_s * dt_s, outlet.rate_kg_s * dt_s
    m = s.mass_kg + incoming - outgoing
    u = s.energy_j + incoming * inlet.h_j_kg - outgoing * outlet.h_j_kg
    return State(m, u + heat_j - boundary_work_j, v)


def example():
    donor = State(0.002, 430.8, 0.0015)
    receiver = State(0.0015, 323.1, 0.0015)
    shared = Stream(0.01, (CV + R) * donor.temperature_k)
    return step(donor, 0.01, outlet=shared), step(receiver, 0.01, inlet=shared)


def check():
    def close(a, b):
        if not isclose(a, b, rel_tol=1e-12, abs_tol=1e-12):
            raise AssertionError((a, b))

    a, b = example()
    close(a.mass_kg, 0.0019)
    close(b.energy_j, 353.25)
    close(a.mass_kg + b.mass_kg, 0.0035)
    close(a.energy_j + b.energy_j, 753.9)
    close(a.temperature_k, 293.6886087084)
    close(b.pressure_pa, 94134.4011142061)
    moved = step(a, 0.01, inlet=Stream(0.01, 301500), outlet=Stream(0.005, 295000),
                 heat_j=3, boundary_work_j=10, end_volume_m3=0.0016)
    close(moved.mass_kg, 0.00195)
    close(moved.energy_j, 400.65 + 30.15 - 14.75 + 3 - 10)
    for invalid in (lambda: step(a, 0), lambda: step(a, 1, outlet=Stream(0.003, 301500)),
                    lambda: step(a, 1, outlet=Stream(0.0015, 301500)),
                    lambda: step(a, 1, heat_j=-500), lambda: step(a, 1, boundary_work_j=1),
                    lambda: step(a, 1, end_volume_m3=0), lambda: Stream(-1, 301500),
                    lambda: Stream(1, 0), lambda: Stream(1, float("nan"))):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError("accepted invalid exchange")


if __name__ == "__main__":
    check()
    print("Synthetic transfer | mass (kg) | energy (J) | T (K) | absolute p (Pa)")
    for name, state in zip(("Donor", "Receiver"), example()):
        print(f"{name:18} | {state.mass_kg:.6f} | {state.energy_j:.2f} | "
              f"{state.temperature_k:.3f} | {state.pressure_pa:.2f}")
