"""Finite tabular decision problems with independent enumeration."""
from fractions import Fraction as F
from itertools import product
from random import Random

from compression import require

ACTIVE = range(1, 15)
MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))


def step(s, a):
    require(s in ACTIVE and a in range(4), "terminal or invalid action")
    r, c = divmod(s, 4)
    dr, dc = MOVES[a]
    r, c = r+dr, c+dc
    return 4*r+c if 0 <= r < 4 and 0 <= c < 4 else s


def solve(optimal):
    values = [0.0]*16
    for iteration in range(1, 2001):
        new = values[:]
        for s in ACTIVE:
            choices = [-1+values[step(s, a)] for a in range(4)]
            new[s] = max(choices) if optimal else sum(choices)/4
        if max(abs(x-y) for x, y in zip(values, new)) < 1e-12:
            return new, iteration
        values = new
    raise ValueError("value iteration did not converge")


def learn():
    # Off-policy one-step Q-learning with a random behavior policy. Reset at a
    # terminal or after 100 steps. An artificial cutoff never zeros the bootstrap.
    q = [[0.0]*4 for _ in range(16)]
    rng = Random(73)
    for _ in range(1200):
        s = rng.choice(ACTIVE)
        for _ in range(100):
            a = rng.randrange(4)
            dest = step(s, a)
            q[s][a] += 0.5*(-1+max(q[dest])-q[s][a])
            if dest not in ACTIVE:
                break
            s = dest
    return q


def ips(log, policy, propensities):
    require(all(propensities[c][a] > 0 for c, a in enumerate(policy)), "missing support")
    return sum(F(reward, propensities[c][a]) for c, a, reward in log
               if policy[c] == a) / len(log)


def contextual():
    # Each observably different context has a different best arm.
    rewards = ((1, 0), (0, 1), (1, 0))
    means = [[0.0]*2 for _ in rewards]
    counts = [[0]*2 for _ in rewards]
    rng = Random(21)
    for i in range(300):
        c = i % len(rewards)
        a = rng.randrange(2) if rng.random() < .2 else int(means[c][1] > means[c][0])
        counts[c][a] += 1
        means[c][a] += (rewards[c][a]-means[c][a])/counts[c][a]
    learned = tuple(int(m[1] > m[0]) for m in means)
    require(learned == (0, 1, 0), "bandit did not learn the contextual optimum")
    behavior = [(F(3, 4), F(1, 4))]*3
    log = [(c, a, rewards[c][a]) for c in range(3) for a in (0, 0, 0, 1)]
    for policy in product(range(2), repeat=3):
        truth = F(sum(rewards[i][a] for i, a in enumerate(policy)), 3)
        require(ips(log, policy, behavior) == truth, "inverse propensity weighting")
    require(sum(r for _, _, r in log) == 7, "logged mean control")
    try:
        ips(log, learned, [(1, 0)]*3)
    except ValueError:
        return
    raise ValueError("unsupported policy accepted")


def experiment():
    # Sutton and Barto, Example 4.1, Figure 4.1, limiting equiprobable values.
    published = [0, -14, -20, -22, -14, -18, -20, -20,
                 -20, -20, -18, -14, -22, -20, -14, 0]
    random_values, k = solve(False)
    optimal, j = solve(True)
    q = learn()
    for s in ACTIVE:
        d = sum(divmod(s, 4))
        require(abs(random_values[s]-published[s]) < 3e-11, "published random-policy value")
        require(optimal[s] == -min(d, 6-d), "shortest-path control")
        for a in range(4):
            require(abs(q[s][a] - (-1+optimal[step(s, a)])) < 1e-10, "Q error")
    require(all(q[s] == [0]*4 for s in (0, 15)), "terminal bootstrapping")
    contextual()
    print(f"Gridworld matched 14 values after {k} sweeps, shortest paths after {j}, "
          "56 Q values matched. All 8 policies recovered by IPS.")


if __name__ == "__main__":
    experiment()
