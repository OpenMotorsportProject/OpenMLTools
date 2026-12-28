# When does a fuel model transfer?

A neural network trained on one Bosch operating condition and adapted to another lowered the held-out fuel error in **three of five initializations**. Reversing the direction reduced that to **one of five**. The comparison uses the same number of gradient updates for a model trained solely on the target condition. Which operating points supply the calibration data also matters.

There are three independent checks here. One audits published percentages, one predicts brake-specific fuel consumption (BSFC) on two EPA maps, and one trains a neural model on measured Bosch data. Their numbers have different units and denominators.

## Run it

Use Python 3.10 or later from the repository root. The [runner](run.py) checks the published percentages, both EPA maps, a constructed neural transfer example, all 53 neural gradients and a two-point ridge solution. It uses the standard library and local files.

```sh
python3 -B engine_physics/ml/fuel/run.py
lean engine_physics/ml/fuel/Fuel.lean
```

To include the measured transfer study, the first command below downloads missing hash-pinned Bosch workbooks and their notices to the ignored `engine_physics/local/fuel/` directory. The second replays them offline. Keep these files together for as long as this version of the benchmark needs to be reproducible. A modified workbook stops the run before parsing.

```sh
python3 -B engine_physics/ml/fuel/run.py --bosch --fetch
python3 -B engine_physics/ml/fuel/run.py --bosch
```

## 1. What can we reproduce from the gasoline engine paper?

Lou, Zhao and Fang, [*Fuel Consumption Modeling of a Turbocharged Gasoline Engine Based on a Partially Shared Neural Network*](https://pmc.ncbi.nlm.nih.gov/articles/PMC8412949/) (ACS Omega, 2021), trained a partially shared model across loads. A bench-calibrated GT-Power simulation at 3,000 rpm varied intake opening, exhaust closing, ignition timing and compression ratio. The authors describe 62, 24 and 29 bench test points at three compression ratios. These sum to 115 test points.

Summing the first three error bands in [Table 4](https://pubs.acs.org/doi/10.1021/acsomega.1c02403) reproduces **81.0% versus 87.0%**, a gain of **6 percentage points** at the paper’s 3% threshold. Treat this as arithmetic on the printed bins. Under nearest-tenth rounding each three-bin sum can move by up to 0.15 percentage points.

There is a useful limit to reconstruction. If each point counted equally once, an integer count $k$ for the conventional network’s first bin would need to satisfy

$$
  661/2000 \leq k/115 \leq 663/2000
$$

to round to the reported 33.1%. Even allowing both endpoints, no such count exists. A count of 38 gives 33.043…%, and 39 gives 33.913…%. Raw predictions and the reporting procedure would be needed to explain this difference. A full replication still requires the authors’ training cases, model weights and test predictions. The replay uses the published table alone.

## 2. Which variable should we interpolate at a missing load?

The [Toyota](../../../applied/Engine.md) and [Mazda](../../../applied/Transfer.md) studies removed speeds. Here we keep the crank speed $n$ fixed and hide each interior torque $t$ once. Only the two adjacent entries at torques $a<t<b$ are visible to the estimator. All 591 map entries satisfy the [existing BSFC check](../../../applied/engine.py) before the holdouts. These are completed ALPHA maps. Treat the result as a map reconstruction test.

For torque in N·m, crank speed in rpm and fuel flow $q$ in g/s, the brake power in kW and BSFC in g/kWh are

$$
  P(t)=\frac{2\pi n t}{60000}, \qquad B(t)=\frac{3600q(t)}{P(t)}.
$$

Define $w=(t-a)/(b-a)$. A direct fit interpolates the two endpoint specific rates. A second fit interpolates fuel flow, then divides by the known brake power. Since power is proportional to torque at fixed speed, the second estimate also equals

$$
  \widehat B(t)=\frac{(1-w)aB(a)+wbB(b)}{t}.
$$

The two formulas for the second estimate are checked at each withheld point. If flow is affine in torque, $q(t)=s t+c$, this method is exact in real arithmetic. A positive intercept introduces a $c/t$ contribution to BSFC that makes a direct straight line particularly risky near zero torque. The runner rejects nonpositive power and extrapolation.

| EPA map | Hidden points | Mean absolute error, direct → via flow (g/kWh) | Median absolute error, direct → via flow (g/kWh) | Lower error via flow |
|---|---:|---:|---:|---:|
| 2018 Toyota 2.5 L | 239 | 74.290830 → 1.264424 | 1.515261 → 0.581914 | 191 |
| 2018 Mazda 2.5 L | 288 | 7.012835 → 0.731385 | 1.091157 → 0.279534 | 215 |

The Toyota mean is sensitive to light loads. Keeping only the 209 withheld torques above 20 N·m gives **6.224967 → 1.257266 g/kWh**. At 2,995.2 rpm and 45.7 N·m the Toyota table gives 307.6780, the direct estimate 317.4541 and the flow estimate 307.8290 g/kWh. Use this known power basis as a control for the [Dynomation readout investigation](../../Readout.md). Its unresolved denominator needs independent evidence.

## 3. Can a frozen feature layer help in another condition?

The [Bosch measurements](https://github.com/boschresearch/Bosch-Engine-Datasets/tree/16d1bae048f5aa9459a5d1f98c695a05ba63c032/pengines) come from **one system under two conditions**. The network shares features across conditions here. The paper studied sharing across discrete loads. We do not have the Bosch system’s physical scale, measurement uncertainty or correspondence to the paper’s engine.

| Quantity | Data used | Meaning and limit |
|---|---|---|
| Inputs $x$ | Worksheet 1, B–E | Engine speed, load, intake valve opening and air–fuel ratio in published standardized coordinates |
| Target $y$ | F | Standardized specific fuel consumption (SFC). Its power basis is unspecified. Negative standardized scores are possible. |
| Excluded | A, G–L, worksheet 2 | Row index, temperatures, roughness, emissions and publisher quantiles |
| Validation | 795 rows in condition 1, 785 in condition 2 | SHA-256, column order, finite values and unique input tuples. No exact normalized input tuple occurs in both files. |

Bosch standardized each file before release. Its centering and scaling already reflect the full condition, including the held-out rows. We fit no additional scaler and withhold the test labels from all training steps in that direction. This evaluates transfer of standardized response shape. It cannot measure absolute fuel error, deployment with unknown scaling or physical units such as g/kWh. Relative percentage errors would also be ill-conditioned near a zero standardized target.

### The experiment

1. In the target file, rank the inputs by load, starting at zero. Keep ranks 2, 7, 12 and so on for adaptation. All other rows are test points. Preserve file order within each partition. Restart independently when reversing direction.
2. Train an eight-unit tanh layer on the full source file. The scalar output is linear in the intercept, four inputs and eight hidden activations. Initialize hidden weights and biases uniformly in $[-0.5,0.5)$, seed 17, and set output weights to zero. Use one example per simultaneous gradient update on half the squared error. Run 20 passes with rate $0.02/(1+e/10)$ for pass $e=0,\ldots,19$.
3. Freeze the hidden weights. Fit a new readout on the labeled target points by minimizing $\sum_i (z_i^T\beta-y_i)^2+0.1\sum_{j>0}\beta_j^2$. The [QR solver](../../../applied/math_tools.py) receives an extra row with $\sqrt{0.1}$ on each penalized coordinate. The intercept stays unpenalized. Check orthogonality of the augmented residual.
4. Compare a mean, linear ridge, full quadratic ridge, initial random features, a target-only network and the unmodified source network. Target-only cycles through the target calibration rows for as many gradient updates as the source model, then fits its own ridge readout. Random features and the frozen networks share the same readout design.
5. Score each target test point once. MAE averages absolute residuals, RMSE takes the square root of mean squared residuals and $R^2=1-\mathrm{SSE}/\mathrm{SST}$ centers SST on the test mean. All errors below are in standardized SFC coordinates. The [implementation](bosch.py) also repeats the comparison for five load-rank offsets and five initialization seeds. Each sensitivity sweep fixes the other choice.

| Method | 1 → 2 MAE | RMSE | R² | 2 → 1 MAE | RMSE | R² |
|---|---:|---:|---:|---:|---:|---:|
| Target mean | 0.797122 | 0.991991 | −0.001926 | 0.792076 | 0.999229 | −0.000002 |
| Linear | 0.429318 | 0.520409 | 0.724254 | 0.442526 | 0.562917 | 0.682635 |
| Quadratic | 0.186160 | 0.238572 | 0.942049 | 0.185687 | 0.244234 | 0.940257 |
| Random features | 0.381110 | 0.477192 | 0.768151 | 0.390495 | 0.503893 | 0.745700 |
| Target only | 0.177305 | 0.226528 | 0.947753 | **0.180826** | **0.237503** | **0.943505** |
| Source unchanged | 0.195647 | 0.246071 | 0.938349 | 0.197069 | 0.267409 | 0.928382 |
| Frozen transfer | **0.162248** | **0.206290** | **0.956671** | 0.183438 | 0.245459 | 0.939657 |

**Direction changes the answer.** Condition 1 → 2 uses 157 target labels and 628 tests. Of those tests, 591 lie inside all four source marginal ranges. In reverse, 159 labels give 636 tests and just 510 lie inside those ranges. This range check says little about joint support. It does not establish a cause for the different errors.

With seeds 17 through 21 at offset 2, the frozen model beats target-only MAE in 3/5 runs forward and 1/5 in reverse. At seed 17 across offsets 0 through 4, it wins 5/5 forward and 3/5 in reverse. The overlapping tests are a sensitivity analysis. Independent replicates, raw-scale data and a new test condition would be needed for stronger claims.

## Mathematics and reproducibility

The [Penn mathematics guide](../../../applied/Math.md) ties these calculations to interpolation (§30.7), derivatives (§§39.1–3), QR and least squares (Ch. 13 and §23.1), and positive definite quadratic optimization (§42.1). The [tool library](../../../Vault/Tools.md) includes `mlp` and `finite_difference`. A central difference check perturbs each hidden and output weight, including biases, to catch a stale gradient or an update in the wrong order.

[Fuel.lean](Fuel.lean) proves the printed bin sum, integer count obstruction, rounding bound, conditional power and interpolation identities, and the exact change in penalized loss when moving a single frozen-feature coefficient. Zero slope along that coordinate implies a minimum there. The scope is rational arithmetic with a supplied approximation of π. Activation evaluations, floating-point QR, gradient convergence and empirical generalization remain outside the proof.

### Source records

- Lou, Zhao and Fang, [ACS Omega 2021, DOI 10.1021/acsomega.1c02403](https://doi.org/10.1021/acsomega.1c02403). The article is CC BY-NC-ND 4.0. The calculations above use selected reported numbers. No simulator, published figures or trained weights are bundled.
- EPA ALPHA Tier 2 map credits, terms and extraction hashes are with [Toyota](../../../applied/Engine.md) and [Mazda](../../../applied/Transfer.md).
- Bosch Research, [Bosch Engine Datasets](https://github.com/boschresearch/Bosch-Engine-Datasets/blob/16d1bae048f5aa9459a5d1f98c695a05ba63c032/README.md), repository contacts Barbara Rakitsch and Cen-You Li. Original files use [CC BY-SA 4.0](https://github.com/boschresearch/Bosch-Engine-Datasets/blob/16d1bae048f5aa9459a5d1f98c695a05ba63c032/LICENSE.txt). The optional replay keeps the originals unchanged and reads only selected columns. The repository includes no Bosch workbooks. [bosch.py](bosch.py) pins their revision and SHA-256 digests and checks the accompanying notices.
