# From a gradient step to missing-channel recall

A **three-parameter attention reader** matched exact lookup on all 1,920 held-out questions at each of three initializations. Lookup remains simpler for this task. In a separate transfer experiment, taking the mean of two noisy sensors matched or beat every learned feature to eight decimal places.

These are educational experiments. This work has not been peer reviewed and is not for submission. The references below are selected sources, not a complete literature review.

## Reproduce the results

Run from the repository root with standard-library Python and the host toolchains.

```sh
python3 -B studies/neural/run.py --python-only
python3 -B studies/neural/run.py
```

The first command retrains and checks the stored [metrics](results.json) and [per-question predictions](predictions.csv). The full [runner](run.py) also compiles [C11](ports.c), [C++17](ports.cpp), [Rust 2021](ports.rs) and [Fortran 2008](ports.f90) in a temporary directory and runs [Lean 4](Ports.lean) using the repository toolchain. Override executable paths with `CC`, `CXX`, `RUSTC`, `FC` and `LEAN`. Use `--record` with full replay only for intentional evidence changes. All inputs are generated locally.

Python trains the models. All six languages execute 31 numerical examples and use the same trained reader weights for inference. For example, a mode-zero input of `0 1 2 3` sends gradients 1 and 2 to a parameter initialized at 3. The first two outputs are 1.5 for their mean and 2.61 after two momentum steps. The [comparison code](ports.py) runs all 125 triples from −2 to 2, four ties and 5,760 reader predictions. It requires equal row counts, shapes, exact labels and finite values within absolute or relative tolerance 1e−10. The maximum absolute difference observed across ports was 8.88e−16. Lean emits binary64 bit patterns. These executable checks establish agreement on the fixtures without proving correctness for all inputs.

The Fortran program uses binary64 arithmetic and rescales the three reader inputs from integer millionths. For example, `1 3000000 3000000 5000000 1 1 0 0 0` gives logits (−5, 5, 5) and label zero. The shared [Fortran builder](../../tools/fortran.py) uses GNU Fortran with runtime checks. Replay includes rejection of a bad mode, an incomplete reader row, an invalid event and an out-of-range step.

## Training and controls

### Gradients and optimizers

[Baydin et al., JMLR 18(153), Table 2, p. 10](https://www.jmlr.org/papers/volume18/17-468/17-468.pdf#page=10) give a worked forward-mode derivative for `log(x) + x*y − sin(y)` at (2, 5). [The Python reproduction](optimize.py) yields 11.652071455, within the table's rounding interval for 11.652. Both the dual derivative and the central difference in the first input give 5.5 to eight decimal places, matching the published tangent. This is a published numerical example from a survey.

The separate regression starts at slope −0.5 with target slope 0.75. Two batches, features ±1 and ±2, alternate for 48 updates. Four half-integer features are reserved for evaluation. At every update, compare the analytic half-squared-error gradient with a dual number and a symmetric finite difference. The final SGD slope also has a closed form, `0.75 − 1.25 × (0.9 × 0.6)^24`.

| Method | Held-out MSE |
|---|---:|
| Initial slope | 1.953125 |
| SGD | < 0.0000000001 |
| Momentum | 0.01242712 |
| AdaGrad | 0.15887889 |
| RMSProp | < 0.0000000001 |
| Adam | 0.00808000 |
| Inverse-time decay | 0.23699848 |
| Gradient clipping | < 0.0000000001 |

All use the same initial step size 0.1. Momentum and RMSProp use 0.9 decay. Adam uses 0.9 and 0.99 with bias correction. Adaptive denominators add 1e−8 after the square root. The equal update budget leaves hyperparameters untuned. Even the inverse-time schedule takes much smaller steps late in this problem.

### Neural blocks and frozen features

[The MLP](layers.py) has three tanh hidden units and nine weights. It learns a nonlinear function of adjacent synthetic readings over 80 passes through sessions 0–2, with initialization seed 3. Session 3 supplies 32 held-out windows. MSE falls from 0.131401164 to **0.000012903**. Predicting zero yields 0.117546120 and copying the latest reading yields 0.260736014. The runner checks every weight's gradient by perturbation before training. The other neural layers below are individual operations. Controls include constant inputs for normalization, both masks for dropout, isolated convolution channels, and a changed future sample for the causal filter.

[The representation study](representation.py) generates four other 48-window sinusoidal recordings, adding independent uniform noise in [−0.45, 0.45] with seed 31 plus the session number. Each encoder takes the noisy left and right readings. Sessions 0–1 supply 96 pretraining windows. The frozen scalar feature gets a least-squares readout fitted to 16 labels from session 2. The target is tanh of the clean center. Evaluate on all of session 3.

| Feature | Held-out MSE |
|---|---:|
| Initial encoder | 0.12534047 |
| Left reading | 0.05302340 |
| Engineered mean | 0.01720829 |
| Predict the masked noisy center | 0.01722610 |
| Denoise to the clean center | 0.01722221 |
| Contrast the center against its sign reversal | 0.01881197 |
| Match a moving teacher on a reversed view | 0.01720829 |

The symmetric signal favors averaging. The scalar teacher converges to nearly equal input coefficients, and the fitted readout can remove a common scale. These examples isolate the loss and update mechanisms. They omit full vision backbones, large negative pools and anti-collapse machinery from the cited work.

### Transformer operations on sensor windows

[The sensor experiment](attention.py) uses the same noisy sessions with a different target, the sign of the clean center. Its fixed teacher reads two tokens with complementary scalar attention heads and sinusoidal keys. A student averages each pair into one patch and adds one learned coefficient times tanh of the patch. It trains for 20 passes over sessions 0–2 against the teacher's soft predictions at temperature 2. On 48 held-out windows, mean binary log loss in nats is **0.19613565** for the student, 0.20551063 for the teacher and 0.43986333 for the identity baseline. Those small differences do not establish superiority.

A six-token causal test compares every cached prefix against full recomputation and perturbs the future with a large value. Caching requires six key projections instead of 21. This counts projections only. There are no hardware timing measurements here.

## Missing, repeated and conflicting keys

The [earlier transformer](../../transformer/README.md) fits 32 weights to complete records. This separate three-weight reader uses a stronger prior, direct key equality in the attention score. It handles a different task, so parameter counts alone cannot rank the two designs.

- A signed event's magnitude is the channel, 1 through 4. Its sign is the value. Zero is padding. The last query asks about one channel. A missing channel or opposing signs return **unknown** (0). Agreeing repeats preserve the sign. Unknown wins a tie.
- Split assignments before ordering events. The 160 training questions use even parity of positive bits, omit 1 or 2, and use canonical order. Evaluation uses odd parity and omits 3 or 4. For each omission, either leave three events, repeat the cyclic successor of the missing channel, or add the opposite sign for that successor.
- A conflict hides the original successor sign. Keep the representative with a positive original successor before enumerating all distinct orders. Check uniqueness of the observed sequence and query. The 1,920 questions represent only eight held-out assignments with correlated permutations. Repeating them for different seeds does not enlarge that split.
- Each head weights matching keys by `exp(gain)`, other events by 1 and a zero-valued null token by `exp(3)`. One head averages positive indicators, the other negative indicators. Their difference times 10 gives the signed score. Logits are its negative, a learned unknown bias and the signed score. Start both gains uniformly in [−0.2, 0.2] and the bias at 0.1. Fit all three by full-batch cross-entropy descent for 50 steps of size 2. Round to millionths before inference in every port.
- Exact lookup and unweighted majority have no fitted parameters. Majority ignores the query and abstains on a tie. Uniform attention sets both gains and the null score to zero while retaining the learned bias. For log loss only, give each rule's prediction probability 0.99 and each other label 0.005. This convention directly affects the rules' scores.

| Predictor | Missing errors / 384 | Repeated errors / 768 | Conflicting errors / 768 | Total errors / 1,920 | Mean log loss in nats across seed range |
|---|---:|---:|---:|---:|---:|
| Lookup | 0 | 0 | 0 | 0 | 0.0100503 |
| Majority | 168 | 384 | 384 | 936 | 2.5880805 |
| Uniform | 240 | 384 | 384 | 1,008 | 1.8158041–1.8197160 |
| Learned | 0 | 0 | 0 | 0 | 0.0339808–0.0345299 |

Error counts agree for seeds 7, 19 and 43. [Results](results.json) report weights, losses by pattern and the prediction file's SHA-256 hash. The CSV stores one row per seed and held-out question and is rechecked against all six ports. A failing label, a collapsed ablation gap, mismatched gradient, padding leak or changed tie decision fails the run. Altering the unknown comparison from `>=` to `>` triggers the tie check.

## Five-language example index and selected sources

Numbers are one-based output columns in mode zero. [The machine-readable index](index.json) gives the comparison for each tool. The linked papers, textbooks and lecture notes motivate the methods. Apart from the stated Baydin trace, the tests here use project fixtures and do not reproduce published benchmark scores.

| Output | Method and Python source | Operation in each language | Open source for the method |
|---|---|---|---|
| 1 | [Minibatch SGD](optimize.py) | Mean of two gradients | [Zhang et al., Dive into Deep Learning §9.2](https://d2l.ai/chapter_optimization/minibatch-sgd.html) |
| 2 | [Momentum](optimize.py) | Two updates with 0.9 velocity decay | [Sutskever et al., ICML 2013](https://proceedings.mlr.press/v28/sutskever13.html) |
| 3 | [AdaGrad](optimize.py) | Two updates with cumulative squared gradients | [Duchi et al., JMLR 2011](https://www.jmlr.org/papers/v12/duchi11a.html) |
| 4 | [RMSProp](optimize.py) | Two updates with 0.9 second-moment decay | [Hinton, lecture 6, RMSProp](https://www.cs.toronto.edu/~tijmen/csc321/slides/lecture_slides_lec6.pdf) |
| 5 | [Adam](optimize.py) | Two updates with bias corrections | [Kingma and Ba, 2014 preprint](https://arxiv.org/abs/1412.6980) |
| 6 | [Learning-rate schedules](optimize.py) | Two steps with inverse-time decay | [Zhang et al., Dive into Deep Learning §9.7](https://d2l.ai/chapter_optimization/lr-scheduler.html) |
| 7 | [Gradient clipping](optimize.py) | Two updates clipped to unit magnitude | [Pascanu et al., ICML 2013](https://proceedings.mlr.press/v28/pascanu13.html) |
| 8 | [Central finite differences](optimize.py) | Central difference of half squared error | [Baydin et al., JMLR 2018](https://www.jmlr.org/papers/v18/17-468.html) |
| 9 | [Automatic differentiation](optimize.py) | Forward-mode dual product | [Baydin et al., JMLR 2018](https://www.jmlr.org/papers/v18/17-468.html) |
| 10 | [MLP training](layers.py) | One hidden-weight gradient step | [Goodfellow et al., Deep Learning, 2016, ch. 6](https://www.deeplearningbook.org/contents/mlp.html) |
| 11 | [Layer normalization](layers.py) | Third standardized activation of three | [Ba et al., 2016 preprint](https://arxiv.org/abs/1607.06450) |
| 12 | [Inverted dropout](layers.py) | Apply an explicit half-keep mask | [Srivastava et al., JMLR 2014](https://www.jmlr.org/papers/v15/srivastava14a.html) |
| 13 | [Residual blocks](layers.py) | One skip connection around a tanh transform | [He et al., ResNet, 2015 preprint](https://arxiv.org/abs/1512.03385) |
| 14–15 | [Depthwise convolution](layers.py) | Two separate two-tap channel outputs | [Howard et al., MobileNets, 2017 preprint](https://arxiv.org/abs/1704.04861) |
| 16 | [Temporal convolution](layers.py) | Three-tap causal filter | [Bai et al., 2018 preprint](https://arxiv.org/abs/1803.01271) |
| 17 | [Gated recurrent unit](layers.py) | One reset and update transition | [Cho et al., 2014 preprint](https://arxiv.org/abs/1406.1078) |
| 18 | [Long short-term memory](layers.py) | One cell transition and output gate | [Zhang et al., Dive into Deep Learning §12.1](https://d2l.ai/chapter_recurrent-modern/lstm.html) |
| 19 | [Autoencoder](layers.py) | Two-to-one mean encoder and tied-value reconstruction loss | [Vincent et al., JMLR 2010](https://www.jmlr.org/papers/v11/vincent10a.html) |
| 20 | [Graph message passing](layers.py) | One neighbor mean and tanh node update | [Gilmer et al., ICML 2017](https://proceedings.mlr.press/v70/gilmer17a.html) |
| 21 | [Contrastive pairs](representation.py) | Two-candidate softmax loss | [Chen et al., SimCLR, ICML 2020](https://proceedings.mlr.press/v119/chen20j.html) |
| 22 | [Masked signals](representation.py) | Squared error on a masked center | [He et al., MAE, 2021 preprint](https://arxiv.org/abs/2111.06377) |
| 23 | [Self-distillation](representation.py) | Exponential moving average teacher update | [Caron et al., DINO, 2021 preprint](https://arxiv.org/abs/2104.14294) |
| 24 | [Transfer learning](representation.py) | One gradient step with a frozen feature | [Yosinski et al., 2014 preprint](https://arxiv.org/abs/1411.1792) |
| 25 | [Denoising](representation.py) | Squared error for additive corruption | [Vincent et al., JMLR 2010](https://www.jmlr.org/papers/v11/vincent10a.html) |
| 26–27 | [Multi-head causal attention](attention.py) | Two scalar heads and full three-parameter reader inference | [Vaswani et al., 2017 preprint](https://arxiv.org/abs/1706.03762) |
| 28 | [Positional encoding](attention.py) | Add a sinusoid to the third key | [Zhang et al., Dive into Deep Learning §10.4](https://d2l.ai/chapter_attention-mechanisms-and-transformers/self-attention-and-positional-encoding.html) |
| 29 | [Causal and padding masks](attention.py) | Prefix context and zero-padded event inference | [Vaswani et al., 2017 preprint](https://arxiv.org/abs/1706.03762) |
| 30 | [Key and value cache](attention.py) | Append a key and value to an existing prefix and score it | [Shazeer, 2019 preprint](https://arxiv.org/abs/1911.02150) |
| 31–32 | [Sequence patching](attention.py) | Two non-overlapping mean patches | [Nie et al., PatchTST, 2022 preprint](https://arxiv.org/abs/2211.14730) |
| 33 | [Residual adapters](attention.py) | One scalar bottleneck residual | [Houlsby et al., ICML 2019](https://proceedings.mlr.press/v97/houlsby19a.html) |
| 34 | [Knowledge distillation](attention.py) | Temperature-scaled logit derivative | [Hinton et al., 2015 preprint](https://arxiv.org/abs/1503.02531) |
