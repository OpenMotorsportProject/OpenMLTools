# 117 runnable tools

Choose a row to open the Python study. Each family links to its other ports, experiment design, references and limits. The six-language column names the calculation shared by Python, C, C++, Rust, Lean and Fortran.

Run `python3 -B studies/run.py --tool q_learning` from the repository root. Substitute any ID below. Each run checks the whole associated group. Add `--python-only` to skip host compilers.

These are selected engineering examples. This work has not been peer reviewed, is not for submission and does not claim a complete literature review.

[Learning path](Catalog.md) · [Board results](Board-measurements.md) · [Home](Home.md)

## Streaming numerics

[Study and ports](../studies/signals/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Welford moments](../studies/signals/stream.py) · `welford` | Online population variance | Compare population variance with centered statistics at a billion-unit offset. | [Source](https://www.osti.gov/servlets/purl/1028931/) |
| [Neumaier compensated sum](../studies/signals/stream.py) · `compensated_sum` | Sum the row between +10¹⁸ and −10¹⁸ | Restore the sum 11 in a cancellation case checked with math.fsum. | [Source](https://www.tuhh.de/ti3/paper/rump/Ru08b.pdf) |
| [Median and MAD](../studies/signals/stream.py) · `median_mad` | Median absolute deviation about the median | Verify the median offset 3.5 and MAD 1 despite a high outlier. | [Source](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm) |
| [Rolling extrema](../studies/signals/stream.py) · `rolling_extrema` | Range in the final three-sample window | Compare both monotone deques with brute-force windows of widths 1–6. | [Source](https://arxiv.org/abs/cs/0610046) |
| [Online covariance](../studies/signals/stream.py) · `covariance` | Population covariance with time 0 through 3 | Compare the one-pass population covariance against a centered two-pass product. | [Source](https://www.osti.gov/servlets/purl/1028931/) |
| [Histogram](../studies/signals/stream.py) · `histograms` | Count in unit bin a | Check counts at and near bin edges and reject the excluded upper boundary. | [Source](https://www.itl.nist.gov/div898/handbook/eda/section3/histogra.htm) |
| [Count-min sketch](../studies/signals/stream.py) · `sketches` | Minimum of counters for a modulo 3 and a divided by 3 rounded down | Force a collision that reports 3 for a true count of 2. | [Source](https://cs.au.dk/~gerth/madalgo/old-madalgo.au.dk/img/SumSchoo2007_Lecture%20slides/Bibliography/p14_Cormode_JAl_05.pdf) |

## Features

[Study and ports](../studies/signals/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Missingness indicator and imputation](../studies/signals/stream.py) · `missingness` | Count missing indicators with sentinel 7 | Recover the training mean with the missing indicator set despite an extreme held-out value. | [Source](https://scikit-learn.org/stable/modules/impute.html) |
| [One-hot encoding](../studies/signals/stream.py) · `one_hot` | Coordinate b of one-hot vector for a | Check reordered vocabulary positions and reject unknown categories. | [Source](https://scikit-learn.org/stable/modules/preprocessing.html) |
| [Min-max scaling](../studies/signals/stream.py) · `scaling` | Scale d on a,b,c with fixed fallback bounds [0,7] for a constant prefix | Compare an extrapolation to 4.5 against the training-only range and reject a constant fit. | [Source](https://scikit-learn.org/stable/modules/preprocessing.html) |
| [Lag windows](../studies/signals/stream.py) · `lags` | Weighted past b + 2c before observing d | Interleave two entities and confirm the target and other entity never enter the window. | [Source](https://otexts.com/fpp3/lagged-predictors.html) |
| [Backward differences](../studies/signals/stream.py) · `differences` | Last past difference c − b | Verify a within-entity difference of 3 and reject duplicate times. | [Source](https://otexts.com/fpp3/stationarity.html) |
| [Radix-2 FFT](../studies/signals/stream.py) · `fft` | Four-point bin 1 squared magnitude (a−c)² + (d−b)² | Compare every coefficient against a direct DFT of sixteen monthly observations. | [Source](https://www.dspguide.com/ch12.htm) |
| [Haar wavelet transform](../studies/signals/stream.py) · `wavelets` | Second-level detail (a+b−c−d)/2 | Check multiscale energy conservation on the sixteen readings. | [Source](https://ocw.mit.edu/courses/18-327-wavelets-filter-banks-and-applications-spring-2003/pages/lecture-notes/) |
| [Haar analysis bank](../studies/signals/stream.py) · `filter_banks` | Last high-pass output (c−d)/√2 | Reconstruct every input from both decimated bands and reject odd lengths. | [Source](https://ocw.mit.edu/courses/18-327-wavelets-filter-banks-and-applications-spring-2003/pages/lecture-notes/) |

## Evaluation

[Study and ports](../studies/signals/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Grouped cross-validation](../studies/signals/evaluation.py) · `grouped_folds` | Mean fitted while holding out A in AABB | Exhaust group holdouts and verify disjoint identities plus full test coverage. | [Source](https://scikit-learn.org/stable/modules/cross_validation.html) |
| [Nested cross-validation](../studies/signals/evaluation.py) · `nested_folds` | Outer prediction for a after inner selection of mean or zero on b,c,d | Perturb outer test labels and check the inner-selected prediction stays 2. | [Source](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html) |
| [Rolling-origin evaluation](../studies/signals/evaluation.py) · `rolling_origin` | Persistence MAE at the two origins predicting c and d | Check an explicit prefix trace and score 24 subsequent NOAA observations. | [Source](https://otexts.com/fpp3/tscv.html) |
| [Exact bootstrap](../studies/signals/evaluation.py) · `bootstrap` | Variance of mean over all four ordered resamples of a,b | Compare exhaustive resampling with population variance divided by sample size. | [Source](https://blogs.helsinki.fi/bk-club/files/2012/05/Efron_Bootstrap_AS1979.pdf) |
| [Exact permutation test](../studies/signals/evaluation.py) · `permutation` | Two-sided p for the mean difference of a,b versus c,d | Recover p = 2/6 for separated groups and 1 for all ties. | [Source](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html) |
| [Confusion matrix](../studies/signals/evaluation.py) · `confusion` | Number correct at threshold 4 | Recover nine true negatives and five true positives from Fawcett’s top six. | [Source](https://www.math.ucdavis.edu/~saito/data/roc/fawcett-roc.pdf) |
| [Precision–recall curve](../studies/signals/evaluation.py) · `precision_recall` | Average precision with ties grouped | Recover average precision equal to prevalence on tied imbalanced data. | [Source](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) |
| [Receiver operating characteristic](../studies/signals/evaluation.py) · `roc` | Area with a half-win per tie | Reproduce Fawcett’s operating point and verify tied scores give area 0.5. | [Source](https://www.math.ucdavis.edu/~saito/data/roc/fawcett-roc.pdf) |
| [Calibration curve](../studies/signals/evaluation.py) · `calibration_curve` | Two-bin expected calibration error on scores divided by 7 | Check perfect and reversed probabilities including predictions of zero and one. | [Source](https://scikit-learn.org/stable/modules/calibration.html) |
| [Split conformal intervals](../studies/signals/evaluation.py) · `conformal` | Upper endpoint at alpha 0.5, residuals a,b,c and estimate d | Verify three covered ranks among four exchangeable positions and reject an infinite rank. | [Source](https://arxiv.org/abs/2107.07511) |

## Linear models

[Study and ports](../studies/classical/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [QR least squares](../studies/classical/linear.py) · `qr` | Slope on predictors −1, 0, 1 by orthogonal projection. | Compare the two-column fit to SVD and recover the slope after a large feature offset. | [Source](https://ee263.stanford.edu/lectures.html) |
| [Singular value decomposition](../studies/classical/linear.py) · `svd` | Minimum-norm slope on a constant predictor of two. | Check full-rank agreement with QR and a known minimum-norm solution on a singular design. | [Source](https://ee263.stanford.edu/lectures.html) |
| [Elastic net](../studies/classical/linear.py) · `elastic_net` | Slope on −1, 0, 1 with both penalties one. | Check the optimality equation and exact shrinkage to zero under a large penalty. | [Source](https://sites.stat.washington.edu/courses/stat527/s13/readings/zouhastie05.pdf) |
| [Iteratively reweighted least squares](../studies/classical/linear.py) · `irls` | One Huber location update from zero at threshold one. | Check both clipped normal equations after robust reweighting. | [Source](https://www.cs.cornell.edu/courses/cs4220/2026sp/lec/2026-04-10.html) |
| [Quantile regression](../studies/classical/linear.py) · `quantile_regression` | Median intercept of three responses. | Recover the clean median line despite contamination and a known upper quartile. | [Source](https://people.eecs.berkeley.edu/~jordan/sail/readings/koenker-bassett.pdf) |
| [Recursive least squares](../studies/classical/linear.py) · `rls` | Slope update from y given sample (x,z), covariance one and forgetting 0.85. | Compare the final stream estimate to discounted batch regression with the same prior. | [Source](https://ocw.mit.edu/courses/2-161-signal-processing-continuous-and-discrete-fall-2008/resources/rls/) |
| [Least mean squares](../studies/classical/linear.py) · `lms` | Slope update from y given sample (x,z) at rate 0.2. | Check the closed-form transient after a slope reversal. | [Source](https://ocw.mit.edu/courses/2-161-signal-processing-continuous-and-discrete-fall-2008/87d4cdc2d6bdc678079a8f07df21c562_lecture_25.pdf) |
| [Huber regression](../studies/classical/linear.py) · `robust_regression` | Huber score at residual z − xy with threshold one. | Compare Huber and ordinary slope errors after one large outlier. | [Source](https://www.cs.cornell.edu/courses/cs4220/2026sp/lec/2026-04-10.html) |

## Probabilistic methods

[Study and ports](../studies/classical/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Bernoulli naive Bayes](../studies/classical/probability.py) · `bernoulli_nb` | Laplace probability of a positive observation from three signs. | Check posterior normalization and compare held-out log loss to a uniform predictor. | [Source](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=295) |
| [Multinomial naive Bayes](../studies/classical/probability.py) · `multinomial_nb` | First smoothed token probability from three absolute counts. | Check token mass and compare held-out log loss to a uniform predictor. | [Source](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=295) |
| [Bayesian linear regression](../studies/classical/probability.py) · `bayesian_regression` | Predict at z after one pair (x,y) with unit slope prior variance and noise, no bias. | Match held-out means and variances to an independent linear-kernel process. | [Source](https://gaussianprocess.org/gpml/chapters/RW2.pdf) |
| [Gaussian mixture model](../studies/classical/probability.py) · `gmm` | Density at x of equally weighted unit normals centered at ±1. | Check integrated mass and compare held-out log density to a single Gaussian. | [Source](https://cs229.stanford.edu/notes_archive/cs229-notes7b.pdf) |
| [Expectation maximization](../studies/classical/probability.py) · `em` | Responsibility for the +1 component in the same mixture. | Check nondecreasing log likelihood, convergence and mixture mean preservation. | [Source](https://cs229.stanford.edu/notes_archive/cs229-notes7b.pdf) |
| [Gaussian process regression](../studies/classical/probability.py) · `gaussian_process` | Unit RBF prediction at z from one pair (x,y) with noise variance 0.25. | Check a one-point posterior and count held-out observations in predictive intervals. | [Source](https://gaussianprocess.org/gpml/chapters/RW2.pdf) |
| [Kernel density estimation](../studies/classical/probability.py) · `kde` | Unit Gaussian kernels centered at x and y, evaluated at z. | Compare integrated mass to one and held-out likelihood to a single Gaussian. | [Source](https://ned.ipac.caltech.edu/level5/March02/Silverman/Silver_contents.html) |

## Filtering and time series

[Study and ports](../studies/signals/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Autoregression](../studies/signals/temporal.py) · `ar` | Least-squares AR(1) forecast with intercept | Recover a known affine recurrence and compare rolling forecasts with persistence. | [Source](https://otexts.com/fpp3/AR.html) |
| [ARIMA](../studies/signals/temporal.py) · `arima` | ARIMA(0,1,1) forecast with MA coefficient 0.5 | Check the impulse response and compare rolling forecasts with persistence. | [Source](https://otexts.com/fpp3/non-seasonal-arima.html) |
| [Additive Holt–Winters](../studies/signals/temporal.py) · `holt_winters` | Season length 2 and gains 0.5 | Predict a repeating seasonal signal and compare with seasonal naive on NOAA data. | [Source](https://otexts.com/fpp3/holt-winters.html) |
| [Scalar Kalman filter](../studies/signals/temporal.py) · `kalman` | Random-walk posterior mean with unit process and observation variance | Check analytic gains 2/3 and 5/8 and compare with persistence. | [Source](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf) |
| [Bootstrap particle filter](../studies/signals/temporal.py) · `particle_filter` | One Cauchy likelihood update at d for equal-weight particles a,b,c | Check exact two-particle reweighting and compare a resampling filter with persistence. | [Source](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf) |
| [Hidden Markov model](../studies/signals/temporal.py) · `hmm` | High-state probability given four bits thresholded at 4 | Compare filtered probability with a sum over all 32 latent paths. | [Source](https://www.cs.sjsu.edu/~stamp/RUA/HMM.pdf) |
| [Single change point](../studies/signals/temporal.py) · `change_points` | Least-squares split after k observations | Detect a noisy step at position 3 and resolve ties by the earliest split. | [Source](https://dev.ipol.im/~truong/ruptures-docs/build/html/costs/costl2.html) |
| [Dynamic time warping](../studies/signals/temporal.py) · `dtw` | Minimum absolute-cost alignment of a,b,c with b,c,d | Check a zero-cost time stretch and a forced singleton path of cost 2. | [Source](https://audiolabs-erlangen.de/resources/MIR/FMP/C3/C3S2_DTWbasic.html) |

## Trees and ensembles

[Study and ports](../studies/classical/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [CART](../studies/classical/tree.py) · `cart` | Squared error reduction from splitting x off from y and z. | Recover a known split and compare held-out correct counts to majority prediction. | [Source](https://stat.cmu.edu/~siva/teaching/462/lec9.pdf) |
| [Cost-complexity pruning](../studies/classical/tree.py) · `pruning_tree` | Keep the split only if it saves more than 0.5 per extra leaf. | Check known tie behavior and compare size and error to an unpruned tree. | [Source](https://stat.cmu.edu/~siva/teaching/462/lec9.pdf) |
| [Bootstrap aggregation](../studies/classical/tree.py) · `bagging` | Average means of fixed resamples xxy, yyx and zzy. | Check bootstrap duplication and compare held-out votes with a single tree. | [Source](https://jjcurtin.github.io/book_iaml/pdfs/breiman1996a.pdf) |
| [Random forest](../studies/classical/tree.py) · `random_forest` | Majority vote of three stumps, one per feature, at threshold zero. | Compare vote accuracy and node counts under bootstrap sampling with two candidate features per node. | [Source](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf) |
| [AdaBoost](../studies/classical/tree.py) · `adaboost` | Signed stump vote margin with weights 2, 1, 1. | Verify each nonperfect learner has weighted error one half after reweighting and reject chance-only weak learners. | [Source](https://ijcai.org/proceedings/1999/0198.pdf) |
| [Gradient boosting](../studies/classical/tree.py) · `gradient_boosting` | Update score x toward mean target of y and z at rate 0.25. | Check that each residual-tree update reduces or preserves training squared loss. | [Source](https://www.cmi.ac.in/~madhavan/courses/dmml2026/literature/Friedman-Gradient-Boosting-Machine-2001.pdf) |
| [Stacked generalization](../studies/classical/tree.py) · `stacking` | Blend predictions x and y with weights 0.25 and 0.75. | Check out-of-fold disjointness and verify convex blend training loss against both endpoints. | [Source](https://yanpuli.github.io/files/stacking/Wolpert1992.pdf) |

## Geometry

[Study and ports](../studies/classical/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Principal component analysis](../studies/classical/geometry.py) · `pca` | Project centered (x,y) onto axis (3,4)/5. | Check conservation of variance and omitted-sample reconstruction against the mean. | [Source](https://www.cs.cmu.edu/~11755/lectures/ICA_Hyvarinen.pdf) |
| [PCA whitening](../studies/classical/geometry.py) · `whitening` | Scale the principal coordinate by inverse standard deviation 0.5. | Check identity covariance and reject a singular input. | [Source](https://www.cs.cmu.edu/~11755/lectures/ICA_Hyvarinen.pdf) |
| [Independent component analysis](../studies/classical/geometry.py) · `ica` | Second coordinate contribution to cubic FastICA at first-axis weight. | Recover both independent sources up to sign and permutation. | [Source](https://www.cs.cmu.edu/~11755/lectures/ICA_Hyvarinen.pdf) |
| [Nonnegative matrix factorization](../studies/classical/geometry.py) · `nmf` | One multiplicative coefficient update for absolute (x,y) and basis (1,2). | Recover an exact positive rank-one basis and compare held-out error to an equal-axis fit. | [Source](https://papers.nips.cc/paper/2000/file/f9d1152547c0bde01830b7e8bd60024c-Paper.pdf) |
| [Sparse coding](../studies/classical/geometry.py) · `sparse_coding` | Scalar soft threshold at penalty 0.2. | Check active and inactive optimality conditions and zero response under strong regularization. | [Source](https://www.cnbc.cmu.edu/~tai/nc19journalclubs/olshausen_field1997.pdf) |
| [Kernel PCA](../studies/classical/geometry.py) · `kernel_pca` | Project x on centered unit RBF anchors −1 and 1. | Check centering, eigenpair residual, score energy and nonnegative projection residuals. | [Source](https://alex.smola.org/papers/1998/SchSmoMul98.pdf) |
| [Isomap](../studies/classical/geometry.py) · `manifold` | One path relaxation using absolute edge lengths x, y and z. | Verify all pairwise geodesic lengths on a sampled semicircle and reject disconnected graphs. | [Source](https://www.gatsby.ucl.ac.uk/~maneesh/dimred/tenenbaum.etal.2000.isomap.pdf) |

## Clustering and novelty

[Study and ports](../studies/classical/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Lloyd iteration](../studies/classical/clusters.py) · `lloyd` | Update center zero given centers zero and one, retaining empty center. | Check descent, known partition, and distortion against a single center. | [Source](https://web.stanford.edu/class/ee398a/handouts/papers/Lloyd%20-%20Least%20Squares%20Q%20in%20PCM.pdf) |
| [Exact k-medoids](../studies/classical/clusters.py) · `kmedoids` | Optimal one-medoid absolute distance cost for three inputs. | Check the known group medians and one-medoid baseline. | [Source](https://arxiv.org/abs/1810.05691) |
| [Single-link hierarchical clustering](../studies/classical/clusters.py) · `hierarchical` | Distance between singleton x and cluster containing y and z. | Check ordered merges, final merge height at the cut and all pair labels. | [Source](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=419) |
| [DBSCAN](../studies/classical/clusters.py) · `dbscan` | Size of the closed radius-one neighborhood around x including itself. | Recover one isolated point and show a tighter radius loses the sparser group. | [Source](https://file.biolab.si/papers/1996-DBSCAN-KDD.pdf) |
| [Isolation forest](../studies/classical/clusters.py) · `isolation_forest` | Anomaly score for path length 1 + abs(x) with sample size four. | Compare the isolated point score with the highest group score and verify path normalization. | [Source](https://seppe.net/aa/papers/iforest.pdf) |
| [One-class support vector machine](../studies/classical/clusters.py) · `one_class_svm` | Unit RBF margin at x for symmetric supports ±1. | Check feasibility, optimality, outlier rejection and an analytic symmetric margin. | [Source](https://proceedings.neurips.cc/paper_files/paper/1999/file/8725fb777f25776ffa9076e44fcfd776-Paper.pdf) |
| [Local outlier factor](../studies/classical/clusters.py) · `lof` | Two-neighbor density ratio using reachability means one plus absolute inputs. | Verify equal-density scores and compare a planted outlier to both groups. | [Source](https://www.cmi.ac.in/~madhavan/courses/dmml2019aug/literature/Outlier-Detection-paper.pdf) |

## Optimization

[Study and ports](../studies/neural/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Minibatch SGD](../studies/neural/optimize.py) · `minibatch` | Mean of two gradients | Compare 48 two-sample updates with the analytic slope trajectory. | [Source](https://d2l.ai/chapter_optimization/minibatch-sgd.html) |
| [Momentum](../studies/neural/optimize.py) · `momentum` | Two updates with 0.9 velocity decay | Compare test MSE with SGD at equal step count and check a stationary point. | [Source](https://proceedings.mlr.press/v28/sutskever13.html) |
| [AdaGrad](../studies/neural/optimize.py) · `adagrad` | Two updates with cumulative squared gradients | Compare test MSE against SGD using the same minibatches. | [Source](https://www.jmlr.org/papers/v12/duchi11a.html) |
| [RMSProp](../studies/neural/optimize.py) · `rmsprop` | Two updates with 0.9 second-moment decay | Check the exponential average against unrolled steps and compare held-out MSE. | [Source](https://www.cs.toronto.edu/~tijmen/csc321/slides/lecture_slides_lec6.pdf) |
| [Adam](../studies/neural/optimize.py) · `adam` | Two updates with bias corrections | Compare bias-corrected loop and unrolled updates against each other and SGD. | [Source](https://arxiv.org/abs/1412.6980) |
| [Learning-rate schedules](../studies/neural/optimize.py) · `schedule` | Two steps with inverse-time decay | Measure how inverse-time decay changes the matched-budget regression error. | [Source](https://d2l.ai/chapter_optimization/lr-scheduler.html) |
| [Gradient clipping](../studies/neural/optimize.py) · `clipping` | Two updates clipped to unit magnitude | Check a large negative outlier and compare test MSE against SGD. | [Source](https://proceedings.mlr.press/v28/pascanu13.html) |
| [Central finite differences](../studies/neural/optimize.py) · `finite_difference` | Central difference of half squared error | Compare a symmetric perturbation with the exact quadratic gradient. | [Source](https://www.jmlr.org/papers/v18/17-468.html) |
| [Automatic differentiation](../studies/neural/optimize.py) · `autodiff` | Forward-mode dual product | Compare product-rule tangents with analytic and central-difference gradients. | [Source](https://www.jmlr.org/papers/v18/17-468.html) |

## Artificial neural networks (ANN)

[Study and ports](../studies/neural/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [MLP training](../studies/neural/layers.py) · `mlp` | One hidden-weight gradient step | Check all nine gradients and compare held-out error before and after training. | [Source](https://www.deeplearningbook.org/contents/mlp.html) |
| [Layer normalization](../studies/neural/layers.py) · `normalization` | Third standardized activation of three | Check a constant triple and compare normalized outputs across implementations. | [Source](https://arxiv.org/abs/1607.06450) |
| [Inverted dropout](../studies/neural/layers.py) · `dropout` | Apply an explicit half-keep mask | Average both equiprobable masks to recover the original activation. | [Source](https://www.jmlr.org/papers/v15/srivastava14a.html) |
| [Residual blocks](../studies/neural/layers.py) · `residual` | One skip connection around a tanh transform | Compare skip plus tanh across all 125 triples including a zero residual. | [Source](https://arxiv.org/abs/1512.03385) |
| [Depthwise convolution](../studies/neural/layers.py) · `depthwise_conv` | Two separate two-tap channel outputs | Check channel isolation by zeroing one input and comparing both outputs. | [Source](https://arxiv.org/abs/1704.04861) |
| [Temporal convolution](../studies/neural/layers.py) · `temporal_conv` | Three-tap causal filter | Change an unseen future sample and require unchanged output. | [Source](https://arxiv.org/abs/1803.01271) |
| [Gated recurrent unit](../studies/neural/layers.py) · `gru` | One reset and update transition | Check zero input and state plus signed transition values across ports. | [Source](https://arxiv.org/abs/1406.1078) |
| [Long short-term memory](../studies/neural/layers.py) · `lstm` | One cell transition and output gate | Check zero state and compare gated output for varying initial cell values. | [Source](https://d2l.ai/chapter_recurrent-modern/lstm.html) |
| [Autoencoder](../studies/neural/layers.py) · `autoencoder` | Two-to-one mean encoder and tied-value reconstruction loss | Compare bottleneck reconstruction error with its closed form in C++. | [Source](https://www.jmlr.org/papers/v11/vincent10a.html) |
| [Graph message passing](../studies/neural/layers.py) · `message_passing` | One neighbor mean and tanh node update | Compare aggregation on an explicit edge list against a two-neighbor mean. | [Source](https://proceedings.mlr.press/v70/gilmer17a.html) |

## Representation learning

[Study and ports](../studies/neural/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Contrastive pairs](../studies/neural/representation.py) · `contrastive` | Two-candidate softmax loss | Reverse positive and negative roles and compare frozen-feature error with a sensor mean. | [Source](https://proceedings.mlr.press/v119/chen20j.html) |
| [Masked signals](../studies/neural/representation.py) · `masked_signals` | Squared error on a masked center | Withhold the middle measurement and compare transferred features with the side mean. | [Source](https://arxiv.org/abs/2111.06377) |
| [Self-distillation](../studies/neural/representation.py) · `self_distillation` | Exponential moving average teacher update | Compare a frozen encoder trained against a moving teacher with fixed features. | [Source](https://arxiv.org/abs/2104.14294) |
| [Transfer learning](../studies/neural/representation.py) · `transfer` | One gradient step with a frozen feature | Fit the same readout on frozen encoders and engineered features with 16 labels. | [Source](https://arxiv.org/abs/1411.1792) |
| [Denoising](../studies/neural/representation.py) · `denoising` | Squared error for additive corruption | Compare clean-target pretraining with a fixed untrained encoder on a held-out session. | [Source](https://www.jmlr.org/papers/v11/vincent10a.html) |

## Small transformers

[Study and ports](../studies/neural/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Multi-head causal attention](../studies/neural/attention.py) · `multihead` | Two scalar heads and full three-parameter reader inference | Compare three fitted seeds with lookup, majority and uniform attention on unseen patterns. | [Source](https://arxiv.org/abs/1706.03762) |
| [Positional encoding](../studies/neural/attention.py) · `positional` | Add a sinusoid to the third key | Compare sinusoidal key projections in full and incremental decoding. | [Source](https://d2l.ai/chapter_attention-mechanisms-and-transformers/self-attention-and-positional-encoding.html) |
| [Causal and padding masks](../studies/neural/attention.py) · `masking` | Prefix context and zero-padded event inference | Append an extreme future value and pad event lists without altering earlier logits. | [Source](https://arxiv.org/abs/1706.03762) |
| [Key and value cache](../studies/neural/attention.py) · `kv_cache` | Append a key and value to an existing prefix and score it | Compare every prefix with and without cached activations. | [Source](https://arxiv.org/abs/1911.02150) |
| [Sequence patching](../studies/neural/attention.py) · `patching` | Two non-overlapping mean patches | Check pair stride and right padding on odd-length sequences. | [Source](https://arxiv.org/abs/2211.14730) |
| [Residual adapters](../studies/neural/attention.py) · `adapters` | One scalar bottleneck residual | Compare held-out log loss of the identity baseline and a fitted up-projection. | [Source](https://proceedings.mlr.press/v97/houlsby19a.html) |
| [Knowledge distillation](../studies/neural/attention.py) · `distillation` | Temperature-scaled logit derivative | Fit to soft teacher logits and compare the student against the teacher on held-out sign labels. | [Source](https://arxiv.org/abs/1503.02531) |

## Compression and deployment

[Study and ports](../studies/edge/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Q4 multiplication](../studies/edge/compression.py) · `fixed_point` | Multiply and rescale with ties away from zero | Check nearest rounding on both signs and half steps. | [Source](https://arxiv.org/abs/1801.06601) |
| [Symmetric int8](../studies/edge/compression.py) · `int8` | Four-input signed margin | Compare against exact squared distances on 100 held-out rows and a signed grid. | [Source](https://arxiv.org/abs/1712.05877) |
| [Calibration](../studies/edge/compression.py) · `calibration` | Maximum absolute range before scaling | Fit each weight scale on its own training fold and verify a rounding bound. | [Source](https://arxiv.org/abs/1712.05877) |
| [Magnitude pruning](../studies/edge/compression.py) · `pruning` | Threshold the four calibrated weights | Drop the smallest weight and count held-out errors. | [Source](https://arxiv.org/abs/1510.00149) |
| [Sparse representation](../studies/edge/compression.py) · `sparse` | Three retained feature indices | Check indexed products against the dense decision after pruning. | [Source](https://www.netlib.org/linalg/html_templates/node91.html) |
| [Loop tiling](../studies/edge/compression.py) · `tiling` | Three-element block with a one-element tail | Compare tiled sums to direct dot products on a non-divisible width. | [Source](https://www.intel.com/content/www/us/en/docs/advisor/cookbook/2024-2/optimize-memory-access-patterns.html) |
| [SIMD reduction](../studies/edge/compression.py) · `simd` | C and C++ vector extensions with scalar lane references elsewhere | Check four lane products and reduction against scalar margins. | [Source](https://arxiv.org/abs/1801.06601) |

## Reinforcement learning (RL)

[Study and ports](../studies/edge/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [Contextual bandit](../studies/edge/decisions.py) · `bandit` | Second-sample mean in half units | Learn the optimal arm for three observable contexts. | [Source](https://arxiv.org/abs/1003.0146) |
| [Tabular Q-learning](../studies/edge/decisions.py) · `q_learning` | Half-rate temporal difference update in half units | Compare 56 learned action values with exact shortest paths. | [Source](https://www.gatsby.ucl.ac.uk/~dayan/papers/cjch.pdf) |
| [Value iteration](../studies/edge/decisions.py) · `value_iteration` | Undiscounted two-action Bellman maximum | Check an equiprobable grid against published values and optimal returns against distance. | [Source](https://www.incompleteideas.net/book/bookdraft2018mar21.pdf#page=96) |
| [Off-policy evaluation](../studies/edge/decisions.py) · `off_policy` | Inverse propensity contribution at probability ¼ | Recover all eight policies and reject an unsupported action. | [Source](https://arxiv.org/abs/1103.4601) |

## Reinforcement learning (RL) algorithms

[Study and ports](../studies/rl/README.md)

| Tool and ID | Six-language example | Validation | Reading |
|---|---|---|---|
| [SARSA](../studies/rl/agents.py) · `sarsa` | Twice the half-rate update of a with reward c and sampled next value b | Check that changing the unselected action value leaves the update unchanged. | [Source](https://www.incompleteideas.net/book/bookdraft2018mar21.pdf) |
| [Deep Q-network (DQN)](../studies/rl/agents.py) · `dqn` | Reward c plus the larger target network output from b and d | Compare the bootstrap target with both candidate action returns. | [Source](https://arxiv.org/abs/1312.5602) |
| [Proximal policy optimization (PPO)](../studies/rl/agents.py) · `ppo` | Ten times the clipped surrogate with ratio abs(a)/10, advantage b and clip width 0.2 | Exercise both signs of the advantage inside and outside the clipping interval. | [Source](https://arxiv.org/abs/1707.06347) |
| [Actor-critic](../studies/rl/agents.py) · `actor_critic` | Log-policy derivative d times TD error (reward c + next value b − current value a) | Check both signs of the temporal difference and a zero policy score. | [Source](https://arxiv.org/abs/1602.01783) |
| [Soft actor-critic (SAC)](../studies/rl/agents.py) · `sac` | Reward c plus the smaller critic value from b and d minus temperature-scaled log density a | Compare with the twin critic target at zero entropy correction. | [Source](https://arxiv.org/abs/1812.05905) |
| [Twin delayed DDPG (TD3)](../studies/rl/agents.py) · `td3` | Reward c plus the smaller critic value from b and d at a smoothed target action | Exercise both critic orderings and ties. | [Source](https://arxiv.org/abs/1802.09477) |
