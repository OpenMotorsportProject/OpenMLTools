---
tags: [openmltools, progress]
---
# Progress and next experiment

## 2026-12-15 · Engine learning studies

[Six papers and their companion experiments](../engine_physics/ml/README.md) now have offline tests. EngineBench, Bosch and compressor files have separate local replays. The [power study](../engine_physics/ml/bridge/README.md) withholds four adjacent rows at once. Its strongest point estimate at 3,000 rpm does not select the best method across the sweep. Validate choices on a different sweep before claiming generalization.

## 2026-12-15 · Engine physics

The [parallel lab](../engine_physics/README.md) connects valve events, ideal-gas exchange, cylinder work and a report audit. The next check needs a second independent run to test the proposed fuel and mass bases, followed by crank-resolved measurements to test combustion phasing. [Validation sources](../engine_physics/Sources.md#public-data-for-future-validation)

## 2026-12-14 · First reproducible series

The [original release](https://github.com/OpenMotorsportProject/OpenMLTools/tree/a51a3e85381c346b35fc5597a0d224641ed6350a) used five host languages. The links below follow the current examples.

| Workstream | Evidence retained | Remaining limit |
|---|---|---|
| Numerical examples | [42 outputs](../core/README.md), five ports, negative controls, Lean theorem | Scalar fixtures test calculations. Most do not fit complete models. |
| Reference comparisons | [Norris, Fisher, Weiss and Kapouleas](../experiments/README.md) | Fisher's normalized coefficients differ by up to 0.00010475. The historical software and individual decisions are unavailable. |
| Real-data classifiers | [Three models](../iris/README.md), 450 predictions per language | A single grouped split of one dataset cannot rank methods in general. |
| Embedded builds | [15 compiler and chip pairs](../embedded/README.md) and 12 distinct listing files | Emulation only. Measurements of execution time, stack and power on real boards are open. |
| Sequence learning | [Four-channel recall](../transformer/README.md) and a uniform-attention ablation | One seed, eight held-out assignments, no noisy or missing events. |
| Reproduction | [Commands and deliberate failures](../verify/README.md) | Recheck on any toolchain or evidence change. |

## 2026-12-14 · Catalog completion

The [catalog release](https://github.com/OpenMotorsportProject/OpenMLTools/tree/65be3ad6faca4de071c4c1efa7c0fb6505e3ecff) added [111 examples](Tools.md) across 15 families. The list identifies the operation compared across languages. Python runs the broader fits and controlled studies.

- [x] Hold out assignments and omission patterns before permutations. Use an explicit unknown class for missing or conflicting keys.
- [x] Compare majority, lookup, uniform and learned attention. The [three-parameter reader](../studies/neural/README.md) matched lookup on each of 1,920 questions at each of three seeds. These questions share eight assignments. [Individual predictions](../studies/neural/predictions.csv) preserve errors and tie behavior is tested separately.
- [x] Recheck the [32-parameter model](../transformer/README.md) separately. Its task, prior information and data differ, so the parameter counts do not measure a compression ratio.
- [x] Add [published numerical checks](../studies/signals/README.md), [Fisher-derived fit checks](../studies/classical/README.md), a [worked derivative](../studies/neural/README.md) and a [textbook gridworld](../studies/edge/README.md).
- [x] Run manual board tests on ESP32 and Nano R4. Retain [counter samples and protocol](Board-measurements.md) separately from the emulated compiler evidence.

## 2026-12-14 · Native Rust app and Fortran

- The [desktop app](../desktop/README.md) brings together 42 foundations and 111 study calculations. The [459 reference rows](../desktop/tests/expected.tsv) cover three inputs per example. The live signal, attention and quantization views have [separate tests](../desktop/src/lab.rs).
- Fortran joins Python, C, C++, Rust and Lean in the [host comparisons](../verify/README.md). The [historical replay](../experiments/reference.f90) covers Norris and Iris. The Fortran classifier runs on the host. The earlier [C board measurements](Board-measurements.md) and C and Rust instruction archives retain their original scope.

## Desktop distribution

The [verification guide](../desktop/BUILD.md) covers the Windows x64, Linux x64 and Apple silicon ZIPs. The release workflow authenticates the archives using GitHub Actions. Apple Developer ID, notarization and Windows Authenticode remain pending. The [security checks](../SECURITY.md) describe the separate scopes of source scanning, dependency alerts, artifact provenance and numerical tests.

## 2026-12-15 · Applied studies

The [automotive collection](../applied/README.md) adds 239 fuel map holdouts across two engines, a later-year fuel economy test, two EPA speed schedules and two synthetic studies of motion. The native Automotive tab compares two estimates on the Toyota map. The [search study](../applied/Search.md) reproduces a historical example and records a discrepancy in the seventh singular value.

Next, [test wider gaps](../applied/Research.md#engine-map-gaps) under the same error measures. Keep reconstruction of an EPA map separate from validation on independent measurements. Use the [mathematics guide](../applied/Math.md) and [study template](Study-template.md) for further cases.

## Open measurements

- [ ] Run the Teensy firmware with a working USB data link. No hardware claim follows from successful compilation.
- [ ] Measure stack high-water marks and calibrated energy on physical boards. The five originally surveyed MCU profiles have instruction replay only.
- [ ] Repeat sequence comparisons on independently recorded sensor sessions. Current specialty attention results use synthetic data.

## Handoff

Use `git log --oneline` to identify the version, then run the [checks](../verify/README.md). Record the question, input hashes, split, negative control and falsifying result before adding the next example. Keep one copy of each evidence file and link to it. The latest accepted evidence stays in Git until a documented replacement supersedes it. Prior commits preserve the historical version.

[Home](Home.md) · [Catalog](Catalog.md) · [Study template](Study-template.md)
