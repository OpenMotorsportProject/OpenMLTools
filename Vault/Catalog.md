# Learning path and evidence

Read down the table for a path from one sample to a sequence. Rows group ideas by the machinery they require. Use the [complete 111-tool index](Tools.md) to look up the shared five-language calculation, Python validation and methodological source for each addition.

| Stage | Runnable examples | Evidence |
|---|---|---|
| 01 · Arithmetic | Sum, dot product, energy, mean, variance, order statistics, scaling, exponential smoothing | [Scalar cases](../core/README.md) |
| 02 · Loss and update | MAE, RMSE, Huber, hinge, cross-entropy, gradient and perceptron steps | [Boundary cases](../core/check.py) |
| 03 · Regression | Least squares, ridge and lasso slope examples | [NIST regression fit](../experiments/README.md) |
| 04 · Distance rules | Nearest centroid, 1-NN and 3-NN | [Five-language fits](../iris/README.md), [integer proof](../core/Centroid.lean), [assembly](../embedded/README.md) |
| 05 · Statistical classifiers | Logistic score, Gaussian naive Bayes, linear and quadratic discriminants | [Iris comparison](../experiments/README.md) |
| 06 · Kernels and trees | Radial basis kernel, support-vector score, stump, depth-two tree, majority and weighted votes | [Fixed decision examples](../core/README.md) |
| 07 · Unsupervised methods | One principal-component projection and one online k-means update | [Worked calculations](../core/README.md) |
| 08 · Neural blocks | ReLU, sigmoid, MLP, convolution, recurrent state, softmax and scalar attention | [Five ports](../core/README.md) |
| 09 · Small transformers | Train a single head, retrieve a flag, remove learned attention, compare against lookup | [Full recall study](../transformer/README.md) |

## Fifteen more families

The first catalog proposed fifteen families. Every named tool now has a runnable example. Each group includes five-language calculations and larger Python experiments. The first catalog also suggested research questions such as measuring deployment energy. Those require separate evidence and remain open where specified in [Progress](Progress.md).

| Study | Tools | What to inspect |
|---|---:|---|
| [Streaming, features, evaluation, time series](../studies/signals/README.md) | 33 | From a stable variance update to 24 rolling-origin forecasts on NOAA measurements |
| [Linear, probabilistic, trees, geometry, clustering](../studies/classical/README.md) | 36 | Compare a small tree with a forest, recover sources and test novelty scores |
| [Optimization, neural networks, representation, transformers](../studies/neural/README.md) | 31 | Check a published derivative, compare frozen encoders and handle missing keys |
| [Compression, deployment and decisions](../studies/edge/README.md) | 11 | Discover a prediction changed by rounding, replay device code and evaluate a policy |

[Tool list](Tools.md) · [Board results](Board-measurements.md) · [Notebook](Home.md) · [Add a study](Study-template.md)
