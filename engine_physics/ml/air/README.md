# What does a manifold pressure reading tell us?

At 2,500 rpm, US EPA Honda row 112 has 123.99 kPa **absolute** in the manifold, 36 °C, fuel flow 2.957 g/s and exhaust λ of 0.99. Use a nominal 14 kg air/kg fuel at stoichiometry and the implied fresh-air flow is 40.984 g/s. The resulting apparent filling is 0.9385. This estimate depends directly on the assumed fuel ratio. The engine test did not measure cylinder charge here.

```sh
python3 -B engine_physics/ml/air/run.py
python3 -B engine_physics/ml/air/source.py --fetch
```

The first command needs only Python. The second optionally rechecks the credited [extract](honda.csv) against the published ZIP. With the original workbook available offline, use `--book PATH` instead. [Source pin and extractor](source.py) · [Calculations](run.py) · [Proofs](Air.lean).

The separate [paper audit](Published.md) checks numerical claims using the published values in Nath and Yahagi. Run `python3 -B engine_physics/ml/air/published.py` to repeat those checks.

## Filling from steady data

Nath, Meng, Smith and Karniadakis, [*Physics-informed neural networks for predicting gas flow dynamics and unknown parameters in diesel engines*](https://arxiv.org/pdf/2304.13799#page=29), Appendix B.2 and D, equations B.5, B.8 and D.1, motivate two comparisons. Their turbocharged diesel work includes recirculated gas and a dynamic physics-informed model. We transfer only the quasi-steady algebra and two regression ideas to a gasoline engine. Our fixed-feature regression is not a replication of their PINN.

For four strokes let total displacement be $V_d$, engine speed $n$ in rpm, specific gas constant $R=287$ J/(kg K), inlet absolute pressure $p$ in Pa and temperature $T$ in K. Unit filling gives $C=pnV_d/(120RT)$ kg/s. The 120 converts minutes to seconds and allows two turns per cycle. Total displacement already counts all cylinders. Given fresh-air flow $w$, define $η=w/C$. This uses manifold density. The [original lab](../../Equations.md) also works with other reference densities, so compare the mass basis first.

- Use only sheet **Steady State**, rows 6–186. Keep 169 rows with column X present. All 12 excluded rows have missing λ. The workbook calls this sensor “Reference Only”. Use A (rpm), H (metered fuel g/s), R (manifold kPaA × 1,000), S (manifold °C + 273.15), X (dimensionless). No gauge offset, cooler measurement, torque or published efficiency enters the prediction.
- Infer $w$ as fuel g/s × λ × 14 / 1,000. This assumes steady fresh-air and fuel accounting, negligible unburned bypass and a representative sensor. A change to 14.5 raises **both** flow and filling by 3.57%. That is a sensitivity scenario. Unknown sensor errors, residual gas and losses preclude a measured total VE claim. Displacement is the nominal 1.5 L. Neither a fuel measurement nor an observed pressure alone identifies VE.
- Withhold each nominal speed group (nearest 250 rpm) in turn. Refit from scratch on the other ten, including for the two endpoint extrapolations. Average absolute errors over individual rows. At nominal 3,000 rpm there are 15 held points, including recorded 2,999 rpm. No held fuel or λ is passed to prediction. The pressure and speed features predict $η$, then the known temperature, pressure and speed convert the estimate back to g/s.

| Fit | Filling MAE | Flow MAE, g/s | At 3,000 rpm, g/s |
|---|---:|---:|---:|
| Training mean | 0.096779 | 2.591228 | 2.608707 |
| Constant plus square roots of pressure and speed | 0.076932 | 2.322599 | 2.598075 |
| Linear terms and 16 fixed tanh units | 0.054353 | 1.422447 | 1.962730 |

The last model fixes hidden weights from seed 81 and fits the output weights with ridge penalty 0.01, excluding the intercept. Both regressions use [two-pass QR](../../../applied/math_tools.py), following [Penn Ch. 13 and §23.1](../../../applied/Math.md). Lower error means better prediction of this constructed label on this engine.

**Data credit.** 2016 Honda 1.5L L15B7 Engine Tier 3 Fuel – Test Data Package. Version 2018-05. Ann Arbor, MI, US EPA, National Vehicle and Fuel Emissions Laboratory, National Center for Advanced Technology, 2018. [Agency catalog](https://www.epa.gov/vehicle-and-fuel-emissions-testing/benchmarking-advanced-low-emission-light-duty-vehicle-technology) · [package](https://www.epa.gov/sites/default/files/2019-02/2016-honda-1-5l-l15b7-engine-tier-3-fuel-test-data-package-02-04-19.zip) · [SAE 2018-01-0319](https://www.epa.gov/sites/default/files/2019-04/documents/sae-2018-01-0319-benchmarking-2016-honda-civic-1.5-liter-l15b7-turbocharged-engine.pdf). Only factual numeric columns and original worksheet indices are included. The value 14 and the model comparisons are our assumptions and analysis. No EPA endorsement is implied.

## Can sparse regression rediscover the sink term?

[Yahagi et al., §3.2](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/97453/IJCAS_paper.pdf#page=4) use a discrete nonlinear model of manifold pressure and EGR rate with VGT and valve commands, injection and speed, evaluated by simulation. We isolate the identification step with a known synthetic answer. [Brunton, Proctor and Kutz](https://pmc.ncbi.nlm.nih.gov/articles/PMC4839439/) motivate the sparse library and thresholded refits. [PySINDy](https://pysindy.readthedocs.io/en/latest/) is an alternative implementation. The classroom loop has no third-party dependency or control interface.

The plenum is 3 L at 320 K, with fixed filling 0.85 and perfect mixing. Write $q$ for total pressure and $z$ for the partial pressure of recirculated gas, both scaled by 100 kPa. Thus the modeled recirculated fraction is $z/q$. Scale incoming fresh and recirculated rates $f,e$ by 0.03 kg/s and speed $s$ by 2,000 rpm. Mass conservation and the four-stroke relation give

```text
dq/dt = A(f + e) − B q s      A = R T × 0.03 / (V × 100000) = 9.184 /s
dz/dt = A e      − B z s      B = 0.85 Vd × 2000 / (120 V) = 7.08333… /s
```

The [exchange model](../../exchange.py) checks the first Euler step separately, removing the net flow work as heat to enforce constant temperature. Feed 960 noise-free Euler samples to a dictionary of 11 columns, including irrelevant products. Drop coefficients smaller than 0.1 in these scales and refit until support stops changing. The test requires recovery of all five nonzero coefficients across the equations and the exact Euler rollout. A deliberately halved sink must fail the accuracy check.

On an untouched 480-step input sequence the generator instead solves the continuous equations exactly over each 5 ms interval with held controls. Pressure MAE in kPa goes from 0.294863 (affine) to 0.037625 (sparse) for one step, and from 3.570024 to 0.403745 when each prediction feeds the next. Even the recovered model retains discretization error. This is a noiseless structural test with the correct terms in the library, separate from the Honda experiment. [Air.lean](Air.lean) checks the gas split, balance, one-step error and charge identities conditional on exact inputs. Learning, sensor fidelity and extrapolation remain empirical.
