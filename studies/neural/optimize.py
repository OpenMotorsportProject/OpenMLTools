"""Matched update budgets on a regression with known minimizer."""

from dataclasses import dataclass
from math import cos, log, sin, sqrt
from attention import require


@dataclass(frozen=True)
class Dual:
    """Primal and tangent for a forward-mode derivative."""
    value: float
    tangent: float

    def __add__(self, other):
        return Dual(self.value + other.value, self.tangent + other.tangent)

    def __mul__(self, other):
        return Dual(self.value * other.value,
                    self.tangent * other.value + self.value * other.tangent)

    def log(self):
        return Dual(log(self.value), self.tangent/self.value)

    def sin(self):
        return Dual(sin(self.value), self.tangent*cos(self.value))


def published_trace():
    """Baydin et al., JMLR 18(153), Table 2. Differentiate in the first input."""
    x, y = Dual(2, 1), Dual(5, 0)
    out = x.log() + x*y + Dual(-1, 0)*y.sin()
    require(abs(out.value-11.652) < 0.0005 and out.tangent == 5.5, "Baydin Table 2")

    def objective(a):
        return log(a) + a*5 - sin(5)

    h = 1e-5
    finite = (objective(2+h)-objective(2-h))/(2*h)
    require(abs(finite-out.tangent) < 1e-8, "Baydin central difference")
    return {"value": round(out.value, 9), "tangent": out.tangent, "central": round(finite, 8)}


def derivative(x, y, w):
    def loss(q):
        return 0.5 * (q*x - y)**2
    h = 1/1024
    finite = (loss(w+h) - loss(w-h)) / (2*h)
    difference = Dual(w, 1) * Dual(x, 0) + Dual(-y, 0)
    dual = Dual(0.5, 0) * difference * difference
    return finite, dual.tangent


METHODS = ("sgd", "momentum", "adagrad", "rmsprop", "adam", "scheduled", "clipped")


def trajectory(method, start, gradients):
    """Each yielded item is the new parameter after one minibatch."""
    w, first, second = start, 0.0, 0.0
    for t, gradient in enumerate(gradients, 1):
        g = gradient(w)
        rate = 0.1
        if method == "momentum":
            first = 0.9*first + g
            g = first
        elif method == "adagrad":
            second += g*g
            g /= sqrt(second) + 1e-8
        elif method == "rmsprop":
            second = 0.9*second + 0.1*g*g
            g /= sqrt(second) + 1e-8
        elif method == "adam":
            first = 0.9*first + 0.1*g
            second = 0.99*second + 0.01*g*g
            g = (first/(1-0.9**t)) / (sqrt(second/(1-0.99**t)) + 1e-8)
        elif method == "scheduled":
            rate /= t
        elif method == "clipped":
            g = min(1, max(-1, g))
        elif method != "sgd":
            raise ValueError("unknown optimizer")
        w -= rate*g
        yield w


def probes(x, y, z):
    grads = [lambda w: x, lambda w: y]
    methods = {name: list(trajectory(name, z, grads))[-1] for name in METHODS[1:]}
    return ((x+y)/2, *methods.values(), *derivative(x, y, z))


def experiment():
    # The fitted slope should approach 3/4. Withhold all half-unit features.
    train = [(-2, -1.5), (-1, -0.75), (1, 0.75), (2, 1.5)]
    test = [(-1.5, -1.125), (-0.5, -0.375), (0.5, 0.375), (1.5, 1.125)]

    def batch(samples):
        def grad(w):
            slopes = []
            for x, y in samples:
                finite, dual = derivative(x, y, w)
                exact = (x*w-y)*x
                require(abs(finite-exact) < 1e-9 and abs(dual-exact) < 1e-12, "derivatives")
                slopes.append(dual)
            return sum(slopes) / len(slopes)
        return grad

    def mse(w):
        return sum((x*w-y)**2 for x, y in test) / len(test)

    # Two batches with different curvature to expose stale state.
    steps = [batch(train[1:3]), batch(train[::3])] * 24
    result = {}
    for method in METHODS:
        path = list(trajectory(method, -0.5, steps))
        require(len(path) == 48, "step count")
        result[method] = {"weight": round(path[-1], 9), "test_mse": round(mse(path[-1]), 10)}
    require(abs(result["sgd"]["weight"] - (0.75 - 1.25*(0.9*0.6)**24)) < 1e-8,
            "closed-form SGD")
    require(all(list(trajectory(m, 0.75, steps))[-1] == 0.75 for m in METHODS),
            "stationary point moved")
    require(abs(list(trajectory("clipped", 0, [lambda w: -100]))[0] - 0.1) < 1e-12,
            "clip negative outlier")
    return {"updates": len(steps), "batch_size": 2, "untrained_mse": mse(-0.5), "fits": result,
            "baydin_table_2": published_trace()}
