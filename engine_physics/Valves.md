# Valve events and steady port flow

[Python calculations](valves.py) · [Lean proofs](Valves.lean)

The cam determines when the valve can open. Lift and valve diameter set a reference flow area. A bench curve describes the flow at a specified pressure difference. The engine also needs a lift history, pressure histories on both sides, gas properties and a model for flow direction to turn those observations into trapped mass. Two timing thresholds and peak lift alone leave many possible histories.

## How to read the timing

Use inches throughout the lift calculation. For a constant rocker ratio and lash measured at the valve, gross lift is lobe lift times rocker ratio. Subtract lash from the unrounded result, clipping negative lift to zero. This approximation neglects deflection, inertia and variation of rocker ratio with angle.

The four signed offsets `io, ic, eo, ec` describe intake opening before TDC, intake closing after BDC, exhaust opening before BDC and exhaust closing after TDC. TDC and BDC are top and bottom dead center. Negative offsets reverse the indicated direction. Place firing TDC at 0° and the exhaust-to-intake transition at 360°. Keep the angles unwrapped across the 720° crank cycle.

| Derived quantity | Intake | Exhaust |
| --- | --- | --- |
| Opening angle | 360 − io | 180 − eo |
| Closing angle | 540 + ic | 360 + ec |
| Duration in crank degrees | 180 + io + ic | 180 + eo + ec |
| Event midpoint relative to 360° | (180 + ic − io) / 2 after | (180 + eo − ec) / 2 before |

Signed overlap is `io + ec`. A negative result indicates a closed interval between events. The cam turns once per two crank revolutions, so the midpoint separation in cam degrees equals half the sum of the two midpoint offsets. Midpoints can move with the lift threshold on asymmetric profiles. Inferring peak-lift positions from them would require more information.

### What the private sample shows

The audit reads the owner's local report, pages 3–5. The PDF and full bench table stay outside the source tree. The following are derived checks on this sample. “True” identifies a report label, with no assertion of independent physical measurement.

- Gross and net lift both calculate to 0.6176 in. The printed gross lift rounds to 0.618 in. Both requested timing rows convert exactly to their printed 720° coordinates.
- At 0.006 in **valve** lift the requested events yield the printed 294°/304° intake/exhaust durations and 79° overlap. The true events instead yield 298°/309° and 84°. Their 113°/106.5° midpoints agree with the printed true centers. Their midpoint separation is 109.75° cam, while the requested events give the printed 110°.
- At 0.050 in **lobe** lift both event sets agree. They give 243°/245° duration and 14° overlap. The 113°/117° midpoints here imply 115° cam separation at this threshold. These observations do not establish which internal definitions produced the labels.

## Flow at a specified pressure drop

For one valve per port use the **test** diameter D and lift L. The curtain is the cylindrical strip of area A = πDL. The running exhaust diameter on page 4 exceeds the page 3 valve diameter by 0.019 in. Neither running dimension replaces the test diameter in this calculation.

Assume steady, incompressible flow and a positive differential pressure Δp across the test piece. With density ρ, equating dynamic pressure to Δp gives the ideal velocity u. The dimensionless discharge coefficient CD relates measured volume flow Q to that ideal flow.

```text
u = √(2 Δp / ρ)          Q = CD · A · u          CD = Q / (A · u)
```

Use Pa, kg/m³, m² and m³/s in SI. At fixed density, geometry and CD, quadrupling Δp doubles Q. This scaling can fail with changing CD, compressibility or choking. The area is a reference even when the seat or port limits the flow. The Python function `bench_cfm` accepts inches, inH₂O and kg/m³ and returns cubic feet per minute.

- The chosen water-column convention uses 1000 kg/m³ and 9.80665 m/s². One inH₂O is then 249.08891 Pa and the sample's 28 inH₂O is about 6.97 kPa **differential**. Water temperature and calibration uncertainty are unspecified. Keep the induction rating in inHg separate.
- One CFM per in² is 0.3048³ / (60 × 0.0254²) = 0.73152 m/s. The bench density and actual versus corrected CFM basis are unspecified. Page 3 simulation air density describes a different reference condition.

### Checking the CD column without assuming a bench density

For each row set f = Q/A in CFM/in². Treat displayed Q, D and L as inputs and allow ±0.0005 for the last printed CD digit. For positive endpoints lo and hi the possible ideal flux lies in [f/hi, f/lo]. Intersect those intervals across both ports. The midpoint is a convenient consistency check. This fit reuses the printed coefficients, so it cannot independently validate them.

All 16 sample coefficients admit a common flux of about 148.920–148.950 CFM/in². The midpoint gives a maximum absolute CD residual below 0.00044. Applying ρ = 2 Δp / u² gives an equivalent density of about 1.175 kg/m³ under the stated assumptions. The range describes CD rounding only. Flow, geometry and pressure uncertainties remain unknown. No specific proprietary correction method follows from this agreement.

Between tabulated lifts use t = (L − L₀)/(L₁ − L₀) and Q = Q₀ + t(Q₁ − Q₀). Outside the measured range `interpolate_cfm` returns `None`. At the sample's net lift the interpolated intake/exhaust flows are 466.86/387.46 CFM at the bench pressure. These single-port estimates cannot determine engine CFM at any RPM.

## Verification

From the repository root run the synthetic checks and typecheck the proofs with Lean 4.36.

```sh
python3 -B engine_physics/valves.py
lean -DwarningAsError=true engine_physics/Valves.lean
```

`Valves` proves lash behavior, the coordinate round trip, event durations, midpoint and overlap identities, forward/inverse flow consistency, conditional pressure scaling, interpolation endpoints and bounds, and the coefficient interval inversion. These are exact rational statements. Circumference and speed are inputs to the proofs. The numerical approximation of π and square roots, PDF parsing, Python floating-point calculations and physical assumptions sit outside the proof boundary.
