"""Two-column regression, contaminated measurements and a stream with a jump."""

from itertools import combinations
from math import atan2, cos, fsum, sin, sqrt
from statistics import fmean

from algebra import dot, near, rejects, require


def qr(x, y, weights=None):
    """Weighted QR of [1,x] with a second orthogonalization pass."""
    weights = weights if weights is not None else [1.0]*len(x)
    require(len(x) == len(y) == len(weights) >= 2 and all(w > 0 for w in weights),
            "invalid rows or weights")
    a = list(map(sqrt, weights))
    b = [u*v for u, v in zip(x, a)]
    target = [u*v for u, v in zip(y, a)]
    r11 = sqrt(dot(a, a))
    q1 = [u/r11 for u in a]
    r12 = 0.0
    for _ in range(2):
        projection = dot(q1, b)
        r12 += projection
        b = [v-projection*u for u, v in zip(q1, b)]
    r22 = sqrt(dot(b, b))
    require(r22 > 1e-14*max(1, abs(r12)), "rank-deficient design")
    q2 = [v/r22 for v in b]
    slope = dot(q2, target) / r22
    return (dot(q1, target) - r12*slope)/r11, slope


def svd(x, y):
    """Fit via one Jacobi rotation of a translated, scaled two-column design."""
    require(len(x) == len(y) > 0, "invalid design")
    origin = x[0]
    shifted = [u-origin for u in x]
    scale = max(map(abs, shifted))
    if scale == 0:
        # Rank one. In the original coordinates the minimum-norm coefficients
        # are parallel to (1, origin), with fitted value equal to mean(y).
        intercept = fmean(y)/(1+origin*origin)
        return [intercept, origin*intercept]
    x = [v/scale for v in shifted]
    a = [1.0]*len(x)
    theta = atan2(2*dot(a, x), dot(a, a)-dot(x, x)) / 2
    c, s = cos(theta), sin(theta)
    # The rotated columns are the scaled left singular vectors.
    columns = [(c, s), (-s, c)]
    result = [0.0, 0.0]
    largest = sqrt(len(x) + dot(x, x))
    for v in columns:
        col = [v[0] + v[1]*u for u in x]
        sigma = sqrt(dot(col, col))
        require(sigma > 1e-12*largest, "unresolved singular direction after rescaling")
        score = dot([z/sigma for z in col], y)/sigma
        for j in range(2):
            result[j] += v[j]*score
    slope = result[1]/scale
    return [result[0]-origin*slope, slope]


def elastic_net(x, y, l1, l2):
    """One feature, unpenalized intercept, half sum of squares."""
    xm, ym = fmean(x), fmean(y)
    z = [v-xm for v in x]
    r = dot(z, [v-ym for v in y])
    b = (max(r-l1, 0) - max(-r-l1, 0))/(dot(z, z) + l2)
    return ym - b*xm, b


def irls(x, y, delta):
    """Huber M-estimate via iteratively reweighted QR."""
    require(delta > 0, "positive Huber threshold required")
    a, b = qr(x, y)
    for step in range(100):
        weights = [delta/max(delta, abs(v-a-b*u)) for u, v in zip(x, y)]
        new_a, new_b = qr(x, y, weights)
        if abs(new_a-a) + abs(new_b-b) < 1e-11:
            return new_a, new_b, step+1
        a, b = new_a, new_b
    raise ValueError("IRLS failed to converge")


def pinball(residual, tau):
    return max(tau*residual, (tau-1)*residual)


def quantile_regression(x, y, tau):
    """A convex piecewise-linear objective attains a minimum at a vertex."""
    require(0 < tau < 1 and len(set(x)) >= 2, "invalid quantile or constant input")
    lines = []
    for i, j in combinations(range(len(x)), 2):
        if x[i] != x[j]:
            b = (y[j]-y[i]) / (x[j]-x[i])
            lines.append((y[i]-b*x[i], b))
    return min(lines, key=lambda p: fsum(pinball(v-p[0]-p[1]*u, tau)
                                         for u, v in zip(x, y)))


def stream(x, y, forgetting, rate):
    """Predict before reading the target. Both filters estimate a slope through zero."""
    require(len(x) == len(y) > 0 and 0 < forgetting <= 1 and rate > 0, "invalid stream")
    rls = lms = 0.0
    p = 1.0
    errors = []
    for u, v in zip(x, y):
        er, el = v-rls*u, v-lms*u
        errors.append((abs(er), abs(el)))
        gain = p*u / (forgetting + u*u*p)
        rls += gain * er
        p = (1-gain*u)*p / forgetting
        lms += rate*u*el
    return rls, lms, errors


def study(train, test):
    x = [p[2] for p, _, _ in train]
    y = [p[3] for p, _, _ in train]
    least = qr(x, y)
    singular = svd(x, y)
    for a, b in zip(least, singular):
        near(a, b)
    flat = [2.0] * 4
    rejects(qr, flat, [1, 2, 3, 4])
    minimum_norm = svd(flat, [1, 2, 3, 4])
    for a, b in zip(minimum_norm, (0.5, 1.0)):
        near(a, b)  # Moore-Penrose solution, not an arbitrary point on a line.
    for offset in (-1e7, 1e7):
        shifted = [offset+i for i in range(9)]
        target = [2*i+1 for i in range(9)]
        for fit in (qr, svd):
            a, b = fit(shifted, target)
            near(b, 2, 1e-7)
            require(max(abs(a+b*u-v) for u, v in zip(shifted, target)) < 1e-6,
                    "translation changed the fit")
    penalty = elastic_net(x, y, 0.2, 1.0)
    a, b = penalty
    near(dot(x, [a+b*u-v for u, v in zip(x, y)]) + 0.2 + b, 0)
    near(elastic_net(x, y, 1e6, 1)[1], 0)
    # Calibration points with one deliberately extreme sensor reading.
    u = list(range(-5, 6))
    v = [1+2*i for i in u]
    v[-1] += 50
    ha, hb, steps = irls(u, v, 1.0)
    residual = [w-ha-hb*t for t, w in zip(u, v)]
    clipped = [max(-1, min(1, z)) for z in residual]
    near(fsum(clipped), 0)
    near(dot(u, clipped), 0)
    require(abs(hb-2) < abs(qr(u, v)[1]-2), "no robust gain")
    rejects(irls, x, y, 0.0)
    for actual, want in zip(quantile_regression(u, v, 0.5), (1, 2)):
        near(actual, want)
    near(quantile_regression([-1, 0, 1, -1, 0, 1], [2]*3+[8]*3, 0.75)[0], 8)
    rejects(quantile_regression, x, y, 1)
    xs = [1, -1] * 40
    ys = [(2 if i < 40 else -1)*z for i, z in enumerate(xs)]
    wr, wl, errors = stream(xs, ys, 0.85, 0.2)
    weights = [0.85**i for i in reversed(range(80))]
    near(wr, fsum(w*z*t for w, z, t in zip(weights, xs, ys))/(0.85**80+fsum(weights)))
    near(wl, -1+(1+2*(1-0.8**40))*0.8**40)
    rejects(stream, xs, ys, 0, 0.2)
    tail = [fmean(col) for col in zip(*errors[-10:])]
    require(max(tail) < 0.02, "filters did not track change")

    def mae(pair):
        return fmean(abs(p[3]-pair[0]-p[2]*pair[1]) for p, _, _ in test)

    return {"qr": {"held_out_mae_cm": mae(least), "mean_baseline_cm": mae((fmean(y), 0))},
            "svd": {"held_out_mae_cm": mae(singular), "minimum_norm_slope": minimum_norm[1]},
            "elastic_net": {"held_out_mae_cm": mae(penalty), "slope": b},
            "irls": {"steps": steps, "max_abs_score": max(abs(fsum(clipped)), abs(dot(u, clipped)))},
            "quantile_regression": {"median_slope": quantile_regression(u, v, 0.5)[1]},
            "rls": {"final_slope": wr, "last_ten_mae": tail[0]},
            "lms": {"final_slope": wl, "last_ten_mae": tail[1]},
            "robust_regression": {"huber_slope": hb, "ols_slope": qr(u, v)[1], "clean_slope": 2}}
