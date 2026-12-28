# Combustion timing, heat release and cylinder pressure

**Can a model trained at other speeds recover combustion timing at 2,000 rpm?** On 156 held-out bench readings the Gaussian process missed by **1.053 crank degrees on average**. The linear fit missed by 1.527°. Two separate simulations below test why accurate pressure and accurate indicated work can disagree.

Run from the repository root with Python 3.10 or newer. These commands use the standard library and the [credited data extract](etrf.csv). They need no downloads.

```sh
python3 -B engine_physics/ml/burn/run.py
python3 -B engine_physics/ml/burn/run.py --bench-predictions
python3 -B engine_physics/ml/burn/run.py --sweep
python3 -B engine_physics/ml/burn/run.py --timing -34
```

## Measured test at 2,000 rpm

The source is one research engine running surrogate gasolines. Select only the ten fuels tested under the shared RON95E10 calibration, preserving every row in those 40 files. The reference fuel’s separate directory and the fuel-specific optimized calibrations stay out. Predict **Q50**, the angle where the published pressure-based heat release calculation reaches 50%. This is a derived bench response. These files do not contain raw pressure curves.

| Input or target | Published signal | Meaning in [the runner](run.py) |
|---|---|---|
| Speed | `RS_CKS` | Crank rpm divided by 1,000 |
| Intake pressure | `P_AVG_IR01_AV` | Cylinder 1 mean runner reading in bar divided by 0.7 bar. Reference unspecified. No conversion to absolute pressure or trapped mass. |
| Spark | `ECU__ZUWI` | Crank degrees **before** TDC divided by 10° |
| Q50 | `CKA_XQR_50_CY_TAV` | Mean crank degrees **after** TDC from the pressure trace, used only as the response |

Assign each reading within 5 rpm of a nominal speed to that band. Fit on the 428 records at 1,000, 1,500 and 3,000 rpm, then score the ten untouched files at 2,000 rpm. The fit sees the three inputs above. Fuel name, file and row only identify observations. No IMEP, exhaust temperature or pressure-derived combustion timing enters the features. All scale factors are fixed. There is no search for hyperparameters on the test band.

| Estimator | Mean absolute error (°) | Root mean square error (°) |
|---|---:|---:|
| Training mean | 8.498327 | 9.254978 |
| Affine, [QR least squares](../../../applied/math_tools.py) | 1.526814 | 1.801416 |
| Gaussian process, diagonal addition 0.03 | 1.052784 | 1.255124 |

Each row has equal weight. Nine test fuels supply 16 readings each and RON96OS7 supplies 12. Averaging the ten fuel MAEs equally gives 1.041681° for the GP. The largest individual GP error occurs on E100, file `T009_DOE_007_filtered`, row 1. The published Q50 is 5.7348° ATDC and the estimate is 8.6923°. Use `--bench-predictions` to inspect all 156 pairs. The same fuels and engine appear at the training speeds. This split tests missing speed coverage. It cannot establish transfer to unseen fuels or a different engine. Sensor uncertainties, shared calibration errors and within-run dependence remain unquantified.

### Data credit and extraction

Lorenzo Ferrari, Frithjof Schomaker, Bastian Lehrheuer, Nicolò Cavina and Stefan Pischinger, [ETRF surrogate gasoline fuels test bench data](https://doi.org/10.5281/zenodo.21408734), Zenodo. The [DataCite rights record](https://api.datacite.org/dois/10.5281/zenodo.21408734) specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This license applies to `etrf.csv`. Our changes select four signals and one common calibration, rename columns, add the source fuel, file stem and one-based row number and convert binary numeric values to decimal CSV. The experiment and interpretation here are independent. The dataset authors studied fuel properties.

To audit the conversion, download the [original ZIP](https://zenodo.org/records/21408734/files/Test%20bench%20fuels%20data.zip?download=1). With `h5py` available, run the command below. [The extractor](extract.py) checks the ZIP SHA-256 before reading the MATLAB 7.3 tables, then compares the resulting CSV byte for byte. Tested with Python 3.13 and h5py 3.16.0. The embedded dictionary supplies units. One row in the selected calibration lacks an unused lambda signal. All four retained signals are finite in every row.

```sh
python3 -B engine_physics/ml/burn/extract.py /path/to/original.zip
```

## Synthetic pressure at a missing timing

[Zhang, Xu and Zhang, *Energies* (2026), §2 and Table 2](https://www.mdpi.com/1996-1073/19/8/1969) trained neural networks to predict pressure or heat release rate from crank angle and spark timing. Their test traces came from a bench-calibrated GT-Power model. At −22° their pressure RMSE was 0.1237 bar for direct prediction and 0.6244 bar after integrating predicted heat release. The second method did better on heat release itself. The [open article](https://doi.org/10.3390/en19081969) gives results and figures. Its data statement does not identify a separate trace download. We did not recover their training arrays or fit their network.

Our experiment preserves the seven-training, one-test split across −34° to −6° at 4° spacing. Here the signed angle is measured relative to firing TDC, with negative values before TDC. Use the paper's 72 mm bore, 55.2 mm stroke, three cylinders and 11.5 compression ratio at 8,000 rpm. The [local air-standard cycle](../../Cycle.md) supplies all other inputs. Burn starts 8 crank degrees after each spark and lasts 50°. The delay and duration are illustrative. A 1° grid covers the closed cylinder from −180° to +180°. Per-step joules divided by the 1° step give the mean rate in J/°.

[The radial-basis network](model.py) takes one spark timing and predicts a whole trace. It uses seven Gaussian hidden units centered at training timings with width 8°. Let $H$ be the training activation matrix and $Y$ the output matrix, with one column per angle or interval. Fix the output bias to the training column means $m$. Fit the linear output weights as $H^T(HH^T+10^{-4}I)^{-1}(Y-m)$. The implementation uses triangular solves. The direct and heat fits share the same hidden units and regularization. Both finish before the reference test trace is generated.

| Held out −22° | Pressure RMSE (bar) | Gross IMEP estimate minus reference (bar) |
|---|---:|---:|
| Nearest training timing, earlier timing wins ties | 2.752026 | +0.207206 |
| Predicted absolute pressure | 0.220211 | −0.031325 |
| Predicted heat, then integrated pressure | 0.220211 | −0.031325 |
| Nonnegative heat with original budget restored | 0.188842 | −0.045996 |

**Why do two rows match?** With fixed volume, gas properties and initial pressure, the first-law recurrence is affine in step heat. Put $d=(V_1-V_0)/2$, $a=V_0/(γ-1)-d$ and $b=V_1/(γ-1)+d$, all in m³. Then $p_1=(a p_0+q)/b$ in Pa for heat $q$ in joules. A fixed blend of inputs propagates to the same blend of pressure outputs. Both centered fits apply identical weights that sum to one, even if individual weights are negative. The runner checks agreement within 0.0001 Pa at every point. This property need not hold with independently optimized nonlinear hidden layers.

**What breaks the tie?** The raw estimate assigns 5.384390 J of negative step heat. In this particular simulated cylinder, heat is an imposed positive energy addition. Set negative terms to zero and rescale the rest to the known training heat budget. This improves pressure RMSE at −22° while increasing the absolute work bias. It improves pressure RMSE at only four of eight timings in `--sweep`. At −34°, extrapolation raises the raw RMSE to 2.3806 bar. Real net heat release can include wall losses, so applying this constraint to measured heat needs separate justification. Gross IMEP is trapezoidal $Σ p ΔV$ divided by swept volume, before pumping and friction.

## Synthetic fraction profiles at 3,000 rpm

[Yuan et al., *Energy* (2024)](https://doi.org/10.1016/j.energy.2024.134074) modeled mass fraction burned (MFB) from 1,258 test cases. The [Bath manuscript, §§3.2.3 and 4.1.2, Figure 17](https://purehost.bath.ac.uk/ws/portalfiles/portal/350381375/Manuscript.pdf) describes a multivariate Gaussian process, sampled profiles and seven thermodynamic inputs. The manuscript mentions supplementary cases and predictions on pp. 6 and 27. The [university publication record](https://researchportal.bath.ac.uk/en/publications/thermodynamics-based-data-driven-combustion-modelling-for-modern-/) lists data access by request. We could read the manuscript but could not verify a public raw-data download or replay those cases. No article or supplement is redistributed.

Here [the cycle solver](../../cycle.py) supplies a normalized cumulative **heat** fraction as a simplified burn proxy. It assumes complete release of the assigned heat. A real MFB profile under incomplete combustion can end below one. Our fixed spark is −15°. Define $s=(N-3000)/1500$ for speed $N$ in rpm and use four mixture ratios λ = 1.0, 1.2, 1.4 and 1.6, with AFR = 14.7 λ. Delay is $5+3s+4(λ-1)$ degrees, duration $42+4s+40(λ-1)$ degrees. These invented coefficients create a controlled interpolation problem. They are excluded from the model inputs.

Sample the fraction 10 through 60 degrees after spark every 10°. Fit on 24 profiles at 1,500 through 4,500 rpm in steps of 500, withholding all four profiles at 3,000 rpm. Six independent GP outputs share the inputs $(N/1500,λ/0.4)$ and a common factorization with diagonal addition $10^{-5}$. The model does not learn cross-output covariance. Pool adjacent decreasing blocks using their sample counts as weights, then clip to [0,1]. The largest fraction change was 0.00001732. Find Q50 by linear interpolation between the adjacent samples bracketing one half. Compare with the synthetic midpoint given by start plus half the duration.

| Method | Fraction RMSE across 24 samples | Q50 RMSE across 4 cases (°) |
|---|---:|---:|
| Linear between neighboring speed curves | 0.001709 | 0.049209 |
| GP with monotone projection | 0.000124 | 0.026564 |

## Algebra and proof boundaries

Both GP experiments use $K(x,z)=\exp(-\lVert x-z\rVert^2/2)$ after the stated input scaling. For each training output $y$ with mean $m$, solve $(K+rI)c=y-m$ by Cholesky. Predict $m+k^Tc$ with test-to-training kernel vector $k$. The regularization is a numerical assumption, without a sensor uncertainty interpretation. See the [library GP example](../../../studies/classical/probability.py), [GP regression reference, chapter 2](https://gaussianprocess.org/gpml/chapters/RW2.pdf) and [Penn math guide](../../../applied/Math.md), especially §§12.1–2, 23.1 and 42.1 on inner products, least squares and positive definite quadratics.

[Burn.lean](Burn.lean) proves eight rational identities and inequalities. They cover the first-law pressure step, two-curve blending through one step and an entire grid, two-term heat normalization, interpolation at half release, the least-squares repair of one decreasing pair and the centered two-observation GP system and its response to a common target shift. The five live probes in [run.py](run.py) compare Python values with Lean. These checks leave full matrix solves, floating-point effects, general pooling optimality, empirical fit quality and physical validity outside the proofs.
