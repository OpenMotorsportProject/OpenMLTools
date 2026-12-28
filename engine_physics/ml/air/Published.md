# How much can a good one-step score hide?

Yahagi and colleagues report the same one-step pressure score, 0.999, at five sparsity settings. One resulting simulation became unstable when it had to use its own predictions. Two others differ by **about 14.54 times in pressure RMSE** over the rollout.

Run `python3 -B engine_physics/ml/air/published.py` for the [calculations](published.py). The script checks selected published simulation results with standard Python. Full training histories, time-series labels and original fitted models would be needed for an independent rerun. See the [air study](README.md) for separate experiments with a known synthetic model and Honda engine measurements.

## Reconstruct the sparse model choice

Yahagi, Seto, Yonezawa and Kajiwara, [*Sparse Identification and Nonlinear Model Predictive Control for Diesel Engine Air Path System*](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/97453/IJCAS_paper.pdf#page=5), §§3.2 and 5.1, equations 22–24 and [Tables 2–4](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/97453/IJCAS_paper.pdf#page=6), use a simulated plant. The one-step model receives the current reference state at each step. In a rollout it receives only the initial reference state and the driving signals.

1. Count two states, two actuator commands and two external inputs. A full quadratic library has 1 constant, 6 linear terms and 21 distinct products including squares. Across two state equations this gives 56 coefficients, matching the largest reported count.
2. Exclude the unstable rollout. Maximizing the remaining pressure R² values selects the paper’s threshold of $2 × 10^{-5}$. It retains 43 coefficients. Doubling the threshold leaves 35, and pressure R² falls from 0.9384 to −12.03. Counts alone cannot establish that the retained terms are nested.
3. On the same pressure sequence, $1-R²$ is squared prediction error summed over time (SSE) divided by total variation about the sample mean. The variation cancels when comparing fits. The SSE ratio is $(1+12.03)/(1-0.9384) ≈ 211.53$. Equal sample counts make the RMSE ratio its square root. Under rounding to the reported decimal places the SSE ratio stays between 211 and 212. This checks the scale of the penalty without assuming a pressure unit or claiming an absolute error in kPa.

These are comparisons on the reported model-selection sequence. The paper’s separate 2,500-second simulation contributes no data to this calculation.

## Carry an inverse-model error through a physical equation

Nath, Meng, Smith and Karniadakis, [*Physics-informed neural networks for predicting gas flow dynamics and unknown parameters in diesel engines*](https://arxiv.org/pdf/2304.13799#page=17), Table 5, compare clean-data fits with self-adaptive weights (case 3) and without (case 5). Use their simulated reference parameters. The two columns below are derived from the displayed estimates and address different physical consequences.

| Fit | Signed maximum EGR area error | Largest isolated decrease in exhaust temperature above ambient, as a share of cylinder-exit excess |
|---|---:|---:|
| Case 3 | −9.75% | 5.88% |
| Case 5 | −43.00% | 13.69% |

[Equation B.22](https://arxiv.org/pdf/2304.13799#page=30) multiplies maximum effective area by a valve factor. Holding that factor fixed and nonzero preserves the relative area error. The reference maximum is $4 × 10^{-4}$ m². The table’s two estimates are $3.61 × 10^{-4}$ and $2.28 × 10^{-4}$ m². This isolates the area factor. Changing the valve factor or gas state would also affect the mass flow.

For the thermal calculation, [equation B.16](https://arxiv.org/pdf/2304.13799#page=30) attenuates the cylinder-exit temperature above ambient by $\exp(-x)$, with $x=hA/(\dot m c_p)$ dimensionless. Here $A$ is pipe heat-transfer area in m², $\dot m$ exhaust flow in kg/s and $c_p$ specific heat in J/(kg K). The reference $h$ is 96.28 W/(m² K). The fitted values are 113 and 140 in the same units.

Fix the other factors and assume a positive cylinder-exit temperature excess. With $r=h_{fit}/h>1$, the decrease as a fraction of that excess is $f(x)=\exp(-x)-\exp(-r x)$. The derivative vanishes at $x=\log(r)/(r-1)$. It changes from positive to negative there, giving a maximum for $x≥0$. The script independently checks this peak with a grid sweep. These bounds are our sensitivity calculation. They describe neither a measured temperature error nor the full coupled simulation, where multiple fitted parameters change together.
