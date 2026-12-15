# From a fitted decision to a signed integer

How much does four-byte weight storage cost in accuracy? On a grouped Iris test, it changed **none of 100 held-out labels**. Moving the same classifier to the edge of its input range exposes twelve changed decisions. Try the first one below.

```sh
python3 -B studies/edge/run.py --python-only
python3 -B studies/edge/run.py
python3 -B studies/edge/boards.py
```

The [runner](run.py) first recomputes the Python studies, then checks [C](kernels.c), [C++](kernels.cpp), [Rust](kernels.rs), [Fortran 2008](kernels.f90) and [Lean](Kernels.lean) on all 4,096 tuples from {−128, −17, −8, −1, 0, 1, 8, 127}⁴. The first command skips the compilers. The last independently checks the retained serial reports. None of these commands accesses USB.

On the host, the full runner also compares all 11 Fortran outputs with exact integer answers on every one of the 65,572 inputs in the target workload below. It verifies rejection of out-of-range bytes, a missing coordinate and fractional input. The [builder](../../tools/fortran.py) uses `gfortran` by default or the executable named by `FC`. These are additional host calculations. The retained target binaries and physical board reports still cover the original C and Rust work described below.

## Learn the direction on training data

[Compression study](compression.py) · [Iris data and fold provenance](../../experiments/README.md#inputs-and-method-references) · [serial and timing evidence](../../Vault/Board-measurements.md)

Keep versicolor and virginica. Convert the four measurements to integer millimetres and subtract (60, 30, 50, 15). Use the original grouped five folds. In each training set compute the two exact centroid vectors μ₀ and μ₁ using rational arithmetic. The signed decision margin equals half the difference between squared distances. With w = μ₁ − μ₀ and b = (‖μ₀‖² − ‖μ₁‖²)/2, predict virginica only when w·x + b > 0.

Set s = max|w| / 127. Round w/s and b/s to nearest integer with ties to even, keep four signed bytes and a signed 32-bit bias, and widen each product before adding. A fixed scale is unnecessary for the zero threshold. Check that the margin error is at most s(1 + Σ|xᵢ|)/2 for every held-out row. The maximum observed was 0.879818 mm². Each version made 12 errors, including after dropping the smallest absolute weight in each fold. The training majority made 51. An unpadded dense payload uses 8 bytes. Three weights, three byte indices and the bias need 10. Sparsity costs two extra bytes here.

### A changed prediction

Fold zero learns an integer margin of **65a + 27b + 127c + 75d − 161** from 80 rows. Its magnitude never exceeds 37,793 for signed-byte inputs. At (0, 0, −69, 119) the exact numerator over 3,200 is −3,273 and the integer margin is +1. This artificial input is outside the flower measurements. It tests rounding, without estimating real-world prevalence. Enumerate all 65,536 choices of the last two coordinates at a = b = 0 to find the twelve disagreements.

### Seven small operations

The shared examples include an independent signed product with four fractional bits, rounded half away from zero. This convention is distinct from the fitted scale above. The other outputs are the learned int8 margin, the maximum magnitude used for scaling, threshold pruning, an indexed sum, a dot product tiled in blocks of three with one tail element and a four-lane dot product. GCC and Clang vector types implement the latter in C and C++. The other ports evaluate the same lanes. No speedup is inferred.

### From C and Rust to 21 builds

[Freestanding C](classify.c) and [bare-metal Rust](classify.rs) use the same four-register signature. The [archive](targets.json) records each command, tool version, listing path, function bytes and output hash. The [target driver](targets.py) reuses the [ELF reader and compiler commands](../../embedded/matrix.py). Use [the cross-build setup](../../embedded/README.md) and add `rustup target add thumbv7em-none-eabi` for the Cortex-M7 soft-float profile. Install the versions in the archive for byte-identical reproduction.

```sh
python3 -B studies/edge/targets.py check
python3 -B studies/edge/targets.py replay
python3 -B studies/edge/targets.py reproduce
```

Check compares records to source hashes and a recomputed output digest. Replay executes the archived instructions in Unicorn. Reproduce recompiles, assembles, extracts and executes every function before comparing records. Use `record` only to replace evidence after an intentional change. Each of seven target profiles uses GCC, Clang and rustc. The input set contains the full two-coordinate slice, 16 signed hypercube corners and 20 held-out fold-zero rows. Each call must return within 64 instructions with the right score and a restored stack pointer. This gives 1,377,012 emulated calls. Matching CPU profiles share listing files. The original ESP32 Xtensa board gets a separate RAM test. The Cortex-M CPU models do not simulate board peripherals or timing.

## Decisions with known answers

[Executable experiments](decisions.py) · [Method index](../../Vault/Tools.md)

On a 4×4 grid, the top left and bottom right terminate. A wall leaves the agent in place. Each move costs one with no discount. Starting from zero, synchronous policy evaluation for uniform random actions reproduces the 14 nonterminal values of Sutton and Barto's [Example 4.1 and Figure 4.1](https://www.incompleteideas.net/book/bookdraft2018mar21.pdf#page=96) to absolute tolerance 3×10⁻¹¹ after 510 sweeps. Optimal value iteration stabilizes in four sweeps and agrees with the negative Manhattan distance to the closer terminal. Separately, Q-learning under random behavior with seed 73, step size ½ and 1,200 episodes recovers all 56 action values to 10⁻¹⁰. Episodes stop at 100 steps or a terminal.

The contextual bandit has three equally likely contexts with deterministic rewards (1,0), (0,1) and (1,0). An ε-greedy learner with ε = 0.2 and seed 21 learns arms (0,1,0) in 300 trials. A separate 12-row log visits each context with actions (0,0,0,1). Its unadjusted mean reward is 7/12. Weight each matching reward by the reciprocal of its action probability and divide by all 12 observations. This recovers the exact values of all eight deterministic policies. A missing-support control must fail. The exact balance of this artificial log removes sampling variability.

For tuple (a,b,c,d), the four shared outputs are a second-sample mean in half units, one Q update in half units, its Bellman target and one importance-weighted reward. The mean uses old value a and observation b. Q starts at a, the reward is c and possible successor returns are b and d. The importance example pays b with logging probability ¼ when a ≥ 0.

## Selected open sources

- Jacob et al. (CVPR 2018), [integer-only inference](https://arxiv.org/abs/1712.05877), and Lai, Suda and Chandra (2018), [CMSIS-NN](https://arxiv.org/abs/1801.06601), motivate the fixed-point and lane examples. These implementations are small illustrative kernels.
- Han, Mao and Dally (ICLR 2016), [Deep Compression](https://arxiv.org/abs/1510.00149), Barrett et al. (1994), [compressed row storage](https://www.netlib.org/linalg/html_templates/node91.html), and Intel's [loop blocking guide](https://www.intel.com/content/www/us/en/docs/advisor/cookbook/2024-2/optimize-memory-access-patterns.html) provide context for reducing weights, storing indices and handling tiles.
- Sutton and Barto (2018), [Reinforcement Learning, second edition draft](https://www.incompleteideas.net/book/bookdraft2018mar21.pdf#page=96), Chapters 2, 4 and 6. The gridworld is a textbook reproduction. Watkins and Dayan (1992), [Q-learning](https://www.gatsby.ucl.ac.uk/~dayan/papers/cjch.pdf), *Machine Learning* 8, 279–292, give the foundational result.
- Li et al. (WWW 2010), [contextual bandits](https://arxiv.org/abs/1003.0146), and Dudík, Langford and Li (ICML 2011), [policy evaluation](https://arxiv.org/abs/1103.4601), describe real applications and related estimators. Here we implement ε-greedy selection and ordinary inverse propensity weighting, without reproducing the authors' datasets or their more complex estimators.

These educational experiments have not been peer reviewed, are not for submission and make no claim to a complete literature review.
