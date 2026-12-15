# Checking the engine from Rust

The Rust executable builds its own examples, renders exact rational calls to Lean and checks the results. It reads no Python output. The timing crate also has a **source-level proof** from its Rust definitions. These two forms of evidence answer different questions.

## Direct offline check

From the repository root with a recent stable Cargo and [Lean 4.36.0](../../lean-toolchain) installed locally, run

```sh
cargo test --locked --offline --manifest-path engine_physics/rust/Cargo.toml
cargo run --locked --offline --manifest-path engine_physics/rust/Cargo.toml
```

The only Cargo dependency is [cam_timing](timing/src/lib.rs) in this repository. Set `LEAN` to an absolute executable path to override elan. The optional original report needs macOS, Swift and PDFKit. The [reader](src/pdf.swift) checks the SHA-256 and page count before it passes page text to the [Rust parser](src/spec.rs). No private PDF library is needed for public examples.

```sh
cargo run --locked --offline --manifest-path engine_physics/rust/Cargo.toml -- --report "$HOME/Desktop/sim_sample.pdf"
```

To compare the two independently generated runs, use `python3 -B engine_physics/hardware/run.py`. Add `--report "$HOME/Desktop/sim_sample.pdf"` to compare both PDF readers. The [comparison](../hardware/run.py) also runs Cargo tests. The [CI workflow](../../.github/workflows/check.yml) gives the standalone Rust route its own job so that a Python failure leaves that check available.

| Source | Public theorems | Public numerical cases | Additional report cases |
|---|---:|---:|---:|
| [Mechanics, valves, cycle and exchange](src/core_model.rs) | 57 | 49 | 112 |
| [Six ML study groups](src/learning.rs) | 41 | 32 | 0 |
| [Cam profiles](../hardware/profiles.rs) | 15 | 8 | 0 |
| [Geometry and pressure steps](src/paths.rs) | 20 | 32 | 0 |
| Total | **133** | **121** | **112** |

The hardware pressure cases switch to the supplied geometry on report runs. The 112 additional comparisons are four calculations at each of 28 speeds. The ML cases exercise specified examples, including a two-point kernel solve and a pressure step. Full training, holdout evaluation and EPA file digest checks remain in the [Python studies](../ml/README.md).

The [driver](src/main.rs) enforces the version, module inventory, ordered result indices and theorem counts. Its [Lean audit](Audit.lean) examines dependencies of every local theorem, including private and generated proofs. Only propositional extensionality, classical choice and quotient soundness are allowed. A local axiom and a native proof must both fail. Each exact fraction is checked against its Rust result. The joint run checks the ordered function and literal inputs of the generated calls, then compares both numerical answers and both Lean results. Maximum absolute error allowed is the larger of 2×10⁻¹³ and 2×10⁻¹² times the larger magnitude. The [duplicate-input control](../../verify/red/engine-hardware.txt) illustrates why checking only outputs is insufficient.

The separate [motored experiment](../hardware/README.md) compares 16 fields per case, 384 in total. With `--tsv`, a proof row has group, zero-based index, Rust value, Lean value, public theorem count and Lean expression. A sweep row has a case label, field index and value. Fields in order are rpm, low-threshold overlap (°), IVC volume ratio, trapped mass (mg), work (J), peak cylinder pressure (Pa), net inlet mass, reverse inlet mass and net outlet mass (mg), two integrated valve areas (m²·s), runner, primary, collector and clearance volumes (m³), then intake duration (°). Keep report-derived output local.

## Proving the Rust timing functions

The [Rust timing kernel](timing/src/lib.rs) takes signed tenths of a crank degree. It widens each i16 to i32 before subtraction. The [sweep](src/paths.rs) checks both intake and exhaust events at both checking heights against that kernel. Integer conversion rejects unrepresentable inputs. The three [Lean proofs](TimingProof.lean) import the [actual generated definitions](extracted/Funs.lean) from the [hax Lean backend](https://pereq.dev/hax/manual/lean/quick_start/). For every signed 16-bit input they establish successful return, including absence of arithmetic panic, and these results.

| Function | Exact result |
|---|---|
| advance(a,d) | a − d |
| duration(a,b,d) | b − a |
| overlap(a,b,i,e) | b − a + i − e |

A sign change in a disposable copy of the Rust source was extracted again. Lean then confronted r = a + d with the goal r = a − d and rejected the proof. Re-extracting the original restored all three proofs.

### Rebuild the source proof

On Apple Silicon with rustup, an installed Rust toolchain, elan and network access, run `engine_physics/rust/verify-extraction.sh`. This isolated [replay](verify-extraction.sh) uses about 14 GiB of disposable space. It verifies the hax archive, runs Charon and Aeneas, compares generated code byte for byte, loads the recorded [Lake dependencies](extracted/lake-manifest.json), builds the extraction and checks the proofs and axiom reports. The isolated toolchain uses **Lean 4.35.0** selected by hax. The repository’s ordinary checks stay on 4.36.0.

For another host with cargo-hax 0.5.0 already installed, copy only `timing/Cargo.toml` and `timing/src` into an empty disposable project. Run `cargo hax tools install` and `cargo hax into lean` there. In its `proofs/lean` directory compare `CamTiming/Extraction/Funs.lean` with the saved extraction, copy in the pinned Lake manifest, run `lake exe cache get`, `lake build`, then `lake env lean -DwarningAsError=true /absolute/path/to/TimingProof.lean`. The verified tool versions were Charon nightly-2026.10.31, Aeneas build-2b9e3ea and hax-lean v0.3.41.

The [hash inventory](extracted/verified.sha256) binds the source, proof and generated files for offline regression. A digest match checks the bytes. Rebuilding the source proof requires the extraction toolchain. The formal claim trusts the extractor and its Rust semantics. Floating-point geometry, PDF interpretation, ML fitting, convergence, physical calibration and agreement with proprietary software stay outside that claim.
