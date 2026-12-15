# From geometry to brake work

[Engine physics lab](README.md) · [Source register](Sources.md) · [Exact Lean definitions](Mechanics.lean) · [Report calculations](mechanics.py)

Use four strokes per cycle, two crank revolutions per firing event. Let N denote crank rpm and z the number of cylinders. Unless specified, physical dimensions below use SI and pressures are absolute. Mean effective pressure represents work divided by displacement. It need not equal a pressure at any crank angle.

## Geometry and mass

1. From bore B and stroke S, the piston crown's projected area is A = πB²/4. The swept volume per cylinder is Vₛ = AS and the whole-engine displacement is D = zVₛ. Doubling bore at fixed stroke quadruples D.
2. A geometric compression ratio r = (Vₛ + V꜀)/V꜀ gives clearance V꜀ = Vₛ/(r − 1), with r > 1. For crank radius a = S/2, rod length L > a, zero pin offset and crank angle θ from TDC, the axial rod projection is t = √(L² − a² sin²θ). Travel is a(1 − cosθ) + (a sinθ)²/(L + t). Multiply by A and add clearance to get V(θ). The rationalized form keeps precision near TDC.
3. Mean piston speed is 2SN/60 m/s. The piston travels twice the stroke per revolution, irrespective of the number of power strokes. With S in inches the same expression in ft/min is 2SN/12.
4. At reference gas density ρ = p/(RT), a supplied dimensionless filling ratio v gives air mass ρVₛv per cylinder. Fuel mass is air mass divided by the air-to-fuel mass ratio. The prescribed energy added is fuel mass × heating value × release fraction. Apply cylinder count, filling, and loss terms once each. Reference density and v must share a basis. A boosted filling ratio based on ambient density already includes the increased charge.
5. A reference volume flow for the whole engine at 100% filling is DN/2 per minute. In the printed units D is in cubic inches. Divide by 1,728 in³/ft³ to get DN/3456 ft³/min. With retained flow M in lb/min, the corresponding filling percentage is 100M/(ρDN/3456) if ρ is in lb/ft³. This interpretation is tested, not presumed, in the [readout](Readout.md).

## Work and pressure

For each closed step in the [cycle model](Cycle.md), the cylinder does work approximately equal to mean pressure times ΔV. The code solves the end pressure together with the energy balance, and sums the signed work. The [exchange model](Exchange.md) adds enthalpy and mass transfers for open volumes.

For gross work Wᵢ in J per cylinder and positive loss pressures F and P in Pa,

- Brake work per cylinder Wᵦ = Wᵢ − (F + P)Vₛ. Net indicated work already includes pumping, so use only F if starting from net work.
- Brake power in W is Wᵦ z N/120. Angular speed is 2πN/60 rad/s. Dividing gives torque Wᵦ z/(4π) in N·m. Thus BMEP = Wᵦ/Vₛ = 4πτ/D.
- A torque curve alone leaves the losses ambiguous. Add the same amount to indicated power and frictional loss, keeping the pumping term fixed. Brake power is unchanged. See `lossesNotUnique`.

For US mechanical horsepower, 1 hp supplies 33,000 ft·lbf/min. One psi times one cubic inch gives one inch-pound of work. Thus

```text
shaft hp = torque (lb·ft) × 2π × N / 33000
hp       = MEP (psi) × D (in³) × N / (2 × 12 × 33000)
MEP      = hp × 792000 / (D × N)
BMEP     = 48π × torque (lb·ft) / D
```

These conversions apply separately to indicated, brake, friction and pumping terms on a consistent basis. When losses are printed as positive magnitudes, subtract both from gross indicated power. Mechanical efficiency is 100 times brake divided by gross indicated power under this convention.

## Verification

The [verification runner](proofs.py) elaborates each file with warnings as errors. It inspects the declarations in Lean's compiled environment, including attributed theorems, private lemmas and generated proofs. It counts public source theorems separately. A control with an attributed theorem using `native_decide` must fail the dependency check before the study proofs run. Only Lean's standard propositional extensionality, classical choice and quotient soundness are allowed. Input variables are exact rational numbers. π, trigonometric evaluations, rod projections, heat schedule coordinates and pressure coefficients enter the algebra as supplied values or hypotheses. A theorem about the first law establishes conservation for the stated recurrence, independent of whether that recurrence represents a particular engine accurately.

| Module | Public theorems | Scope and representative names |
|---|---:|---|
| [Mechanics](Mechanics.lean) | 24 | Area scaling and compression, centered travel, distance, shaft conversion, pressure budget, loss ambiguity, force work, charge and fuel rates, heat basis, charge-loss proxy and zero increment. See `recoverPower`, `torqueMEP`, `alternativeFuel`, `proxyRemainder`. |
| [Valves](Valves.lean) | 12 | Lift and lash cases, event round trip, duration, center and overlap, flow and discharge coefficient, reference pressure scaling and interpolation. See `cycleRoundTrip` and `coefficientInterval`. |
| [Cycle](Cycle.lean) | 16 | Geometry, mass and energy input, smooth burn fraction on [0,1], pressure law, step positivity under step-size conditions, work, and gas energy over a finite list of steps. See `firstLaw`, `gridBalance` and `shaft`. |
| [Exchange](Exchange.lean) | 5 | Mass, enthalpy, heat, work, positivity, cancellation across a shared flow and state recovery. See `sharedTransfer`. |

Separate tests compare Python with exact Lean evaluations on 49 synthetic outputs and, for the private case, four quantities at every printed speed. The comparison uses relative tolerance 2×10⁻¹² or absolute tolerance 2×10⁻¹³. This samples implementation agreement. It does not prove Python execution, PDF parsing, floating-point rounding, the accuracy of time integration, or physical calibration. In particular, a proof for the algebra of an empirical proxy leaves the proxy itself open to falsification.

Negative controls include impossible geometry, singular denominators, missing units, repeated rows, a lost table cell, doubled force and torque, omitted pumping loss, overdrawn gas, incompatible event timing and an unstable step. A zero-fuel trace and a shrinking heat pulse check independent limiting cases. See the [cycle convergence table](Cycle.md) and the [root checks](../verify/README.md).
