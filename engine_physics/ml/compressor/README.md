# What happens beyond the last compressor speed line?

A Gaussian process (GP) gave lower mean absolute error on every one of seven archived prediction tables. Withholding the two outer speeds in separate fits, then pooling their errors, favored a quadratic on **all four maps** in our independent study. The model and sampling protocol both changed. This comparison cannot isolate which change caused the reversal.

[Author publication page](https://buseskorkmaz.github.io/publication/BS2022f) · [Repository at the tested revision](https://github.com/buseskorkmaz/data-driven-modelling-of-centrifugal-compressor-maps/tree/db8efd937ae11e4d4ffb5aac2e9192997ca38a8e) · [Our calculation](run.py) · [Fold scores](scores.json) · [Exact checks](Compressor.lean)

```sh
python3 -B engine_physics/ml/compressor/run.py
python3 -B engine_physics/ml/compressor/run.py --fetch
python3 -B engine_physics/ml/compressor/run.py --directory engine_physics/local/compressor
```

The first command tests a synthetic surface and a two-point posterior offline. It recomputes weighted errors from the recorded fold counts and checks the rankings. It does not refit the published maps. The second reads 16 public files into memory and compares all results to [the saved scores](scores.json). The third uses local copies with the original filenames. Only one replay route is required. For the combined offline run, copy the 16 named files from the linked repository's `data/` directory into `engine_physics/local/compressor/`. See the [nine map hashes](pins.json) and [seven export hashes](author-pins.json). The fetch command leaves no files behind.

## Re-score the archived estimates

Buse Sibel Korkmaz and Mehmet Mercangöz, *Data Driven Modelling of Centrifugal Compressor Maps for Control and Optimization Applications*, European Control Conference, 2022, pp. 2260–2265. The authors compare optimized Gaussian processes with polynomial regression. We read each archived triplet of target and two predictions. These are saved model outputs on map coordinates, without enough identifiers to audit the grouping of all original training cases. We did not retrain their optimization search. The 1544 pressure file names its alternative “polynomial” and wraps each estimate in double brackets. The others name theirs “paraboloid”.

| Export | Rows | Polynomial MAE | GP MAE |
|---|---:|---:|---:|
| 3076R pressure ratio | 128 | 0.077976 | 0.018600 |
| 1544 pressure ratio | 110 | 0.020915 | 0.013476 |
| TO4B pressure ratio | 90 | 0.038311 | 0.012766 |
| EFR efficiency, percentage points | 483 | 2.850144 | 1.370634 |
| 3076R efficiency, percentage points | 432 | 2.302574 | 1.324786 |
| 1544 efficiency, percentage points | 372 | 0.758608 | 0.483554 |
| TO4B efficiency, percentage points | 393 | 2.361249 | 1.959999 |

There is no EFR speed prediction export among the seven. The independent study below does include its speed coordinates.

## Refit on unseen groups

For pressure ratio, train on (native flow coordinate, speed coordinate) with **one entire speed line removed**. Use every line once. Pool errors separately for interior lines and for the two endpoint lines, weighting each point equally. Interior speed does not guarantee interior flow at every point. For efficiency, use the map's (flow, pressure ratio) coordinates. Withhold all observations between 40% and 60% of the observed flow range, inclusive. This split uses known input coordinates only. Multiply fractional efficiency errors by 100 to report percentage points. Do not mix efficiency and pressure errors or join the two files by row.

| Machine and group | Held points | Quadratic MAE | GP MAE |
|---|---:|---:|---:|
| EFR 91S74 interior | 92 | 0.31502 | 0.24346 |
| EFR endpoints | 47 | 0.59464 | 2.06549 |
| EFR efficiency | 136 | 2.58577 | 0.54926 |
| GT 3076R interior | 110 | 0.09681 | 0.04852 |
| GT 3076R endpoints | 39 | 0.26064 | 0.52326 |
| GT 3076R efficiency | 128 | 2.59988 | 0.76112 |
| GT 1544 interior | 98 | 0.02698 | 0.03703 |
| GT 1544 endpoints | 33 | 0.05376 | 0.34612 |
| GT 1544 efficiency | 112 | 0.66339 | 0.19872 |
| TO4B interior | 101 | 0.04953 | 0.02116 |
| TO4B endpoints | 28 | 0.08974 | 0.27104 |
| TO4B efficiency | 105 | 2.01356 | 0.89081 |

Use the EFR `etas_speed.csv` chosen by the repository's utilities. The additional 158-row `etas_full_speed.csv` gives the same ranking on both speed tests. The two series may overlap. They are alternatives, never independent replications. The [map pins](pins.json) and [estimate pins](author-pins.json) identify different inputs. The speed and efficiency tables have no header, so we include the first numeric record. No files from the authors' repository are redistributed here. The source tree listed no general reuse license at the pinned revision.

## Math and limits

- Rescale each input to its training minimum and range. For the polynomial, solve least squares over $1,x,y,x²,xy,y²$ by [QR](../../../applied/math_tools.py). For the GP use a constant training-mean prior and Matérn 3/2 covariance $(1+r)\exp(-r)$, where $r=\sqrt{3}\,\lVert x-x'\rVert/0.38$. Solve $(K+0.001I)α=y-\bar y$ by [Cholesky](../../../studies/classical/algebra.py). Then predict $\bar y + k_*^T α$. These fixed settings keep every excluded label out of selection. See [Penn least squares and positive definite quadratics](../../../applied/Math.md).
- A far-away query drives each Matérn covariance toward zero, so the predictive mean returns toward the training average. The polynomial can also leave the physical domain. We score raw predictions without clipping. These errors are neither uncertainty bands nor operating limits.
- Only pressure ratio and fractional efficiency have a common physical interpretation across the files. The native input coordinates have different scales and no assured shared correction convention. No conversion to shaft rpm or kg/s, matching to a specific engine or interpretation as intake boost is warranted. Calibration, digitization error and measurement uncertainties are unknown.
- [Lean](Compressor.lean) proves rescaling identities, a symmetric two-point posterior and the efficiency error conversion in exact arithmetic. Synthetic checks require a known quadratic, detect leaked coordinates, perturb held targets and check that translating and rescaling coordinates leaves errors unchanged. They do not establish general GP accuracy.
