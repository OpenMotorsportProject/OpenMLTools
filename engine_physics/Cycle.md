# From a trapped charge to crankshaft work

[Run the Python model](cycle.py) · [Read the Lean proofs](Cycle.lean) · [Trace the underlying equations](Sources.md#public-equations-in-si-units)

What drives the answer? In this **synthetic** example, each cylinder receives 1,298.36 J of heat over two crank revolutions. The gas does 683.09 J of gross work. The remaining 615.27 J increases the gas's internal energy. Pumping and friction cost another 64.94 J of work, leaving 618.14 J at the crankshaft. Four cylinders at 3,000 rpm supply 100 such events per second, or **61.81 kW and 196.76 N·m**.

All inputs in [`Spec`](cycle.py) are illustrative. No report, manufacturer calibration or test measurement enters this calculation. Numerical agreement with a conservation law says nothing about the accuracy of the chosen inputs.

## Reproduce the example

Run from the repository root with Python 3.10+ and the [pinned Lean version](../lean-toolchain).

```sh
python3 -B engine_physics/cycle.py
python3 -B engine_physics/cycle.py --trace
python3 -B engine_physics/cycle.py --motored
python3 -B engine_physics/cycle.py --steps 720 --rpm 4000
python3 -B engine_physics/cycle.py --check
lean -DwarningAsError=true engine_physics/Cycle.lean
```

The default JSON includes the assumed inputs and the model outputs. The CSV trace covers **compression and expansion only**, from −180° to +180° of crank rotation about firing top dead center (TDC). Each step's heat and work belong to the interval ending on that row. The initial row has zero increments. The other two strokes enter through the prescribed charge and pumping work. The next cycle starts with a fresh charge, discarding the previous end state.

To change the combustion phasing with everything else held constant, compare two calls from the repository root.

```python
from engine_physics.cycle import Spec, simulate

for start in (-15, 0):
    run = simulate(Spec(burn_start_deg=start))
    peak = max(run.trace, key=lambda point: point.pressure_pa)
    print(start, peak.crank_deg, peak.pressure_pa, run.brake_torque_nm)
```

## One cylinder, one event

1. **Volume.** Use metres, crank radius `a = stroke/2`, rod length `L > a`, area `A = π bore²/4`, swept volume `Vs = A stroke` and clearance `Vc = Vs/(CR − 1)`. For crank angle θ converted to radians, let `z = a sin θ`. Then `V = Vc + A [a (1 − cos θ) + z²/(L + √(L² − z²))]`. Rationalizing the rod term avoids subtracting nearly equal lengths near TDC.
2. **Air-standard charge.** Use absolute reference pressure in Pa, temperature in K and specific gas constant R in J/(kg·K). Trapped air mass `m = [p_ref/(R T_ref)] Vs VE` in kg uses volumetric efficiency on that reference density basis exactly once. Fuel mass `mf = m/AFR` supplies energy only. The working gas keeps the air mass and fixed properties. With `k = γ − 1`, start at `U = m R T_ref/k` J. At every point `p = k U/V` and `T = k U/(m R)`. Initial cylinder pressure is therefore **81 kPa absolute** in the example, even though the density reference is 100 kPa.
3. **Prescribed heat.** Set `H = mf LHV release_fraction` J with LHV in J/kg. The release fraction sets net heat delivered to the gas. For `x = (angle − start)/duration` limited to [0,1], the cumulative fraction is `F(x) = x²(3 − 2x)`. This illustrative smooth curve releases half the heat at the midpoint. The default starts 15° before TDC and ends 35° after TDC. Changing these angles moves heat relative to piston motion. This model has no ignition chemistry, explicit wall heat transfer or measured burn profile.
4. **First law.** Let subscripts 0 and 1 denote adjacent grid points. Heat into the gas and work by the gas are positive. Apply trapezoidal pressure integration and solve the implicit energy equation algebraically.

```text
q  = H (F₁ − F₀)
d  = (V₁ − V₀)/2
a₀ = (k/V₀) d                      a₁ = (k/V₁) d
w  = (p₀ + p₁) d = a₀ U₀ + a₁ U₁
U₁ − U₀ = q − w
U₁ = [(1 − a₀) U₀ + q] / (1 + a₁)
```

Both factors `1 − a₀` and `1 + a₁` must be positive. Refine the grid if a factor fails. These guards preserve positive energy for a nonnegative heat increment. They do not ensure a sufficiently fine grid. The output `balance_error_j` reports `U_end − U_start + Σw − H` before pumping and friction.

## Whole engine

The two nonnegative loss inputs are mean effective pressures in Pa, each referenced to the swept volume. The pumping term represents the gas-exchange loop. The friction term excludes pumping.

```text
gross work        Wg = Σw
net indicated     Wi = Wg − pumping_loss_pa Vs
brake work        Wb = Wi − friction_loss_pa Vs
brake power        P = Wb cylinders rpm/120      [W]
mean brake torque  τ = Wb cylinders/(4π)          [N·m]
```

Work, volume and masses in the result refer to one cylinder. Power and torque refer to the whole engine. At fixed inputs rpm only scales the event rate. An engine speed sweep needs independent models or data for filling, combustion and losses. Valve flow, residuals, wave effects, blow-by and boost work are outside this solver. `--motored` cuts fuel, sets the burn fraction to zero throughout the trace and transfers no heat. Gross work then vanishes within rounding, and the negative brake work is the external drive requirement.

## What the checks establish

| Steps per stroke | Crank grid | Gross work (J) |
| ---: | ---: | ---: |
| 180 | 1° | 683.079146 |
| 360 | 0.5° | 683.087336 |
| 720 | 0.25° | 683.089384 |

[`check()`](cycle.py) requires the second change to be smaller than a third of the first and the last two values to agree within 0.01%. It also checks geometry, charge and heat, state and work at each step, cycle energy, speed and cylinder scaling, VE scaling and invalid inputs. The motored TDC pressure agrees with `p_start CR^γ` within 0.01%. A lossless 0.02° heat pulse centered on TDC approximates constant-volume heat addition. The resulting efficiency 0.553309 agrees with the ideal Otto limit `1 − CR^(1 − γ) = 0.553316` within 0.002% relative. These tolerances apply to the fixed controls.

[Lean](Cycle.lean) checks the following exact rational identities using `Std`.

| Component | Theorems in `Cycle` | Scope |
| --- | --- | --- |
| Slider-crank | `rodShortening`, `deadCenters`, `compression` | Rod projection given the right-triangle constraint, endpoint travel and volume ratio |
| Charge and gas | `charge`, `fuelHeat`, `initialGasLaw` | Recover mass and energy relations by clearing nonzero denominators |
| Heat | `burnEnds`, `burnMonotone` | Endpoints and monotonicity on the normalized interval |
| Pressure step | `trapezoid`, `firstLaw`, `positiveEnergy`, `reverseUnheated` | Work formula, conservation, positivity under the guards and reversal without heat |
| Grid | `stepBalance`, `gridBalance` | Folding any finite list of steps with nonzero denominators preserves `U + Wg − H F` |
| Shaft | `lossBudget`, `shaft` | Total loss work and `τ ω = P` |

Lean takes the grid coefficients and normalized burn coordinates as inputs. It does not establish the trigonometric evaluations, floating-point implementation, convergence, or agreement with hardware. A physical comparison needs matched engine geometry, intake reference, trapped mass, fuel properties, phased cylinder pressure and measured brake torque at the same operating point. Measurement uncertainty and model error remain unknown.
