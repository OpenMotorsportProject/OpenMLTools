# Ten automotive experiments to try next

**Proposed studies.** These are original questions for public datasets. The authors of the [Penn mathematics text](https://www.cis.upenn.edu/~jean/gbooks/geomath.html) supply the mathematics. Each entry credits its own data source. The comparisons below have no reported outcomes yet.

For a small first experiment, try [speed trace compression](#speed-trace-compression). For engine studies, start with the [Toyota example](Engine.md) and [Mazda transfer](Transfer.md), then try [wider gaps](#engine-map-gaps).

| Question | Penn mathematics | OpenMLTools starting points |
|---|---|---|
| [How much detail does a speed trace need?](#speed-trace-compression) | Orthogonal projection, §14.6 | `wavelets`, `filter_banks` |
| [What if two engine speeds are missing?](#engine-map-gaps) | Polynomial interpolation, §30.7 | `qr`, `grouped_folds` |
| [Can displacement predict CO₂ ratings?](#vehicle-emissions) | Elastic net, §55.6 | `elastic_net`, `one_hot` |
| [How quickly does cell capacity fall?](#battery-aging) | Least squares, §23.1 | `qr`, `robust_regression` |
| [How much energy will a charging session deliver?](#charging-demand) | Absolute loss and subgradients, §51.2 | `quantile_regression`, `rolling_origin` |
| [How much motion does smoothing hide?](#vehicle-trajectories) | Curve interpolation, §8.1 | `differences`, `qr` |
| [Can a forecast beat last week’s traffic?](#traffic-counts) | Least squares, §23.1 | `ar`, `lags`, `rolling_origin` |
| [Which vehicle shapes look alike?](#vehicle-silhouettes) | Principal components, §23.4 | `pca`, `cart`, `confusion` |
| [Can a short pose history fill a gap?](#odometry-gaps) | Rigid motions and rotation interpolation, §§27.2, 16.6 | `lags`, `differences` |
| [Does a bearing signature generalize?](#bearing-condition) | Fourier coefficients, Appendix A.1 | `fft`, `one_class_svm`, `precision_recall` |

Section numbers refer to the **16 November 2026** Penn manuscript. The [tool IDs](../Vault/Tools.md) point to existing worked operations. Some proposals need extensions such as multivariate elastic net or higher-dimensional PCA. Use the [study template](../Vault/Study-template.md) to record those additions and their checks.

## Speed trace compression

Extend the [existing energy calculation](Cycles.md). Use the EPA’s [urban UDDS](https://www.epa.gov/sites/default/files/2015-10/uddscol.txt) for development and [US06](https://www.epa.gov/system/files/other-files/2025-03/us06col.txt) for the final test. Both [dynamometer schedules](https://www.epa.gov/vehicle-and-fuel-emissions-testing/dynamometer-drive-schedules) specify target speed in mph at one-second intervals.

Split into nonoverlapping 128-sample blocks. This gives ten full urban blocks and four US06 blocks, leaving 90 and 89 samples unused. Retain the mean and 15 largest absolute Haar details per block, reconstruct and compare with 16 consecutive eight-sample means. Check reconstruction with all coefficients first. Clip negative reconstructed speeds to zero and report the count. Does Haar lower speed RMSE in mph **and** absolute error in summed positive kinetic energy changes in Wh for a 1,500 kg vehicle? Join full blocks before scoring to preserve boundary transitions. Count the index bits for selected coefficients before claiming a storage saving. Both methods see the full block.

The [EPA data policy](https://edg.epa.gov/epa_data_license.html) places EPA-produced data in the US public domain by default, subject to exceptions. Check file notices and provenance, especially for other agencies’ schedules on the same page.

## Engine map gaps

Does the [Mazda result](Transfer.md) survive a wider hole in the map? On both the Toyota and Mazda Tier 2 maps in the [EPA ALPHA collection](https://www.epa.gov/vehicle-and-fuel-emissions-testing/combining-data-complete-engine-alpha-maps), remove every adjacent pair of interior speeds in turn. At each common torque in N·m, predict both missing values without restoring the first. Compare nearest, linear and quadratic MAE in g/s with the same targets withheld individually. Report by engine and by gap width in rpm. Keep overlapping pairs together when interpreting uncertainty.

Keep both endpoints. The design yields 12 speed pairs on Toyota and 14 on Mazda. These maps contain modeled values. Use the individual packages’ citation and source terms and preserve the existing credit with each extract.

## Vehicle emissions

Use Natural Resources Canada’s [2015–2024 light-duty ratings and field definitions](https://open.canada.ca/data/en/dataset/98f1a129-f628-4ce4-b24d-6f16bf24dd64/resource/c98b9dc8-b23f-4cd8-8b19-e892da1e4688). Fit model years 2015–2021, select penalties on 2022, then score 2023–2024. Compare a line fitted to engine size in litres with an elastic net adding cylinders, vehicle class and fuel type. Exclude fuel consumption, emissions and rating columns from the predictors. Does the expanded fit lower CO₂ MAE in g/km for make–model pairs absent from training? Report repeat models separately. The target is a published rating.

The [catalog record](https://open.canada.ca/data/en/dataset/98f1a129-f628-4ce4-b24d-6f16bf24dd64?res_page=1) identifies the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada/). Retain attribution and the release date.

## Battery aging

Howey and Birkl’s [Oxford Battery Degradation Dataset 1](https://ora.ox.ac.uk/objects/uuid:03ba4b01-cfed-46d3-9b1a-7d4a7bdf6fac) covers eight laboratory lithium-ion cells. Use the readme’s reference discharge protocol consistently. Starting with five observations, estimate next-checkpoint capacity in mAh from cycle number. Compare the last capacity, a fitted line and a Huber fit over the same five readings. Hold out each entire cell when choosing the Huber threshold. Within the held-out cell, only its history up to the forecast origin is visible. Report each cell’s MAE and the equally weighted mean across cells. Keep claims at cell scale.

Oxford lists the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). Preserve credit and license notices, and account for share-alike obligations before publishing adapted databases or results from them.

## Charging demand

From [Caltech ACN-Data](https://ev.caltech.edu/dataset), predict delivered kWh at plug-in. Compare the training median against separate median regressions for weekdays and weekends, each using local arrival hour. Use Caltech sessions for development, then evaluate on later whole months at JPL. Freeze a common calendar cutoff. Only sessions already disconnected at that cutoff may enter training. Report MAE in kWh per session and the same comparison on later Caltech sessions to separate a time shift from a site change. A full study would need a solver that scales beyond the catalog’s tiny quantile example.

Use the web export or a registered API account. Honor the requested citation. No blanket redistribution grant was established from the dataset page. Keep identifiers, credentials and raw session logs out of the library.

## Vehicle trajectories

The [FHWA NGSIM trajectory tables](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj) give longitudinal coordinates in feet every 0.1 s. On I-80, fit a line to the latest five positions and extrapolate 0.5 s. Compare with extrapolation using just the last difference. Freeze the settings and measure position MAE in metres on US-101, converting feet with 0.3048 m/ft. Separate recording intervals and break tracks at gaps. Reused vehicle numbers alone cannot identify a trajectory. Average errors within each track first and stratify by changes in speed estimated from past samples.

Use the [federal catalog’s CC BY-SA 3.0 terms](https://catalog.data.gov/dataset/next-generation-simulation-ngsim-vehicle-trajectories-and-supporting-data) and requested FHWA citation. Limit the study to the numerical records.

## Traffic counts

[Hogue’s UCI Metro Interstate Traffic Volume](https://archive.ics.uci.edu/dataset/492/metro%2Binterstate%2Btraffic%2Bvolume) records westbound I-94 at one Minnesota station. Predict the next hour in 2018 using only earlier counts. Compare last hour, same hour one week earlier, and an autoregression fitted to residuals from that weekly baseline. Report mean absolute error in vehicles per hour for identical forecast times, with weekday and weekend results. Collapse duplicate timestamps only when counts agree. Flag conflicts, require exact clock lags and report lost coverage.

UCI lists CC BY 4.0. Credit Hogue and describe all row exclusions. One station cannot establish performance on a road network.

## Vehicle silhouettes

[UCI Statlog Vehicle Silhouettes](https://archive.ics.uci.edu/dataset/149/statlog%2Bvehicle%2Bsilhouettes) provides 18 integer shape descriptors for views of four model vehicles. Within each training fold, standardize and fit PCA. Compare the same depth-limited tree on two components and on all 18 descriptors. Keep exact feature duplicates in the same fold and use five stratified groups of records. Report macro recall and the two-way Opel–Saab confusion count. Does removing dimensions specifically hurt that pair? Multiple views of the same four objects limit this to a study of representations.

UCI lists CC BY 4.0. Credit the data creators and record the actual parsed count from the source files.

## Odometry gaps

Use the [KITTI odometry reference poses](https://www.cvlibs.net/datasets/kitti/eval_odometry.php) for sequences 00–10 only. On sequences 00–07, develop an offline repair for one missing pose every ten samples. Compare copying the previous pose with linear translation and [shortest-path quaternion interpolation](Attitude.md) between neighboring poses. Reserve sequences 08–10. Measure translation RMSE in metres and median rotation error in degrees per sequence. Flipping a quaternion’s sign must leave the result unchanged. This exercise uses the next observation and makes no claim about causal forecasting or official benchmark scores.

KITTI requires [registration](https://www.cvlibs.net/datasets/kitti/user_login.php) and lists [CC BY-NC-SA 3.0](https://www.cvlibs.net/datasets/kitti/). Keep original poses outside the distribution.

## Bearing condition

Paderborn’s [bench recordings](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter/data-sets-and-download) include four-second motor-current and vibration records. Fit a one-class model to healthy bearings using spectral band energy fractions. Compare against total current RMS in amperes as a scalar anomaly score. Use the same operating setting in both arms. Hold out each healthy bearing in turn and score it against bearings damaged in accelerated lifetime tests. Exclude artificial defects from this comparison. Aggregate repeats to one score per bearing, then report average precision with damage as positive and include class prevalence. Repeated damaged specimens across folds are dependent. This bench test cannot establish on-vehicle performance.

The [KAt DataCenter](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter) specifies CC BY-NC 4.0 and requests credit to Christian Lessmeier and colleagues, Paderborn University, with its paper and site link.

## Before running a study

Source pages checked 15 December 2026. Record the exact revision, raw and transformed SHA-256 values, units, split, baseline, tolerances and one negative control before fitting. Fit preprocessing on training data alone. Retain grouped errors, exclusions and failures even if the baseline wins. Keep third-party terms with any permitted extracts.
