"""Offline one-step estimation on two EPA engine datasets. See Automotive.md."""

from math import isfinite
from pathlib import Path
from statistics import fmean
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from applied.engine import load
from applied.math_tools import dot, qr_fit
from engine_physics.ml.air.run import band, label, records

METHODS = ("sarsa", "dqn", "ppo", "actor_critic", "sac", "td3")
SEEDS = (7, 23, 61)


def datasets():
    # The first field is the split key only. Inputs never include BSFC or lambda.
    honda = [(band(p), (p.rpm, p.p_pa), label(p)) for p in records()]
    speeds, _, fuel = load()
    toyota = [(n, (n, flow * 120 / n), torque)
              for n in speeds for torque, flow in fuel[n].items()]
    yield "Honda apparent VE (fraction)", honda, 3000, 15
    yield "Toyota torque (N m)", toyota, speeds[7], 19


class Estimate:
    actions = tuple(i / 4 for i in range(-4, 5))

    def __init__(self, rows):
        states, targets = zip(*rows)
        self.bounds = [(min(x), max(x)) for x in zip(*states)]
        self.center = (max(targets) + min(targets)) / 2
        self.radius = (max(targets) - min(targets)) / 2
        self.samples = [(self.scale(s), (y - self.center) / self.radius)
                        for s, y in rows]

    def scale(self, state):
        return tuple(2 * (x - lo) / (hi - lo) - 1
                     for x, (lo, hi) in zip(state, self.bounds, strict=True))

    def reset(self, rng):
        state, self.target = rng.choice(self.samples)
        return state

    def step(self, action):
        if not -1 <= action <= 1:
            raise ValueError("estimate outside normalized range")
        return (0., 0.), -(action - self.target)**2, True

    def decode(self, action):
        if not -1 <= action <= 1:
            raise ValueError("invalid policy output")
        return self.center + self.radius * action


def quadratic(state):
    x, y = state
    return (1., x, y, x*x, x*y, y*y)


def run():
    if __package__:
        from .agents import train
    else:
        from agents import train

    for name, rows, held, count in datasets():
        fit = [(s, y) for group, s, y in rows if group != held]
        test = [(s, y) for group, s, y in rows if group == held]
        if len(test) != count or set(s for s, _ in fit) & set(s for s, _ in test):
            raise ValueError("unexpected speed holdout")
        env = Estimate(fit)
        targets = [y for _, y in fit]
        mean = fmean(targets)
        beta = qr_fit(zip(*(quadratic(env.scale(s)) for s, _ in fit)), targets)

        def mae(predict):
            error = fmean(abs(y - predict(env.scale(s))) for s, y in test)
            if not isfinite(error):
                raise ValueError("nonfinite held-out error")
            return error

        print(f"{name}, {held:.2f} rpm, {len(fit)} train, {count} test")
        baseline = mae(lambda s: mean)
        print(f"MAE: mean {baseline:.6f}, "
              f"quadratic {mae(lambda s: dot(beta, quadratic(s))):.6f}")
        for method in METHODS:
            errors = []
            for seed in SEEDS:
                policy = train(method, env, seed)
                errors.append(mae(lambda s: env.decode(policy(s))))
            if fmean(errors) >= baseline:
                raise ValueError(f"{method} failed to improve on the training mean for {name}")
            print(f"{method:14} {fmean(errors):.6f}  "
                  f"seed range [{min(errors):.6f}, {max(errors):.6f}]")


if __name__ == "__main__":
    run()
