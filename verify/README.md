# Reproduction guide

From a checkout with Python 3.10 or newer, run `python3 -B verify/check.py --quick`. This checks local note links, all 15 trace selections, input rejection, Python numerical examples, published comparisons, Python Iris fits and archived build records. It also runs the 111 Python examples and compares the tool index, new archive and serial records. It skips the host compilers and the original transformer retraining.

Run **`python3 -B verify/check.py`** with the [full toolchain](../README.md) to add host builds, the Lean proof, five-way comparisons and deterministic transformer retraining. The runner fails on missing tools. It uses temporary compilation directories and leaves the retained measurements untouched.

| Evidence | Recompute | Interpretation |
|---|---|---|
| [743 triples in five languages](../core/README.md) | `python3 -B core/check.py` | 156,030 scalar comparisons including boundary cases. Only the mathematical integer decision has a general Lean proof. |
| [Published reference values](../experiments/README.md) | `python3 -B experiments/validate.py --fetch-norris` | Optional network check also verifies NIST's raw source and reconstructs the sums. |
| [Grouped Iris fits](../iris/README.md) | `python3 -B iris/run.py` | All three classifications for all 150 held-out rows match across the five implementations, including incorrect classifications. |
| [Compiler evidence](../embedded/README.md) | `python3 -B embedded/matrix.py check` | Verifies source, commands, listings, function bytes and output hash against the archive. |
| [Instruction execution](../embedded/matrix.json) | `python3 -B embedded/matrix.py replay` | With Unicorn 2.1.4, reruns 983,040 calls. For full source regeneration follow [cross-build instructions](../embedded/README.md). |
| [Transformer scores](../transformer/results.json) | `python3 -B transformer/run.py` | Recomputes the model, gradients, ablation and baselines, then compares all 1,536 logits per port. |

Use `python3 -B studies/run.py --group edge` or choose signals, classical or neural. Each group runs separate host comparisons. The [index](../Vault/Tools.md) is generated from [the family list](../studies/catalog.json) and four study indexes. Regenerate it with `python3 -B studies/run.py --write-index` after reviewing changes to the sources. A missing, duplicate or empty entry fails the inventory checks.

`--emulate` adds both instruction replays to either main check. The [four-input replay](../studies/edge/README.md) runs 1,377,012 calls in addition to the original 983,040. [USB measurements](../Vault/Board-measurements.md) are checked offline. Changing compiler versions can legitimately change assembly. Never update the archive just to get a passing test. Record the change, repeat the execution and explain any new behavior.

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
