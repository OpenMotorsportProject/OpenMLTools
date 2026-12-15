# Signals, validation and time series

Can a forecast of the fourth reading use a feature computed from all four? The lag example shows how to keep the target out of the input. Start with one quartet, then compare all 4,096 quartets and run an expanding-window forecast on monthly observations.

These educational experiments have not been peer reviewed and are not intended for submission. The references are selective. No comprehensive literature review was conducted.

## Reproduce the results

From the repository root, run either command offline with the tools installed.

```sh
python3 -B studies/signals/run.py --python-only
python3 -B studies/signals/run.py
```

The first runs the Python tests, two external examples and the complete Python input grid. The second adds C11, C++17, Rust 2021, Lean 4 and Fortran 2008. Use the repository's pinned Lean version and GNU Fortran. The runner accepts `CC`, `CXX`, `RUSTC`, `LEAN` and `FC` as compiler paths. It builds in a temporary directory. No downloads, third-party Python libraries or hardware are required.

For the numbers in the **Example** columns below, run this from the same root.

```sh
(cd studies/signals && python3 -B -c 'from checks import project
for key, value in project((1, 3, 4, 7)).items():
    print(key, round(value, 6))')
```

[Python](checks.py), [C](example.c), [C++](example.cpp), [Rust](example.rs), [Lean](Example.lean) and [Fortran](example.f90) calculate the same 33 quantities on all integer inputs `a,b,c,d` from 0 to 7 inclusive. Each additional language matched all 135,168 Python values within absolute or relative tolerance 10⁻¹¹. Lean transmits the binary64 bit pattern for each result. The Lean examples are executable floating-point calculations. No theorem about accuracy follows from this comparison.

The Fortran example reads four digits per line with one space between them, such as `1 2 3 4`. It writes 33 binary64 results as decimal text in the table order below. The [shared compiler driver](../../tools/fortran.py) enables runtime checks and traps invalid arithmetic, division by zero and overflow. The runner also checks eight malformed records, including repeat counts and slash termination that Fortran would otherwise accept.

The ports specialize the operation described in each row to a fixed size. Some use closed forms, for example the two-observation bootstrap variance is (a−b)²/8. Python also implements the broader procedures and runs independent tests. This separates agreement on the small examples from evidence about longer sequences. [index.json](index.json) maps the catalog identifiers to source files, tests, port scope and method references.

## Streaming numerics

[stream.py](stream.py) divides moments by the population size. The offset test compares with centered calculations on six numbers near 10⁹. A naive difference of raw moments loses precision. Median absolute deviation (MAD) uses the unscaled median of absolute residuals. The count-min example uses two fixed rows of width three. It illustrates collisions without claiming a randomized error bound.

| Method and source | Six-language output | Example | Independent check or control |
|---|---|---:|---|
| [Welford moments](https://www.osti.gov/servlets/purl/1028931/) | Online population variance | 4.6875 | Compare population variance with centered statistics at a billion-unit offset. |
| [Neumaier compensated sum](https://www.tuhh.de/ti3/paper/rump/Ru08b.pdf) | Sum the row between +10¹⁸ and −10¹⁸ | 15 | Restore the sum 11 in a cancellation case checked with math.fsum. |
| [Median and MAD](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm) | Median absolute deviation about the median | 1.5 | Verify the median offset 3.5 and MAD 1 despite a high outlier. |
| [Rolling extrema](https://arxiv.org/abs/cs/0610046) | Range in the final three-sample window | 4 | Compare both monotone deques with brute-force windows of widths 1–6. |
| [Online covariance](https://www.osti.gov/servlets/purl/1028931/) | Population covariance with time 0 through 3 | 2.375 | Compare the one-pass population covariance against a centered two-pass product. |
| [Histogram](https://www.itl.nist.gov/div898/handbook/eda/section3/histogra.htm) | Count in unit bin a | 1 | Check counts at and near bin edges and reject the excluded upper boundary. |
| [Count-min sketch](https://cs.au.dk/~gerth/madalgo/old-madalgo.au.dk/img/SumSchoo2007_Lecture%20slides/Bibliography/p14_Cormode_JAl_05.pdf) | Minimum of counters for a modulo 3 and a divided by 3 rounded down | 1 | Force a collision that reports 3 for a true count of 2. |

For background see Pébay (2008), Sandia report SAND2008-6212 on one-pass covariance, Rump (2009), *SIAM Journal on Scientific Computing* 31, pp. 3466–3502 on compensated arithmetic, the NIST Dataplot and Engineering Statistics handbooks, Lemire's streaming filter paper and Cormode & Muthukrishnan (2005), *Journal of Algorithms* 55, pp. 58–75. The separate monotone deques here do not implement Lemire's comparison bound.

## Features

[stream.py](stream.py) computes lag features before adding a target. A lag counts observations of the same entity. A gap in timestamps needs its own elapsed-time feature if time spacing matters. Missingness and scaling are separate experiments. Only the missingness example treats 7 as absent. The FFT and Haar routines use complete blocks, so using a future sample in a block would leak it into an earlier prediction.

| Method and source | Six-language output | Example | Independent check or control |
|---|---|---:|---|
| [Missingness indicator and imputation](https://scikit-learn.org/stable/modules/impute.html) | Count missing indicators with sentinel 7 | 1 | Recover the training mean with the missing indicator set despite an extreme held-out value. |
| [One-hot encoding](https://scikit-learn.org/stable/modules/preprocessing.html) | Coordinate b of one-hot vector for a | 0 | Check reordered vocabulary positions and reject unknown categories. |
| [Min-max scaling](https://scikit-learn.org/stable/modules/preprocessing.html) | Scale d on a,b,c with fixed fallback bounds [0,7] for a constant prefix | 2 | Compare an extrapolation to 4.5 against the training-only range and reject a constant fit. |
| [Lag windows](https://otexts.com/fpp3/lagged-predictors.html) | Weighted past b + 2c before observing d | 11 | Interleave two entities and confirm the target and other entity never enter the window. |
| [Backward differences](https://otexts.com/fpp3/stationarity.html) | Last past difference c − b | 1 | Verify a within-entity difference of 3 and reject duplicate times. |
| [Radix-2 FFT](https://www.dspguide.com/ch12.htm) | Four-point bin 1 squared magnitude (a−c)² + (d−b)² | 25 | Compare every coefficient against a direct DFT of sixteen monthly observations. |
| [Haar wavelet transform](https://ocw.mit.edu/courses/18-327-wavelets-filter-banks-and-applications-spring-2003/pages/lecture-notes/) | Second-level detail (a+b−c−d)/2 | −3.5 | Check multiscale energy conservation on the sixteen readings. |
| [Haar analysis bank](https://ocw.mit.edu/courses/18-327-wavelets-filter-banks-and-applications-spring-2003/pages/lecture-notes/) | Last high-pass output (c−d)/√2 | −2.121320 | Reconstruct every input from both decimated bands and reject odd lengths. |

The feature sources are the scikit-learn guides, Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed.), Smith, *The Scientist and Engineer's Guide to Digital Signal Processing*, chapter 12, and MIT OpenCourseWare 18.327. The forward FFT has no normalization. The two Haar channels are orthonormal sum and difference filters followed by decimation.

## Evaluation

[evaluation.py](evaluation.py) holds out whole groups, preserves chronology in forecasting and limits exhaustive resampling to small samples. In nested validation the fitted mean competes with fixed zero by summed inner absolute error. A tie selects zero. The classification columns use the labels 0,1,0,1 and scores a,b,c,d. Threshold equality counts as positive. Binning uses normalized scores in [0,1] with 0.5 assigned to the upper bin.

| Method and source | Six-language output | Example | Independent check or control |
|---|---|---:|---|
| [Grouped cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html) | Mean fitted while holding out A in AABB | 5.5 | Exhaust group holdouts and verify disjoint identities plus full test coverage. |
| [Nested cross-validation](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html) | Outer prediction for a after inner selection of mean or zero on b,c,d | 4.666667 | Perturb outer test labels and check the inner-selected prediction stays 2. |
| [Rolling-origin evaluation](https://otexts.com/fpp3/tscv.html) | Persistence MAE at the two origins predicting c and d | 2 | Check an explicit prefix trace and score 24 subsequent NOAA observations. |
| [Exact bootstrap](https://blogs.helsinki.fi/bk-club/files/2012/05/Efron_Bootstrap_AS1979.pdf) | Variance of mean over all four ordered resamples of a,b | 0.5 | Compare exhaustive resampling with population variance divided by sample size. |
| [Exact permutation test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html) | Two-sided p for the mean difference of a,b versus c,d | 0.333333 | Recover p = 2/6 for separated groups and 1 for all ties. |
| [Confusion matrix](https://www.math.ucdavis.edu/~saito/data/roc/fawcett-roc.pdf) | Number correct at threshold 4 | 2 | Recover nine true negatives and five true positives from Fawcett’s top six. |
| [Precision–recall curve](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) | Average precision with ties grouped | 0.833333 | Recover average precision equal to prevalence on tied imbalanced data. |
| [Receiver operating characteristic](https://www.math.ucdavis.edu/~saito/data/roc/fawcett-roc.pdf) | Area with a half-win per tie | 0.75 | Reproduce Fawcett’s operating point and verify tied scores give area 0.5. |
| [Calibration curve](https://scikit-learn.org/stable/modules/calibration.html) | Two-bin expected calibration error on scores divided by 7 | 0.25 | Check perfect and reversed probabilities including predictions of zero and one. |
| [Split conformal intervals](https://arxiv.org/abs/2107.07511) | Upper endpoint at alpha 0.5, residuals a,b,c and estimate d | 10 | Verify three covered ranks among four exchangeable positions and reject an infinite rank. |

Resampling and metrics draw on Efron (1979), *Annals of Statistics* 7, pp. 1–26, and the linked SciPy and scikit-learn guides. The permutation test includes every arrangement and its ties. Average precision sums precision times the increase in recall. It differs from trapezoidal integration. The split-conformal construction follows Angelopoulos & Bates, [*A Gentle Introduction to Conformal Prediction*](https://arxiv.org/abs/2107.07511). The finite-rank check uses a fixed predictor with exchangeable observations. It provides no time-series coverage guarantee.

### Published classification check

Tom Fawcett (2006), [*An introduction to ROC analysis*](https://www.math.ucdavis.edu/~saito/data/roc/fawcett-roc.pdf#page=4), *Pattern Recognition Letters* 27, pp. 861–874, [DOI 10.1016/j.patrec.2005.10.010](https://doi.org/10.1016/j.patrec.2005.10.010), Fig. 3 and §4. The fixture keeps the 20 class labels in descending score order and substitutes integer ranks for the scores. The article's threshold of 0.54 selects the first six. The test reproduces the reported false-positive rate **0.1**, true-positive rate **0.5** and best accuracy **70%** over all thresholds. The counts are nine true negatives, one false positive, five false negatives and five true positives. This reproduces a worked calculation from a peer-reviewed article. It does not retrain a classifier.

## Filtering and time series

[temporal.py](temporal.py) fits the AR intercept and slope by least squares. A constant predictor column falls back to the fitted response mean. ARIMA fixes the initial innovation to zero. Additive Holt–Winters initializes level from the first season, its offsets from that level and trend at zero. The Kalman example sets initial state to the first observation and initial variance to one. The hidden Markov model starts at equal state probabilities. Its state persists with probability 3/4 and emits a matching bit with probability 3/4.

| Method and source | Six-language output | Example | Independent check or control |
|---|---|---:|---|
| [Autoregression](https://otexts.com/fpp3/AR.html) | Least-squares AR(1) forecast with intercept | 9.928571 | Recover a known affine recurrence and compare rolling forecasts with persistence. |
| [ARIMA](https://otexts.com/fpp3/non-seasonal-arima.html) | ARIMA(0,1,1) forecast with MA coefficient 0.5 | 8.5 | Check the impulse response and compare rolling forecasts with persistence. |
| [Additive Holt–Winters](https://otexts.com/fpp3/holt-winters.html) | Season length 2 and gains 0.5 | 6.0625 | Predict a repeating seasonal signal and compare with seasonal naive on NOAA data. |
| [Scalar Kalman filter](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf) | Random-walk posterior mean with unit process and observation variance | 5.619048 | Check analytic gains 2/3 and 5/8 and compare with persistence. |
| [Bootstrap particle filter](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf) | One Cauchy likelihood update at d for equal-weight particles a,b,c | 3.247220 | Check exact two-particle reweighting and compare a resampling filter with persistence. |
| [Hidden Markov model](https://www.cs.sjsu.edu/~stamp/RUA/HMM.pdf) | High-state probability given four bits thresholded at 4 | 0.785714 | Compare filtered probability with a sum over all 32 latent paths. |
| [Single change point](https://dev.ipol.im/~truong/ruptures-docs/build/html/costs/costl2.html) | Least-squares split after k observations | 3 | Detect a noisy step at position 3 and resolve ties by the earliest split. |
| [Dynamic time warping](https://audiolabs-erlangen.de/resources/MIR/FMP/C3/C3S2_DTWbasic.html) | Minimum absolute-cost alignment of a,b,c with b,c,d | 5 | Check a zero-cost time stretch and a forced singleton path of cost 2. |

For forecasting see Hyndman & Athanasopoulos, chapters 8–9. For state estimation see Särkkä & Svensson (2023), *Bayesian Filtering and Smoothing* (2nd ed.) and Mark Stamp's HMM tutorial. The split maximizes between-segment variation, equivalent to minimizing within-segment squared error. It always returns one split even for a constant signal, so it cannot establish that a change occurred. DTW permits horizontal, vertical and diagonal steps with fixed endpoints, as in Müller's FMP materials.

### Monthly forecast experiment

The [fixture](checks.py) contains 72 monthly Mauna Loa CO₂ means in parts per million (ppm). January 2016 through December 2019 form the initial history. Forecast the next month, reveal its observation, then expand the history and refit. The first target is January 2020 and the last December 2021. Each row below reports the mean of the 24 absolute errors. The two baselines reuse last month's and last year's observations respectively.

| Method | MAE in ppm |
|---|---:|
| Persistence | 1.164167 |
| Seasonal naive | 2.382500 |
| AR(1) | 1.226214 |
| ARIMA(0,1,1), θ = 0.5 | 0.853661 |
| Additive Holt–Winters, period 12 | 0.761880 |
| Scalar Kalman | 1.621821 |
| Bootstrap particle filter | 1.927929 |

The particle filter starts all 128 particles at the first reading. Each step draws ancestors with replacement, adds independent standard Gaussian increments, then weights by a unit-scale Cauchy observation likelihood. Each expanding fit resets the pseudorandom seed to 19. The weighted state mean predicts the next random-walk state. This single seed and short test period do not establish a general ranking. In this window only ARIMA and Holt–Winters beat persistence. The script checks each retained MAE to 5.1 × 10⁻⁷ ppm, accounting for the six displayed decimal places. These forecasts are original comparisons on open observations.

### Data provenance

Credit **Xin Lan, NOAA Global Monitoring Laboratory**, and **Ralph Keeling, Scripps Institution of Oceanography**, per the [Mauna Loa data page](https://gml.noaa.gov/ccgg/trends/data.html). The selected dates are in the NOAA era of the combined record. [Monthly text file](https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt) created 19 November 2026, accessed 14 December 2026. Use the fourth whitespace-separated column, the monthly average, for years 2016–2021 inclusive, in file order. All 72 rows have positive observation counts and positive standard deviations. The live file can change. The embedded values let the suite run offline.

* Full file SHA-256 at retrieval was `e6d6c73cd73eab0ccc27123035a0adeab1a34584b91a06a8e6b82ad4a6664ec6`.
* Selected source lines preserving spaces and ending each with LF had SHA-256 `69e2f0dab651c68da5af7d560a372455d922fd47e6ef5803e5f13340dd15109d`.

NOAA GML makes these data freely available and asks users to include relevant citations. Preserve the data credit. The project MIT license covers the original examples and notes. External data and published material retain their source terms.
