# Fortran regression checks

Run these commands at the repository root with Python 3.10+ and GNU Fortran. Set `FC` to override the compiler executable. These checks run offline on the host.

```sh
python3 -B verify/fortran.py
python3 -B verify/fortran.py --mutate
```

[The checker](fortran.py) builds all nine programs in separate temporary directories. It checks output dimensions, finite values and selected numerical results. It also sends one invalid record to each input-driven program and checks for a nonzero exit without a prediction. The embedded host example generates its own grid. [Full verification](README.md) exercises the larger fixtures and cross-language comparisons.

With `--mutate`, a second pass applies the following changes one at a time to disposable copies. A changed program must compile, run successfully and produce a wrong value at the designated check. A compiler failure, crash or timeout fails the test. The compiler helper has its own check using Fortran's `compiler_options()` intrinsic.

| Source | Deliberate change | Expected result on the original |
|---|---|---|
| [Compiler helper](../tools/fortran.py) | Omit runtime checks | The compiled probe reports `-fcheck=all` and floating-point traps. |
| [Scalar operations](../core/models.f90) | Divide the least-squares slope by three instead of two | Readings 1, 2, 3 give slope 1. A separate check preserves a softmax probability near 10⁻¹¹¹. |
| [Iris classifiers](../iris/classify.f90) | Use the closest label for three-neighbor voting | The tie case gives 1 for centroid, 2 for nearest and 0 for the vote. |
| [Transformer](../transformer/predict.f90) | Halve the scaled attention scores | Scores 1001, 1000, 1000, 1000 yield a weighted value of (e − 3)/(e + 3) before the residual and feed-forward steps. |
| [Historical studies](../experiments/reference.f90) | Add 0.1 to the fitted slope | The Norris slope is 1.002116818 at the stored precision. Additional checks cover Fisher and Iris record 71. |
| [Signed-byte grid](../embedded/classify.f90) | Award a tie to class one | The label is 0 at (−1, −1) and 1 at (0, −1). |
| [Signals](../studies/signals/example.f90) | Drop the compensation term | Summing 1, 2, 3, 7 between opposite 10¹⁸ terms recovers 13. |
| [Classical methods](../studies/classical/ports.f90) | Change the forgetting factor to one | The recursive update on 2, 1, 0 gives 1 − 4/4.85. |
| [Neural methods](../studies/neural/ports.f90) | Prefer a positive label at a tied maximum | Opposing events with zero parameters yield the unknown label. |
| [Deployment](../studies/edge/kernels.f90) | Increase the fitted bias by one | The margin at (0, 0, −69, 119) is exactly +1. |

GNU Fortran 16.2.0 on Apple silicon passed the original checks and all ten isolated controls. These tests cover the named fixtures and faults. They do not measure physical board behavior or prove correctness on every input.
