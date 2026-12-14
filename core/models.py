"""Three-observation examples. See README.md for parameters and scope."""

from math import exp, log, sqrt, tanh


def positive(value):
    return float(value > 0)


def evaluate(x, y, z):
    total = x + y + z
    dot = x - 2*y + z
    energy = x*x + y*y + z*z
    mean = total / 3
    variance = ((x-mean)*(x-mean) + (y-mean)*(y-mean) + (z-mean)*(z-mean)) / 3
    low = min(x, min(y, z))
    high = max(x, max(y, z))
    median = total - low - high
    minmax = (z-low) / (high-low) if high > low else 0
    standard = (z-mean) / sqrt(variance) if variance > 0 else 0
    ema = ((x+y) / 2 + z) / 2

    mae = (abs(x) + abs(y) + abs(z)) / 3
    rmse = sqrt(energy / 3)
    huber = z*z / 2 if abs(z) <= 1 else abs(z) - 0.5
    hinge = max(0, 1-z)
    relu = max(0, z)
    sigmoid = 1 / (1 + exp(-z))
    softmax = exp(z-high) / (exp(x-high) + exp(y-high) + exp(z-high))
    cross_entropy = (high-z) + log(exp(x-high) + exp(y-high) + exp(z-high))

    ols = (z-x) / 2
    ridge = (z-x) / 3
    lasso = (max(0, z-x-1) - max(0, x-z-1)) / 2
    gradient_step = x - 0.125*(x*y-z)*y
    hinge_step = x + 0.125*y if x*y < 1 else x
    perceptron = x+y if x*y <= 0 else x

    logistic = 1 / (1 + exp(-(x - 2*y + 1)))
    centroid = 1 if 3*x - 2*y + 1 > 0 else 0
    rbf = exp(-0.5*((x-y)*(x-y) + (y-z)*(y-z)))
    knn = 0 if abs(x+2) <= abs(x-1) else 1
    naive_bayes = 1 / (1 + exp(-(2*x + 2*y)))
    kernel_svm = exp(-0.5*(x-1)*(x-1)) - exp(-0.5*(x+1)*(x+1))
    pca = (x+y) / sqrt(2)

    stump = 1 if x > 0 else 0
    tree = positive(y) if x > 0 else positive(z)
    forest = positive(stump + positive(y) + positive(z) - 1)
    boost = positive(2*stump + positive(y) + positive(z) - 2)
    kmeans = (-2+x) / 2 if x <= 0 else -2

    neuron = max(0, x - 2*y + 1)
    mlp = max(0, x-y) + max(0, y-x)
    convolution = (x + 2*y + z) / 4
    rnn = tanh(z + 0.5*tanh(y + 0.5*tanh(x)))
    attention = (x*exp(x-high) + y*exp(y-high) + z*exp(z-high)) / (exp(x-high) + exp(y-high) + exp(z-high))

    return {
        "total": total,
        "dot": dot,
        "energy": energy,
        "mean": mean,
        "variance": variance,
        "low": low,
        "high": high,
        "median": median,
        "minmax": minmax,
        "standard": standard,
        "ema": ema,
        "mae": mae,
        "rmse": rmse,
        "huber": huber,
        "hinge": hinge,
        "relu": relu,
        "sigmoid": sigmoid,
        "softmax": softmax,
        "cross_entropy": cross_entropy,
        "ols": ols,
        "ridge": ridge,
        "lasso": lasso,
        "gradient_step": gradient_step,
        "hinge_step": hinge_step,
        "perceptron": perceptron,
        "logistic": logistic,
        "centroid": centroid,
        "rbf": rbf,
        "knn": knn,
        "naive_bayes": naive_bayes,
        "kernel_svm": kernel_svm,
        "pca": pca,
        "stump": stump,
        "tree": tree,
        "forest": forest,
        "boost": boost,
        "kmeans": kmeans,
        "neuron": neuron,
        "mlp": mlp,
        "convolution": convolution,
        "rnn": rnn,
        "attention": attention,
    }


if __name__ == "__main__":
    import sys
    for line in sys.stdin:
        print(*evaluate(*map(float, line.split())).values())
