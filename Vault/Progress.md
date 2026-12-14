---
tags: [openmltools, progress]
---
# Progress and next experiment

## 2026-12-14 · First reproducible series

| Workstream | Evidence retained | Remaining limit |
|---|---|---|
| Numerical examples | [42 outputs](../core/README.md), five ports, negative controls, Lean theorem | Scalar fixtures test calculations. Most do not fit complete models. |
| Reference comparisons | [Norris, Fisher, Weiss and Kapouleas](../experiments/README.md) | Fisher's normalized coefficients differ by up to 0.00010475. The historical software and individual decisions are unavailable. |
| Real-data classifiers | [Three models](../iris/README.md), 450 predictions per language | A single grouped split of one dataset cannot rank methods in general. |
| Embedded builds | [15 compiler and chip pairs](../embedded/README.md) and 12 distinct listing files | Emulation only. Measurements of execution time, stack and power on real boards are open. |
| Sequence learning | [Four-channel recall](../transformer/README.md) and a uniform-attention ablation | One seed, eight held-out assignments, no noisy or missing events. |
| Reproduction | [Commands and deliberate failures](../verify/README.md) | Recheck on any toolchain or evidence change. |

## Next experiment · Can a smaller model handle missing data?

- [ ] Define an explicit “unknown” label for a missing channel. Specify duplicate and conflicting keys before training.
- [ ] Hold out whole assignments and missing-key patterns before constructing permutations.
- [ ] Compare exact lookup, majority, uniform attention and learned attention on the same queries. Include parameter counts, log loss, per-pattern errors and multiple seeds.
- [ ] Add per-query predictions and tie tests to the five ports. Report failures and retain the previous model for comparison.
- [ ] Open a separate note for board measurements. Keep clock configuration, toolchain versions, workload, instrumentation uncertainty and raw traces together.

## Handoff

Use `git log --oneline` to identify the version, then run the [checks](../verify/README.md). Record the question, input hashes, split, negative control and falsifying result before adding the next example. Keep one copy of each evidence file and link to it. The latest accepted evidence stays in Git until a documented replacement supersedes it. Prior commits preserve the historical version.

[Home](Home.md) · [Catalog](Catalog.md) · [Study template](Study-template.md)
