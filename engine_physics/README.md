# Engine physics lab

**How does a line of engine specifications become a torque number?** Start with an idealized cylinder, calculate the heat released and the work at each crank angle, then account for the work lost before the flywheel. Follow a second path from a printed simulation report back to the equations its columns satisfy. The two paths answer different questions.

This is a separate Python, Rust and Lean project inside [OpenMLTools](../README.md). It has no vehicle connection. The [hardware experiment](hardware/README.md) goes from timing and flow measurements to cylinder pressure, trapped gas and work. The [independent Rust verifier](rust/README.md) runs Lean directly and includes proofs extracted from the Rust timing code.

## Run from the repository root

Run the engine verification directly with Cargo, then compare the two independent implementations with the second command.

```sh
cargo run --locked --offline --manifest-path engine_physics/rust/Cargo.toml
python3 -B engine_physics/hardware/run.py
```

For individual Python models and the original four-module check, use

```sh
python3 -B engine_physics/run.py --python-only
python3 -B engine_physics/cycle.py
python3 -B engine_physics/cycle.py --trace
python3 -B engine_physics/exchange.py
python3 -B engine_physics/run.py
```

Use Python 3.10 or later. The last command also requires [Lean 4.36.0](../lean-toolchain) and its bundled standard library. The default run needs no personal files or network. The Python demo produces **61.81449 kW and 196.76163 N·m** from a synthetic four-cylinder case at 3,000 rpm. The trace returns 721 rows including both endpoints. Change the burn profile, use `--motored` for fuel cutoff, or compare `--steps 180` and `--steps 720`.

For the private case only, use the original PDF and `pypdf` (tested with 7.3.1). This command verifies its SHA-256 before reading the 28 printed speeds, shows one selected row, and checks the equations in Lean. Add `--python-only` for a quicker comparison.

```sh
python3 -B engine_physics/run.py --report "$HOME/Desktop/sim_sample.pdf" --rpm 3000
```

## Test the model on withheld data

The [machine learning experiments](ml/README.md) cover the six papers, companion data and a [power study](ml/bridge/README.md) using the optional report. Run `python3 -B engine_physics/ml/run.py` for the separate study suite. It checks the new Lean modules. The original engine command above continues to check the four core modules independently.

## Follow the calculation

| Question | Implementation and evidence |
|---|---|
| Which equations are public, and what does SAE J1349 establish? | [Standards, model families and validation datasets](Sources.md) |
| Where do displacement, compression, piston speed, MEP and torque come from? | [Equations and proof boundaries](Equations.md) · [Python](mechanics.py) · [Lean](Mechanics.lean) |
| What do valve lift, event references and bench CFM tell us? | [Valvetrain and head flow](Valves.md) · [Python](valves.py) · [Lean](Valves.lean) |
| How do mass and energy move between two volumes? | [Filling and emptying](Exchange.md) · [Python](exchange.py) · [Lean](Exchange.lean) |
| How do pressure and volume make work? | [First-law simulator](Cycle.md) · [Python](cycle.py) · [Lean](Cycle.lean) |
| Why can the printed BSFC differ from fuel rate divided by flywheel power? | [Dynomation readout](Readout.md) · [Importer](readout.py) · [Audit](run.py) |
| What mathematical claims does the verifier check? | [Proof inventory and numerical controls](Equations.md#verification) · [Runner](proofs.py) |

**Current boundary.** The four-volume experiment couples the intake, moving cylinder, primary and collector with prescribed temperatures and reservoir pressures. The fired cycle still takes filling and losses as inputs. Hardware-to-torque prediction needs measured inlet and outlet conditions, wave dynamics, turbo maps, gas composition, combustion and loss calibration, and independent validation.

[Earlier automotive studies](../applied/README.md) · [Penn math guide](../applied/Math.md) · [Research queue](../applied/Research.md) · [Notebook](../Vault/Home.md)
