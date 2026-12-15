"""Shared checks and dense linear algebra for deliberately small, finite studies."""

from math import exp, fsum, isclose, sqrt


def require(test, message):
    if not test:
        raise ValueError(message)


def near(got, expected, tol=1e-8):
    require(isclose(got, expected, rel_tol=tol, abs_tol=tol),
            f"got {got}, expected {expected}, tolerance {tol}")


def rejects(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise ValueError(f"{function.__name__} accepted a designated invalid input")


def dot(x, y):
    require(len(x) == len(y), "mismatched vectors")
    return fsum(a*b for a, b in zip(x, y))


def gaussian(x, y, width=1.0):
    return exp(-0.5 * ((x-y) / width)**2)


def factor(matrix):
    """Cholesky factor for a positive-definite symmetric matrix."""
    n = len(matrix)
    lower = [[0.0] * n for _ in matrix]
    for i in range(n):
        for j in range(i+1):
            v = matrix[i][j] - dot(lower[i][:j], lower[j][:j])
            if i == j:
                require(v > 0.0, "matrix must be positive definite")
                lower[i][i] = sqrt(v)
            else:
                lower[i][j] = v / lower[j][j]
    return lower


def solve(lower, b):
    """Solve L Lᵀ x = b by forward and backward substitution."""
    n = len(b)
    x = list(b)
    for i in range(n):
        x[i] = (x[i] - dot(lower[i][:i], x[:i])) / lower[i][i]
    for i in reversed(range(n)):
        x[i] = (x[i] - fsum(lower[j][i]*x[j] for j in range(i+1, n))) / lower[i][i]
    return x
