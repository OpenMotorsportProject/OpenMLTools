"""Neural blocks and a two-input, three-hidden-unit regression experiment."""

from math import exp, sqrt, tanh
from random import Random
from attention import require


def sigmoid(x):
    return 1/(1+exp(-x))


def cells(x, y, z):
    """One GRU and one LSTM step from (input, hidden, cell)."""
    update, reset = sigmoid(x+y), sigmoid(x-y)
    gru = update*y + (1-update)*tanh(x + reset*y)
    forget, write, read = sigmoid(y), sigmoid(x), sigmoid(x+y)
    cell = forget*z + write*tanh(x-y)
    return gru, read*tanh(cell)


def normalized(values):
    mean = sum(values)/len(values)
    var = sum((x-mean)**2 for x in values)/len(values)
    return [(v-mean)/sqrt(var + 1e-5) for v in values]


def depthwise(channels, filters):
    return [sum(x*w for x, w in zip(channel, kernel))
            for channel, kernel in zip(channels, filters)]


def temporal(samples, t):
    return sum(w*samples[t-k] for k, w in enumerate((1, -0.5, 0.25)) if k <= t)


def message(node, features, edges):
    neighbors = [features[src] for src, dst in edges if dst == node]
    return node_update(features[node], neighbors)


def node_update(current, neighbors):
    return tanh(current + sum(neighbors)/max(1, len(neighbors)))


def inverted_dropout(value, keep):
    return value*2 if keep else 0.0


def probes(x, y, z):
    # Update the input weight z for a single tanh hidden unit with unit readout.
    h = tanh(x*z)
    next_w = z - 0.1*(h-y)*(1-h*h)*x
    channels = depthwise([[x, y], [y, z]], [[1, -1], [2, 1]])
    encoded = (x+y)/2
    reconstruction = ((x-encoded)**2 + (y-encoded)**2) / 2
    return (next_w, normalized([x, y, z])[-1], inverted_dropout(x, y > 0),
            x + tanh(y*x + z), *channels, temporal([x, y, z], 2),
            *cells(x, y, z), reconstruction, message(1, [x, y, z], [(0, 1), (2, 1)]))


def session(index):
    """Synthetic sensor windows, one continuous recording per session."""
    from math import sin
    x = [sin(i*0.55 + index*0.8) + 0.1*index for i in range(34)]
    return [(x[t-1], x[t], tanh(0.9*x[t] - 0.6*x[t-1])) for t in range(1, 33)]


def network(weights, x, y, target):
    """Three tanh units with independent readout coefficients and no biases."""
    hidden = [tanh(a*x+b*y) for a, b, _ in weights]
    prediction = sum(h*v for h, (_, _, v) in zip(hidden, weights))
    error = prediction - target
    grad = []
    for h, (_, _, v) in zip(hidden, weights):
        common = error*v*(1-h*h)
        grad.append((common*x, common*y, error*h))
    return prediction, grad


def experiment():
    train = session(0) + session(1) + session(2)
    test = session(3)
    rng = Random(3)
    weights = [[rng.uniform(-0.3, 0.3) for _ in range(3)] for _ in range(3)]
    x, y, target = train[0]
    _, grad = network(weights, x, y, target)
    for i in range(3):
        for j in range(3):
            old = weights[i][j]
            losses = []
            for delta in [-1e-5, 1e-5]:
                weights[i][j] = old + delta
                p, _ = network(weights, x, y, target)
                losses.append((p-target)**2/2)
            weights[i][j] = old
            require(abs((losses[1]-losses[0])/2e-5 - grad[i][j]) < 1e-8, "MLP gradient")

    def mse(predict):
        return round(sum((predict(x, y)-z)**2 for x, y, z in test) / len(test), 9)

    def predict(x, y):
        return network(weights, x, y, 0)[0]

    before = mse(predict)
    for _ in range(80):
        for row in train:
            _, grad = network(weights, *row)
            weights = [[v - 0.025*g for v, g in zip(unit, update)]
                       for unit, update in zip(weights, grad)]

    # Controls chosen to distinguish each operation from a plausible shortcut.
    require(normalized([3, 3, 3]) == [0, 0, 0], "constant signal")
    require(sum(inverted_dropout(3, k) for k in [False, True])/2 == 3, "dropout mean")
    require(cells(0, 0, 0) == (0, 0), "zero recurrent state")
    require(depthwise([[1, 2], [0, 0]], [[1, 1], [4, 5]]) == [3, 0], "channel mixing")
    require(temporal([1, 2, 9], 1) == temporal([1, 2, -1], 1) == 1.5, "future leak")
    require(message(1, [1, 0, 3], [(0, 1), (2, 1)]) == tanh(2), "neighbor mean")
    require(mse(predict) < before, "MLP did not learn")
    return {"training_sessions": [0, 1, 2], "test_session": 3, "held_out_windows": len(test),
            "untrained_mse": before, "zero_mse": mse(lambda x, y: 0),
            "persistence_mse": mse(lambda x, y: y), "trained_mse": mse(predict)}
