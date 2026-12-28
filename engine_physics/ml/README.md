# Engine physics and machine learning

**What does the model know when it makes a prediction?** Hide four neighboring speeds in a power curve, a whole test speed on a bench or an area of a velocity field. Compare with the simplest estimator that gets the same information. A good fit between measured points can still give a poor answer beyond them.

Start with the [power experiment](bridge/README.md) for the supplied Dynomation 6 report or [combustion phasing](burn/README.md) for a run on openly licensed bench readings. Return to the [engine equations](../README.md), [Penn math guide](../../applied/Math.md) or [tool catalog](../../Vault/Tools.md).

## Six papers and the evidence we could test

| Starting point | Experiment in this library | What the result can establish |
|---|---|---|
| [Lou, Zhao and Fang · fuel consumption](https://pmc.ncbi.nlm.nih.gov/articles/PMC8412949/) | [Audit the printed error bins](fuel/README.md), hide torque points on two EPA maps, then transfer neural features between Bosch conditions. | The bins support a six percentage point gain at the paper's threshold. Transfer gains on the separate Bosch measurements depend on direction and initialization. The original GT-Power data are missing. |
| [Zhang, Xu and Zhang · cylinder pressure](https://www.mdpi.com/1996-1073/19/8/1969) | [Hold out a timing](burn/README.md), regress pressure or released heat and propagate heat through the first law. | The two unconstrained fits agree under a shared affine update. A heat constraint can reduce pressure error while increasing indicated work bias. This is a controlled simulation. |
| [Yuan et al. · burned fraction](https://purehost.bath.ac.uk/ws/portalfiles/portal/350381375/Manuscript.pdf) | [Predict a synthetic burn profile and measured Q50](burn/README.md) on independent data. | For the 156 ETRF bench responses at 2,000 rpm, mean absolute timing error was 1.053° for the Gaussian process and 1.527° for a linear fit. Q50 is derived from pressure. The 1,258 original cases were unavailable. |
| [Oxford EngineBench · particle image velocimetry](https://arxiv.org/abs/2406.03325) | [Hide a central patch](flow/README.md) of measured in-cylinder velocities at a held-out crank angle. | A learned correction improved 158 of 191 fields. [Edge reconstruction](flow/Edge.md) tests the source benchmark separately. This engine was motored without combustion. |
| [Nath et al. · diesel gas flow](https://arxiv.org/abs/2304.13799) | [Propagate published parameter errors](air/Published.md) and [fit charge flow](air/README.md) on 169 EPA Honda gasoline points. | Pressure, temperature, fuel flow and exhaust lambda permit a conditional air estimate. The reference depends on an assumed air–fuel ratio. It cannot validate the authors' diesel neural network. |
| [Yahagi et al. · sparse diesel dynamics](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/97453/IJCAS_paper.pdf) | [Compare the paper's one-step and rollout scores](air/Published.md), then [identify a synthetic plenum](air/README.md) using sparse regression. | Equal rounded one-step scores can hide a large difference when predicted states are fed back. The synthetic example has a known generating equation, so we can test which terms are recovered. |

### Further tests with real data and code

- **[Bosch Engine Datasets](https://github.com/boschresearch/Bosch-Engine-Datasets)** supply two standardized operating conditions. [Fuel](fuel/README.md) compares transfer with a model given the same training budget on the target alone. Errors are in the repository's standardized units.
- **[Korkmaz and Mercangöz](https://github.com/buseskorkmaz/data-driven-modelling-of-centrifugal-compressor-maps)** supply maps and prediction files. [Compressor](compressor/README.md) rescores seven author exports and fits new models across four map families. The Gaussian process wins on all seven exports. A quadratic wins at the outer speed lines on all four maps under the new protocol. Both method and split changed.
- **[Ferrari et al.](https://doi.org/10.5281/zenodo.21408734)** supply the ETRF gasoline data. [Combustion](burn/README.md) includes the credited extract, source hash and selection rule. The same fuels and engine occur at other speeds.
- **[Dynomation 6](../Readout.md)** supplies simulator outputs from one private report. [Power](bridge/README.md) separates prediction from speed alone from a calculation that also uses the hidden row's printed filling and losses. Standards and identities constrain units and accounting. They do not identify the simulator's internal laws or an automaker's calibration.

## Reproduce the checks

From the repository root with Python 3.10+ and the [engine Lean toolchain](../README.md), run

```sh
python3 -B engine_physics/ml/run.py
python3 -B engine_physics/ml/run.py --study burn --python-only
```

The first command runs six groups and checks their Lean declarations, dependencies and numerical examples. The second shows how to select one group and skip Lean. Choices are `fuel`, `burn`, `flow`, `air`, `compressor` and `bridge`. The default uses only the Python standard library, committed extracts, numerical fixtures and synthetic controls. In particular it checks archived compressor scores and small flow cases. Recomputing the large experiments requires the external inputs.

For the combined `--local` run, first place the external inputs as follows. You can limit the run to one data source with `--study`.

| Source | Expected location and preparation |
|---|---|
| [Bosch workbooks](fuel/README.md) | `python3 -B engine_physics/ml/fuel/run.py --bosch --fetch` retains the two workbooks and their notices in `engine_physics/local/fuel/`. |
| [Oxford EngineBench](flow/README.md) | Extract the single HDF5 member of the linked version 1 archive to `engine_physics/local/flow/LSP_r1300_p40_small.h5`. The standalone flow `--fetch` command uses temporary storage. |
| [Compressor tables](compressor/README.md) | Copy the nine map files and seven archived predictions with their original names to `engine_physics/local/compressor/`. The standalone compressor `--fetch` command reads into memory only. |

Run the following from the project root. The first command replays the central flow gap. The [edge benchmark](flow/Edge.md) has its own optional NumPy command.

```sh
python3 -B engine_physics/ml/run.py --local
python3 -B engine_physics/ml/run.py --study bridge --report "$HOME/Desktop/sim_sample.pdf"
python3 -B engine_physics/ml/bridge/report.py --report "$HOME/Desktop/sim_sample.pdf"
```

Only the last two commands need the private PDF and `pypdf`. The last generates an interactive local HTML file containing values from the report. Keep it with the private evidence. Open access to a paper does not grant permission to redistribute its datasets or code. Each guide gives credits, access terms and limitations for its inputs.

## Follow the math

1. Follow least squares from Penn Ch. 13 and §23.1 into [charge estimation](air/run.py). Read [Brunton, Proctor and Kutz](https://pmc.ncbi.nlm.nih.gov/articles/PMC4839439/) for sparse identification. Compare our small explicit implementation with [PySINDy](https://pysindy.readthedocs.io/en/latest/).
2. Follow projections and SVD from §§12.1–2 and 22.4–23.4 into [velocity reconstruction](flow/README.md). A direction extracted using the hidden field would contaminate this test.
3. Follow Jacobians and gradient descent from §§39.1–3 and 49.6 into [the fuel network](fuel/bosch.py). The test checks every neural gradient by finite differences.
4. Follow positive definite quadratic forms from §42.1 into the [Gaussian process solve](burn/model.py). Then trace work per cycle through [the power identities](bridge/Bridge.lean).

Lean verifies algebra under the stated assumptions, including exact rational examples. The Python checks cover numerical implementations and observed errors. Neither proves that a learned law is physically correct outside its measured range. For the original mechanical identities and the distinction between measured, reported and inferred quantities see the [engine readout audit](../Readout.md).
