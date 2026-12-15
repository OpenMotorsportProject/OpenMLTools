# Forty-two scalar examples

Start with the three readings `1 2 3`. Their average is 2. The slope of the line through them at times −1, 0, 1 is 1. A ridge penalty of one reduces the slope to ⅔. The readings stay the same while the assumptions about the model change.

With Python 3.10 or newer, run `python3 -B core/check.py` from the repository root. For one named example, use

```sh
python3 -B -c 'from core.models import evaluate; print(evaluate(1, 2, 3)["ridge"])'
```

Compare [Python](models.py), [C](models.c), [C++](models.cpp), [Rust](models.rs), [Fortran 2008](models.f90) and [Lean](Models.lean) side by side. They return results in the same order. Each row below names the returned values, the operation and an open source that explains it. Examples are purposely small. Some compute one training step or one prediction from fixed parameters. The [Iris models](../iris/README.md) and [transformer](../transformer/README.md) show fitting and evaluation on separate data.

## From readings to losses

| Outputs | Meaning for the input (x, y, z) | Reading |
|---|---|---|
| `total`, `dot`, `energy` | Sum, dot product with (1, −2, 1), squared Euclidean norm | [Goodfellow et al., ch. 2][DL] |
| `mean`, `variance`, `low`, `high`, `median` | Population summaries of the triple. Variance uses divisor 3. | [Zhang et al., ch. 1][D2L] |
| `minmax`, `standard` | Last value scaled to [0,1] and standardized by the population SD. Return zero for constant input. | [James et al., chs. 6, 12][ISL] |
| `ema` | Initialize at x, then smooth y and z with weight ½ on each new sample. | [NIST, §6.3.2.4][EWMA] |
| `mae`, `rmse` | Mean absolute and root mean squared errors when the three readings are residuals. | [James et al., ch. 2][ISL] |
| `huber`, `hinge` | Huber loss on residual z with threshold 1. Hinge loss on signed margin z. | [Huber formula][Huber] and [support vectors][SVM] |
| `relu`, `sigmoid` | Rectification and the logistic function applied to z. | [Glorot et al.][ReLU] and [Goodfellow et al., ch. 6][DL] |
| `softmax`, `cross_entropy` | Third probability among three logits and its negative log. Subtract the largest logit before exponentiating. | [Goodfellow et al., chs. 4, 6][DL] |

## From fitting to prediction

| Outputs | Model and assumptions | Reading |
|---|---|---|
| `ols`, `ridge`, `lasso` | Fit responses x, y, z at −1, 0, 1 with unpenalized intercept equal to their mean. Minimize half the residual sum of squares plus 0, b²/2 or the absolute value of b. Return slope b. | [James et al., chs. 3, 6][ISL] and [Tibshirani][Lasso] |
| `gradient_step` | Update weight x by gradient descent on (xy − z)²/2 at rate ⅛. | [Zhang et al., ch. 2][D2L] |
| `hinge_step`, `perceptron` | Weight x, feature y, label +1. Take a hinge step of size ⅛ below unit margin or a unit perceptron step at nonpositive margin. | [Cortes and Vapnik][SVM] and [Rosenblatt][Rosenblatt] |
| `logistic`, `naive_bayes` | Logistic regression with logit x − 2y + 1. Gaussian naive Bayes with equal priors, identity covariance and means (−1, −1), (1, 1), giving log odds 2x + 2y. | [Mitchell, §§2–4][NB] |
| `centroid` | Classify (x,y) by distance to (−4,1) and (2,−3), tie to class 0. Follow the [integer proof](Centroid.lean) and [target builds](../embedded/README.md). | [Manning et al., ch. 14][IR] |
| `rbf`, `kernel_svm` | Unit-width Gaussian kernel between (x,y) and (y,z). Fixed support-vector score with supports −1, +1, signed weights −1, +1 and zero bias. | [Cortes and Vapnik][SVM] and [James et al., ch. 9][ISL] |
| `knn` | One nearest neighbor along x. Training points −2 and 1 have labels 0 and 1. Break ties toward 0. | [Cover and Hart][NN] |
| `pca` | Project centered (x,y) onto (1,1)/√2. This is the leading direction for covariance with diagonal 2 and off-diagonal 1. | [James et al., ch. 12][ISL] |
| `stump`, `tree` | Test x > 0. For the depth-two tree, test y > 0 on the positive branch and z > 0 otherwise. | [James et al., ch. 8][ISL] |
| `forest`, `boost` | Voting rules only. Three fixed positive-coordinate tests vote with weights (1,1,1) or (2,1,1), strict majority. No bootstrap fitting, feature sampling or sequential reweighting. | [Breiman][RF] and [Cornell, lecture 19][Boost] |
| `kmeans` | Online two-center example with one initial point each at −2 and +2. Assign x to its closest center, tie left. Return the updated left center. | [MacQueen][KM] |

## From a neuron to attention

| Outputs | Operation | Reading |
|---|---|---|
| `neuron`, `mlp` | One ReLU with weights (1, −2) and bias 1. A separate network sums ReLU(x−y) and ReLU(y−x) to construct absolute difference. | [Glorot et al.][ReLU] |
| `convolution` | One valid output of a symmetric three-tap smoothing filter (¼, ½, ¼). | [Goodfellow et al., ch. 9][DL] |
| `rnn` | Start hidden state at zero. For each reading v update h = tanh(v + h/2). Return the last state. | [Goodfellow et al., ch. 10][DL] |
| `attention` | One scalar query equal to 1, with the three inputs as both keys and values. Return their softmax-weighted mean. | [Vaswani et al., §3.2][Attention] |

## What the tests establish

The Fortran port uses `real64` and normalizes the three exponential weights after subtracting the maximum. The [shared build helper](../tools/fortran.py) runs GNU Fortran with runtime checks in a temporary directory. Set `FC` to choose another compatible compiler executable. Run `python3 -B core/check.py --python-only` to skip compiler checks.

[The runner](check.py) checks **743 triples** per implementation. The integer cube from −4 through 4 contributes 729, with eight byte-range cases and six half-unit cases. At x = ½ and y = 1, the hinge update moves but the perceptron stays put. Integer-only testing would miss this difference. Lean reads double the values as integer half-units and emits `Float.toBits` to preserve binary64 precision. The other runners use ordinary numbers. The low-level programs expect harness-generated data.

[The reference calculations](oracle.py) use standard-library statistics, distances and alternate formulas where available. Compare class labels exactly, probabilities at relative tolerance 2 × 10⁻¹² with zero absolute tolerance, and other outputs at that relative tolerance or 2 × 10⁻¹³ absolute. Reject missing, nonfinite and incorrect values. These checks cover the supplied domain. Arbitrary magnitudes can overflow and the raw readers have no general data-validation contract.

The [Lean theorem](Centroid.lean) proves a decision identity and tie policy over mathematical integers. It does not prove floating-point or compiler behavior. See [validation scope](../verify/README.md) for the other checks. This material has not been peer reviewed and is not for submission.

## Selected open readings

The links above point to these sources, accessed 14 December 2026. Books and lecture notes explain the calculations. Primary articles give the original research context. These teaching fixtures do not reproduce each paper's experiment.

- [Goodfellow, Bengio and Courville (2016), *Deep Learning*. MIT Press.][DL]
- [James, Witten, Hastie, Tibshirani and Taylor (2023), *An Introduction to Statistical Learning with Applications in Python*. Springer.][ISL]
- [Zhang, Lipton, Li and Smola (2023), *Dive into Deep Learning*. Cambridge University Press.][D2L]
- [NIST/SEMATECH, *e-Handbook of Statistical Methods*, EWMA control charts.][EWMA]
- [SciPy, *scipy.special.huber*, with reference to Huber (1964).][Huber]
- [Tibshirani (1996), “Regression Shrinkage and Selection via the Lasso.” JRSS B 58, 267–288.][Lasso]
- [Rosenblatt (1958), “The Perceptron.” Psychological Review 65, 386–408.][Rosenblatt]
- [Cortes and Vapnik (1995), “Support-Vector Networks.” Machine Learning 20, 273–297.][SVM]
- [Mitchell (2020), “Generative and Discriminative Classifiers: Naive Bayes and Logistic Regression.” *Machine Learning*, draft chapter dated 1 October.][NB]
- [Manning, Raghavan and Schütze (2008), *Introduction to Information Retrieval*. Cambridge University Press.][IR]
- [Cover and Hart (1967), “Nearest Neighbor Pattern Classification.” IEEE Transactions on Information Theory 13, 21–27.][NN]
- [Breiman (2001), “Random Forests.” Machine Learning 45, 5–32.][RF]
- [Cornell CS4780 (2018), “Boosting.” Lecture 19.][Boost]
- [MacQueen (1967), “Some Methods for Classification and Analysis of Multivariate Observations.” Fifth Berkeley Symposium, vol. 1, 281–297.][KM]
- [Glorot, Bordes and Bengio (2011), “Deep Sparse Rectifier Neural Networks.” AISTATS, PMLR 15, 315–323.][ReLU]
- [Vaswani et al. (2017), “Attention Is All You Need.” NeurIPS 30.][Attention]

[DL]: https://www.deeplearningbook.org/
[ISL]: https://www.statlearning.com/
[D2L]: https://d2l.ai/
[EWMA]: https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc324.htm
[Huber]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.huber.html
[Lasso]: https://www2.stat.duke.edu/courses/Spring06/sta395/tibshirani.pdf
[Rosenblatt]: https://www.cs.cmu.edu/~epxing/Class/10715-14f/reading/Rosenblatt.perceptron.pdf
[SVM]: https://homepages.math.uic.edu/~lreyzin/papers/cortes95.pdf
[NB]: https://www.cs.cmu.edu/~tom/mlbook/NBayesLogReg.pdf
[IR]: https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=331
[NN]: https://isl.stanford.edu/~cover/papers/transIT/0021cove.pdf
[RF]: https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf
[Boost]: https://www.cs.cornell.edu/courses/cs4780/2018fa/lectures/lecturenote19.html
[KM]: https://digicoll.lib.berkeley.edu/record/113015?v=pdf
[ReLU]: https://proceedings.mlr.press/v15/glorot11a.html
[Attention]: https://arxiv.org/abs/1706.03762
