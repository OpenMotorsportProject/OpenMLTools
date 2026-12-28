"""Compile each Lean module, inspect dependencies and compare live exact evaluations."""

from fractions import Fraction
from math import isclose, pi
import os
from pathlib import Path
import re
import shutil
import subprocess

from . import cycle, exchange, mechanics as m, valves

HERE = Path(__file__).resolve().parent
# Audit the actual declarations created by elaboration, including private and
# generated proofs. Only the public, source-level theorems contribute to the count.
IMPORTS = """import Lean.Elab.Command
import Lean.DeclarationRange
import Lean.Util.CollectAxioms"""
AUDIT = """
open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let mut publicCount := 0
  for (name, info) in env.constants.map₂.toList do
    if info.isTheorem then
      let dependencies ← collectAxioms name
      for used in dependencies do
        unless [``propext, ``Classical.choice, ``Quot.sound].contains used do
          throwError "unverified dependencies for {name}: {used}"
      if !isPrivateName name && (← findDeclarationRanges? name).isSome then
        publicCount := publicCount + 1
    else if info.isAxiom then
      throwError "unexpected local axiom {name}"
  IO.println s!"verified-theorems {publicCount}"
"""


def rat(number):
    """Embed only integers in Lean source. Treat the decimal representation as exact."""
    x = Fraction(str(number))
    return f"(({x.numerator} : Rat) / {x.denominator})"


def call(name, *args):
    return "(" + name + " " + " ".join(map(rat, args)) + ")"


def probes(case=None):
    """Python value vs Lean expression. Floating-point trigonometry precedes the checks."""
    data = {name: [] for name in ("Mechanics", "Valves", "Cycle", "Exchange")}

    def add(namespace, value, name, *args):
        data[namespace].append((value, call(namespace + "." + name, *args)))

    for n in (900, 3500, 6000):
        b = m.shaft_hp(123.4, n)
        add("Mechanics", b, "shaftHP", pi, 123.4, n)
        add("Mechanics", m.mep_psi(b, 345, n), "hpMEP", b, 345, n)
    for lobe, rocker, lash in [(0.2, 1.5, 0.01), (0.05, 1, 0.08)]:
        gross, net = valves.lifts(lobe, rocker, lash)
        add("Valves", gross, "grossLift", lobe, rocker)
        add("Valves", net, "netLift", lobe, rocker, lash)
    add("Valves", valves.interpolate_cfm([(0.2, 120), (0.5, 250)], 0.35),
        "blend", 120, 250, 0.5)
    for events in ((10, 42, 51, 15), (-3, 22, 35, -4)):
        e = "⟨" + ",".join(map(rat, events)) + "⟩"
        timing = valves.timing(events)
        for name, value in zip(("intakeDuration", "exhaustDuration", "overlap", "separation"),
                               (*timing.durations, timing.overlap, timing.separation)):
            data["Valves"].append((value, f"Valves.{name} {e}"))

    s = cycle.Spec()
    out = cycle.simulate(s)
    add("Cycle", out.air_kg, "air", s.reference_pa, out.swept_m3, s.ve, s.gas_constant_j_kg_k, s.reference_k)
    add("Cycle", out.fuel_kg, "fuel", out.air_kg, s.afr)
    add("Cycle", out.released_j, "released", out.fuel_kg, s.lhv_j_kg, s.release_fraction)
    add("Cycle", out.brake_work_j, "brake", out.gross_work_j, out.swept_m3,
        s.pumping_loss_pa, s.friction_loss_pa)
    add("Cycle", out.brake_torque_nm, "torque", out.brake_work_j, s.cylinders, pi)
    add("Cycle", out.brake_power_w, "power", out.brake_work_j, s.cylinders, s.rpm)
    k = s.gamma - 1
    for j in (1, 342, 360, 380, 720):
        p, q = out.trace[j-1:j+1]
        dv = (q.volume_m3 - p.volume_m3)/2
        a, b = k / p.volume_m3 * dv, k / q.volume_m3 * dv
        add("Cycle", q.energy_j, "advance", p.energy_j, q.step_heat_j, a, b)
        add("Cycle", q.pressure_pa, "pressure", q.energy_j, k, q.volume_m3)
        add("Cycle", q.step_work_j, "work", p.energy_j, q.energy_j, a, b)
        x = max(0, min(1, (q.crank_deg - s.burn_start_deg) / s.burn_duration_deg))
        add("Cycle", q.burned, "smooth", x)
    donor, receiver = exchange.example()
    for state, expr in [
        (donor, "Exchange.step ⟨2/1000, 4308/10⟩ (1/100) Exchange.closed ⟨1/100, 301500⟩ 0 0"),
        (receiver, "Exchange.step ⟨15/10000, 3231/10⟩ (1/100) ⟨1/100, 301500⟩ Exchange.closed 0 0"),
    ]:
        data["Exchange"].extend([(state.mass_kg, f"({expr}).m"), (state.energy_j, f"({expr}).u")])
    if case:
        spec, _, rows = case
        for r in rows:
            labels = m.comparisons(spec, r)
            add("Mechanics", labels["brake from torque (hp)"][1].mid, "shaftHP", pi, r.torque, r.rpm)
            add("Mechanics", labels["brake from losses (hp)"][1].mid, "brake", r.indicated, r.friction, r.pumping)
            add("Mechanics", labels["grains via fuel proxy"][1].mid, "proxyGrains", r.fuel, spec["afr"],
                r.rpm, spec["cylinders"], r.loss / 100)
            base = call("Mechanics.forceBrake", r.force, spec["stroke"], spec["cylinders"],
                        r.rpm, r.friction, r.pumping)
            data["Mechanics"].append((labels["BSFC via BASE (lb/hp·h)"][1].mid,
                                      f"Mechanics.bsfc {rat(r.fuel)} {base}"))
    return data


def check(case=None):
    check_modules([(HERE / (name + ".lean"), comparisons)
                   for name, comparisons in probes(case).items()])


def elaborate(lean, source, commands=()):
    program = "\n".join([IMPORTS, source, AUDIT, *commands]) + "\n"
    return subprocess.run([lean, "-DwarningAsError=true", "--stdin"], cwd=HERE,
                          input=program, capture_output=True, encoding="utf-8", timeout=120)


def audit_control(lean):
    # Attribute syntax used to hide this declaration from a line-oriented inventory.
    example = """namespace AuditControl
@[simp] theorem attributed : (1 : Nat) + 1 = 2 := by native_decide
end AuditControl"""
    probe = elaborate(lean, example)
    log = probe.stdout + probe.stderr
    if not (probe.returncode and "AuditControl.attributed" in log and
            ("unexpected local axiom" in log or "unverified dependencies" in log)):
        raise ValueError("Expected rejection of an attributed theorem using a native axiom")


def check_modules(modules):
    """Verify one named Lean namespace per file with nonempty numerical probes."""
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    expected = (HERE.parent / "lean-toolchain").read_text().strip().split(":v")[-1]
    hint = f"Select Lean {expected} with LEAN or use --python-only to skip proofs."
    try:
        version = subprocess.run([lean, "--version"], encoding="utf-8", cwd=HERE,
                                 capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"Cannot check Lean at {lean}. {error}. {hint}") from error
    if version.returncode:
        raise ValueError(f"Lean version check at {lean} exited {version.returncode}. {hint}")
    if f"version {expected}," not in version.stdout:
        raise ValueError(f"Unexpected version from {lean}. {hint}")
    audit_control(lean)
    observed = {}
    for path, comparisons in modules:
        name = path.stem
        if not comparisons:
            raise ValueError(f"missing Python comparisons for {name}")
        source = path.read_text(encoding="utf8")
        commands = ['def fractionText (x : Rat) := s!"{x.num}/{x.den}"']
        for _, expr in comparisons:
            commands.append(f'#eval IO.println ("result " ++ fractionText ({expr}))')
        proc = elaborate(lean, source, commands)
        if proc.returncode:
            raise ValueError(f"{name} failed Lean verification\n{proc.stdout[:1600]}{proc.stderr[:500]}")
        counts = re.findall(r"^verified-theorems ([0-9]+)$", proc.stdout, re.M)
        if len(counts) != 1 or int(counts[0]) == 0:
            raise ValueError(f"missing or ambiguous Lean declaration count for {name}")
        values = [Fraction(x) for x in re.findall(r"^result (.+)$", proc.stdout, re.M)]
        if name in observed:
            raise ValueError(f"duplicate Lean module {name}")
        observed[name] = (int(counts[0]), list(map(float, values)))
        for value, (want, expr) in zip(values, comparisons, strict=True):
            if not isclose(float(value), want, rel_tol=2e-12, abs_tol=2e-13):
                raise ValueError(f"Lean disagrees on {expr} by {float(value)-want}")
        print(f"{name:11} {int(counts[0]):2} public theorems checked   {len(values):3} Python/Lean comparisons")
    return observed
