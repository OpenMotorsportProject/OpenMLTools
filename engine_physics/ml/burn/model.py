"""Small dense kernel fits. All inputs must already be on their declared scales."""
import math
from operator import mul


def dot(x, y):
    return math.fsum(a*b for a, b in zip(x, y, strict=True))


def gaussian(x, y):
    return math.exp(-0.5*math.fsum((a-b)**2 for a, b in zip(x, y, strict=True)))


def factor(matrix):
    """Cholesky factor of a symmetric positive definite Gram matrix."""
    lower = []
    for i, row in enumerate(matrix):
        v = []
        for j, other in enumerate(lower):
            # v has length j. Only the first j entries of row j enter this dot product.
            v.append((row[j] - math.fsum(map(mul, v, other))) / other[j])
        diagonal = row[i] - dot(v, v)
        if not math.isfinite(diagonal) or diagonal <= 0:
            raise ValueError("nonpositive Cholesky pivot")
        lower.append(v + [math.sqrt(diagonal)])
    return lower


def solve(lower, rhs):
    """Solve L Lᵀ a = rhs using the same factor for every output."""
    a = []
    for row, value in zip(lower, rhs, strict=True):
        a.append((value - dot(a, row[:-1])) / row[-1])
    for i in reversed(range(len(lower))):
        correction = math.fsum(lower[j][i]*a[j] for j in range(i+1, len(a)))
        a[i] = (a[i] - correction) / lower[i][i]
    return a


def fit(x, targets, ridge, *, network=False):
    """Fit either a finite Gaussian radial-basis network or independent GPs."""
    if not x or len(x) != len(targets) or not targets[0] or not ridge > 0:
        raise ValueError("supply inputs, outputs and a positive diagonal correction")
    if not all(math.isfinite(z) for rows in (x, targets) for row in rows for z in row):
        raise ValueError("need finite training data")
    features = [tuple(gaussian(row, center) for center in x) for row in x]
    gram = ([[dot(a, b) for b in features] for a in features] if network else
            [list(a) for a in features])
    for i, row in enumerate(gram):
        row[i] += ridge
    lower = factor(gram)
    parameters = []
    for column in zip(*targets, strict=True):
        mean = math.fsum(column) / len(column)
        coeff = solve(lower, [y-mean for y in column])
        if network:
            coeff = [dot(col, coeff) for col in zip(*features, strict=True)]
        parameters.append((mean, coeff))

    def predict(query):
        if not all(map(math.isfinite, query)):
            raise ValueError("need finite query")
        hidden = [gaussian(query, center) for center in x]
        return tuple(mean + dot(hidden, a) for mean, a in parameters)
    return predict
