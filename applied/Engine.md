# What happens when an engine map loses a row?

At **45.7 N·m and 2,995.2 rpm**, the published Toyota map reports **1.22510 g/s**. Hide that value. Copying the nearest engine speed gives 1.01133 g/s. Drawing a line between the neighboring entries gives 1.24726 g/s. Can a local curve do better?

Run the [Python study](engine.py) from the repository root. In the [native app](../desktop/README.md), select **Automotive**. Change the torque or click a speed on the plot. **Largest linear error** jumps to the hardest of 104 gaps. Reset restores this example. The app compares the first two methods. The Python study adds a third.

```sh
python3 -B applied/engine.py
python3 -B applied/engine.py --points
```

![Native Toyota fuel map with one entry held out](../desktop/screens/automotive.png)

## Predict the missing entry

The EPA ALPHA Tier 2 fuel map for the 2018 Toyota A25A-FKS 2.5 L engine contains 269 different speed and torque pairs. Eight torques occur at all 15 speeds. Each trial removes one interior speed from the selected torque slice. The model sees only the other 14 points. Coordinates remain known and no other torque supplies a fuel rate. The two end speeds stay in training to avoid extrapolation.

| Estimate | Construction at fixed torque | Mean absolute error across 104 entries (g/s) |
|---|---|---:|
| Nearest | Copy the closer speed. Choose the lower one in a tie. | 0.182693 |
| Linear | Interpolate between the immediately lower and higher speeds. | 0.007161 |
| Local quadratic | Add the closest remaining speed, with the same tie policy, and fit a parabola through the three points. | 0.003862 |

Linear interpolation wins against nearest lookup in all 104 comparisons. The largest absolute linear error, about 0.03053 g/s, occurs at 3,571.2 rpm and 72.758 N·m. The shared grid deliberately excludes much of the high-torque region. The reference is a **constructed simulation map** with modeled values. These errors describe recovery of its entries. Reused neighbors make trials dependent, and measurement uncertainty is unknown. A check on raw dynamometer records would answer a different question.

The [Mazda comparison](Transfer.md) repeats the same rule on a second engine.

## Reuse the mathematics

For neighboring speeds $a,b$ and a missing speed $s$, let $w=(s-a)/(b-a)$. The estimate is $(1-w)f(a)+wf(b)$. At the default point, $w$ is about 0.4441. The speeds are irregular, so averaging the two flows would imply the wrong location. The quadratic uses $u=(\mathrm{rpm}-s)/1000$ and the [QR solver](math_tools.py) on columns $1,u,u^2$. The constant coefficient predicts the flow at $u=0$. See [Gallier and Quaintance](https://www.cis.upenn.edu/~jean/gbooks/geomath.html), §30.7 on polynomial interpolation and §23.1 on least squares.

Check the units independently. For torque $T$ in N·m and engine speed $n$ in revolutions per minute, shaft power is $P=T(2\pi n/60)/1000$ kW. A fuel mass flow $f$ in g/s gives brake-specific fuel consumption $3600f/P$ in g/kWh at positive power. The script recovers **all 269** values in column D to relative tolerance $10^{-12}$. This checks arithmetic and units using a derived column. It supplies no independent fuel measurement. At 3,000 rpm, 100 N·m and 2 g/s the answer is $720/\pi$ g/kWh.

Controls with points on $x^2$ check ties and curvature. The runner rejects a missing bracket and a target left in training. Aggregate regression checks use absolute tolerance 0.00000051 g/s for the six-decimal means. The [Rust tests](../desktop/src/auto.rs) check selected entries, the worst case and both aggregate errors.

## Data and scope

U.S. EPA National Vehicle and Fuel Emissions Laboratory, National Center for Advanced Technology, Ann Arbor, MI. *2018 Toyota 2.5L A25A-FKS Engine Tier 2 Fuel – ALPHA Map Package*, version 2020-07. [EPA collection](https://www.epa.gov/vehicle-and-fuel-emissions-testing/combining-data-complete-engine-alpha-maps) and [source ZIP](https://www.epa.gov/sites/default/files/2020-08/2018-toyota-2.5l-a25a-fks-engine-tier2-fuel-alpha-map-package-dated-07-30-20.zip), accessed 15 December 2026.

Use workbook 6, *Fuel Map Data.xlsx*, sheet **Fuel Map**, A7:D275, in row order. Read each numeric cell's stored XML value without display rounding. The [local CSV](data/toyota-tier2.csv) adds unit headers and LF endings. Workbook 4a contains separate test measurements. No macros, worksheets or calibration software are distributed.

| File | SHA-256 |
|---|---|
| ZIP | `c05bee476ad0fd16e449352317d1d51db389d57db7c693381f43c24e24ce7644` |
| Workbook 6 | `19863fb1cd997e1ef3ee1e446341a3b3e66963cdb65e316f8f152535fd06641c` |
| CSV | `dc92a8119c26c6c04c9391391f171867c9eceb858d622dcedd5a0238f4527b79` |

[US EPA data terms](https://edg.epa.gov/epa_data_license.html) place EPA-produced data in the U.S. public domain by default, subject to exceptions. This educational example uses the numerical fields and credits EPA. The original study code and notes use [MIT](../LICENSE). No vehicle interface is involved.
