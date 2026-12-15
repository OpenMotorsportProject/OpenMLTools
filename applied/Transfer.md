# Does a third point help on a different engine?

On the EPA’s 2018 Mazda 2.5 L map, the quadratic fit reduced average absolute fuel-rate error but lost to a straight line at **43 of 135** points. At the two highest speeds we could withhold, the straight line had a slight advantage on average.

Run the [transfer study](transfer.py) from the repository root with Python 3.10 or newer. The second command prints the individual predictions as CSV.

```sh
python3 -B applied/transfer.py
python3 -B applied/transfer.py --points
```

## What transfers

Keep the [Toyota study](Engine.md) procedure fixed. Fit fresh interpolants using only Mazda rows. The hypothesis is that mean absolute error (MAE) again falls from nearest neighbor to linear to quadratic interpolation. A tie or reversal on the whole tested grid would contradict that ordering. No coefficients or fuel rates carry over from Toyota.

1. In the [Mazda extract](data/mazda-tier2.csv), all 322 operating points have cylinder deactivation **inactive**. Only nine torque levels, from 14.003 to 99.900 N·m after rounding, occur at all 17 speeds. Select them by exact agreement of the parsed torque values. This leaves 153 points and excludes 169 with incomplete speed coverage.
2. Keep the two endpoint speeds for bracketing. Hide each of the 15 interior speeds across all nine torque levels in turn. Each of the resulting 135 targets is estimated using only the other speeds at its own torque. This scores 41.9% of the map. It excludes much of the high-torque region.
3. Call the same [estimator](engine.py) each time. Take the nearest value, interpolate between the bracketing speeds, then add the closest remaining speed and fit a quadratic by [QR](math_tools.py). Equal distances favor lower rpm. Compare unrounded absolute errors in grams per second, weighting every tested point equally.

## Results on the completed map

| Speed (rpm) | Targets | Nearest MAE (g/s) | Linear MAE (g/s) | Quadratic MAE (g/s) | Quadratic wins |
|---|---:|---:|---:|---:|---:|
| Below 2,000 | 54 | 0.085780625 | 0.000575024 | 0.000401255 | 33 |
| 2,000 to below 4,000 | 63 | 0.167139003 | 0.004437731 | 0.002235959 | 50 |
| 4,000 and above | 18 | 0.347939292 | 0.003825987 | 0.003832081 | 9 |
| **All** | **135** | **0.158702357** | **0.002811082** | **0.001714894** | **92** |

Linear interpolation beats nearest lookup at all 135 points. A quadratic win means strictly less error than linear. The final band covers just 4,493.5 and 4,993 rpm and splits the wins evenly. Its MAE difference is about 0.0000061 g/s. This descriptive breakdown gives little basis for choosing a model by engine speed.

For a counterexample, inspect 3,994 rpm and 91.762 N·m (rounded). The tabulated fuel rate is 2.851138 g/s. Linear gives 2.850108, while quadratic gives 2.842161. The extra point bends the fitted curve away from the target.

The completed EPA maps combine data and modeling. Nearby targets share many training values. This original experiment measures how well the rules reconstruct two specific maps. It cannot establish performance on new dynamometer measurements, other engines or the alternate cylinder mode.

## Checks and mathematics

The loader verifies the CSV hash, grid dimensions, unique keys and all 322 brake-specific fuel consumption (BSFC) values against shaft power and mass flow at relative tolerance 10⁻¹². BSFC never enters the fit. The test compares every prediction with direct Lagrange interpolation or nearest lookup at relative tolerance 10⁻¹² or absolute tolerance 10⁻¹³ g/s. It checks the table’s nine-place MAEs within 5.1 × 10⁻¹⁰ g/s and counts wins exactly. A deliberately leaked target must raise an error.

See Gallier and Quaintance’s [Penn manuscript](https://www.cis.upenn.edu/~jean/gbooks/geomath.html), §§23.1 and 30.7 on least squares and polynomial interpolation. Compare the outcome with the [proposed wider-gap experiment](Research.md#engine-map-gaps).

## Credit and extraction

US EPA, National Vehicle and Fuel Emissions Laboratory, National Center for Advanced Technology. *2018 Mazda 2.5L Skyactiv-G Engine Tier 2 Fuel – ALPHA Map Package*. Version 2023-08, Ann Arbor, MI, 2023. [EPA map collection](https://www.epa.gov/vehicle-and-fuel-emissions-testing/combining-data-complete-engine-alpha-maps) and [14 August 2023 archive](https://www.epa.gov/system/files/other-files/2023-09/2018-mazda-2.5l-skyactiv-g-engine-tier2-fuel-alpha-map-package-dated-08-14-23.zip), accessed 15 December 2026. See the [EPA data policy](https://edg.epa.gov/epa_data_license.html) for EPA-produced data and possible exceptions. Preserve this credit with the extract. The project MIT license covers the original analysis and code.

Open `6- 2018 Mazda 2.5L Skyactiv-G Engine Tier 2 Fuel - Fuel Map Data.xlsx`, sheet `Fuel Map`. From `xl/worksheets/sheet1.xml` retain the original numeric text of cells **A5:D326**, in row order, without display rounding. Write ASCII comma-separated rows under `rpm,torque_Nm,fuel_g_s,bsfc_g_kWh` with LF after every line. Omit efficiency in E and all of F–H, which describe the other operating mode. No missing values were filled.

| File | SHA-256 |
|---|---|
| ZIP | `ffde26fa62c5cdf51845ac1a31d3b71fd604efa122a2742f84bafd7b96ea74ed` |
| XLSX | `63c9eb9736e6cc8ea6ab9652bd3026f80f9b146f3e1ec5f16a9d06968e92efaa` |
| CSV | `2e79ba3ac759742e4c59599138d418cb79a62ec373ce8af4970edb816d1862ee` |
