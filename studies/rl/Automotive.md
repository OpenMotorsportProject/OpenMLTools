# Estimating filling and torque at an unseen engine speed

Run `python3 -B studies/rl/automotive.py` from the repository root. The [experiment](automotive.py) uses two hash-checked EPA datasets already in the repository. It reads no vehicle signals and issues no commands.

## What is hidden?

- **Apparent volumetric efficiency (VE)** on the [EPA Honda L15B7 steady-state extract](../../engine_physics/ml/air/README.md). Use speed and absolute manifold pressure. Withhold all 15 points rounding to 3,000 rpm at 250 rpm resolution, including 2,999 rpm. Train on 154 other points. The reference divides inferred fresh-air flow (fuel mass flow × exhaust λ × 14) by unit filling at manifold density (pressure × rpm × 0.0015 m³ / (120 × 287 × absolute temperature), in SI units with rpm). The assumed stoichiometric ratio, nominal displacement and reference-only λ sensor make this a proxy. An error of 0.05 means five percentage points of filling.
- **Torque** on the [EPA Toyota A25A-FKS ALPHA Tier 2 map](../../applied/Engine.md). Hide the entire middle speed line, 19 points at 2,995.24 rpm. Train on 250 other points. Predict torque in N·m from rpm and total grams of fuel per four-stroke cycle (120 × g/s divided by rpm). The learner never sees brake-specific fuel consumption, which would reveal shaft power given fuel rate. This inverts a constructed fuel map. A real engine can produce different torques at identical fuel rates as timing, mixture and losses change.

## Why use reinforcement learning here?

This tests whether a policy can learn a calibration surface from a scalar error signal. Each episode samples one training row uniformly with replacement. The action is an estimate. Reward is the negative squared difference between action and normalized reference. The episode ends immediately, so every temporal bootstrap vanishes. These contextual bandits cannot test delayed credit assignment, transients or closed-loop performance.

Scale each input and target separately using its training extrema as −1 and +1. SARSA, DQN, PPO and actor-critic choose among nine equally spaced estimates. SAC and TD3 use the continuous interval. That resolution difference matters. Both types are bounded by the training target range. Evaluate the frozen policy with no exploration on every withheld point, undo the target scaling and report mean absolute error (MAE). The reported seed range spans seeds 7, 23 and 61 on the same split. It measures training variability only.

Compare against the training mean and a supervised least-squares fit with an intercept, both inputs, their squares and their product. These baselines use the training labels directly. The quadratic can extrapolate outside the training target range. A single interior speed line tests local interpolation on one engine per task. It cannot establish generalization to other speeds or engines.

## Held-out results

Mean MAE over the three seeds at 4,096 training steps per fit. Lower is better. As a regression check, each policy must beat the training mean on average across seeds for each task.

| Estimator | Honda apparent VE (fraction) | Toyota torque (N·m) |
|---|---:|---:|
| Training mean | 0.079702 | 56.099 |
| Quadratic | 0.059597 | 3.742 |
| SARSA | 0.068529 | 18.951 |
| DQN | 0.056327 | 30.372 |
| PPO | 0.056014 | 23.281 |
| Actor-critic | 0.057733 | 35.863 |
| SAC | 0.066174 | 13.433 |
| TD3 | 0.066575 | 12.785 |

PPO and DQN were close on apparent VE. Their seed ranges overlap. For torque the supervised quadratic had less than a third of the mean error of TD3, the best policy here. When the map labels are available, the direct fit is a strong first choice for this torque slice.
