# Applied examples

Can a speed log get the distance right and still miss almost a quarter of the changes that cost energy? On the EPA highway schedule, taking one reading every ten seconds gives **0.098% less distance** and **23.03% less positive kinetic energy** than using all the one-second targets. Try changing the sampling phase.

```sh
python3 -B applied/run.py
python3 -B applied/cycles.py --step 10 --phase 4
python3 -B applied/run.py --find battery
```

From the repository root, Python 3.10+ runs the checks offline with its standard library. For the interactive map, run the [native app](../desktop/README.md) and select **Automotive**. For further work, search [ten proposed experiments](Research.md) by topic, Penn section, or [tool ID](../Vault/Tools.md) with `--find`. Search covers proposal text and metadata. It never fetches a dataset.

## Choose a question

| Study and command after `python3 -B` | Evidence | What to change |
|---|---|---|
| [Toyota fuel map](Engine.md) · `applied/engine.py --points` | 269 published entries, 104 gaps | Compare a nearest neighbor, a line and a local quadratic. |
| [Transfer to Mazda](Transfer.md) · `applied/transfer.py` | 322 entries, 135 gaps | Check whether the winning method changes at higher rpm. |
| [Fuel economy](Efficiency.md) · `applied/efficiency.py --through 1979 --hp 98` | 392 historical vehicles and a published table | Move the training cutoff. Inspect the local slope in mpg/hp. |
| [Sampling speed](Cycles.md) · `applied/cycles.py --step 5` | Two published EPA target schedules | Change cadence, offset or mass and compare the distance and energy errors. |
| [Orientation at an event](Attitude.md) · `applied/attitude.py --ms 50` | Synthetic yaw and a tilted-axis rotation | Move the camera timestamp across the signed-angle boundary. |
| [Suspension mode](Suspension.md) · `applied/suspension.py` | Simulated displacement and velocity, second initial condition for testing | Compare differentiation windows and remove sparse selection. |
| [Semantic search](Search.md) · `applied/search.py --rank 3` | Historical patent example outside automotive engineering | Change SVD rank or the cosine cutoff. Inspect which titles disappear. |

The [runner](run.py) also checks the [QR and derivative examples](Math.md) separately. Run one group with `python3 -B applied/run.py --study engine`. The six automotive studies use Python. The Rust view independently computes Toyota's linear and nearest predictions. The [six-language catalog](../Vault/Tools.md) describes the scope of each smaller calculation.

## Follow the evidence

[Mathematics by topic](Math.md) connects the Penn text to derivations, source code and tests. The vehicle data come from independent sources. These are educational studies, unreviewed academically and unsuitable for making decisions about a specific vehicle.

- Original code and notes are [MIT licensed](../LICENSE). The Penn text, Brunton lectures and publisher material remain at their sources. The [search study](Search.md) records the specific US patent, simplified diagram and numerical discrepancy.
- [Auto MPG](Efficiency.md#data-credit) is CC BY 4.0. Keep its credit and transformation history. The [EPA engine maps](Engine.md#data-and-scope), [Mazda subset](Transfer.md) and [speed targets](Cycles.md#verification-and-sources) have their own provenance and [EPA terms](https://edg.epa.gov/epa_data_license.html).
- Each tracked input has one copy in `applied/data/` or in a named calculation. Checks bind the source bytes or normalized values. Simulated cases regenerate from their stated inputs. Retain the inputs with the experiments until a documented revision replaces them. Recompute predictions when the inputs, solver or protocol changes.

[Learning path](../Vault/Catalog.md) · [Study template](../Vault/Study-template.md) · [Proposed experiments](Research.md)
