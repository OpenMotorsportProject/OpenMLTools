# Filling and emptying one volume

[Python step and checks](exchange.py) · [Exact balance proofs](Exchange.lean) · [MIT control-volume first law](https://web.mit.edu/16.unified/www/SPRING/thermodynamics/notes/node18.html)

This component advances a uniform cylinder or plenum **given** the flows through its boundaries. It stands separately from the [closed cycle](Cycle.md). It supplies no valve, duct or turbocharger flow law and predicts no pressure waves.

## One time step

Supply positive elapsed time Δt in seconds, separate nonnegative inlet and outlet rates in kg/s and stream enthalpies h in J/kg. Hold these values constant over the step. Supply integrated heat Q into the gas and moving-boundary work W done by the gas, both in joules. For a monotone moving piston the caller supplies the final volume and `W = ∫p dV`. A rigid volume has zero boundary work. Stream enthalpy already includes flow work. Neglect changes in kinetic and potential energy.

```text
mi = ṁi Δt                             mo = ṁo Δt
m₁ = m₀ + mi − mo                      [kg]
U₁ = U₀ + mi hi − mo ho + Q − W        [J]
T₁ = U₁/(m₁ cv)                        [K]
p₁ = m₁ R T₁/V₁                        [Pa absolute]
```

Use illustrative constant ideal-gas properties R = 287 and cv = 718 J/(kg·K), with `u = cv T` and `h = (cv + R) T`. Both streams must use this same energy reference. Pass the returned state to the next step and update the rates and enthalpies as appropriate. The solver rejects nonpositive remaining mass, energy or volume. It cannot check whether supplied flow rates or work are physically achievable.

## Two rigid volumes, one shared transfer

Both synthetic volumes are 0.0015 m³ at 300 K. The donor starts with 0.002 kg, so `U = 0.002 × 718 × 300 = 430.8 J` and `p = 114800 Pa`. The receiver starts with 0.0015 kg, 323.1 J and 86100 Pa. Set heat and moving-boundary work to zero.

Prescribe 0.01 kg/s for 0.01 s. The donor's initial specific enthalpy is `(718 + 287) × 300 = 301500 J/kg`. Use the **same stream** on both sides. The receiver gains exactly the mass and energy the donor loses, namely 0.0001 kg and `0.0001 × 301500 = 30.15 J`. Recompute each temperature and absolute pressure from its new inventory.

| After one step | Mass (kg) | Energy (J) | T (K) | p (Pa) |
| --- | ---: | ---: | ---: | ---: |
| Donor | 0.0019 | 400.65 | 293.689 | 106765.60 |
| Receiver | 0.0016 | 353.25 | 307.495 | 94134.40 |
| Combined | 0.0035 | 753.90 | — | — |

The donor cools because a kilogram leaving carries enthalpy greater than the donor's initial internal energy per kilogram. Holding that enthalpy fixed across the step is an explicit approximation.

## Why a bench curve cannot supply the rate directly

For **actual** bench CFM, the mass-flow magnitude at that test point is `ρ Q_cfm × 0.3048³/60` kg/s. Density must match the station, absolute pressure and temperature of the reported volume. Standardized flow requires the specified standard density. Record the direction, lift and bench pressure difference separately. The pressure drop alone does not determine absolute density. Running flow also depends on changing upstream and downstream pressures, gas temperatures and valve opening, with possible reversal. See the [valve and bench calculations](Valves.md).

## Verification

```sh
python3 -B engine_physics/exchange.py
lean -DwarningAsError=true engine_physics/Exchange.lean
```

Python checks the example, simultaneous flow with heat and expansion work, and invalid inputs including mass and energy overdraw. In namespace `Exchange`, `massBalance` and `energyBalance` prove the step equations. `positiveState` gives sufficient inventory conditions. `sharedTransfer` proves cancellation of a common stream even with external heat and work. `gasLaw` recovers both state identities for nonzero denominators. The proofs use exact rational arithmetic and assume the supplied transfers. They do not establish floating-point accuracy or validate a running engine.
