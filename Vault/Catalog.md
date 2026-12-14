# Catalog and expansion queue

Read down the table for a path from one sample to a sequence. Rows group ideas by the machinery they require. A fixed calculation, a training example, a reproduced result and a proposal are different kinds of coverage.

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

## Proposed additions

These are candidates for future work. Each needs an open study or data source, a baseline and a failure case before it moves into the table.

| Family | Candidate tools | First comparison |
|---|---|---|
| Streaming numerics | Welford moments, compensated sums, robust median and MAD, rolling extrema, covariance, histograms, sketches | Two-pass statistics on offset signals |
| Features | Missingness indicators, one-hot encoding, scaling, lag windows, finite differences, FFT, wavelets, filter banks | Test leakage across time and entity boundaries |
| Evaluation | Grouped and nested folds, rolling origin, bootstrap, permutation tests, confusion matrices, PR and ROC, calibration curves, conformal intervals | Known class imbalance and repeated identities |
| Linear models | QR and SVD fits, elastic net, IRLS, quantile regression, recursive least squares, online LMS, robust regression | Ill-conditioning and abrupt drift |
| Probabilistic methods | Bernoulli and multinomial Bayes, Bayesian regression, Gaussian mixtures, EM, Gaussian processes, density estimation | Held-out likelihood and interval coverage |
| Filtering and time series | AR, ARIMA, Holt–Winters, Kalman filters, particle filters, hidden Markov models, change points, dynamic time warping | Causal forecast versus last reading |
| Trees and ensembles | CART fitting and pruning, bootstrapping, random forests, AdaBoost, gradient boosting, stacking | Compare depth, error and integer memory budget |
| Geometry | PCA fitting, whitening, ICA, NMF, sparse coding, kernel PCA, manifold embeddings | Reconstruction on omitted samples |
| Clustering and novelty | Lloyd iterations, k-medoids, hierarchical clustering, DBSCAN, isolation forests, one-class SVM, local outlier factor | Known outliers and variable-density groups |
| Optimization | Minibatches, momentum, AdaGrad, RMSProp, Adam, learning-rate schedules, gradient clipping, finite differences, automatic differentiation | Analytic gradients and matched update budgets |
| Neural networks | MLP training, normalization, dropout, residual blocks, depthwise convolutions, temporal convolutions, GRU, LSTM, autoencoders, graph message passing | Generalization by held-out recording session |
| Representation learning | Contrastive pairs, masked signals, self-distillation, transfer learning, denoising | Frozen features versus engineered features |
| Small transformers | Multi-head causal attention, positional encoding, masking, KV cache, patching, adapters, distillation | [Missing-key recall](Progress.md) and held-out sensor windows |
| Compression and deployment | Fixed-point arithmetic, symmetric int8 quantization, calibration, pruning, sparse formats, loop tiling, SIMD | Compare float decisions, flash, RAM, timing and energy on each board |
| Decisions | Contextual bandits, tabular Q-learning, value iteration, offline policy evaluation | Small fully specified simulator and exhaustive optimum |

[Notebook](Home.md) · [Add a study](Study-template.md) · [Current evidence](Progress.md)
