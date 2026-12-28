# How much motion does a slower speed logger miss?

On the EPA highway schedule, keeping one speed every ten seconds changes the estimated distance by **−0.098%**. It misses **23.03%** of the increases in kinetic energy. A logger can agree with the odometer and still miss short accelerations.

These are **EPA dynamometer speed targets**. The experiment assumes a 1,500 kg point mass tracks them exactly. It measures the information lost when thinning those targets. No vehicle, fuel use or battery draw was measured.

Run the [study](cycles.py) offline from the repository root with Python 3.10 or newer. Compare the default with a one-second log and a shifted logging clock.

```sh
python3 -B applied/cycles.py
python3 -B applied/cycles.py --step 1
python3 -B applied/cycles.py --step 10 --phase 4 --mass-kg 1100
```

## What changes when logging slows down?

Keep the first and last readings and sample every *step* seconds starting at *phase*. Both controls use whole seconds, with the offset running from zero through *step* minus one. The table uses zero offset, so a ten-second UDDS log ends at seconds 1360 and 1369. The last interval counts for nine seconds.

| Schedule | Step | Samples | Distance (mi) | Distance change | Positive kinetic energy (Wh) | Missed |
|---|---:|---:|---:|---:|---:|---:|
| UDDS city | 1 s | 1,370 | 7.45039 | — | 874.346 | — |
| UDDS city | 5 s | 275 | 7.46261 | +0.164% | 809.336 | 7.44% |
| UDDS city | 10 s | 138 | 7.45854 | +0.109% | 761.225 | 12.94% |
| HWFET highway | 1 s | 766 | 10.25669 | — | 485.387 | — |
| HWFET highway | 5 s | 154 | 10.25847 | +0.017% | 444.916 | 8.34% |
| HWFET highway | 10 s | 78 | 10.24660 | −0.098% | 373.603 | 23.03% |

The start time matters. Across all ten offsets at a ten-second interval, the city log misses **12.44–17.18%** and the highway log misses **14.80–23.03%** of the one-second value. These are ranges over the possible offsets on two fixed schedules. Changing the mass scales the watt-hours proportionally and leaves the percentages unchanged.

## From speed samples to energy

Take a three-reading pulse of 0, 10 and 0 mph, one second apart. Sampling only at the endpoints records a stationary vehicle. Retaining the middle reading reveals a rise of about 2.78 Wh for a mass of 1,000 kg, followed by an equal decrease.

1. Assume linear speed between retained readings. Multiply the mean of each pair of speeds in mph by the elapsed seconds divided by 3,600. Add the resulting distances in miles.
2. Convert mph to m/s by multiplying by 0.44704. Compute the [translational kinetic energy](https://www.grc.nasa.gov/WWW/k-12/BGA/Mike/energy_act.htm) at each retained instant as $K_i = m v_i^2/2$ in joules.
3. Sum the positive changes, $\sum_i \max(0, K_{i+1}-K_i)$, and divide by 3,600 to obtain Wh. The missed fraction is one minus the ratio of this sum to the one-second sum.

If a speed rises and falls between samples, the endpoints retain only the net change. Removing intermediate points can therefore only reduce or preserve the sum of rises. The distance estimate can move in either direction. For a logger with limited storage, one option is to accumulate both quantities at full rate and save interval totals alongside the slower trace.

The one-second file is the reference for this calculation. It cannot reveal faster fluctuations. The calculation omits grade, rotating parts, air drag, rolling resistance, auxiliaries, regenerative braking and conversion losses. A vehicle can expend energy even at constant speed.

## Verification and sources

The [EPA schedule charts](https://downloads.regulations.gov/EPA-HQ-OAR-2018-0283-0649/content.pdf) and [DOE study, Table E-1](https://afdc.energy.gov/files/u/publication/phev_study_final_report#page=149) report 1,369 s and 7.45 mi for UDDS, 765 s and 10.26 mi for HWFET. The runner checks the durations exactly and distances within 0.005 mi at 1 Hz. The energy and sampling results above are our calculations.

For an independent check, both traces begin and end at rest. The sum of positive changes must equal half the sum of absolute changes. The test recomputes this quantity with integer speeds in tenths of mph, converting units at the end, and compares within $10^{-9}$ Wh. It also checks a constant speed, a missed pulse, a shifted sample, invalid inputs and the ten-second Wh figures recorded after the run.

**Data credit.** U.S. Environmental Protection Agency, [Dynamometer Drive Schedules](https://www.epa.gov/vehicle-and-fuel-emissions-testing/dynamometer-drive-schedules), retrieved 15 December 2026. We retained both header lines and every target speed from these two light-duty one-hertz schedules. Only CRLF line endings changed to LF for Git. SHA-256 digests follow.

- [UDDS source](https://www.epa.gov/sites/default/files/2015-10/uddscol.txt) `cc9f3edf2f0626976a6552d9f5c88867e1805ed3f321df9ec943a3e0353687b6`
- [UDDS local](data/uddscol.txt) `4f2971fecc96cbcc840b77c42370c7fb4099d0d5e2902235b920d6cbfdc86f86`
- [HWFET source](https://www.epa.gov/sites/default/files/2015-10/hwycol.txt) `e48e278a40312dfe84d31b5f448b601e7046c72487a6a20d3db1d4f85fb3e10a`
- [HWFET local](data/hwycol.txt) `c88a1c65c53526a8ae67f08e41a6b616d615047c220b68246de6351a036dad2f`

The [EPA Standard Open Data License](https://edg.epa.gov/EPA_Data_License.html) places EPA-produced data in the U.S. public domain by default. The linked schedules list no separate restrictions. The [project license](../LICENSE) applies to the original code and notes. This educational study has not been peer reviewed.
