# Does a horsepower curve predict later cars?

On 392 historical cars, a quadratic curve explains about 69% of the observed variation in miles per gallon (mpg). Fit the same curve only through model year 1979 and it underpredicts the 85 later cars by **6.20 mpg on average**.

Run the [study](efficiency.py) from the project root. The first lines use all 392 complete records for the published check. The second part fits fresh models with a year boundary. Change the boundary or inspect the local slope at a different horsepower.

```sh
python3 -B applied/efficiency.py
python3 -B applied/efficiency.py --through 1976 --hp 120
```

## Reproduce the printed values

James, Witten, Hastie and Tibshirani, [*An Introduction to Statistical Learning*, seventh printing, pp. 91–92](https://www.statlearning.com/s/ISLRSeventhPrinting.pdf#page=100), Figure 3.8, equation 3.36 and Table 3.10, compare polynomial fits on the Auto data. The linear and quadratic training $R^2$ values round to **0.606** and **0.688**. The quadratic coefficients round to the reported **56.9001, −0.4662, 0.0012** in ascending powers of horsepower. The runner checks half a unit in each last printed place. Use the unrounded coefficients for predictions.

The [ISLP dataset description](https://islp.readthedocs.io/en/main/datasets/Auto.html) describes 397 rows before five exclusions. UCI supplies 398 before six. Both lead to 392 complete cases. Matching summaries cannot establish row identity across editions.

## Withhold later model years

Use model years 1970–79 for fitting (307 records) and 1980–82 for evaluation (85). Keep every complete observation, including repeated model names. This is an original chronological comparison. No labels from the later years enter the fit. Model year is used only for splitting. Each observation has equal weight. Bias is predicted minus observed.

| Degree | Test MAE (mpg) | Test RMSE (mpg) | Test bias (mpg) |
|---|---:|---:|---:|
| 0, training mean | 11.0404 | 12.4363 | −10.8909 |
| 1 | 7.2495 | 8.4147 | −6.8863 |
| 2 | 6.5482 | 7.5656 | −6.2003 |
| 5 | 6.3662 | 7.4307 | −6.0039 |

The fifth-degree fit has the smallest MAE here. A single historical split cannot rank methods for other fleets. Horsepower alone misses changes in the vehicles and their mix. Model families can recur across years. The results describe associations. A change to an individual engine need not follow this slope.

## Differentiate the fitted curve

For horsepower $h$, fit the columns $1,u,\ldots,u^d$ with $u=(h-100)/100$. This fixed scaling reduces the range of the powers. The [QR solver](math_tools.py) reorthogonalizes each column and solves the upper triangular system. A degree-five curve remains linear in its six unknown coefficients.

Horner's recurrence evaluates the polynomial and its derivative in one pass. At each coefficient $b$, replace the derivative with $u p'+p$ **before** updating the value to $up+b$. Divide the final derivative by 100 to obtain mpg per hp. At 98 hp, the 1970–79 quadratic predicts **21.82 mpg**, with slope **−0.1879 mpg/hp**. The same calculation covers [Penn](https://www.cis.upenn.edu/~jean/gbooks/geomath.html) §23.1 and §§39.1–2.

The checks span eight boundaries from 1974 through 1981 and all four degrees. Replacing later responses with 100,000 must leave each fit unchanged. Check residual orthogonality, compare the linear fit with Python's statistics library, and compare analytic slopes with central differences at 98 hp. The 1979 MAEs have a regression tolerance of 0.00005 mpg. No instrument uncertainty is available.

## Data credit

R. Quinlan (1993), [Auto MPG](https://doi.org/10.24432/C5859H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain attribution and specify any changes. Retrieved 15 December 2026 from the [UCI ZIP](https://archive.ics.uci.edu/static/public/9/auto+mpg.zip), SHA-256 `5fc1507522b73b8050d3aa45df51eefe1b666ae5f428a5f1347b6483339f1003`.

The [unmodified auto-mpg.data](data/auto-mpg.data) has SHA-256 `48b830e11feee5572525f8f1691ddb9d38d3d7b7063edcd8fca672c2a5e17d8d`. UCI already removed records missing mpg. At runtime skip the six question marks in column 4, add 1900 to column 7, and use columns 4 and 1 for horsepower and city-cycle mpg. The [MIT license](../LICENSE) covers original contributions.
