"""Small, full-rank least squares problems and polynomial sensitivities."""

from math import fsum, hypot, isfinite


def dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


def qr_fit(columns, target):
    """Two passes of modified Gram–Schmidt, then triangular back substitution.

    Inputs are columns, not rows. This educational solver expects scaled features.
    Rejects numerically dependent columns instead of choosing a minimum-norm fit.
    """
    y = tuple(target)
    cols = [tuple(c) for c in columns]
    if not 1 <= len(cols) <= len(y) or any(len(c) != len(y) for c in cols):
        raise ValueError("expected a nonempty, tall or square design and matching target")
    if not all(isfinite(v) for c in [*cols, y] for v in c):
        raise ValueError("nonfinite least-squares input")
    basis = []
    r = [[0.0]*len(cols) for _ in cols]
    for j, col in enumerate(cols):
        v = col
        for _ in range(2):
            for i, q in enumerate(basis):
                proj = dot(q, v)
                r[i][j] += proj
                v = [a - proj*b for a, b in zip(v, q)]
        norm = hypot(*v)
        if not isfinite(norm) or norm <= 1e-12*hypot(*col):
            raise ValueError("dependent design columns")
        r[j][j] = norm
        basis.append([a/norm for a in v])
    beta = [dot(q, y) for q in basis]
    for i in reversed(range(len(cols))):
        beta[i] = (beta[i]-dot(r[i][i+1:], beta[i+1:]))/r[i][i]
    if not all(map(isfinite, beta)):
        raise ValueError("nonfinite least-squares fit")
    return tuple(beta)


def polynomial(coefficients, x):
    """Horner evaluation of both value and derivative. Coefficients start at x⁰."""
    if not coefficients or not isfinite(x) or not all(map(isfinite, coefficients)):
        raise ValueError("expected finite point and coefficients")
    value = slope = 0.0
    for b in reversed(coefficients):
        slope = slope*x + value
        value = value*x + b
    return value, slope


def check():
    # A fourth observation adds a residual orthogonal to the quadratic design.
    x = (-1, 0, 1, 2)
    cols = [[u**d for u in x] for d in range(3)]
    y = [2-3*u+u*u+e for u, e in zip(x, (-1, 3, -3, 1))]
    b = qr_fit(cols, y)
    if max(abs(v-w) for v,w in zip(b, (2, -3, 1), strict=True)) > 1e-12:
        raise ValueError("quadratic fit with orthogonal residual")
    for u in x:
        value, slope = polynomial(b, u)
        if abs(value-(u-1)*(u-2)) > 1e-12 or abs(slope-(2*u-3)) > 1e-12:
            raise ValueError("value or derivative failed")
    for bad in ([], [x, x], [x, [1]], [[0]*4], [[1, 2, float('nan'), 4]]):
        try:
            qr_fit(bad, y)
        except ValueError:
            continue
        raise ValueError("invalid design accepted")
    return "QR and derivatives   Orthogonal residual, four slopes and five invalid designs checked"


if __name__ == "__main__":
    print(check())
