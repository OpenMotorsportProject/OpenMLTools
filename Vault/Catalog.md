# Learning path and evidence

Read down the table for a path from one sample to a sequence. The [Rust desktop app](../desktop/README.md) combines 42 foundational calculations and all [117 study tools](Tools.md). Change an input to see how a result varies, then follow the links to the six-language examples, tests and sources.

| Stage | Runnable examples | Evidence |
|---|---|---|
| 01 · Arithmetic | Sum, dot product, energy, mean, variance, order statistics, scaling, exponential smoothing | [Scalar cases](../core/README.md) |
| 02 · Loss and update | MAE, RMSE, Huber, hinge, cross-entropy, gradient and perceptron steps | [Boundary cases](../core/check.py) |
| 03 · Regression | Least squares, ridge and lasso slope examples | [NIST regression fit](../experiments/README.md) |
| 04 · Distance rules | Nearest centroid, 1-NN and 3-NN | [Six-language fits](../iris/README.md), [integer proof](../core/Centroid.lean), [assembly](../embedded/README.md) |
| 05 · Statistical classifiers | Logistic score, Gaussian naive Bayes, linear and quadratic discriminants | [Iris comparison](../experiments/README.md) |
| 06 · Kernels and trees | Radial basis kernel, support-vector score, stump, depth-two tree, majority and weighted votes | [Fixed decision examples](../core/README.md) |
| 07 · Unsupervised methods | One principal-component projection and one online k-means update | [Worked calculations](../core/README.md) |
| 08 · Neural blocks | ReLU, sigmoid, MLP, convolution, recurrent state, softmax and scalar attention | [Six ports](../core/README.md) |
| 09 · Small transformers | Train a single head, retrieve a flag, remove learned attention, compare against lookup | [Full recall study](../transformer/README.md) |

## Applied studies

[Explore six automotive studies](../applied/README.md) or [reproduce a search patent](../applied/Search.md). Follow [Penn sections to the calculations](../applied/Math.md), then choose from [ten research questions](../applied/Research.md) with datasets, controls and proposed measurements.

## Sixteen more families

Each group includes six-language calculations and larger Python experiments. See [Progress](Progress.md) for open measurements, including deployment energy.

| Study | Tools | What to inspect |
|---|---:|---|
| [Streaming, features, evaluation, time series](../studies/signals/README.md) | 33 | From a stable variance update to 24 rolling-origin forecasts on NOAA measurements |
| [Linear, probabilistic, trees, geometry, clustering](../studies/classical/README.md) | 36 | Compare a small tree with a forest, recover sources and test novelty scores |
| [Optimization, neural networks, representation, transformers](../studies/neural/README.md) | 31 | Check a published derivative, compare frozen encoders and handle missing keys |
| [RL algorithms](../studies/rl/README.md) | 6 | Estimate apparent VE and torque at withheld engine speeds |
| [Compression, deployment and decisions](../studies/edge/README.md) | 11 | Discover a prediction changed by rounding, replay device code and evaluate a policy |

[Tool list](Tools.md) · [Board results](Board-measurements.md) · [Notebook](Home.md) · [Add a study](Study-template.md)
