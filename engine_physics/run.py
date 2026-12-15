"""Run the engine lab and optionally compare the pinned local Dynomation report."""

import argparse
from math import isclose, pi
from pathlib import Path
import subprocess
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine_physics import cycle, exchange, mechanics as m, proofs, readout, valves


def check_importer():
    # The fourth percentage is absent. The last one still means spoilage.
    fixture = "4800 42.001 Lb/m 2.103 grains 19.00 % 19.00 % 3.7 %"
    if readout.table(12, fixture, [4800])[4800][-2:] != [None, 3.7]:
        raise AssertionError("blank cell shifted")
    for bad in ("", fixture.replace("Lb/m", "kg/h"), fixture + "\n" + fixture, fixture[:-6]):
        try:
            readout.table(12, bad, [4800])
        except ValueError:
            continue
        raise AssertionError("invalid input table passed")
    # A mock shaft with known work and indicated power. No vendor data required.
    s = dict(bore=4, stroke=3, rod=6, offset=0, cylinders=6, compression=9,
             density=0.075, afr=14, nitrous=0)
    n, t = 4400, 7 * 33000/(2*pi*4400)
    scale = 792000/(72*pi*n)
    retained = 0.075*72*pi*n/3456
    row = readout.Row(n, 7, t, 10, 1, 2, 100, 2200, 100, 70, 30,
                      10*scale, 7*scale, scale, 2*scale, 15, retained/.075, 15, 12, .5, 3.5,
                      retained, 0, 0, 0, 0, 0, 7, 7, t, t)
    tests = m.comparisons(s, row)
    for label, (obs, calc) in tests.items():
        if not obs.overlaps(calc) and label != "fuel via listed AFR (lb/h)":
            raise AssertionError(f"synthetic identity failed · {label}")
    alt = m.comparisons(s, row._replace(force=200, torque=2*t, pumping=0, exhaust=None))
    for k in ("brake from torque (hp)", "brake from losses (hp)", "BSFC via BASE (lb/hp·h)"):
        if alt[k][0].overlaps(alt[k][1]):
            raise AssertionError(f"failed negative control · {k}")
    if "loss partition (%)" in alt:
        raise AssertionError("treated missing exhaust as zero")


def scenario_spec(spec, r):
    """Conditional forward calculation. Prescribe printed VE and both loss MEPs once."""
    k = (spec["temp_f"] - 32) * 5/9 + 273.15
    rho = spec["density"] * 0.45359237 / 0.3048**3
    return cycle.Spec(
        bore_m=spec["bore"] * .0254, stroke_m=spec["stroke"] * .0254, rod_m=spec["rod"] * .0254,
        cylinders=int(spec["cylinders"]), compression_ratio=spec["compression"], rpm=r.rpm,
        reference_pa=rho * cycle.Spec.gas_constant_j_kg_k * k, reference_k=k, ve=r.ve / 100,
        afr=spec["afr"], pumping_loss_pa=r.pmep * 6894.757293168, friction_loss_pa=r.fmep * 6894.757293168,
    )


def scenario(spec, r):
    result = cycle.simulate(scenario_spec(spec, r))
    if not isclose(result.brake_power_w, result.brake_torque_nm * 2*pi*r.rpm/60, rel_tol=1e-11):
        raise AssertionError("conditional shaft balance")
    return result


def report(case, rpm):
    s, bench, rows = case
    row = next((x for x in rows if x.rpm == rpm), None)
    if row is None:
        raise ValueError("Choose a printed speed from 1600 to 7000 in steps of 200. No 7200 row was printed.")
    area, volume, clearance, maximum = m.geometry(s)
    print(f"\nDM6 FE Wave · {len(rows)} printed speeds · {rows[0].rpm}–{rows[-1].rpm} rpm"
          f" · configured through {s['finish']:g} rpm · SHA-256 verified")
    print(f"Swept {volume:.5f} in³ · per cylinder clearance {clearance:.4f} cc · BDC {maximum:.4f} cc")
    for value, key, digits in ((volume, "displacement", 1), (clearance, "clearance_cc", 1),
                               (maximum, "bdc_cc", 1), (s["rod"]/s["stroke"], "rod_ratio", 3)):
        if not m.printed(s[key], digits).overlaps(m.exact(value)):
            raise ValueError(f"geometry mismatch · {key}")
    print(f"Exhaust diameter · head {s['exhaust_in']} in · running {s['running_exhaust']:.3f} in")
    print("\n".join(valves.audit(s, bench)))
    tests = m.comparisons(s, row)
    print(f"\nAt {rpm} rpm · display intervals checked over all rows · agreement alone cannot identify a solver")
    print(f"{'Relationship':30} {'Printed':>11} {'Computed':>11} {'Fits':>8} {'Worst Δ':>11} {'rpm':>6}")
    # These regression counts were recorded after inspection. Discrepancies are evidence.
    exceptions = {"BASE as IMEP × area (lbf)": 3, "BSFC from brake (lb/hp·h)": 10,
                  "flow at ambient (lb/min)": 0, "fuel via listed AFR (lb/h)": 0, "grains if loss is share": 0}
    grouped = m.rows_summary(s, rows)
    if not exceptions.keys() <= grouped.keys() or len(grouped) != 22:
        raise AssertionError("relationship index changed")
    for name, values in grouped.items():
        n = len(values)
        hits = sum(item[1] for item in values)
        worst, _, delta = max(values, key=lambda item: abs(item[2]))
        expected_n = 27 if name == "loss partition (%)" else 28
        if n != expected_n or hits != exceptions.get(name, expected_n):
            raise AssertionError(f"result changed for {name} · {hits}/{n}")
        pair = f"{tests[name][0].mid:11.5f} {tests[name][1].mid:11.5f}" if name in tests else "   missing exhaust cell"
        print(f"{name:30} {pair}   {hits:2}/{n} {delta:11.6f} {worst:6}")
    print("\nCommon ranges inferred on these same rows")
    for key in m.implied(row):
        values = [m.implied(r)[key] for r in rows]
        lo, hi = max(x.lo for x in values), min(x.hi for x in values)
        if lo > hi:
            raise AssertionError("empty intersection · " + key)
        print(f"{key}   {lo:.9g} to {hi:.9g}")
    alt = m.base_brake(row.force, s["stroke"], s["cylinders"], rpm, row.friction, row.pumping)
    print(f"\nBSFC hypothesis at {rpm} rpm · {row.force:g} lbf × {s['stroke']:g} in × {s['cylinders']:g} × "
          f"{rpm} / 792000 − {row.friction:g} − {row.pumping:g} = {alt:.5f} hp")
    print(f"Fuel {row.fuel:g} lb/h ÷ {alt:.5f} hp = {row.fuel/alt:.6f} lb/(hp·h) · printed {row.bsfc:.3f}")
    print(f"Unmodeled · spark {row.spark:g}° BTDC · manifold/port {row.manifold:g}/{row.port:g} psi "
          f"(reference unresolved) · spoilage {row.spoilage:g}%")
    pred = scenario(s, row)
    print(f"Conditional cycle · printed VE, AFR and loss MEPs with synthetic burn and fuel heat · "
          f"{pred.brake_power_w / 745.699871582:.2f} hp vs printed {row.brake:.1f} hp. No calibration.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="skip Lean proofs and cross-checks")
    parser.add_argument("--report", type=Path, help="path to the original 17-page PDF, requires pypdf")
    parser.add_argument("--rpm", type=int, help="select a printed row with --report (default 3000)")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run without Python optimization so every check executes")
    if args.rpm is not None and args.report is None:
        parser.error("--rpm selects a report row. Use cycle.py --rpm for a synthetic case.")
    for fn in (check_importer, m.check, valves.check, exchange.check, cycle.check):
        fn()
    out = cycle.simulate()
    print(f"Synthetic four-stroke · {out.brake_power_w/1000:.5f} kW · {out.brake_torque_nm:.5f} N·m"
          f" · energy residual {out.balance_error_j:.2e} J per cylinder")
    print("Passed Python controls for tables, mechanics, valves, flow and the closed cycle.")
    case = readout.load(args.report) if args.report else None
    if case:
        report(case, args.rpm if args.rpm is not None else 3000)
    if not args.python_only:
        proofs.check(case)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Engine lab stopped. {exc}")
