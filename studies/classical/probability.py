"""Class probabilities, calibrated regression formulas and continuous densities."""

from math import exp, fsum, log, pi, sqrt
from statistics import fmean, pvariance

from algebra import dot, factor, gaussian, near, rejects, require, solve


def naive(train, bernoulli):
    """Multinomial receives integer millimeters as counts. Bernoulli uses train means."""
    cut = [fmean(axis) for axis in zip(*(p for p, _, _ in train))]

    def features(point):
        return [int(v > t) if bernoulli else round(10*v) for v, t in zip(point, cut)]

    components = []
    for label in range(3):
        group = [features(p) for p, c, _ in train if c == label]
        require(group, "class missing")
        counts = [sum(col) for col in zip(*group)]
        denominator = len(group)+2 if bernoulli else sum(counts)+len(counts)
        probabilities = [(v+1)/denominator for v in counts]
        if not bernoulli:
            near(sum(probabilities), 1)
        components.append((log(len(group)/len(train)), probabilities))

    def predict(point):
        row = features(point)
        scores = []
        for prior, probabilities in components:
            score = prior + fsum(n*log(p) + ((1-n)*log(1-p) if bernoulli else 0)
                                 for n, p in zip(row, probabilities))
            scores.append(score)
        weights = [exp(s-max(scores)) for s in scores]
        return [w/fsum(weights) for w in weights]

    return predict


def bayesian_regression(x, y, noise):
    """Weights N(0,I), observation variance noise, features [1,x]."""
    require(noise > 0, "positive noise variance required")
    precision = [[1+len(x)/noise, fsum(x)/noise],
                 [fsum(x)/noise, 1+dot(x, x)/noise]]
    lower = factor(precision)
    mean = solve(lower, [fsum(y)/noise, dot(x, y)/noise])
    return lambda z: (dot([1, z], mean), noise+dot([1, z], solve(lower, [1, z])))


def gaussian_process(x, y, noise, kernel):
    """Direct dense posterior for a zero-mean process with Gaussian noise."""
    require(noise > 0, "positive noise variance required")
    lower = factor([[kernel(a, b)+noise*(i == j) for j, b in enumerate(x)]
                    for i, a in enumerate(x)])
    weights = solve(lower, y)

    def predict(z):
        k = [kernel(a, z) for a in x]
        return dot(k, weights), noise+kernel(z, z)-dot(k, solve(lower, k))

    return predict


def normal(x, mean, variance):
    return gaussian(x, mean, sqrt(variance)) / sqrt(2*pi*variance)


def mixture_pdf(components, x):
    return fsum(w*normal(x, mu, var) for w, mu, var in components)


def em(x, max_steps=100):
    """Two univariate normals. The variance floor prevents component collapse."""
    require(min(x) != max(x), "mixture needs distinct values")
    params = [(0.5, center, pvariance(x)) for center in (min(x), max(x))]
    history = []
    for step in range(max_steps+1):
        likelihoods = [mixture_pdf(params, v) for v in x]
        history.append(fsum(map(log, likelihoods)))
        if step == max_steps or (step and abs(history[-1]-history[-2]) < 1e-9):
            break
        updated = []
        for weight, mu, var in params:
            responsibilities = [weight*normal(v, mu, var)/p for v, p in zip(x, likelihoods)]
            count = fsum(responsibilities)
            center = dot(responsibilities, x)/count
            variance = dot(responsibilities, [(v-center)**2 for v in x])/count
            updated.append((count/len(x), center, max(variance, 1e-4)))
        params = updated
    return params, history


def kde(x, bandwidth):
    require(bandwidth > 0, "positive bandwidth required")
    return lambda z: fmean(normal(z, v, bandwidth**2) for v in x)


def study(train, test):
    results = {}
    for name, bernoulli in (("bernoulli_nb", True), ("multinomial_nb", False)):
        predictor = naive(train, bernoulli)
        pred = [predictor(p) for p, _, _ in test]
        for row in pred:
            near(sum(row), 1)
            require(all(0 < v < 1 for v in row), "nonprobability")
        correct = sum(row.index(max(row)) == c for row, (_, c, _) in zip(pred, test))
        results[name] = {"correct": correct, "uniform_log_loss": log(3),
                         "log_loss": -fmean(log(row[c]) for row, (_, c, _) in zip(pred, test))}
        rejects(naive, [row for row in train if row[1] != 1], bernoulli)

    x = [p[2] for p, _, _ in train]
    y = [p[3] for p, _, _ in train]
    noise = 0.04
    line = bayesian_regression(x, y, noise)
    linear_gp = gaussian_process(x, y, noise, lambda a, b: 1+a*b)
    rbf_gp = gaussian_process(x, y, noise, gaussian)
    # A linear-kernel GP must match weight-space inference for every query.
    for p, _, _ in test:
        for a, b in zip(line(p[2]), linear_gp(p[2])):
            near(a, b)
    rejects(gaussian_process, x, y, 0.0, gaussian)
    rejects(bayesian_regression, x, y, 0.0)
    near(gaussian_process([1], [2], 1, gaussian)(1)[0], 1)
    for name, predictor in (("bayesian_regression", line), ("gaussian_process", rbf_gp)):
        data = [(p[3], *predictor(p[2])) for p, _, _ in test]
        require(all(var >= noise-1e-10 for _, _, var in data), "variance below noise")
        results[name] = {
            "covered_95": sum(abs(t-mu) <= 1.959963985*sqrt(var) for t, mu, var in data),
            "mae_cm": fmean(abs(t-mu) for t, mu, _ in data),
            "gaussian_nll": -fmean(log(normal(t, mu, var)) for t, mu, var in data),
        }

    params, history = em(x)
    rejects(em, [1, 1])
    near(sum(w for w, _, _ in params), 1)
    near(sum(w*mu for w, mu, _ in params), fmean(x))
    require(all(b >= a-1e-9 for a, b in zip(history, history[1:])), "EM likelihood decreased")
    require(history[-1] > history[0] and abs(history[-1]-history[-2]) < 1e-9, "EM convergence")
    results["em"] = {"iterations": len(history)-1, "train_log_gain": history[-1]-history[0]}
    smoothed = kde(x, 0.25)
    rejects(kde, x, 0)
    near(kde([-1, 1], 0.5)(0), normal(0, 1, 0.25))
    single = (fmean(x), pvariance(x))

    def nll(pdf):
        return -fmean(log(pdf(p[2])) for p, _, _ in test)

    for name, density in (("gmm", lambda z: mixture_pdf(params, z)), ("kde", smoothed)):
        # The bounded quadrature interval covers the Iris range with wide margins.
        near(fsum(density(i/40) for i in range(-200, 601))/40, 1, 1e-7)
        results[name] = {"test_nll": nll(density),
                         "single_normal_nll": nll(lambda z: normal(z, *single))}
    return results
