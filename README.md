# OpenMLTools

Trace one prediction from arithmetic to assembly. Fit the same classifier in six languages. Then check what a 32-parameter transformer can learn from four telemetry flags.

**This is a public engineering reference. It has not been peer reviewed, is not for submission and does not claim a comprehensive literature review.** Use the [learning path](Vault/Catalog.md) or go directly to the [117-tool index](Vault/Tools.md).

## Reinforcement learning (RL) and artificial neural networks (ANN)

Search the desktop catalog for **RL** or **ANN** to explore individual calculations. Run the Python studies below for the full training loops.

- [SARSA, DQN, PPO, actor-critic, SAC and TD3](studies/rl/README.md) include interactive update calculations and Python training. Compare them on [apparent volumetric efficiency and inverse torque estimation](studies/rl/Automotive.md).
- [Reinforcement learning](Vault/Tools.md#reinforcement-learning-rl) compares tabular Q-learning with exact shortest paths on a 4×4 grid. Explore value iteration, a contextual bandit and off-policy evaluation in the same study.
- [Artificial neural networks](Vault/Tools.md#artificial-neural-networks-ann) checks all nine gradients of a multilayer perceptron (MLP) and compares held-out error before and after training. The study also covers convolution, GRU and LSTM cells, and an autoencoder.

```sh
python3 -B studies/run.py --group rl --python-only
python3 -B studies/run.py --tool q_learning --python-only
python3 -B studies/run.py --tool mlp --python-only
```

## Try an automotive study

Hide a fuel rate on a [Toyota engine map](applied/Engine.md), test the same rule on [Mazda](applied/Transfer.md), or see why thinning a [speed log](applied/Cycles.md) can hide 23% of the positive kinetic energy while changing distance by less than 0.1%. The [applied collection](applied/README.md) includes six vehicle studies, a [mathematics guide](applied/Math.md), a [patent reproduction](applied/Search.md) and [ten proposed experiments](applied/Research.md).

```sh
python3 -B applied/run.py
python3 -B applied/run.py --find battery
```

## Engine physics lab

[Start with a cylinder](engine_physics/README.md) and follow charge, pressure, work and losses to the crankshaft. The [hardware experiments](engine_physics/hardware/README.md) vary intake and exhaust geometry, valve timing, lift and chamber volume. The [Rust verifier](engine_physics/rust/README.md) drives Lean directly with `cargo run --offline --locked --manifest-path engine_physics/rust/Cargo.toml`. Run `python3 -B engine_physics/hardware/run.py` to compare both implementations. A separate [fuel consumption audit](engine_physics/Readout.md) examines the local simulation report.

[Engine machine learning studies](engine_physics/ml/README.md) test fuel maps, charge flow, heat release, optical flow, compressor predictions and withheld power across an engine sweep. Run `python3 -B engine_physics/ml/run.py` for the offline studies and their Lean checks. The [private report explorer](engine_physics/ml/bridge/README.md) can compare predicted and reported power without uploading the PDF.

## Try the native Rust app

Explore **159 interactive examples** on macOS, Windows or Linux. Compare filters on the same noisy signal, change attention weights and see where int8 rounding flips an Iris prediction. With Rust 1.95 or newer and the [desktop prerequisites](desktop/README.md), run from the repository root.

```sh
cargo run --locked --manifest-path desktop/Cargo.toml
```

The app computes locally in Rust. Select **Automotive** in a build from this checkout to explore the Toyota map. The first build may download dependencies. You can also [download a platform build and verify its signed provenance](desktop/BUILD.md). Released builds through 0.1.1 predate the Automotive view. The Python examples and [language comparisons](verify/README.md) run separately.

![Native signal tracking view with a moving average pinned against the active filter](desktop/screens/signal.png)

## Find an example

```sh
python3 -B studies/run.py --list
python3 -B studies/run.py --tool kalman --python-only
python3 -B studies/run.py --tool kv_cache
```

The [42 foundations](core/README.md) and [117 study tools](Vault/Tools.md) each have a worked calculation in **Python, C, C++, Rust, Lean and Fortran**. Python runs the broader fits and training loops unless a study lists additional ports. Selecting a tool runs its whole study group.

| New studies | Tools | Result to explore |
|---|---:|---|
| [Signals and evaluation](studies/signals/README.md) | 33 | Recompute a published ROC example and compare seven forecasts on NOAA measurements. |
| [Classical learning](studies/classical/README.md) | 36 | A five-node tree tied a 133-node forest on 20 held-out flowers. |
| [Neural models and transformers](studies/neural/README.md) | 31 | Three learned parameters matched exact lookup on a missing-key test. Inspect 5,760 predictions across three seeds. |
| [RL algorithms](studies/rl/README.md) | 6 | Compare learned estimates with supervised regression at withheld speeds. |
| [Deployment and decisions](studies/edge/README.md) | 11 | Quantization changed 12 synthetic decisions and none of 100 held-out predictions. Inspect [serial results from two boards](Vault/Board-measurements.md). |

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
| [04 · From a classifier to a chip](embedded/README.md) | Compare GCC, Clang and rustc on five microcontroller profiles. Inspect 15 builds and 983,040 emulated calls. This first kernel was tested in emulation. |
| [05 · Small transformer](transformer/README.md) | Train one attention head in Python and compare all six inference ports. Retrieval and exact lookup both scored 768/768 on eight held-out synthetic assignments. Uniform attention scored 576/768. |

| Language | Scalar examples | Fitted Iris models | Transformer | Classifier and checks |
|---|---|---|---|---|
| Python | [evaluate](core/models.py) | [fit](iris/classify.py) | [train and predict](transformer/model.py) | [distance oracle](embedded/matrix.py) |
| C11 | [source](core/models.c) | [source](iris/classify.c) | [source](transformer/predict.c) | [source](embedded/classify.c) |
| C++17 | [source](core/models.cpp) | [source](iris/classify.cpp) | [source](transformer/predict.cpp) | — |
| Rust 2021 | [source](core/models.rs) | [source](iris/classify.rs) | [source](transformer/predict.rs) | [no_std](embedded/classify.rs) |
| Lean 4 | [source](core/Models.lean) | [source](iris/Classify.lean) | [source](transformer/Predict.lean) | [integer proof](core/Centroid.lean) |
| Fortran 2008 | [source](core/models.f90) | [source](iris/classify.f90) | [source](transformer/predict.f90) | [host only](embedded/classify.f90) |

The embedded example covers STM32F103C8, ESP32-C3, RP2040, nRF52840 and ATSAMD21G18A. We picked one part from each of the five leading named families by planned use in the [2024 Embedded Rust community survey](https://onevariable.com/blog/embedded-rust-production/). This measures interest among respondents. It cannot establish a global sales ranking of individual parts.

## Reproduce a run

For the **six-language checks**, install Python 3.10+, GCC or Clang for C11 and C++17 with vector extensions, a recent stable Rust compiler, GNU Fortran and [Lean via elan](https://github.com/leanprover/elan). From the checkout, `lean --version` should report the [pinned version](lean-toolchain). The host runners accept `CC`, `CXX`, `RUSTC`, `FC` and `LEAN` as executable paths.

```sh
python3 -B verify/check.py
```

The default suite runs offline once these tools are present. It checks archived target records without executing their instructions. For independent emulator replay, compiler regeneration, a live NIST comparison and negative tests, see [the verification guide](verify/README.md).

## Notebook and attribution

Open this checkout's root folder as an **Obsidian vault** and start at [Home](Vault/Home.md). The [progress log](Vault/Progress.md) retains limits and next steps. Use the [study template](Vault/Study-template.md) for new work.

Cite the revision you used with [CITATION.cff](CITATION.cff), plus the relevant papers and datasets linked in each example. Original code and notes use [MIT](LICENSE). The [Iris measurements](experiments/data/iris.csv) and [derived predictions](experiments/predictions.csv) include UCI data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the [credit and transformation notes](experiments/README.md#inputs-and-method-references) with those files. NIST raw observations are not redistributed.

The [signal studies](studies/signals/README.md) separately credit the NOAA Global Monitoring Laboratory monthly CO₂ observations and the ranking derived from Fawcett’s published ROC example. The MIT grant applies only to our original contributions.

The [ETRF bench extract](engine_physics/ml/burn/etrf.csv) uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve [Ferrari et al. attribution and changes](engine_physics/ml/burn/README.md#data-credit-and-extraction). Keep the [Honda extract and EPA credit](engine_physics/ml/air/README.md#filling-from-steady-data) together. The external Bosch, EngineBench and compressor tables retain their respective terms.

Retain the [R. Quinlan Auto MPG credit and CC BY 4.0 notice](applied/Efficiency.md#data-credit) and the [EPA source and transformation notes](applied/README.md#follow-the-evidence) with their respective inputs.
