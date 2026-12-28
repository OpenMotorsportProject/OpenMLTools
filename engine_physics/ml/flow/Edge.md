# Reconstructing missing flow near the optical boundary

How much of a measured velocity field can we recover when the view ends before the cylinder wall? At the boundary, interpolation loses one of its two anchors. The [central patch experiment](README.md) has observations on all sides, so its 26.66% error cannot be compared with this benchmark.

## Primary result with hidden edges isolated

Using raw velocities, gappy proper orthogonal decomposition with a median filter (GPOD-MF) reduced mean relative L2 error from **0.757204 to 0.663459** for the smaller gap and **0.799333 to 0.745218** for the larger gap. It improved on the training mean in each of the six comparisons. The checking band selected 60 modes every time, the largest rank tested. The sweep therefore leaves the optimum unresolved.

All scores are dimensionless. Larger relevance (RI) and magnitude (MI) indices are better. Smaller relative L2 errors are better.

| Nominal gap | Rule | RI | MI | Relative L2 | Edge L2 by assignment A / B / C |
|---|---|---:|---:|---:|---|
| 10% | Training mean | 0.675227 | 0.504543 | 0.757204 | 0.742220 / 0.750089 / 0.779304 |
| 10% | Checking band | 0.750952 | 0.627607 | 0.663459 | 0.666311 / 0.669046 / 0.655019 |
| 25% | Training mean | 0.609599 | 0.463552 | 0.799333 | 0.764131 / 0.780479 / 0.853389 |
| 25% | Checking band | 0.690921 | 0.595948 | 0.745218 | 0.740421 / 0.743290 / 0.751943 |

The [isolation check](#target-isolation) changed 299,088 hidden velocity components per assignment at 10% and 828,000 at 25%. Every input to fitting and rank selection stayed identical.

## Reproduction status

Baker et al. provide a valuable test of how a model selects its complexity. In the [journal article](https://ora.ox.ac.uk/objects/uuid%3A5481ad96-b61d-42ff-a7cd-155436d0ac9a/files/rr207tr72h), the method on p. 1659 selects the number of modes using a second band of withheld observations. The results on p. 1663 also consider the actual missing-region error and give fixed ranks of **26 and 9**. These are distinct selection rules. The [independent implementation](edge.py) reports both. The fixed-rank run is a retrospective comparison.

[The authors’ released evaluation code](https://github.com/sambkr/EngineBench/tree/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting) supplies the mask and metric conventions. [The preprint, Appendix A](https://arxiv.org/pdf/2406.03325#page=15) describes the adaptive GPOD-MF algorithm. That repository snapshot contains no GPOD-MF solver. Its neural-network evaluator does not establish every choice used by the authors' separate GPOD implementation.

## Comparison with the published ranks

The reference rows report means in [Baker et al., Tables 8 and 9](https://doi.org/10.1177/14680874251330354). The printed ± values are standard deviations across assignments A, B and C. They do not quantify sensor uncertainty. The assignments reuse the same 180° test images and overlap in their training phases.

| Nominal gap | Rule | Modes A/B/C | RI | MI | Relative L2 |
|---|---|---|---:|---:|---:|
| 10% | Published GPOD-MF | 26/26/26 | 0.797 | 0.666 | 0.610 ± 0.002 |
| 10% | Raw, fixed | 26/26/26 | 0.774723 | 0.6419235 | 0.641926 |
| 10% | Retrospective scaling, fixed | 26/26/26 | 0.765307 | 0.645398 | 0.654779 |
| 10% | Retrospective scaling, checking band | 57/60/60 | 0.720016 | 0.617493 | 0.713355 |
| 25% | Published GPOD-MF | 9/9/9 | 0.762 | 0.629 | 0.654 ± 0.009 |
| 25% | Raw, fixed | 9/9/9 | 0.764858 | 0.635941 | 0.653998 |
| 25% | Retrospective scaling, fixed | 9/9/9 | 0.757087 | 0.638277 | 0.662088 |
| 25% | Retrospective scaling, checking band | 60/60/60 | 0.637520 | 0.570996 | 0.866868 |

At the published ranks the raw 10% error exceeds the reported mean by **0.031926**. The 25% error agrees with 0.654 to three decimals, but the raw RI and MI differ. That single matching error leaves the authors' preprocessing and solver details unresolved.

The retrospective run gives errors of 0.654779 and 0.662088 at the same ranks. Switching mask orientation halfway through the images (`--retrospective --fixed --halves`) gives 0.651294 and 0.659659. At 25% with retrospective scaling, checking-band selection scored 0.866868, worse than its scaled training mean of 0.717135.

## Replay

Use the [EngineBench LSP small v1 data and credits](README.md#credit-and-reuse). Download the .h5 file from the [Kaggle release](https://www.kaggle.com/datasets/samueljbaker/enginebench-lsp-small). Keep the original file outside source control. This optional computation requires NumPy, tested with 2.5.5 and Python 3.15. It verifies the same SHA-256 as the central study and never uses the network.

```sh
python3 -B engine_physics/ml/flow/edge.py
python3 -B engine_physics/ml/flow/edge.py /path/to/LSP_r1300_p40_small.h5 --verbose
python3 -B engine_physics/ml/flow/edge.py /path/to/LSP_r1300_p40_small.h5 --retrospective --verbose
python3 -B engine_physics/ml/flow/edge.py /path/to/LSP_r1300_p40_small.h5 --retrospective --halves --fixed
```

The first command checks the metrics, a channel-specific median, a projection against direct SVD and a synthetic reconstruction before and after target perturbation. The second runs the primary experiment in raw units. The last two explicitly enable the retrospective comparison. The full sweep takes several minutes to evaluate all 59 ranks from 2 through 60. Restrict a run with `--perm A --gap 10`. Use `--fixed` to stop at the journal ranks. The native linear algebra library and floating-point thresholds may affect the final selected rank.

## Frames and masks

All data come from a motored TCC-III at 1,300 rpm and 40 kPa intake pressure. We use the paper's five phases and its Table 3 assignments. Each assignment has 3,123 training fields without artificial gaps. The 1,041 fields at 180° supply the partially observed test set. Like the paper's GPOD procedure, we omit the standalone validation phase from the decomposition. The additional checking band on each test image selects the rank.

| Assignment | Training angles | Omitted phase |
|---|---|---:|
| A | 90°, 135°, 225° | 270° |
| B | 135°, 225°, 270° | 90° |
| C | 90°, 225°, 270° | 135° |

The [reader](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/data_loading/michigan_piv.py) treats either velocity component equal to zero as missing. For the primary run, a site qualifies for masking if both components are nonzero in at least **1,562 of the 3,123 training fields**. All three assignments independently yield the same 1,750 sites. The decomposition keeps 1,752 sites with at least one nonzero measurement during training. The [released test routine](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/test.py) uses the first 180° field for its mask. On this release that happens to give the same 1,750 sites.

The 50 × 49 array is placed in a 128 × 128 grid with a 39-pixel top and left margin. The [mask algorithm](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/evaluation/create_test_mask.py) grows both opposite strips by one pixel at a time and backs off at the first width reaching the requested fraction. Sorting valid cells by distance from the padded boundary gives the same widths.

| Nominal | Vertical strips, left and right | Horizontal strips, top and bottom | Extra sites in checking band, vertical / horizontal |
|---|---|---|---|
| 10% | 44 pixels, 124 sites (7.09%) | 45 pixels, 168 sites (9.60%) | 178 / 124 |
| 25% | 48 pixels, 370 sites (21.14%) | 49 pixels, 432 sites (24.69%) | 226 / 154 |

Widths include padding. To form the checking band, expand the target threshold by ten percentage points and remove the original gap. The code switches orientation at the first **batch** beginning after index 520. With 64 images per batch this gives 576 vertical and 465 horizontal images. The `--halves` sensitivity run uses 521 and 520 instead.

## Target isolation

The default (`--raw`) uses unscaled HDF5 velocities. No test mean or variance enters the calculation. Before fitting, the code stores the edge answers separately and replaces both hidden bands with the training mean. The fit function receives the filled array, training data, mask geometry, identity scaling and checking-band answers. Its only validation signal is the checking band. The solver uses observed pixels from the 180° images, so the task remains reconstruction of partially observed images, with no claim about forecasting a new cycle.

Each primary run repeats preparation after replacing every hidden scalar, including those in the first image. Nonzero scalars become zero and zeros become one. It checks that the training matrix, spatial support, masks, filled arrays, scaling and checking-band answers are identical, and that exactly the target scalars changed. The synthetic control also reruns the solver on both inputs and compares the chosen rank, checking loss and reconstructed arrays.

Only `--retrospective` uses the first 180° image for support and applies the preprint's full-phase standardization. Subtract the phase mean and divide by the phase standard deviation independently per component, then set originally missing pairs to zero. Invert the scaling before scoring. **Hidden answers influence those statistics.** These runs are useful for comparing protocols and cannot serve as evidence of target isolation.

As a separate check on assignment A at 10%, we tripled the hidden velocities to preserve every zero flag. In a short sweep over ranks 2 and 3, the raw reconstruction stayed identical and both runs chose rank 3 with checking error 0.677294. Changing the answers moved the final edge error from 0.703780 to 0.843345. Under retrospective scaling the same change altered 3,023,694 entries of the filled input array before fitting.

The fixed geometry includes 501 invalid pairs among 149,544 scored sites at nominal 10% and 799 among 414,000 at 25%. Keeping the same mask avoids selecting test sites based on hidden velocities. The primary run retains the released values, including zero sentinels. Retrospective inverse scaling maps the invalid pairs to phase means. Both choices limit interpretation as measurement error.

## What changes during a fit

1. Stack the training fields and the test images. Replace the two hidden bands in each test image by the training ensemble mean at each site. The observed part of the test data contributes to the modes. This is a transductive reconstruction.
2. For the current rank $r$, retain the leading right singular vectors $V_r$. With training matrix $X$ and filled test matrix $Y$, the scatter operator acts as $v \mapsto (X^T X)v + Y^T(Yv)$. Use subspace iteration with 96 starting directions, seed 10. Require relative residuals below 0.003 within 80 iterations. Keep both velocity components in the same decomposition.
3. Replace only missing entries with the corresponding entries of $Y V_r V_r^T$. Iterate until the relative change in the vector of retained eigenvalues is below 0.001 in Euclidean norm, failing after 100 iterations. This checks the whole spectrum retained at this rank. A preliminary check of each individual eigenvalue stalled at rank 13 on the larger gaps.
4. From rank 3 onward, retain a new scalar only if its absolute deviation from its eight-neighbour median decreases. Neighbours use the same velocity component, with zero beyond support. Keep rank 2 as the first comparison field. Tolerances, neighbourhood and first-step handling are implementation choices.
5. Across candidate ranks minimize the mean relative error in the checking band. The target band is scored only after selection. A rank of 60 means the best result occurred at the search limit.

For each image flatten both components at the edge sites. For measured vector $a$ and prediction $b$, compute the [three vector metrics](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/evaluation/metrics.py) and average over images with equal weights. Relevance is cosine similarity. Magnitude index is $1-\lVert a-b\rVert_2/(\lVert a\rVert_2+\lVert b\rVert_2)$. Relative L2 is $\lVert a-b\rVert_2/\lVert a\rVert_2$. Finally average across A, B and C. This study excludes spectral divergence and neural network retraining. The [Penn mathematics guide](../../../applied/Math.md) links the projection and SVD derivations in §§12.1–2, 22.4 and 23.3.
