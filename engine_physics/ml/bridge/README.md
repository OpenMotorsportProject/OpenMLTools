# How much can RPM tell us about power?

With 2,400–3,000 rpm hidden, a Gaussian process (GP) fitted only to speed and power predicts **274.84 hp at 3,000 rpm**. The simulator reports **275.1 hp**. That close point sits in a block with a **10.44 hp** mean absolute error. The same fit struggles at the boundaries of the speed range.

The public [runner](run.py) checks a synthetic case offline. The following optional commands read only the hash-verified [original report format](../../Readout.md) with `pypdf`. The [view generator](report.py) creates `engine_physics/local/power.html` with the numeric curves embedded. Keep the generated file private. It opens locally with no network access. On systems supporting POSIX permissions, the generator creates the file with read and write access for the owner only, including when replacing an earlier view.

```sh
python3 -B engine_physics/ml/bridge/run.py
python3 -B engine_physics/ml/bridge/run.py --report "$HOME/Desktop/sim_sample.pdf"
python3 -B engine_physics/ml/bridge/report.py --report "$HOME/Desktop/sim_sample.pdf"
```

Select a hidden block and choose **Show errors** for signed model minus report values. Try 6,400–7,000 rpm and a kernel length of 400 rpm. The power GP tends back toward the training average away from the observed speeds.

## What was withheld

The 28 printed speeds from 1,600 to 7,000 rpm form seven successive, disjoint four-row blocks. Fit on the other 24 speeds. Each power appears as a target once and 7,200 rpm is never inferred as a printed point. Five interior blocks have known speeds on either side. The lowest and highest blocks require extrapolation. Compute mean absolute error over individual predictions in mechanical hp.

| Method at 800 rpm kernel length | Interior, 20 rows | Ends, 8 rows | All 28 |
|---|---:|---:|---:|
| Linear interpolation or extrapolation of hp | 18.548 | 25.363 | 20.495 |
| GP on hp | 12.120 | 139.338 | 48.468 |
| GP on net work per cylinder | 12.997 | 45.898 | 22.397 |
| Printed VE and losses, fixed heat scale 0.85 | 117.937 | 118.636 | 118.137 |
| Printed VE and losses, GP heat scale | 12.090 | 49.635 | 22.817 |

The first three models need only the query speed and fixed engine information. In a training row convert hp to work in J per cylinder per cycle by multiplying by 745.699871582 W/hp and by $120/(n N_c)$, where $n$ is rpm and $N_c$ the cylinder count. Reverse the conversion at the hidden speed. Linear interpolation uses the bracketing training points, or the closest endpoint pair for extrapolation.

The last two methods **also receive the hidden row’s printed volumetric efficiency and loss pressures**. These can depend on the simulator's own power calculation. They answer a conditional accounting question. Their scores cannot establish independent hardware prediction. The [existing fixed model](../../run.py) is unchanged and yields 385.91 hp at 3,000 rpm.

## Why a single number can absorb several errors

Hold the geometry, air charge, heat profile shape, initial state and mechanical losses fixed. Compute the [cycle](../../cycle.py) at zero and unit heat scales. Define $b=P(0)$ and $g=P(1)-b$. The [affine pressure recurrence](../burn/Burn.lean) and trapezoidal work rule give $P(s)=b+gs$. We verify this numerically at 0.85 for each row. A training label $s=(P_{report}-b)/g$ therefore fits an **effective multiplier**. No physical combustion efficiency was measured. Changing the gain and compensating the multiplier by its inverse preserves output. [Bridge.lean](Bridge.lean) proves this ambiguity, the inverse for fixed nonzero gain, propagation of scale error and the work conversion. The original combustion, turbocharger and friction laws remain unknown.

All three [GP regressions](../burn/model.py) use separate target means, Gaussian covariance in rpm and a fixed diagonal addition of 0.001. They share a matrix factorization. At kernel lengths 400, 800 and 1,200 rpm the overall GP power errors are 136.542, 48.468 and 36.188 hp. For the conditional model the errors are 25.418, 22.817 and 11.721 hp. The three lengths are a sensitivity study on the same sweep. Choosing the smallest error after seeing these predictions would need another sweep to validate it.

**Controls.** For each synthetic block in turn, alter all four target labels and require exactly unchanged predictions there. Vary a query's conditional baseline and require that only conditional estimates respond. Recover a constant scale from synthetic data and reject zero gain and a missing speed. Results describe one simulation report. They are neither dynamometer measurements nor a fuel, spark or boost recommendation.
