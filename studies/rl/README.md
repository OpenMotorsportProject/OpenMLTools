# Reinforcement learning from delayed rewards to engine estimates

Run `python3 -B studies/run.py --group rl --python-only` from the repository root. Omit `--python-only` to compare the six languages. Every tool in this group runs both experiments.

1. **Delayed reward.** Choose an action in [−1, 1]. Observe it in the next state and receive zero. The second action has no effect and the episode pays the first action. The optimal undiscounted return is 1. The [runner](run.py) requires at least 0.8 after 4,096 transitions with seed 42. This is a smoke test for bootstrapping.
2. **Engine estimation.** Compare 36 fits on [Honda apparent VE and Toyota torque](Automotive.md). The policy observes two inputs and receives a reward immediately after estimating the target. Compare against direct regression before choosing a method.

## What each example computes

In the desktop **Tools** view, search for the acronym or `actor_critic`. Each plot varies one input to an update. **Source** shows the corresponding calculation in six languages. Expand the Python module to inspect the [trainers](agents.py). Training runs separately in Python with discount 0.95.

| Method | Desktop calculation | Training |
|---|---|---|
| SARSA | Twice the new Q at learning rate ½ | Four bins per observation dimension, sampled next action, learning rate 0.2 |
| DQN | Reward plus the largest next action value | Ten tanh hidden units, replay and a target network copied every 80 transitions |
| PPO | Ten times the clipped objective | Categorical policy, 32 transitions per batch, four passes with frozen one-step advantages |
| Actor-critic | Policy score times temporal difference error | Online categorical actor and state-value critic |
| SAC | Smaller of two critic values plus reward minus temperature times log density | Squashed Gaussian policy with learned log standard deviation, temperature 0.03 |
| TD3 | Reward plus the smaller critic value at a smoothed action | Deterministic policy, clipped target noise and one actor update per two critic updates |

The last four trainers use quadratic features. SAC and TD3 use replay and twin critics. The [index](../../Vault/Tools.md#reinforcement-learning-rl-algorithms) links the algorithm references. These compact models illustrate the updates and make no attempt to reproduce published benchmark scores.

## Try a clipping boundary

In PPO set the ratio input to 14 and advantage to 3. The probability ratio is 1.4 and clipping at 1.2 gives 36 in tenths. Change the advantage to −3. The smaller objective is now −42 in tenths, so the unclipped term wins.

The [integer examples](kernels.py) assume a nonterminal transition and unit discount. The runner compares each port against an independent expression on 750 signed-byte inputs, including ties, both signs of the advantage and both clipping boundaries.
