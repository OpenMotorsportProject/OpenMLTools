# Which flower is closest?

Iris records 71 and 139 are only √5 mm apart in four-dimensional feature space. Each serves as the other's nearest training example when its fold is withheld. Their species differ, so the nearest-neighbor rule gets both wrong.

Run the same study in six languages from the repository root.

```sh
python3 -B iris/run.py
```

The [runner](run.py) reads the shared [measurements](../experiments/data/iris.csv) and [grouped folds](../experiments/predictions.csv). It checks both SHA-256 digests and row identities, keeps identical feature vectors together and withholds each of 150 rows once. Each port gets the training measurements and labels plus **only the four measurements** for each query. Python checks every output against the corresponding row in the [reference experiment](../experiments/README.md).

| Rule | Correct / 150 | Accuracy | Tie policy |
|---|---:|---:|---|
| Nearest class centroid | 138 | 92.0% | Lower class index |
| Nearest neighbor | 143 | 95.3% | Earlier training row |
| Three nearest neighbors | 143 | 95.3% | Earlier rows by distance, then lower class index by votes |

Each implementation reproduced all 450 reference predictions, including the mistakes. Five synthetic controls exercise ties, disagreement between neighbor rules, fractional means, unequal class counts and wide integer products. The two neighbor rules happen to agree on every grouped Iris query. The disagreement control would catch a program that reused the first neighbor for both.

## Follow record 71

In fold 1 the training set has 40 *setosa*, 40 *versicolor* and 39 *virginica* examples, indexed 0, 1 and 2. Record 71 is *versicolor*. Its sepal length, sepal width, petal length and petal width are (59, 32, 48, 18) mm.

| Comparison | Squared distance in mm² |
|---|---:|
| *setosa* centroid | 1439.428 |
| *versicolor* centroid | 67.982 |
| *virginica* centroid | 120.141 |
| Closest sample, record 139 at (60, 30, 48, 18) | 5 |

The centroid predicts *versicolor*. The three closest samples all belong to *virginica*, at squared distances 5, 9 and 13. The output for this query is `1 2 2`.

## Compare the implementations

Each language fits its own class means and searches its own copy of the training examples. All features use integer millimetres, preserving the original precision. Given a class of size n and its four component sums s, its squared distance from q is

```text
D(q) = Σⱼ (n qⱼ − sⱼ)² / n²
```

Comparing positive-denominator fractions by cross multiplication avoids rounding a class mean. With at most 150 examples and features in 0…255, each cross product is at most 4 × 255² × 150⁴, well within signed 64-bit range.

| Source | Approach |
|---|---|
| [Python](classify.py) | Rational means with `Fraction` and stable sorting |
| [C11](classify.c) | Fixed storage and single-pass insertion into the nearest three |
| [C++17](classify.cpp) | Class totals, fraction comparison and `std::stable_sort` |
| [Rust 2021](classify.rs) | A predictor closure over the fitted class totals and borrowed training rows |
| [Fortran 2008](classify.f90) | Integer class sums and repeated `minloc` selection, retaining the first training row on ties |
| [Lean 4](Classify.lean) | Unbounded integer arithmetic and merge sort with earlier rows first |

The runner uses the Python standard library. Set `CC`, `CXX`, `RUSTC`, `FC` or `LEAN` to override the compiler executables. Pass `--python-only` for a quick check without compilers. The five host programs launched by Python accept a trusted batch stream until EOF. Use one record per line and one space between fields, including for Lean. Each batch starts with training and query counts. Each training line has four integer features followed by a class index. Query lines omit the label. Output order is centroid, 1-NN, 3-NN. The six-language comparison tests these inputs and does not establish a theorem or on-device performance.

## Sources and scope

R. A. Fisher (1936), [*Iris*](https://doi.org/10.24432/C56C76), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [data credit and transformations](../experiments/README.md#inputs-and-method-references), including the corrected source variant. For methods see [Cover and Hart (1967)](https://isl.stanford.edu/~cover/papers/transIT/0021cove.pdf) and [Manning, Raghavan and Schütze (2008), chapter 14](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=331).

This five-fold protocol is a project experiment. Reusing one split across languages checks implementation agreement. It does not create additional independent evidence about model quality. This example is not for submission, has not been peer reviewed and uses a selective reading list.
