# Recall a telemetry flag with 32 learned weights

Four synthetic channels each report one bit. The last token asks which bit a specified channel reported. A one-block transformer learned to retrieve every held-out bit. **An exact lookup also got every answer right** and needs no training. Use lookup for this task in practice. The reason to learn it here is to inspect what an attention head does.

This educational experiment has not been peer reviewed and is not for submission. The reading list is selective.

## Replay

From the repository root run

```sh
python3 -B transformer/run.py
```

The [runner](run.py) uses Python's standard library, C11, C++17, Rust 2021, Fortran 2008 and Lean 4.36.0. It retrains the model, compiles host programs in a temporary directory, compares raw logits and classes and checks the stored [weights and scores](results.json). Set `CC`, `CXX`, `RUSTC`, `FC` or `LEAN` to override the executable paths. Use `--record` only to replace the evidence after an intentional change and inspect the diff.

| Inference source | What to inspect |
|---|---|
| [Python](model.py) | Training, softmax weights and gradient |
| [C](predict.c) | Weighted numerator and denominator accumulated together |
| [C++](predict.cpp) | Fixed-size arrays and a two-unit feed-forward layer |
| [Rust](predict.rs) | Stack arrays and a caller-supplied exponential. The runner also compiles the kernel as a `no_std` library. |
| [Fortran 2008](predict.f90) | A vector subscript selects the attention scores, then `dot_product` reduces the four weighted values. |
| [Lean](Predict.lean) | Channel indices of type `Fin 4` and executable floating-point arithmetic. No accuracy theorem is claimed. |

## What was measured

Each channel takes value −1 or +1. Split the 16 assignments by parity **before** permuting the observations. Training uses the eight assignments with an even number of positive values, four questions each and canonical channel order. Evaluation uses the other eight, all four questions and all 24 event orders. There are 768 held-out queries but only eight held-out assignments. Treating the permutations as independent trials would inflate the sample size.

| Predictor on held-out queries | Correct | Accuracy |
|---|---:|---:|
| Last event regardless of channel | 480 / 768 | 62.5% |
| Majority vote | 576 / 768 | 75% |
| Same trained network with uniform attention | 576 / 768 | 75% |
| Learned transformer | 768 / 768 | 100% |
| Direct key lookup | 768 / 768 | 100% |

Zeroing the query projection gives the uniform-attention row. All other weights stay fixed. Mean logistic loss in nats rose from 0.00106333 on training examples to 0.03517877 on held-out queries despite perfect classification.

This split deliberately changes the balance of positive values within each window. We tested one seed and no missing keys, repeated keys, noise, changing channel counts or measured vehicle data. This demonstrates finite associative recall. It provides no evidence about forecasting, timing or suitability for control applications.

## Trace one query

For channels 0 through 3 reporting `[-1, -1, -1, +1]`, ask for channel 0. The first held-out query gives attention weights near `[0.550, 0.155, 0.153, 0.142]`. Their weighted sum is −0.7154. The first residual brings it to −0.7827. The feed-forward residual produces a logit of −9.2263, so the prediction is −1. Change the query to 3 and the same observations give the opposite class.

The model is a sparse, single-head transformer with one layer. Only the final query position is needed. Its mask permits the four earlier events and excludes itself. Fixed four-dimensional one-hot channel keys and scalar payload values make the attention calculation short. The query token carries the one-hot channel and a learned fifth coordinate. The attention output and feed-forward update write to coordinate five. The other coordinates carry the channel identity through the residual path. There is no position encoding, layer normalization or dropout.

| Indices in the 32-element weight array | Role |
|---|---|
| 0–15 | Row-major query projection, four channels by four key dimensions |
| 16–19 | Fifth coordinate of the four query embeddings |
| 20–25 and 26–31 | Two ReLU units, each with four channel coefficients, a context coefficient and an output coefficient |

For query channel `q` and events `(kᵢ, vᵢ)`, the one-hot keys turn dot products into array accesses. Divide by √4 and subtract the maximum score before exponentiation.

```text
aᵢ    = softmaxᵢ(w[4q + kᵢ] / 2)
z     = w[16 + q] + Σᵢ aᵢ vᵢ
logit = z + Σⱼ w[j+5] max(0, w[j+q] + w[j+4] z)    j ∈ {20, 26}
class = +1 if logit ≥ 0, otherwise −1
```

Python samples initial weights uniformly from [−0.4, 0.4] using seed 17. It minimizes `log(1 + exp(−label × logit))` by fixed-order stochastic gradient descent with step 0.05 for 200 epochs. Only after training does it round weights to integer millionths. Each port divides these integers by 1,000,000 and uses double precision. The host harnesses consume a trusted generated stream with the packed weights on line one and each subsequent line containing the query followed by four key/value pairs. Labels stay in Python.

## Checks and evidence

- A hand calculation from the attention equation gives weights of ½, ⅙, ⅙, ⅙ and output ⅓. The test adds a large common offset to expose unstable exponentiation.
- Central differences check all 32 derivatives on all 32 training rows at initialization with step 10⁻⁶ and absolute tolerance 10⁻⁷.
- Every implementation evaluates all 1,536 valid ordered inputs, including training permutations. The runner rejects missing rows, nonfinite logits, class mismatches and absolute logit differences above 10⁻⁶ against Python. The recorded SHA-256 covers the weights and every input in stream order.
- On arm64 macOS with Python 3.15.2, Apple Clang 21.0.0, rustc 1.95.0, GNU Fortran 16.2.0 and Lean 4.36.0, maximum observed differences were 3.55 × 10⁻¹⁵ in C, Rust and Fortran, 5.33 × 10⁻¹⁵ in C++ and 5.00 × 10⁻⁷ in Lean. Lean prints six decimal places. This comparison measures the printed results and includes conversion error. The Rust library build checks compilation only. All inference comparisons ran on the host.

## Open sources and experimental lineage

- Vaswani, A. et al. (2017). [Attention Is All You Need](https://proceedings.neurips.cc/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html). *Advances in Neural Information Processing Systems 30*, §§3.1–3.3. Equation 1 supplies the scaled dot-product attention test. The authors evaluated translation with a much larger architecture.
- Arora, S. et al. (2024). [Zoology: Measuring and Improving Recall in Efficient Language Models](https://openreview.net/attachment?id=LY3ukUANko&name=pdf). *ICLR*. Our single-query test adapts associative recall. We use explicit channel/value pairs and a parity split. We did not reproduce their multi-query protocol or published scores.
- Drouin, A., Marcotte, É. & Chapados, N. (2022). [TACTiS: Transformer-Attentional Copulas for Time Series](https://proceedings.mlr.press/v162/drouin22a.html). *ICML*, PMLR 162, 5447–5493. Their experiments on real multivariate series give context for forecasting and interpolation beyond this synthetic exercise.
