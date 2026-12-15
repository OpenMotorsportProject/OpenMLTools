# From two timing rows to valve lift and effective area

[Python](profiles.py) · [Rust](profiles.rs) · [Lean](Profiles.lean) · [Timing and bench conventions](../Valves.md) · [Readout checks](../Readout.md)

The timing rows constrain the valve at particular lifts. Between those points several curves fit. In this report two such curves put the intake at **0.51471 in** and **0.44946 in** at 435° crank, despite matching every chosen anchor. That 0.06525 in difference matters when port pressure changes during a stroke.

## What the readout constrains

The [Dynomation 6 manual](https://www.motionsoftware.com/UpdaterData/Dynomation6/Dynomation-UsersManual.pdf) distinguishes desired inputs from timings evaluated on the generated curve. It also distinguishes bench-test valve diameters from the diameters installed in the simulated engine. The displayed acceleration rating is a relative index. Determining acceleration in m/s² would require a lift history and a time base.

Pages 3–5 of the pinned local example give the following checks. “Actual” means DM6’s reported true events, with no independent engine measurement implied.

| Timing basis | Intake duration | Exhaust duration | Signed overlap |
| --- | ---: | ---: | ---: |
| Requested at 0.006 in valve | 294° | 304° | 79° |
| Actual at 0.006 in valve | 298° | 309° | 84° |
| Requested and actual at 0.050 in lobe | 243° | 245° | 14° |

Firing TDC is 0°/720°. Gas-exchange TDC is 360°. In signed BTDC, ABDC, BBDC, ATDC order, convert `(io, ic, eo, ec)` to `(360−io, 540+ic, 180−eo, 360+ec)`. The Python code reuses [valves.timing and valves.lifts](../valves.py). Keep the differences unwrapped. Shift a query by any multiple of 720° to recover the same lift.

Use constant rocker ratio R and valve-side lash H in inches. The inner checking height at the valve is max(0, 0.050 R − H). The outer 0.006 in is already at the valve. Baseline peak lift is max(0, lobe lift × R − H). In this example R = 1.6 with zero lash, so the inner and peak heights are 0.0800 and 0.6176 in. This implementation assumes both lobes share the reported lift, ratio and lash.

## What we supply

For each valve, use the low threshold's midpoint for peak lift and put zero lift **6 crank degrees** outside each low crossing. Both choices are modeling assumptions. Seven knots then describe seat, low, inner, peak, inner, low, seat. The actual-basis zero endpoints in the example are 318°–628° intake and 93°–414° exhaust. Their 96° signed overlap includes 12° of assumed ramps. The 84° result at the low threshold remains unchanged.

In Python, `pair(spec, bench, **options)` returns intake then exhaust. In Rust use `pair(&spec, &bench, options)`. Each profile exposes the seven `knots`, zero endpoints `open_deg` and `close_deg`, `lift_in(deg)` and `area_m2(deg)`. Use finite crank angles in degrees.

The standalone profiles default to the actual timing rows to inspect the reported curve. The [coupled path sweep](paths.py) starts with requested timings so that its reference uses cam inputs alone. Its `true-events` case switches to the reported result.

| Python option | Rust field | Meaning |
| --- | --- | --- |
| `basis="actual"` | `requested=false` | Both timing rows come from the same basis. Select `"requested"` / `true` for the desired inputs. |
| `intake_advance=0`, `exhaust_advance=0` | Same | Positive values move that entire event earlier, in crank degrees. |
| `duration_delta=0` | Same | Add this many degrees to each valve's duration at both thresholds. Move openings earlier by half and closings later by half. |
| `lift_scale=1` | Same | Multiply net peak lift only. Each checking height and the lash convention stay fixed. |
| `shape="smooth"` | `linear=false` | Monotone Hermite cubic on each interval. Select `"linear"` / `true` to join the same knots with straight lines. |
| `exhaust_diameter="head"` | `block_exhaust=false` | Use running exhaust diameter from the head data. Select `"block"` / `true` to try the competing diameter. |

The constructors require one valve per port, ordered heights and angles, event length below 720°, and a peak within both tables' upper limits. A sweep describes a new candidate geometry. No cam grinding, spring dynamics, interference or clearance checks are implied.

On a segment from (a, A) to (b, B), define t = (θ − a)/(b − a). At each interior threshold choose the adjacent secant slope with smaller magnitude, keeping the sign of that branch. Set the slope to zero at the peak and both seats. Multiply the endpoint slopes by b − a to get m and n in inches.

```text
linear = A + t (B − A)
smooth = A + t² (3 − 2t) (B − A) + t (1 − t) ((1 − t) m − t n)
```

The shared endpoint slopes give a continuous first derivative across knots. The second derivative can jump. On each segment m/(B − A) and n/(B − A) lie in [0, 1], including the falling branch. The exact proof factors the difference of two normalized cubic values into nonnegative terms. This rules out excursions beyond the knot heights.

## From lift to flow area

Each bench row holds intake and exhaust triples of lift in inches, flow in CFM and dimensionless discharge coefficient Cd. The profile interpolates **Cd** linearly against lift on the corresponding side. [The steady bench audit](../Valves.md) separately interpolates flow in CFM. These operations need not agree at an intermediate lift.

For one valve with running diameter D and lift L in inches, use

```text
A_eff [m²] = Cd(L) × π × D × L × (0.0254)²
```

The printed Cd is assumed transferable to the running diameter. Applying the diameter a second time would count that change twice. Below the first measured lift, hold Cd at the first tabulated value, so area falls to zero at the seat. This extrapolation accounts for roughly 11.8% of intake and 13.0% of exhaust integrated effective area in the smooth example. A low-lift bench sweep below 0.200 in would directly test that assumption.

| Single change from actual, smooth, head | Intake ∫A_eff dθ | Exhaust ∫A_eff dθ | Zero-endpoint overlap |
| --- | ---: | ---: | ---: |
| Baseline | 328,935 | 288,155 | 96° |
| Linear shape | 315,357 | 274,802 | 96° |
| Requested timing | 329,960 | 289,048 | 91° |
| Intake advanced 4° | 328,935 | 288,155 | 100° |
| Duration increased 10° | 343,034 | 300,254 | 106° |
| Peak lift increased 10% | 344,782 | 302,440 | 96° |
| Block exhaust diameter | 328,935 | 285,274 | 96° |

Entries use mm²·crank degree, rounded to the nearest unit, summed every 0.25° on [0°,720°). Advancing one valve alone preserves its full-cycle area integral while moving that area relative to cylinder pressure. At peak lift the baseline areas are 1937 and 1681 mm². Choosing 1.881 instead of 1.900 in for the exhaust reduces its area by exactly 1% with Cd held fixed.

Effective area alone cannot give trapped mass. [Winroth, Ford and Alfredsson (2018)](https://link.springer.com/article/10.1007/s00348-017-2478-8) compared steady flow with transient exhaust blowdown. Their results motivate tests across pressure ratio and valve speed before applying a steady Cd curve dynamically. An angle-resolved lift trace would separately test the assumed ramps, shape and peak angle. No proprietary fitter or OE calibration is inferred here.

## Reproduce the checks

From the repository root, the synthetic case works without a private report.

```sh
python3 -B engine_physics/hardware/profiles.py
python3 -B - <<'PY'
from pathlib import Path
from engine_physics import proofs
from engine_physics.hardware import profiles
spec, bench = profiles.demo_spec()
for valve in profiles.pair(spec, bench):
    print(valve.knots)
    print(sum(valve.area_m2(j/4) for j in range(2880))*250000)
proofs.check_modules([(Path("engine_physics/hardware/Profiles.lean"), profiles.probes())])
PY
```

To reproduce the table locally, substitute `spec, bench, _ = readout.load(Path.home() / "Desktop/sim_sample.pdf")` after importing `readout` from `engine_physics`. Pass the corresponding single option to `pair`.

The Python and Rust modules expose `check()` for synthetic controls and `probes()` for the same eight numerical comparisons. The Lean statements cover exact rational timing, height, interpolation and area identities under their hypotheses. They take circumference as input. Floating arithmetic, angle wrapping, file parsing, physical assumptions and a real engine's response require separate tests.
