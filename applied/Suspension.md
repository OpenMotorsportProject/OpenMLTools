# What makes a suspension settle after a bump?

Two simulated sensors record vertical position and velocity as the body returns to rest. Can we infer the spring and damper terms, then predict a second bounce? Widening the window for estimating acceleration cuts its error by about eightfold in one noisy run. The resulting model predicts the second bounce **less accurately**.

From the repository root, run the [Python study](suspension.py) offline with the standard library.

```sh
python3 -B applied/suspension.py
```

## From a spring to six possible terms

Hold the road height fixed after the disturbance. Measure displacement *x* in metres from static equilibrium and velocity *v* in m/s. Our illustrative mass of 250 kg, stiffness of 16,000 N/m and viscous damping of 1,000 N·s/m give

$$
\dot{x}=v,\qquad \dot{v}=-\frac{k}{m}x-\frac{c}{m}v=-64x-4v.
$$

The motion alone can identify the ratios *k/m* and *c/m*. Doubling the mass, stiffness and damping together would leave this motion unchanged.

1. **Generate two seconds at 200 Hz.** Start at +40 mm with zero velocity. The exact solution uses decay rate 2 s⁻¹ and angular frequency √60 rad/s. For the noisy run, add independent uniform errors bounded by ±0.1 mm and ±5 mm/s to each of the 401 pairs, drawing position first with Python's `Random(19)`. All three spans share these readings.
2. **Estimate acceleration.** Subtract the velocity *h* seconds earlier from that *h* seconds later and divide by 2*h*. Always use the same 385 centres, indices 8–392. This is an offline operation that uses future training samples. The true acceleration is reserved for scoring.
3. **Fit six candidate terms.** Keep the known relation between displacement and velocity. For acceleration, try 1, *x*, *v*, *x²*, *xv* and *v²*. Divide each column by its training root mean square so each fitted weight has units of m/s². Solve least squares with the [shared Cholesky routines](../studies/classical/algebra.py), drop weights below 0.05 m/s² in absolute value and refit until the retained terms stop changing. Convert to SI coefficients. This small, scaled example uses normal equations, which square the design's condition number. Nearly dependent features warrant a QR or SVD solver.
4. **Predict a fresh trajectory.** Start at −20 mm moving upward at 0.20 m/s. Use fourth-order Runge–Kutta with 5 ms steps. Compare all 400 future displacements with the exact solution, without feeding observations back into the prediction.

## Where the estimates diverge

All six fits retained only *x* and *v*. Their coefficients should approach −64 s⁻² and −4 s⁻¹ as the clean difference interval shrinks. The last two columns report root mean squared errors on different trajectories.

| Training data | Half-window *h* | Coefficient of *x* (s⁻²) | Coefficient of *v* (s⁻¹) | Training acceleration (m/s²) | Test displacement (mm) |
|---|---:|---:|---:|---:|---:|
| Clean | 5 ms | −63.9872 | −3.9981 | 0.000145 | 0.003083 |
| Clean | 20 ms | −63.7953 | −3.9702 | 0.002320 | 0.049559 |
| Clean | 40 ms | −63.1826 | −3.8813 | 0.009249 | 0.201377 |
| Noisy | 5 ms | −63.6573 | −3.9922 | 0.395916 | 0.048817 |
| Noisy | 20 ms | −63.6407 | −3.9693 | 0.095429 | 0.063891 |
| Noisy | 40 ms | −63.2574 | −3.8887 | 0.049796 | 0.186863 |

A wider difference divides the velocity noise by a longer interval. It also averages over more of the curve, shifting the inferred damping. For the noisy 5 ms run, keeping all six terms gives **0.290057 mm** test error. Always predicting equilibrium gives **6.209443 mm**.

The script checks the clean coefficients against the exact centred difference of the analytic velocity. It tests the integrator separately with the known coefficients, rejects an unexcited trace and tests a threshold high enough to remove every term. Recorded displacement errors are regression checks chosen after the run.

This is an original simulation with one noise seed, one training trajectory and one test trajectory. It omits wheel motion, tyre compliance, nonlinear damping and continued road input. The errors describe this fixture only. No vehicle was measured or controlled.

## Sources and reuse

- [Gallier and Quaintance, Penn text](https://www.cis.upenn.edu/~jean/math-deep.pdf), 16 November 2026 edition, §§8.9 and 23.1, covers Cholesky factorization and least squares. The automotive application is ours.
- [Stanford EE102, *Transfer functions and convolution*, slide 8–7](https://web.stanford.edu/class/ee102/lectures/tf.pdf#page=7) gives the vehicle suspension model with a moving road. Here its input is zero throughout the recorded interval.
- [Brunton, Proctor and Kutz, open preprint](https://arxiv.org/pdf/1509.03580#page=6), Code 1 and §4.1.1, describes sequential thresholded least squares and a damped oscillator. See also the [2016 PNAS article](https://doi.org/10.1073/pnas.1517384113) and [Brunton’s SINDy video](https://www.youtube.com/watch?v=gSCa78TIldg). Our physical states, coefficients, scaling and noise experiment differ.
- [PySINDy’s linear 2D example](https://pysindy.readthedocs.io/en/stable/examples/sindy-original-example/30f4dcd/original_paper.html) illustrates the open-source implementation. Its [STLSQ defaults](https://pysindy.readthedocs.io/en/stable/generated/pysindy.optimizers.STLSQ.html) include a ridge penalty. Here the penalty is zero. PySINDy is [MIT licensed](https://raw.githubusercontent.com/dynamicslab/pysindy/main/LICENSE) and is neither bundled nor required.

Sources checked 15 December 2026. The [project license](../LICENSE) covers the original code and notes. The script generates its inputs in memory. No third-party datasets, figures or code are included.
