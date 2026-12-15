# Classical learning in 36 worked examples

On one held-out Iris fold, a five-node tree classified **17 of 20 flowers** correctly. A 133-node forest scored the same. On a synthetic mixture, halving the DBSCAN radius turned a whole group into noise. Both examples illustrate why this collection tracks cost and failure cases alongside accuracy.

**Educational reference only.** This work has not been peer reviewed and is not for submission. The references are selective. The measurements below come from this code. A link to a paper identifies the method or an external check, without implying that we repeated the authors’ whole experiment.

## Run offline

From the repository root, with Python 3.9 or later and its standard library, run either command.

```sh
python3 -B studies/classical/run.py --python-only
python3 -B studies/classical/run.py
```

The first command recomputes all Python studies, checks known solutions and invalid inputs, and compares each value with [results.json](results.json) to absolute tolerance 10⁻⁸. The file records nine decimal places at most, so a printed zero can be a rounded residual. Use `--record` only to regenerate those measurements after reviewing a change. The Python checks run with optimization enabled too.

The second command also runs the [C11](ports.c), [C++17](ports.cpp), [Rust 2021](ports.rs), [Lean 4](Ports.lean) and [Fortran 2008](ports.f90) examples. Set `CC`, `CXX`, `RUSTC`, `LEAN` or `FC` to override compiler paths. [run.py](run.py) compiles into a temporary directory and drives all five ports with every integer triple in [−2, 2]³. For each port **4,500 values** matched [Python](examples.py) within relative tolerance 10⁻¹¹ or absolute tolerance 10⁻¹². Lean transmits binary64 bits. A digest of the Python examples rounded to 10⁻⁷ also protects the quick run.

The [GNU Fortran build](../../tools/fortran.py) checks array bounds and traps invalid arithmetic, division by zero and overflow. Each input record has three signed integers separated by single spaces, such as `-2 0 1`. It emits 36 binary64 results as decimal text, in the same order as [the reference](examples.py). The full runner also checks eight invalid inputs, including excess fields, missing fields and Fortran-specific repetition syntax.

[The index](index.json) gives the calculation, source file, check and method reference for every tool. **Python fits the models.** The six-language exercise for each entry isolates one operation, such as the minimum-norm slope on a singular design, a split gain, a single update or a posterior score. Many formulas use a fixed design or coefficients. Agreement exercises arithmetic and conventions, including ties. It provides neither independent statistical replication nor a formal proof. See [algebra.py](algebra.py) for the shared vector operations and Cholesky solver.

## Data and published checks

We reuse R. A. Fisher’s [Iris](https://doi.org/10.24432/C56C76) from the UCI Machine Learning Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [data credit, corrections and hashes](../../experiments/README.md#inputs-and-method-references) accompany the [measurements](../../experiments/data/iris.csv) and [grouped fold assignments](../../experiments/predictions.csv). The runner checks both digests. It reads only row identifiers, labels and fold IDs from the prediction file.

We recover all eight means in Table II of Fisher (1936), [*The use of multiple measurements in taxonomic problems*](https://sci2s.ugr.es/keel/pdf/algorithm/articulo/fisher1936.pdf#page=4), *Annals of Eugenics* 7, 179–188. For the same 100 setosa and versicolor flowers we center petal length and width separately within each class. QR and SVD give the slope **0.315454797** implied by the Table III scatter ratio 3.8794 / 12.2978. Both PCA eigenpairs satisfy the printed two-feature scatter matrix to tolerance 10⁻¹². The slope and eigenpair checks are our deductions from those published numbers. They do not feed the held-out fits.

For new Iris experiments, fold 0 supplies 30 test observations, ten per species. Folds 1–4 supply the remaining 120. No identical measurement vector crosses the boundary. This is a single fixed split. A difference of one flower changes three-class accuracy by 3.3 percentage points. These results alone cannot rank models for deployment.

## [Linear models](linear.py)

Predict petal width from petal length in centimeters, with an intercept. The training-width mean gives mean absolute error (MAE) 0.5883 cm on the test fold.

| Tool and method source | Check and result |
|---|---|
| QR and SVD · Stanford [EE263 matrix methods](https://ee263.stanford.edu/lectures.html) | Both give 0.1558 cm MAE and recover slope 2 after offsets of ±10⁷. For a varying feature the SVD solver translates and scales before the Jacobi rotation, then converts the coefficients back. It rejects a singular value at or below 10⁻¹² times the scaled design's Frobenius norm. For a constant feature QR rejects the fit and the rank-one formula gives the expected minimum-norm slope 1. |
| Elastic net · Zou and Hastie (2005), [Regularization and variable selection via the elastic net](https://sites.stat.washington.edu/courses/stat527/s13/readings/zouhastie05.pdf) | Soft thresholding with L1 weight 0.2 and L2 weight 1 gives MAE 0.1552 cm. A much larger L1 weight zeros the slope. The objective uses half the residual sum of squares and half the weighted squared slope. |
| IRLS and robust regression · Bindel (2026), [CS 4220, robust regression](https://www.cs.cornell.edu/courses/cs4220/2026sp/lec/2026-04-10.html) | Add 50 to the last of 11 responses on y = 1 + 2x for integer x from −5 to 5. Ordinary least squares gives slope 4.273. Nine Huber updates with threshold 1 give 2.067 and satisfy both clipped score equations. |
| Quantile regression · Koenker and Bassett (1978), [Regression quantiles](https://people.eecs.berkeley.edu/~jordan/sail/readings/koenker-bassett.pdf) | Enumerating line intersections to minimize pinball loss recovers the exact median line in the same contaminated sample. A separate example checks the 75th percentile. |
| Recursive least squares and least mean squares · Rowell (2008), MIT 2.161 [RLS](https://ocw.mit.edu/courses/2-161-signal-processing-continuous-and-discrete-fall-2008/resources/rls/) and [Lecture 25](https://ocw.mit.edu/courses/2-161-signal-processing-continuous-and-discrete-fall-2008/87d4cdc2d6bdc678079a8f07df21c562_lecture_25.pdf) | Inputs alternate ±1 for 80 steps. The slope switches from 2 to −1 after step 40. Predict before updating. Last-ten MAE is 0.01224 with forgetting 0.85 and 0.00166 with LMS rate 0.2. Discounted batch regression and a geometric transient check each final coefficient. |

These are small two-column and scalar examples. The quantile search grows cubically with sample count.

## [Probabilities and densities](probability.py)

| Tool and method source | Check and result |
|---|---|
| Bernoulli and multinomial naive Bayes · Manning, Raghavan and Schütze (2008), [Introduction to Information Retrieval, ch. 13](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=295) | Binarizing each feature at its training mean gives 22/30 correct and log loss 0.558. Treating integer millimeters as token counts gives 29/30 and 0.245. Both use add-one smoothing. Uniform loss is 1.099. This count encoding is a demonstration, with no claim about how flower measurements arise. |
| Bayesian linear regression and Gaussian processes · Rasmussen and Williams (2006), [Gaussian Processes for Machine Learning, ch. 2](https://gaussianprocess.org/gpml/chapters/RW2.pdf) | Predict width given length. Independent unit Gaussian coefficient priors agree with a process using kernel 1 + xx′ on every test mean and variance. Linear and unit-width RBF fits give MAE 0.156 and 0.180 cm. Both nominal 95% predictive intervals cover 28/30 with assumed noise variance 0.04 cm². |
| Gaussian mixtures and EM · Ng, [CS229 mixture notes](https://cs229.stanford.edu/notes_archive/cs229-notes7b.pdf) | Two univariate components fit petal length. Starting at both extremes with equal weights, log likelihood increases by 137.30 over 11 iterations. The variance floor is 0.0001 cm². Held-out mean negative log density is 1.379 versus 1.989 for one Gaussian. |
| Kernel density estimation · Silverman (1986), [Density Estimation for Statistics and Data Analysis](https://ned.ipac.caltech.edu/level5/March02/Silverman/Silver_contents.html) | A Gaussian kernel with bandwidth 0.25 cm gives 1.450 on the same task. Numerical integration checks the KDE and mixture densities each have mass one to 10⁻⁷. |

Logs are natural. Densities depend on measurement units and can exceed one. Thirty test observations cannot establish interval calibration.

## [Trees and ensembles](tree.py)

Classify versicolor (−1) versus virginica (+1) with all four features, 80 training rows and 20 held out. Ties predict −1. The training majority rule scores 10/20 and every model below scores 17/20. For a rough storage comparison, budget eight bytes per node, for example one byte each for feature and flags and two each for a threshold or leaf score and two child indices. This excludes coefficients, headers and alignment. The tests use floating point and do not validate quantized decisions or measure device memory.

| Method and source | Fit | Depth | Nodes | Node bytes |
|---|---|---:|---:|---:|
| CART · Balakrishnan, [Decision trees](https://stat.cmu.edu/~siva/teaching/462/lec9.pdf) | Weighted squared error over all midpoint splits | 4 | 13 | 104 |
| Cost-complexity pruning · [same lecture](https://stat.cmu.edu/~siva/teaching/462/lec9.pdf#page=23) | Minimize subtree error plus 3 per leaf | 2 | 5 | 40 |
| Bagging · Breiman (1996), [Bagging predictors](https://jjcurtin.github.io/book_iaml/pdfs/breiman1996a.pdf) | 13 full-size bootstrap samples | 4 | 97 | 776 |
| Random forest · Breiman (2001), [Random forests](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf) | 13 bootstrap trees with two candidate features per node | 4 | 133 | 1,064 |
| AdaBoost · Schapire (1999), [A brief introduction to boosting](https://ijcai.org/proceedings/1999/0198.pdf) | Eight reweighted stumps | 1 | 24 | 192 |
| Gradient boosting · Friedman (2001), [Greedy function approximation](https://www.cmi.ac.in/~madhavan/courses/dmml2026/literature/Friedman-Gradient-Boosting-Machine-2001.pdf) | Eight residual trees at learning rate 0.25 | 2 | 56 | 448 |
| Stacking · Wolpert (1992), [Stacked generalization](https://yanpuli.github.io/files/stacking/Wolpert1992.pdf) | Out-of-fold least squares gives stump weight 0.9933 and the remainder to the deep tree | 4 | 16 | 128 |

Bootstrap sampling starts from seed 324. Stacking trains the blend on held-out predictions within folds 1–4, then refits both base learners. Checks include a known split and pruning tie, chance-only weak learners, gradient loss descent and disjoint inner folds.

## [Geometry and reconstruction](geometry.py)

The first two reconstruction errors below use the mean squared Euclidean distance per held-out petal length–width pair in cm². Test points supply coordinates in a basis learned from training points. This measures compression, with both coordinates visible at encoding time.

| Tool and method source | Check and result |
|---|---|
| PCA and whitening · Hyvärinen and Oja (2000), [Independent component analysis, preprocessing](https://www.cs.cmu.edu/~11755/lectures/ICA_Hyvarinen.pdf) | One principal coordinate yields 0.03684 versus 3.60154 for mean-only reconstruction. Whitening produces identity population covariance and rejects collinear inputs. |
| NMF · Lee and Seung (2000), [Algorithms for non-negative matrix factorization](https://papers.nips.cc/paper/2000/file/f9d1152547c0bde01830b7e8bd60024c-Paper.pdf) | Forty rank-one updates yield 0.04523 versus 3.97750 for the equal-weight direction through the origin. Negative inputs are rejected. |
| Sparse coding · Olshausen and Field (1997), [Sparse coding with an overcomplete basis set](https://www.cnbc.cmu.edu/~tai/nc19journalclubs/olshausen_field1997.pdf) | Two fixed unit atoms and L1 weight 0.2 give five zeros among 60 coefficients and error 0.04902 cm² on centered pairs. Active and inactive optimality conditions both hold. The dictionary is fixed and square. |
| Kernel PCA · Schölkopf, Smola and Müller (1998), [Nonlinear component analysis as a kernel eigenvalue problem](https://alex.smola.org/papers/1998/SchSmoMul98.pdf) | Fit a centered unit RBF on every fifth training length. One component gives feature-space squared error 0.2363 versus 0.5990 for its mean. These are kernel units. |
| ICA · Hyvärinen and Oja (2000), [FastICA](https://www.cs.cmu.edu/~11755/lectures/ICA_Hyvarinen.pdf) | Whiten the mixture (2a + b, a + 3b) of all ten pairs from a = ±1 and b = −2 through 2. Cubic FastICA recovers both sources up to ordering and sign, absolute correlation 1 within 10⁻⁸. |
| Isomap · Tenenbaum, de Silva and Langford (2000), [A global geometric framework for nonlinear dimensionality reduction](https://www.gatsby.ucl.ac.uk/~maneesh/dimred/tenenbaum.etal.2000.isomap.pdf) | Nine equally spaced points on a unit semicircle form a path at radius 0.4. The one-dimensional embedding reproduces every shortest path, including span 3.12145 versus chord 2. Radius 0.1 disconnects the graph. |

The two spectral examples diagonalize small centered matrices using Jacobi rotations. Regression tests reorder repeated kernel anchors and a connected line so a single unfortunate starting direction cannot hide the main axis. The semicircle and source mixtures are constructed cases with known answers.

## [Clustering and novelty](clusters.py)

Use two nine-point groups centered at 0 and 8 with spacing ⅛ and ⅜. An optional isolated observation sits at 25. Pair agreement ignores cluster label order and counts all 153 unordered pairs of the 18 ordinary points.

| Tool and method source | Check and result |
|---|---|
| Lloyd iteration · Lloyd (1982), [Least squares quantization in PCM](https://web.stanford.edu/class/ee398a/handouts/papers/Lloyd%20-%20Least%20Squares%20Q%20in%20PCM.pdf) | Starting both centers in the dense group gives 153/153 agreements at convergence. Squared distortion falls from a one-center baseline of 297.375 to 9.375. Empty groups are rejected in the study. |
| k-medoids · Schubert and Rousseeuw (2018 preprint), [Faster k-medoids clustering](https://arxiv.org/abs/1810.05691) | Exhaustive enumeration minimizes the same distance objective for this small input. Absolute distance falls from 72 to 10 with 153/153 agreements. |
| Single linkage · Manning et al. (2008), [Introduction to Information Retrieval, ch. 17](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=419) | Merge distances never decrease. Cutting at two groups gives final merge height 0.375 and 153/153 agreements. |
| DBSCAN · Ester et al. (1996), [A density-based algorithm for discovering clusters](https://file.biolab.si/papers/1996-DBSCAN-KDD.pdf) | Including the isolated point, radius 0.4 with three neighbors counting self finds one noise point and 153/153 agreements. Radius 0.2 flags ten points. |
| Isolation forest · Liu, Ting and Zhou (2008), [Isolation forest](https://seppe.net/aa/papers/iforest.pdf) | Fit 128 random trees on all 19 points with seed 159. The isolated point scores 0.820 against the next highest 0.538. |
| One-class SVM · Schölkopf et al. (1999), [Support vector method for novelty detection](https://proceedings.neurips.cc/paper_files/paper/1999/file/8725fb777f25776ffa9076e44fcfd776-Paper.pdf) | Fit only the 18 group members with ν = 0.2 and RBF width 1.2. The signed margin at 25 is −0.322 versus +0.00058 at 8.15. Pairwise dual updates satisfy the simplex, box and optimality checks. |
| Local outlier factor · Breunig et al. (2000), [LOF](https://www.cmi.ac.in/~madhavan/courses/dmml2019aug/literature/Outlier-Detection-paper.pdf) | With k = 3 including ties, 25 scores 18.367 versus at most 1.068 elsewhere. A uniform-spacing control scores one. |

The isolation and local-density scores include 25 during fitting. Only the one-class SVM treats it as a new query. The example tests one conspicuous outlier and makes no estimate of real-world detection rates.
