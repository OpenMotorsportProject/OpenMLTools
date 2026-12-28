"""Small, seeded RL trainers for bounded offline examples.

Observations are fixed-length tuples scaled to [-1, 1]. The environment
implements reset(random_generator), step(action) -> (state, reward, done)
and exposes finite scalar actions for the discrete methods. Continuous
methods use the entire interval [-1, 1]. Each fit returns a frozen decision
rule without exploration. A training budget cutoff does not imply termination.
"""
from collections import defaultdict, deque
from copy import deepcopy
from math import exp, log, tanh
from random import Random

METHODS = ("sarsa", "dqn", "ppo", "actor_critic", "sac", "td3")
GAMMA = 0.95


def dot(w, x):
    return sum(a*b for a, b in zip(w, x, strict=True))


def add(w, x, scale):
    for i, v in enumerate(x):
        w[i] += scale*v


def best(values):
    return max(range(len(values)), key=values.__getitem__)


def explore(rng, values, t, steps):
    if rng.random() < max(.08, 1 - 1.3*t/steps):
        return rng.randrange(len(values))
    return best(values)


def sarsa(env, rng, steps, state):
    actions = env.actions
    table = defaultdict(lambda: [0.] * len(actions))

    def key(s):
        return tuple(max(0, min(3, int(2*(v+1)))) for v in s)

    q = table[key(state)]
    a = explore(rng, q, 0, steps)
    for t in range(steps):
        nxt, reward, done = env.step(actions[a])
        following = table[key(env.reset(rng) if done else nxt)]
        # Carry this exact sampled behavior action into the next transition.
        b = explore(rng, following, t+1, steps)
        target = reward if done else reward + GAMMA*following[b]
        q[a] += .2*(target - q[a])
        q, a = following, b

    return lambda s: actions[best(table.get(key(s), [-abs(a) for a in actions]))]


def dqn(env, rng, steps, state):
    actions = env.actions
    hidden = [[rng.uniform(-.6, .6) for _ in range(len(state)+1)] for _ in range(10)]
    output = [[0.] * 11 for _ in actions]
    target = deepcopy((hidden, output))
    replay = deque(maxlen=1024)

    def encode(layer, s):
        x = (*s, 1.)
        return [tanh(dot(w, x)) for w in layer] + [1.]

    def values(net, s):
        h = encode(net[0], s)
        return [dot(w, h) for w in net[1]]

    for t in range(steps):
        a = explore(rng, values((hidden, output), state), t, steps)
        nxt, r, done = env.step(actions[a])
        replay.append((state, a, r, nxt, done))
        state = env.reset(rng) if done else nxt
        for s, a, r, nxt, done in rng.sample(replay, min(3, len(replay))):
            y = r if done else r + GAMMA*max(values(target, nxt))
            h = encode(hidden, s)
            delta = .025*max(-1., min(1., y-dot(output[a], h)))
            for i, w in enumerate(hidden):
                add(w, (*s, 1.), delta*output[a][i]*(1-h[i]**2))
            add(output[a], h, delta)
        if (t+1) % 80 == 0:
            target = deepcopy((hidden, output))
    return lambda s: actions[best(values((hidden, output), s))]


def features(s):
    return (*s, *(u*v for i, u in enumerate(s) for v in s[i:]), 1.)


def categorical(env, rng, steps, state, ppo):
    actions = env.actions
    critic = [0.] * len(features(state))
    actor = [critic.copy() for _ in actions]

    def probabilities(x):
        logits = [dot(w, x) for w in actor]
        peak = max(logits)
        weights = [exp(z-peak) for z in logits]
        total = sum(weights)
        return [v/total for v in weights]

    batch = []
    for t in range(steps):
        x = features(state)
        p = probabilities(x)
        a = rng.choices(range(len(actions)), p)[0]
        nxt, reward, done = env.step(actions[a])
        y = reward if done else reward + GAMMA*dot(critic, features(nxt))
        batch.append((x, a, p[a], y, y-dot(critic, x)))
        state = env.reset(rng) if done else nxt
        if ppo and len(batch) < 32 and t+1 < steps:
            continue
        # PPO reuses frozen one-step advantages and behavior probabilities.
        # Online actor-critic takes one update per transition.
        for _ in range(4 if ppo else 1):
            rng.shuffle(batch)
            for x, a, old, y, adv in batch:
                add(critic, x, .04*(y-dot(critic, x)))
                p = probabilities(x)
                ratio = p[a]/old
                if ppo and ((adv > 0 and ratio > 1.2) or (adv < 0 and ratio < .8)):
                    continue
                rate = (.12 if ppo else .25)*ratio*adv
                for j, w in enumerate(actor):
                    add(w, x, rate*((j == a)-p[j]))
        batch.clear()
    return lambda s: actions[best(probabilities(features(s)))]


def bounded(x):
    return max(-1., min(1., x))


def continuous(env, rng, steps, state, soft):
    # Linear in the parameters, quadratic in the state and scalar action.
    # This gives the actor an analytic action derivative of each critic.
    actor = [0.] * len(features(state))
    target_actor = actor.copy()
    critics = [[rng.uniform(-.1, .1) for _ in features((*state, 0.))] for _ in range(2)]
    targets = deepcopy(critics)
    replay = deque(maxlen=1024)
    log_std = -.7
    alpha = .03

    def sample(x):
        noise = rng.gauss(0., 1.)
        offset = exp(log_std)*noise
        a = tanh(dot(actor, x)+offset)
        # Change of variables for the tanh-squashed Gaussian.
        logp = -.5*(noise**2 + log(2*3.141592653589793)) - log_std - log(max(1e-12, 1-a*a))
        return a, logp, offset

    def polyak(target, source):
        for i, value in enumerate(source):
            target[i] += .02*(value-target[i])

    for t in range(steps):
        x = features(state)
        if t < min(128, steps//4):
            a = rng.uniform(-1., 1.)
        elif soft:
            a = sample(x)[0]
        else:
            a = bounded(tanh(dot(actor, x))+rng.gauss(0., .18))
        nxt, reward, done = env.step(a)
        replay.append((state, a, reward, nxt, done))
        state = env.reset(rng) if done else nxt
        s, a, y, nxt, done = rng.choice(replay)
        if not done:
            x = features(nxt)
            if soft:
                b, logp, _ = sample(x)
            else:
                noise = max(-.5, min(.5, rng.gauss(0., .2)))
                b = bounded(tanh(dot(target_actor, x))+noise)
                logp = 0.
            z = features((*nxt, b))
            y += GAMMA*(min(dot(w, z) for w in targets)-alpha*logp)
        z = features((*s, a))
        for w in critics:
            add(w, z, .05*(y-dot(w, z)))

        if not soft and (t+1) % 2:
            continue
        x = features(s)
        if soft:
            a, _, offset = sample(x)
            w = min(critics, key=lambda c: dot(c, features((*s, a))))
        else:
            a = tanh(dot(actor, x))
            w = critics[0]
        # Q(s,a) = constant + slope*a + curvature*a².
        plus = dot(w, features((*s, 1.)))
        minus = dot(w, features((*s, -1.)))
        dq = .5*(plus-minus) + 2*w[-2]*a
        gradient = dq*(1-a*a)
        if soft:
            gradient -= 2*alpha*a
            log_std = max(-4., min(0., log_std+.02*(gradient*offset+alpha)))
        add(actor, x, .02*gradient)
        if not soft:
            polyak(target_actor, actor)
        for target, source in zip(targets, critics):
            polyak(target, source)

    return lambda s: tanh(dot(actor, features(s)))


def train(method, env, seed, steps=4096):
    if method not in METHODS or steps <= 0:
        raise ValueError("unknown method or nonpositive transition budget")
    rng = Random(seed)
    args = env, rng, steps, env.reset(rng)
    if method == "sarsa":
        return sarsa(*args)
    if method == "dqn":
        return dqn(*args)
    if method in ("ppo", "actor_critic"):
        return categorical(*args, ppo=method == "ppo")
    return continuous(*args, soft=method == "sac")
