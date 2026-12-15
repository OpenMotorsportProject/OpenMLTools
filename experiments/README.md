# From a published table to a prediction

One nearest neighbor makes **zero errors on its training rows** and **six errors when each row is withheld**. Both results agree with the 1989 Iris experiment below. In a new five-fold test that keeps equal measurements together, the same method misses seven rows. The evaluation protocol changes the answer.

These are educational reproductions and a new comparison. This work has not been peer reviewed and is not for submission. The references are selective.

## Run the checks

From the repository root, use Python 3.9 or later with the standard library.

```sh
python3 -B experiments/validate.py
python3 -B experiments/validate.py --fetch-norris
python3 -B experiments/validate.py --fortran
```

The first command works offline. It checks the Iris input digest, repeats both published Iris analyses, recomputes the Norris regression from six stored sums and compares the full [results](results.json) and [individual predictions](predictions.csv). The second command also reads the NIST source into memory and checks its digest, observations and ten certified results. Add `--write` to the second command only to regenerate the two output files. Review the diff before accepting a changed result.

The third command uses GNU Fortran 2008 mode with runtime checks. Override the compiler executable with `FC`. [The Fortran implementation](reference.f90) receives only the six Norris input sums and the Iris measurements, species labels and fold assignments. It fits the classifiers and recomputes the regression and discriminant independently. [The Python runner](validate.py) checks all ten Norris statistics at relative tolerance 10⁻¹¹, eight means and 16 scatter entries at absolute tolerance 10⁻¹² and four direction entries against their eight-place representation within 5.1 × 10⁻⁹. The two historical protocols and the new grouped one account for 150 × (3 + 3 + 7) = 1,950 exact classification comparisons. These compare implementations on the same rows.

The reference run on 14 December 2026 used CPython 3.15.2 on Apple silicon. Python-only replays also passed with Python 3.9.6 and 3.14. Python optimization leaves the checks active. The independent replay used GNU Fortran 16.2.0.

## 1. Fit a calibration line

NIST's [Norris study](https://www.itl.nist.gov/div898/strd/lls/data/LINKS/i-Norris.shtml) contains 36 paired readings from an ozone monitor calibration. Predict the customer's reading from NIST's reading using ordinary least squares with an intercept.

| Quantity | Computed here |
|---|---:|
| Slope | 1.002116818 |
| Intercept | −0.26232307377 |
| Residual standard deviation | 0.88479639614 |
| R² | 0.99999374588 |

All ten unrounded estimates agreed with the [NIST certified values](https://www.itl.nist.gov/div898/strd/lls/data/LINKS/v-Norris.shtml) within relative tolerance 10⁻¹¹. The JSON stores 11 significant figures. This checks numerical agreement on the fitted sample. It gives no estimate of future prediction error.

Fortran keeps the residual calculation in signed 64-bit integers until the final division. For centered integer sums a, b and c of x², xy and y², direct evaluation of ac − b² would overflow here. The equivalent form a(c + a − 2b) − (b − a)² keeps these particular products in range.

**Reproduction detail.** J. Norris, *Calibration of Ozone Monitors*, NIST [Statistical Reference Datasets, SRD 140](https://www.nist.gov/srd/mathematics-and-statistics), [source file](https://www.itl.nist.gov/div898/strd/lls/data/LINKS/DATA/Norris.dat), lines 31–46 and 61–96. Source SHA-256 is in [results.json](results.json). The source lists y before x. Multiply each reading by ten, then compute the count, sums of x and y, and sums of x², xy and y². The residual sum of squares uses exact integer arithmetic until the final division to avoid subtracting nearly equal floating-point values. The repository includes derived sums and estimates only. NIST publishes its [data terms](https://www.nist.gov/open/license) separately.

## 2. Recover Fisher's two-species direction

R. A. Fisher (1936), [*The use of multiple measurements in taxonomic problems*](https://lgross.utk.edu/Math589Fall2020/RAFisher1936measurementsFlowerTaxa.pdf#page=4), *Annals of Eugenics* 7, 179–188, [DOI](https://doi.org/10.1111/j.1469-1809.1936.tb02137.x). We use only the flower measurements and mathematical analysis in §II.

Take the 50 *setosa* and 50 *versicolor* rows. Compute the four means per species, subtract each class mean from its own observations and pool the unscaled within-class sums of products into S. Solve S w = μᵥ − μₛ by Cholesky factorization. Divide all four coefficients by the first to compare the direction with page 182.

| Feature in cm | Printed | Recomputed |
|---|---:|---:|
| Sepal length | 1 | 1 |
| Sepal width | 5.9037 | 5.90380475 |
| Petal length | −7.1299 | −7.12998132 |
| Petal width | −10.1036 | −10.10366410 |

The class means and within-class scatter match Tables II and III within 10⁻¹² absolute error. The direction differs by up to 0.00010475. We report the discrepancy and use 0.0002 as a regression threshold chosen after inspecting the historical precision. This is a numerical reconstruction on the original sample.

## 3. Recompute three published classification results

S. M. Weiss and I. Kapouleas (1989), [*An empirical comparison of pattern recognition, neural nets, and machine learning classification methods*](https://ijcai.org/proceedings/1989/0125.pdf#page=4), *IJCAI-89*, 781–786, Figure 3. The paper's methods specify Euclidean 1-nearest-neighbor and normal discriminants. Here we use equal class priors and sample covariance estimates. All four measurements enter each model.

| Rule | Published training error | Observed training errors | Published leave-one-out error | Observed leave-one-out errors |
|---|---:|---:|---:|---:|
| 1-nearest-neighbor | 0.000 | 0 / 150 | 0.040 | 6 / 150 |
| Linear discriminant (LDA) | 0.020 | 3 / 150 | 0.020 | 3 / 150 |
| Quadratic discriminant (QDA) | 0.020 | 3 / 150 | 0.027 | 4 / 150 |

Each held-out row is predicted after fitting on the other 149. All six rates match to the three places printed in the proceedings. Row-level historical predictions and exact software settings are unavailable here. Agreement at the published precision cannot establish that every decision was identical.

## 4. Change the split

This is a new experiment. Rows 102 and 143 have identical features. Leaving one out gives its neighbor access to an exact match. Keep both rows in the same fold, retain their individual scores and require disjoint train and test feature sets. The data give no specimen IDs to establish why these rows match.

| Rule | Correct / 150 | Accuracy |
|---|---:|---:|
| Most common training class | 49 | 32.7% |
| Nearest class mean | 138 | 92.0% |
| 1-nearest-neighbor | 143 | 95.3% |
| 3-nearest-neighbors | 143 | 95.3% |
| Gaussian naive Bayes | 144 | 96.0% |
| Linear discriminant | 147 | 98.0% |
| Quadratic discriminant | 145 | 96.7% |

LDA missed rows 71, 84 and 134. Inspect the `grouped_lda` column in [predictions.csv](predictions.csv). The confusion matrices in [results.json](results.json) use true species as rows and predicted species as columns. Both axes follow *setosa*, *versicolor*, *virginica*.

- Convert the four values in centimetres to integer millimetres. Within each species, sort distinct four-byte vectors by SHA-256 digest and assign successive vectors to folds 0 through 4 cyclically. The test sets have 30, 31, 30, 30 and 29 rows. Fit each rule on the other four folds. Score every row once.
- Use unstandardized Euclidean distance. Resolve equal neighbor distances by earlier source row and tied class scores or votes by species order. A separate synthetic control forces the 1- and 3-neighbor rules to disagree because they agree on every grouped Iris row.
- LDA pools within-class scatter and divides by training count minus three. QDA divides each class scatter by its class count minus one. Gaussian naive Bayes uses diagonal class variances with the class count as divisor. All three use equal priors. Only the majority baseline uses class frequencies.

The split changes both training size and composition. The extra 1-neighbor error cannot be attributed solely to grouping. This single small dataset and split do not establish a reliable model ranking or transfer to other measurements.

### Inputs and method references

**Data credit.** R. A. Fisher (1936), [*Iris*](https://doi.org/10.24432/C56C76), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 14 December 2026. [UCI](https://archive.ics.uci.edu/dataset/53/iris) documents corrections to rows 35 and 38. We selected `bezdekIris.data` in the [archive](https://archive.ics.uci.edu/static/public/53/iris.zip), which includes both corrections. [iris.csv](data/iris.csv) adds a header and removes the final blank line. Values and order are unchanged. [predictions.csv](predictions.csv) retains row IDs and species and adds our folds and predictions. Keep this attribution with the data.

| File | SHA-256 |
|---|---|
| UCI archive | `d11fe30213d36434a0879aab7cb00ce3c812eb7ba2495874438abff7b7b762e9` |
| Original member | `0fed2a99db77ec533a62dc66894d3ec6df3b58b6a8f3cf4a6b47e4086b7f97dc` |
| Repository CSV with LF endings | `7866a81bd4601f74577a9cd0a7f03b35dcb0c361cf1e578a3930697524b0edeb` |

For the neighbor rule, see T. M. Cover and P. E. Hart (1967), [*Nearest neighbor pattern classification*](https://isl.stanford.edu/~cover/papers/transIT/0021cove.pdf), *IEEE Transactions on Information Theory* 13, 21–27. For centroid and k-neighbor classifiers see C. D. Manning, P. Raghavan and H. Schütze (2008), [*Introduction to Information Retrieval*](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=331), ch. 14. For the Gaussian independence model see G. H. John and P. Langley (1995), [*Estimating continuous distributions in Bayesian classifiers*](https://arxiv.org/abs/1302.4964), *UAI*, 338–345.
