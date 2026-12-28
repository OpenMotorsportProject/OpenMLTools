# Reproduction guide

From a checkout with Python 3.10 or newer, run `python3 -B verify/check.py --quick`. This checks local note links, all 15 trace selections, input rejection, Python numerical examples, published comparisons, Python Iris fits and archived build records. It also runs the 117 Python examples and compares the tool index, new archive and serial records. It skips the host compilers and the original transformer retraining.

Run **`python3 -B verify/check.py`** with the [full toolchain](../README.md) to add host builds, the Lean proof, six-language comparisons and deterministic transformer retraining. The runner fails on missing tools. It uses temporary compilation directories and leaves retained measurements untouched.

### Reading the verification records

The [property ledger](ledger.tsv) and [run history](history.tsv) record the Git revision checked out when each command began. The tool can run while files are being edited. In those rows the revision identifies the base checkout, and the coverage hash identifies the versions of the covered files that were actually checked. For example, early engine study runs against the base `8d4b114` used a working copy that already contained the new study runner. A checkout of that base alone cannot reproduce those runs.

To record a reproducible source revision, commit the implementation first, run the relevant checks, then commit only the updated records. Compare the ledger's `ran_hash` and `covers_hash` with the current files using `100x verify status`. The commands in the table below also run directly without that optional ledger tool.

### Local Swarm Dashboard checks on macOS

After linking this repository in **Commit history → Repositories**, opt in per checkout with `git config --local openml.swarmChecks true`. The regular full check above records its latest result under `~/Library/Application Support/Swarm Dashboard/Checks` for this checkout and commit. The record contains the commit hash, status, time and a short description. The dashboard reads it on refresh. Nothing is uploaded. The optional private PDF comparison is a separate check.

Only a full run starting and ending clean at the same revision writes a result. A quick run, interrupted run or dirty checkout leaves earlier results alone. Committing alone does not run project code. Use `git config --local --unset openml.swarmChecks` to stop recording future results.

The [Fortran builder](../tools/fortran.py) uses `gfortran` or the compiler path in `FC`, with `-std=f2008 -O2 -fcheck=all -ffpe-trap=invalid,zero,overflow`. The [Fortran regression checks](Fortran.md) include deliberate faults for all nine executable examples. The NIST download and instruction replays are optional.

| Evidence | Recompute | Interpretation |
|---|---|---|
| [Rust engine verification](../engine_physics/rust/README.md) | `cargo run --offline --locked --manifest-path engine_physics/rust/Cargo.toml` | Direct Rust and Lean comparisons. The networked source extraction has a separate replay. |
| [Hardware sweeps](../engine_physics/hardware/README.md) | `python3 -B engine_physics/hardware/run.py` | Full runs compare both numerical implementations, inputs and Lean evaluations. Quick runs cover Python controls and extraction hashes. |
| [Optional engine inputs](engine_io.py) | `python3 -B verify/engine_io.py` | Test help and bad input diagnostics without optional packages. Check that the private report protects existing files, restricts POSIX permissions and survives an interrupted write. Uses synthetic inputs in temporary storage. |
| [Engine learning](../engine_physics/ml/README.md) | `python3 -B engine_physics/ml/run.py` | Six study groups, with printed tables, EPA and ETRF data and synthetic controls. Full checks add Lean, quick checks skip it. Use `--local` for the separate original Bosch, EngineBench central mask and compressor replay. |
| [Engine physics](../engine_physics/README.md) | `python3 -B engine_physics/run.py` | Quick runs check simulated cycles, valves, exchange and accounting. Full runs also check exact Lean results and proof dependencies. PDF replay is optional and private. |
| [Applied examples](../applied/README.md) | `python3 -B applied/run.py` | Six automotive studies, QR and derivative controls, and the historical search example run in both quick and full checks. The research index check validates local references offline. |
| [743 triples in six languages](../core/README.md) | `python3 -B core/check.py` | 187,236 scalar comparisons including boundary cases. Only the mathematical integer decision has a general Lean proof. |
| [Fortran reference replay](../experiments/reference.f90) | `python3 -B experiments/validate.py --fortran` | Compare ten Norris statistics, 28 Fisher entries and 1,950 classifications with Python. |
| [Published reference values](../experiments/README.md) | `python3 -B experiments/validate.py --fetch-norris` | Optional network check also verifies NIST's raw source and reconstructs the sums. |
| [Grouped Iris fits](../iris/README.md) | `python3 -B iris/run.py` | All three classifications for all 150 held-out rows match across the six implementations, including incorrect classifications. |
| [Fortran classifier](../embedded/classify.f90) | `python3 -B embedded/check_fortran.py` | Compare 65,536 signed-byte pairs with the distance oracle on the host. No Fortran target build or board run is implied. |
| [Compiler evidence](../embedded/README.md) | `python3 -B embedded/matrix.py check` | Verifies source, commands, listings, function bytes and output hash against the archive. |
| [Instruction execution](../embedded/matrix.json) | `python3 -B embedded/matrix.py replay` | With Unicorn 2.1.4, reruns 983,040 calls. For full source regeneration follow [cross-build instructions](../embedded/README.md). |
| [Transformer scores](../transformer/results.json) | `python3 -B transformer/run.py` | Recomputes the model, gradients, ablation and baselines, then compares all 1,536 logits per port. |

Use `python3 -B studies/run.py --group edge` or choose signals, classical or neural. Each group runs separate host comparisons. The [index](../Vault/Tools.md) is generated from [the family list](../studies/catalog.json) and four study indexes. Regenerate it with `python3 -B studies/run.py --write-index` after reviewing changes to the sources. A missing, duplicate or empty entry fails the inventory checks.

`--emulate` adds both instruction replays to either main check. The [four-input replay](../studies/edge/README.md) runs 1,377,012 calls in addition to the original 983,040. [USB measurements](../Vault/Board-measurements.md) are checked offline. Changing compiler versions can legitimately change assembly. Never update the archive just to get a passing test. Record the change, repeat the execution and explain any new behavior.

## Desktop tests

Both quick and full runs check the [desktop fixtures](../desktop/tests/expected.tsv). Run the [Rust app](../desktop/README.md) tests separately with Cargo. From the repository root, use these commands to check both sides.

```sh
python3 -B desktop/tests/oracle.py
cargo test --locked --manifest-path desktop/Cargo.toml
```

Python recomputes 477 rows from the reference examples. [Rust](../desktop/tests/parity.rs) compares three distinct inputs for each of 159 tools. Additional tests cover signal replay, attention weights and the 65,536-point quantization slice.

## Failure evidence

The [property ledger](ledger.tsv) records local verification commands and source fingerprints. [History](history.tsv) preserves rechecks. The [deliberate faults](red/numeric.txt) were applied one at a time in disposable source copies. Each log records the edit, command, exit and diagnostic. Those are expected failures of modified programs, separate from the passing checks of the source here. The public checks do not require 100x.

| Failure injected | Expected detection |
|---|---|
| [Accept centroid ties](red/numeric.txt) | Wrong class at the first affected triple |
| [Allow zero for a tiny probability](red/invalid.txt) | Negative control accepted |
| [Invert the fitted slope](red/fit.txt) | Reference table drift |
| [Use the nearest label for three-neighbor voting](red/iris.txt) | Synthetic voting disagreement |
| [Change the archived C decision](red/embedded.txt) | Source fingerprint mismatch before replay |
| [Erase the transformer's output](red/recall.txt) | Learned retrieval advantage lost |
| [Remove required tool metadata](red/system.txt) | Integrated check rejects incomplete evidence |
| [Duplicate a tool ID](red/inventory.txt) | Inventory rejects the duplicate |
| [Drop process noise](red/signals.txt) | Kalman gains fail their analytic check |
| [Remove recursive forgetting](red/classical.txt) | Closed-form discounted regression disagrees |
| [Change an unknown-class tie](red/neural.txt) | The equal-logit case changes label |
| [Disable Q updates](red/edge.txt) | The learned values disagree with optimal returns |
| [Change a Rust weight](red/deploy.txt) | The target source and archive differ |
| [Change the hardware checksum seed](red/devices.txt) | The serial evidence belongs to a different program |

A successful rerun is a software check. It grants no deployment approval. None of this project has been peer reviewed or prepared for submission. Return to the [research log](../Vault/Progress.md).
