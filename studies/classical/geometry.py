"""Small dense embeddings and source recovery with explicit reconstruction checks."""

from itertools import product
from math import atan2, cos, fsum, inf, pi, sin, sqrt
from statistics import fmean

from algebra import dot, gaussian, near, rejects, require


def norm(v):
    return sqrt(dot(v, v))


def unit(v):
    length = norm(v)
    require(length > 1e-14, "zero direction")
    return [z/length for z in v]


def pca(points):
    """Analytic eigensystem of a 2×2 population covariance."""
    center = list(map(fmean, zip(*points)))
    centered = [[x-a for x, a in zip(p, center)] for p in points]
    u, v = zip(*centered)
    angle = atan2(2*dot(u, v), dot(u, u)-dot(v, v))/2
    axes = [(cos(angle), sin(angle)), (-sin(angle), cos(angle))]
    sigma = [sqrt(fmean(dot(p, a)**2 for p in centered)) for a in axes]
    return center, axes, sigma


def whiten(points):
    center, axes, sigma = pca(points)
    require(min(sigma) > 1e-10, "singular covariance")
    return [[dot([x-b for x, b in zip(p, center)], a)/s for a, s in zip(axes, sigma)]
            for p in points]


def ica(points):
    """FastICA with cubic nonlinearity. The other direction is orthogonal in 2D."""
    z = whiten(points)
    w = unit([1, 0.3])
    for _ in range(100):
        scores = [dot(w, p) for p in z]
        direction = [fmean(a*s**3 for a, s in zip(col, scores))-3*b
                     for col, b in zip(zip(*z), w)]
        new = unit(direction)
        if 1-abs(dot(w, new)) < 1e-12:
            return [[dot(p, a) for p in z] for a in (new, (-new[1], new[0]))]
        w = new
    raise ValueError("ICA failed to converge")


def nmf(points):
    """Rank-one multiplicative updates with a unit-length basis."""
    require(all(min(row) >= 0 for row in points), "negative factorization input")
    h = unit([1.0]*len(points[0]))
    w = [1.0]*len(points)
    for _ in range(40):
        w = [v*dot(row, h)/(v*dot(h, h)) if v else 0 for v, row in zip(w, points)]
        require(any(w), "zero matrix")
        h = unit([v*dot(col, w)/(v*dot(w, w)) if v else 0 for col, v in zip(zip(*points), h)])
    return h


def sparse_coding(x, atoms, penalty):
    """Coordinate descent on half squared error plus penalty times L1 norm."""
    require(penalty >= 0 and all(dot(a, a) > 0 for a in atoms), "invalid dictionary")
    code = [0.0]*len(atoms)
    residual = list(x)
    for _ in range(200):
        change = 0
        for j, a in enumerate(atoms):
            partial = [r+u*code[j] for r, u in zip(residual, a)]
            z = dot(a, partial)
            updated = (max(0, z-penalty)-max(0, -z-penalty))/dot(a, a)
            change += abs(code[j]-updated)
            code[j] = updated
            residual = [v-u*updated for v, u in zip(partial, a)]
        if change < 1e-11:
            return code
    raise ValueError("sparse coding failed to converge")


def principal(gram):
    """Double center a small symmetric Gram matrix and diagonalize by Jacobi rotations."""
    means = list(map(fmean, gram))
    grand = fmean(means)
    centered = [[a-r-s+grand for a, s in zip(row, means)] for row, r in zip(gram, means)]
    for row in centered:
        near(fsum(row), 0)
    # A single power-iteration seed can be orthogonal to the leading direction.
    n = len(gram)
    a = [row[:] for row in centered]
    basis = [[float(i == j) for j in range(n)] for i in range(n)]
    for _ in range(60):
        done = True
        for p in range(n):
            for q in range(p+1, n):
                if abs(a[p][q]) <= 1e-13:
                    continue
                done = False
                angle = atan2(2*a[p][q], a[p][p]-a[q][q])/2
                c, s = cos(angle), sin(angle)
                for matrix in (a, basis):
                    for row in matrix:
                        x, y = row[p], row[q]
                        row[p], row[q] = c*x+s*y, c*y-s*x
                for j in range(n):
                    x, y = a[p][j], a[q][j]
                    a[p][j], a[q][j] = c*x+s*y, c*y-s*x
        if done:
            j = max(range(n), key=lambda i: a[i][i])
            value = a[j][j]
            require(value > 1e-12, "no positive principal direction")
            v = [row[j] for row in basis]
            # The two-anchor example orients its positive pole toward the last anchor.
            if v[-1] < 0:
                v = [-x for x in v]
            require(norm([dot(row, v)-value*x for row, x in zip(centered, v)]) < 1e-9,
                    "principal residual")
            return value, v, means, grand
    raise ValueError("eigenpair failed to converge")


def kernel_pca(fit):
    """Project a new point and return its centered feature-space squared norm."""
    gram = [[gaussian(x, y) for y in fit] for x in fit]
    value, v, means, grand = principal(gram)

    def embed(z):
        k = [gaussian(x, z) for x in fit]
        mean = fmean(k)
        col = [x-m-mean+grand for x, m in zip(k, means)]
        return dot(v, col)/sqrt(value), 1-2*mean+grand

    near(fsum(embed(x)[0]**2 for x in fit), value)
    return embed


def isomap(points, radius):
    """Radius graph with Euclidean edge lengths, Floyd–Warshall and classical MDS."""
    n = len(points)
    distances = [[norm([x-y for x, y in zip(a, b)]) for b in points] for a in points]
    d = [[u if u <= radius else inf for u in row] for row in distances]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    require(max(map(max, d)) < inf, "disconnected graph")
    value, v, _, _ = principal([[-0.5*u*u for u in row] for row in d])
    return [sqrt(value)*x for x in v], d


def study(train, test):
    fit = [p[2:] for p, _, _ in train]
    held = [p[2:] for p, _, _ in test]
    center, axes, sigma = pca(fit)
    near(sum(s*s for s in sigma), fmean(sum((u-v)**2 for u, v in zip(p, center)) for p in fit))
    require(sigma[0] > sigma[1], "PCA axis order")
    x, y = zip(*whiten(fit))
    near(dot(x, x)/len(x), 1)
    near(dot(y, y)/len(y), 1)
    near(dot(x, y)/len(x), 0)
    rejects(whiten, [(1, 1), (2, 2)])

    def error(point, axis, origin):
        residual = [x-b for x, b in zip(point, origin)]
        return sum((x-dot(residual, axis)*v)**2 for x, v in zip(residual, axis))

    pca_err = fmean(error(p, axes[0], center) for p in held)
    null_err = fmean(error(p, [0, 0], center) for p in held)
    require(pca_err < null_err, "no reconstruction gain")
    # Exactly independent, non-Gaussian sources with all pairs equally frequent.
    sources = list(product((-1, 1), (-2, -1, 0, 1, 2)))
    recovered = ica([(2*a+b, a+3*b) for a, b in sources])
    which = [abs(dot(unit(recovered[0]), unit(source))) for source in zip(*sources)]
    matched = list(zip(*sources))
    if which[1] > which[0]:
        matched.reverse()
    corr = min(abs(dot(unit(a), unit(b))) for a, b in zip(matched, recovered))
    near(corr, 1)
    basis = nmf(fit)
    near(dot(nmf([(1, 2), (3, 6)]), unit([1, 2])), 1)
    rejects(nmf, [(1, -1)])
    atoms = [(1, 0), (0.6, 0.8)]
    rejects(sparse_coding, [0, 1], atoms, -1)
    near(sum(map(abs, sparse_coding([0, 1], atoms, 10))), 0)
    zeroes, squared = 0, []
    for p in held:
        target = [u-v for u, v in zip(p, center)]
        code = sparse_coding(target, atoms, 0.2)
        r = [a-dot(code, col) for a, col in zip(target, zip(*atoms))]
        squared.append(dot(r, r))
        for a, c in zip(atoms, code):
            if c:
                near(dot(r, a), 0.2 if c > 0 else -0.2)
            else:
                zeroes += 1
                require(abs(dot(r, a)) <= 0.2+1e-9, "inactive atom violates optimality")
    for order in ([-1, 1, 1, -1], [-1, 1, -1, 1]):
        project = kernel_pca(order)
        near((project(1)[0]-project(-1)[0])**2, 2-2*gaussian(-1, 1))
    rejects(kernel_pca, [1, 1, 1])
    for order in ([-1, 3, -3, 1], [-3, -1, 1, 3]):
        positions, _ = isomap([(x,) for x in order], 2)
        for i, j in product(range(4), repeat=2):
            near(abs(positions[i]-positions[j]), abs(order[i]-order[j]))
    embed = kernel_pca([p[0] for p in fit[::5]])
    coords = [embed(p[0]) for p in held]
    require(all(q >= s*s-1e-10 for s, q in coords), "negative projection error")
    arc = [(cos(i*pi/8), sin(i*pi/8)) for i in range(9)]
    rejects(isomap, arc, 0.1)
    pos, distances = isomap(arc, 0.4)
    for i, j in product(range(9), repeat=2):
        near(distances[i][j], abs(i-j)*2*sin(pi/16))
        near(abs(pos[i]-pos[j]), distances[i][j])
    return {"pca": {"held_out_squared_cm": pca_err, "mean_baseline": null_err},
            "whitening": {"cross_moment": dot(x, y)/len(x), "first_variance": dot(x, x)/len(x)},
            "ica": {"min_abs_correlation": corr},
            "nmf": {"held_out_squared_cm": fmean(error(p, basis, (0, 0)) for p in held),
                    "equal_axis_baseline": fmean(error(p, unit([1, 1]), (0, 0)) for p in held)},
            "sparse_coding": {"zero_coefficients": zeroes, "held_out_squared_cm": fmean(squared)},
            "kernel_pca": {"feature_error": fmean(q-s*s for s, q in coords),
                           "feature_mean_baseline": fmean(q for s, q in coords)},
            "manifold": {"geodesic_span": abs(pos[-1]-pos[0]), "chord": 2.0}}
