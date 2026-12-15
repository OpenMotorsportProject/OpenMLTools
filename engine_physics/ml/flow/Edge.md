# Reconstructing missing flow near the optical boundary

How much of a measured velocity field can we recover when the view ends before the cylinder wall? At the boundary, interpolation loses one of its two anchors. The [central patch experiment](README.md) has observations on all sides, so its 26.66% error cannot be compared with this benchmark.

## Reproduction status

Baker et al. provide a valuable test of how a model selects its complexity. In the [journal article](https://ora.ox.ac.uk/objects/uuid%3A5481ad96-b61d-42ff-a7cd-155436d0ac9a/files/rr207tr72h), the method on p. 1659 selects the number of modes using a second band of withheld observations. The results on p. 1663 also consider the actual missing-region error and give fixed ranks of **26 and 9**. These are distinct selection rules. The [independent implementation](edge.py) reports both. The fixed-rank run is a retrospective comparison.

[The authors’ released evaluation code](https://github.com/sambkr/EngineBench/tree/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting) supplies the mask and metric conventions. [The preprint, Appendix A](https://arxiv.org/pdf/2406.03325#page=15) describes the adaptive median-filter gappy proper orthogonal decomposition (GPOD-MF) algorithm. That repository snapshot contains no GPOD-MF solver. Its neural-network evaluator does not establish every choice used by the authors' separate GPOD implementation.

## Measured results

The published ranks improved on the training mean for both gaps. Selecting the rank using the extra checking band did worse than the training mean at 25%. For all three assignments the checking error reached its minimum at the search limit of 60 modes. The inner band was a poor guide to the unseen outer edge.

All scores are dimensionless. Larger relevance (RI) and magnitude (MI) indices are better. Smaller relative L2 errors are better. Reference rows give the means in [Baker et al., Tables 8 and 9](https://doi.org/10.1177/14680874251330354). Other rows use the independent implementation with phase standardization.

| Nominal gap | Rule | Modes A/B/C | RI | MI | Relative L2 |
|---|---|---|---:|---:|---:|
| 10% | Published GPOD-MF | 26/26/26 | 0.797 | 0.666 | 0.610 |
| 10% | Training mean | — | 0.690271 | 0.574623 | 0.722896 |
| 10% | Fixed | 26/26/26 | 0.765307 | 0.645398 | 0.654779 |
| 10% | Checking band | 57/60/60 | 0.720016 | 0.617493 | 0.713355 |
| 25% | Published GPOD-MF | 9/9/9 | 0.762 | 0.629 | 0.654 |
| 25% | Training mean | — | 0.696700 | 0.568736 | 0.717135 |
| 25% | Fixed | 9/9/9 | 0.757087 | 0.638277 | 0.662088 |
| 25% | Checking band | 60/60/60 | 0.637520 | 0.570996 | 0.866868 |

At the published ranks the default replay exceeds the reported relative L2 error by **0.044779** and **0.008088**. Switching mask orientation halfway through the test images (`--fixed --halves`) yields 0.651294 and 0.659659. With raw velocities and the default orientation switch (`--fixed --raw`), the errors are **0.641926** and **0.653998**. The latter agrees with the reported 0.654 to three decimals, but the raw 25% RI and MI are 0.764858 and 0.635941. That single matching error leaves the authors' preprocessing and solver details unresolved.

## Replay

Use the [EngineBench LSP small v1 data and credits](README.md#credit-and-reuse). Download the .h5 file from the [Kaggle release](https://www.kaggle.com/datasets/samueljbaker/enginebench-lsp-small). Keep the original file outside source control. This optional computation requires NumPy, tested with 2.5.5 and Python 3.14. It verifies the same SHA-256 as the central study and never uses the network.

```sh
python3 -B engine_physics/ml/flow/edge.py
python3 -B engine_physics/ml/flow/edge.py /path/to/LSP_r1300_p40_small.h5 --fixed
python3 -B engine_physics/ml/flow/edge.py /path/to/LSP_r1300_p40_small.h5 --verbose
```

The first command checks scalar metrics, a channel-specific median and a small projection against direct SVD. The second stops at the journal ranks. The third takes several minutes and evaluates all 59 ranks from 2 through 60. Restrict a run with `--perm A --gap 10`. The native linear algebra library and floating-point thresholds may affect the final selected rank.

## Frames and masks

All data come from a motored TCC-III at 1,300 rpm and 40 kPa intake pressure. We use the paper's five phases and its Table 3 assignments. Each assignment has 3,123 complete training fields. The 1,041 fields at 180° supply the partially observed test set. Like the paper's GPOD procedure, we omit the standalone validation phase from the decomposition. The additional checking band on each test image selects the rank.

| Assignment | Training angles | Omitted phase |
|---|---|---:|
| A | 90°, 135°, 225° | 270° |
| B | 135°, 225°, 270° | 90° |
| C | 90°, 225°, 270° | 135° |

The [reader](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/data_loading/michigan_piv.py) treats either velocity component equal to zero as missing. The [test routine](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/test.py) fixes the spatial support from the first 180° field. This gives 1,750 available sites. The 50 × 49 array is placed in a 128 × 128 grid with a 39-pixel top and left margin. The [mask algorithm](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/evaluation/create_test_mask.py) grows both opposite strips by one pixel at a time and backs off at the first width reaching the requested fraction. Sorting valid cells by distance from the padded boundary gives the same widths.

| Nominal | Vertical strips, left and right | Horizontal strips, top and bottom | Extra sites in checking band, vertical / horizontal |
|---|---|---|---|
| 10% | 44 pixels, 124 sites (7.09%) | 45 pixels, 168 sites (9.60%) | 178 / 124 |
| 25% | 48 pixels, 370 sites (21.14%) | 49 pixels, 432 sites (24.69%) | 226 / 154 |

Widths include padding. To form the checking band, expand the target threshold by ten percentage points and remove the original gap. The code switches orientation at the first **batch** beginning after index 520. With 64 images per batch this gives 576 vertical and 465 horizontal images. The `--halves` sensitivity run uses 521 and 520 instead.

For the default run, follow the preprint's phase standardization. Subtract the phase mean and divide by the phase standard deviation independently per velocity component, then set original missing pairs to zero. Invert the scaling before scoring. Full-phase statistics include test targets, so this is a reconstruction benchmark with access to aggregate statistics. The `--raw` sensitivity run bypasses that operation. A fixed first-frame mask also admits some later invalid vectors. Across all 1,041 images these account for 501 scored sites at nominal 10% and 799 at 25%. The default inverse transform maps such zeros to their phase means.

## What changes during a fit

1. Stack the complete training fields and the test images. Replace the two hidden bands in each test image by the training ensemble mean at each site. The observed part of the test data contributes to the modes. This is a transductive reconstruction.
2. For the current rank $r$, retain the leading right singular vectors $V_r$. With training matrix $X$ and filled test matrix $Y$, the scatter operator acts as $v \mapsto (X^T X)v + Y^T(Yv)$. Use subspace iteration with 96 starting directions, seed 10. Require relative residuals below 0.003 within 80 iterations. Keep both velocity components in the same decomposition.
3. Replace only missing entries with the corresponding entries of $Y V_r V_r^T$. Iterate until the relative change in the vector of retained eigenvalues is below 0.001 in Euclidean norm, failing after 100 iterations. This checks the whole spectrum retained at this rank. A preliminary check of each individual eigenvalue stalled at rank 13 on the larger gaps.
4. From rank 3 onward, retain a new scalar only if its absolute deviation from its eight-neighbour median decreases. Neighbours use the same velocity component, with zero beyond support. Keep rank 2 as the first comparison field. Tolerances, neighbourhood and first-step handling are implementation choices.
5. Across candidate ranks minimize the mean relative error in the checking band. The target band is scored only after selection. A rank of 60 means the best result occurred at the search limit.

For each image flatten both components at the edge sites. For measured vector $a$ and prediction $b$, compute the [three vector metrics](https://github.com/sambkr/EngineBench/blob/8db1c4610dc28e03e6267adde0f9f9ad5d96e0e8/inpainting/utils/evaluation/metrics.py) and average over images with equal weights. Relevance is cosine similarity. Magnitude index is $1-\lVert a-b\rVert_2/(\lVert a\rVert_2+\lVert b\rVert_2)$. Relative L2 is $\lVert a-b\rVert_2/\lVert a\rVert_2$. Finally average across A, B and C. This study excludes spectral divergence and neural network retraining. The [Penn mathematics guide](../../../applied/Math.md) links the projection and SVD derivations in §§12.1–2, 22.4 and 23.3.
