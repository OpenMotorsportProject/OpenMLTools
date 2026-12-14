# Why a tie reaches class zero

Suppose x and y are signed bytes. The centers are A = (−4, 1) and B = (2, −3). Choose B only when its squared distance is strictly smaller. At the midpoint (−1, −1), both distances are 13. A wins by the tie rule.

Subtract the squared distances. The quadratic terms cancel.

```text
dA − dB = (x+4)² + (y−1)² − (x−2)² − (y+3)²
        = 12x − 8y + 4
        = 4(3x − 2y + 1)
```

The [Lean proof](../core/Centroid.lean) establishes this identity and the strict decision over all integers. The [C](../embedded/classify.c) and [Rust](../embedded/classify.rs) functions widen their inputs first. Their limited domain makes overflow impossible here.

Run these from the root. The second command changes just one coordinate.

```sh
python3 -B tools/trace.py -1 -1
python3 -B tools/trace.py 0 -1
python3 -B tools/trace.py 0 -1 --build RP2040/clang
```

| Input | dA | dB | Margin | Class |
|---|---:|---:|---:|---:|
| (−1, −1) | 13 | 13 | 0 | 0 |
| (0, −1) | 20 | 8 | 3 | 1 |

The trace calculates a Python prediction and reads a matching archived listing. Look for `sltiu` in [the ESP32-C3 Rust output](../embedded/asm/rv32imc/rustc.s). For integer operands, testing 3x − 2y + 1 > 0 is equivalent to testing 3x − 2y ≥ 0. The largest possible nonnegative difference is 637. Viewing the difference as unsigned puts negatives above 637, so an unsigned comparison against 638 suffices.

The [emulator replay](../embedded/README.md) checks all 65,536 pairs per build. That catches a changed tie rule on 85 inputs. It says nothing about the quality of the centers. For learned centers and a real counterexample, see [Iris record 71](../iris/README.md).

[Notebook](Home.md) · [Experiment record](Progress.md)
