# OpenMLTools

Trace one prediction from arithmetic to assembly. Fit the same classifier in five languages. Then check what a 32-parameter transformer can learn from four telemetry flags.

**This is a public engineering reference. It has not been peer reviewed, is not for submission and does not claim a comprehensive literature review.** The [catalog](Vault/Catalog.md) distinguishes runnable examples from proposed additions.

## Try a tie

With Python 3.10 or newer, from the repository root run

```sh
python3 -B tools/trace.py -1 -1
python3 -B tools/trace.py 0 -1 --build RP2040/clang
python3 -B verify/check.py --quick
```

At (−1, −1), both squared distances equal 13, so class 0 wins the tie. Increase the first coordinate by one and the answer flips. The trace runs Python and displays the archived compiler output. Follow the [derivation and Lean proof](Vault/Decision.md) or [replay the machine code](embedded/README.md).

## Read from small to large

| Start here | What you can verify |
|---|---|
| [01 · Numerical building blocks](core/README.md) | Compare 42 named results on 743 input triples per language. Follow a loss through an update or a reading through an attention calculation. |
| [02 · Reproduce published numbers](experiments/README.md) | Recompute ten NIST regression statistics, inspect a small discrepancy with Fisher's coefficients and match six Iris error rates from IJCAI 1989 to their printed precision. |
| [03 · Fit on real data](iris/README.md) | Fit three classifiers and check 450 held-out predictions per language. See why records 71 and 139 cause two nearest-neighbor errors. |
| [04 · From a classifier to a chip](embedded/README.md) | Compare GCC, Clang and rustc on five microcontroller profiles. Inspect 15 builds and 983,040 emulated calls. No physical boards were tested. |
| [05 · Small transformer](transformer/README.md) | Train one attention head in Python and compare all five inference ports. Retrieval and exact lookup both scored 768/768 on eight held-out synthetic assignments. Uniform attention scored 576/768. |

| Language | Scalar examples | Fitted Iris models | Transformer | Freestanding classifier |
|---|---|---|---|---|
| Python | [evaluate](core/models.py) | [fit](iris/classify.py) | [train and predict](transformer/model.py) | [distance oracle](embedded/matrix.py) |
| C11 | [source](core/models.c) | [source](iris/classify.c) | [source](transformer/predict.c) | [source](embedded/classify.c) |
| C++17 | [source](core/models.cpp) | [source](iris/classify.cpp) | [source](transformer/predict.cpp) | — |
| Rust 2021 | [source](core/models.rs) | [source](iris/classify.rs) | [source](transformer/predict.rs) | [no_std](embedded/classify.rs) |
| Lean 4 | [source](core/Models.lean) | [source](iris/Classify.lean) | [source](transformer/Predict.lean) | [integer proof](core/Centroid.lean) |

The embedded example covers STM32F103C8, ESP32-C3, RP2040, nRF52840 and ATSAMD21G18A. We picked one part from each of the five leading named families by planned use in the [2024 Embedded Rust community survey](https://onevariable.com/blog/embedded-rust-production/). This measures interest among respondents. It cannot establish a global sales ranking of individual parts.

## Reproduce a run

For **all host checks**, install Python 3.10+, a C11 compiler, a C++17 compiler, Rust with 2021 edition support and [Lean via elan](https://github.com/leanprover/elan). From the checkout, `lean --version` should report the [pinned version](lean-toolchain). The host runners accept `CC`, `CXX`, `RUSTC` and `LEAN` as executable paths.

```sh
python3 -B verify/check.py
```

The default suite runs offline once these tools are present. It checks archived target records without executing their instructions. For independent emulator replay, compiler regeneration, a live NIST comparison and negative tests, see [the verification guide](verify/README.md).

## Notebook and attribution

Open this checkout's root folder as an **Obsidian vault** and start at [Home](Vault/Home.md). The [progress log](Vault/Progress.md) retains limits and next steps. Use the [study template](Vault/Study-template.md) for new work.

Cite the revision you used with [CITATION.cff](CITATION.cff), plus the relevant papers and datasets linked in each example. Original code and notes use [MIT](LICENSE). The [Iris measurements](experiments/data/iris.csv) and [derived predictions](experiments/predictions.csv) include UCI data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the [credit and transformation notes](experiments/README.md#inputs-and-method-references) with those files. NIST raw observations are not redistributed.
