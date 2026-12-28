# Can measured flow around a gap predict the missing vectors?

At **180° crank angle**, a model that learns a correction to straight-line interpolation reduced the pooled relative error from **30.75% to 26.66%**. It improved 158 of 191 held-out fields. These are paired tests on a single motored optical engine. The 33 remaining fields are a reason to check individual reconstructions before interpreting a velocity feature.

## What was measured

General Motors and the University of Michigan used particle image velocimetry (PIV) to measure the air moving through the TCC-III cylinder. This study uses Oxford's lower swirl plane at 1,300 rpm and 40 kPa intake air pressure. A dynamometer drove the engine without fuel. At 180° after exhaust top dead centre the piston reverses near the end of the intake stroke. Both planar velocity components must be reconstructed.

The [paper, §§3–4 and Appendices B–D](https://arxiv.org/pdf/2406.03325) tests missing **edges** using several models including U-Net and gappy proper orthogonal decomposition. Here we use its phase assignment A, reserve disjoint blocks of snapshot indices and test a **central gap** with linear regression. The paper's scores and ours measure different experiments. For the original type of mask see the [separate edge study](Edge.md), including the rank sweep and results that differed from the journal.

| Role | Crank angles | Indices within each phase, zero-based and inclusive | Fields |
|---|---|---|---:|
| Fit | 90°, 135°, 225° | 0–699 | 2,100 |
| Choose penalty | 270° | 700–849 | 150 |
| Score once after selection | 180° | 850–1,040 | 191 |

Each phase provides 1,041 fields. We align cycle indices by array position and exclude all training and tuning positions from the test. The HDF5 subset has no separate acquisition log to establish cycle independence or confirm cross-phase synchronization. The other 2,764 fields are unused. No test means, standard deviations or hidden velocities enter model selection.

## Calculation

1. From each 50 × 49 grid take rows 20–29 and columns 19–28. Hide the interior 8 × 8. The remaining 36 two-component vectors provide 72 scalar inputs. Coordinates increase to the right and decrease downward. Use the grid indices for the interpolation fractions, with a nine-interval span on each axis.
2. For each hidden component average the straight line between the left and right endpoints and the line between the top and bottom endpoints. Call this estimate $B$. For an affine velocity component the estimate is exact.
3. Subtract each component's perimeter mean from that field's observed velocities to form a row of $X$. A common velocity offset then changes the baseline but leaves the learned correction unchanged. Set the training targets $R=Y-B$ for the 128 hidden scalars.
4. Learn $W$ from $(X^T X + p s I) W = X^T R$ with $s = \mathrm{tr}(X^T X)/72$. The [Cholesky solver](../../../studies/classical/algebra.py) factors one regularized matrix for 128 right-hand sides. A positive $p$ and nonzero input variation make that matrix positive definite. Predict $B+XW$.
5. Score just the hidden components by $\lVert Y - \hat Y \rVert_F / \lVert Y \rVert_F$ pooled across fields. A separate win count compares sums of squared errors per field. Both velocities use the raw HDF5 component scale. That scale cancels in the reported ratio, and $p$ is dimensionless. The file's component attributes report means and standard deviations without unit labels. No calibration uncertainty is inferred from reconstruction error.

| Penalty $p$ | 0.0001 | 0.01 | 0.1 | 1 |
|---|---:|---:|---:|---:|
| Validation relative error | 0.23768110 | 0.23616434 | **0.23452428** | 0.23879716 |

The 180° test used $p=0.1$. Interpolation scored 0.3075062666 and the corrected estimate scored 0.2666138230. This measures how well the model reproduces released vectors in one region of one plane. No conclusion about total cylinder mass, pressure, volumetric efficiency or combustion follows without further flow and thermodynamic information.

**Math and proofs.** See the [Penn guide](../../../applied/Math.md) §§12.1–2, 23.1, 30.7 and 42.1 for inner products, least squares, interpolation and positive definite optimization. [Flow.lean](Flow.lean) proves endpoints, reconstruction of an affine scalar field, offset identities and the change in squared error from a correction. These rational identities do not guarantee a lower error on experimental data.

## Reproduce from the repository root

```sh
python3 -B engine_physics/ml/flow/run.py
python3 -B engine_physics/ml/flow/run.py --fetch
```

The first command runs offline controls with a synthetic affine field, corrupted hidden values, conflicting splits, a known ridge solution and a curved field. The second explicitly downloads the [Kaggle version 1 archive](https://www.kaggle.com/api/v1/datasets/download/samueljbaker/enginebench-lsp-small?datasetVersionNumber=1), replays the measurements and releases both temporary files. Allow about 600 MB of temporary disk space. For an existing copy use `--file /path/to/LSP_r1300_p40_small.h5` instead of `--fetch`.

To keep the file for the combined offline study, extract the version 1 ZIP from the link above to `engine_physics/local/flow/LSP_r1300_p40_small.h5`. Then run `python3 -B engine_physics/ml/run.py --study flow --local`. That command requires the extracted HDF5 file. It makes no network request.

The [runner](run.py) checks SHA-256 `7e292d9fe5d3c227c2331e1881e8d60464a9d1080edb8bb3994f4aa0e216da6f` before indexing the contiguous arrays in this exact 408,076,480-byte file. It reads only the selected windows from `r1300_p40/cadNNN` using the pinned byte offsets and four little-endian doubles per point (x, y, u, v). A different HDF5 layout fails the digest check. The routine is specific to v1.

The independent [audit](audit.py) resolves HDF5 dataset names, compares every selected patch and recomputes the regression by SVD. Run `python3 -B engine_physics/ml/flow/audit.py /path/to/LSP_r1300_p40_small.h5` with NumPy and h5py. NumPy 2.5.5 and h5py 3.16.0 agreed on all 2,441 patches, both test ratios within $10^{-9}$, selected penalty and win count.

## Credit and reuse

Samuel J. Baker, Michael A. Hobley, Isabel Scherl, Xiaohang Fang, Felix C. P. Leach and Martin H. Davy, [EngineBench paper](https://arxiv.org/abs/2406.03325) and [database DOI](https://doi.org/10.34740/KAGGLE/DS/5000332). The [Oxford dataset page](https://eng.ox.ac.uk/tpsrg/research/enginebench/) distinguishes the underlying CC BY 4.0 measurements from the curated [EngineBench LSP small release](https://www.kaggle.com/datasets/samueljbaker/enginebench-lsp-small), marked [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This repository distributes the independent calculation and aggregate scores. The data remain with the source. The [authors' code](https://github.com/sambkr/EngineBench) has a separate MIT license.

> The TCC engine work has been funded by General Motors through the General Motors University of Michigan Automotive Cooperative Research Laboratory, Engine Systems Division.
