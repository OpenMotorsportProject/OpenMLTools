"""Partition and novelty tests on a known two-density mixture in one dimension."""

from itertools import combinations
from math import ceil, fsum, log2
from random import Random
from statistics import fmean

from algebra import dot, gaussian, near, rejects, require


def assign(xs, centers):
    return [min(range(len(centers)), key=lambda i: abs(x-centers[i])) for x in xs]


def lloyd(xs, centers):
    """Lloyd iteration with explicit rejection of empty clusters."""
    previous = float("inf")
    for _ in range(100):
        labels = assign(xs, centers)
        groups = [[x for x, j in zip(xs, labels) if i == j] for i in range(len(centers))]
        require(all(groups), "empty cluster")
        updated = list(map(fmean, groups))
        error = fsum((x-updated[j])**2 for x, j in zip(xs, labels))
        require(error <= previous+1e-10, "increasing Lloyd distortion")
        if updated == centers:
            return labels, error
        previous, centers = error, updated
    raise ValueError("Lloyd did not converge")


def kmedoids(xs, k):
    """Exact k-medoids for small n. Enumerate all subsets, then assign by L1 distance."""
    require(1 <= k <= len(set(xs)), "invalid medoid count")
    cost, centers = min((fsum(min(abs(x-c) for c in cs) for x in xs), cs)
                        for cs in combinations(sorted(set(xs)), k))
    return assign(xs, centers), cost


def hierarchical(xs, k):
    require(1 <= k <= len(xs), "invalid cluster count")
    groups = [{i} for i in range(len(xs))]
    heights = []
    while len(groups) > k:
        h, i, j = min((min(abs(xs[a]-xs[b]) for a in groups[i] for b in groups[j]), i, j)
                      for i, j in combinations(range(len(groups)), 2))
        groups[i].update(groups.pop(j))
        heights.append(h)
    return [next(j for j, g in enumerate(groups) if i in g) for i in range(len(xs))], heights


def dbscan(xs, radius, minimum):
    require(radius > 0 and minimum >= 1, "invalid neighborhood")
    neighbors = [[j for j, y in enumerate(xs) if abs(x-y) <= radius] for x in xs]
    labels = [-1]*len(xs)
    group = 0
    for i, near_i in enumerate(neighbors):
        if labels[i] != -1 or len(near_i) < minimum:
            continue
        # A point first seen as noise can be reached from a core point later.
        todo = [i]
        labels[i] = group
        while todo:
            j = todo.pop()
            if len(neighbors[j]) >= minimum:
                for v in neighbors[j]:
                    if labels[v] == -1:
                        labels[v] = group
                        todo.append(v)
        group += 1
    return labels


def correction(n):
    return 2*fsum(1/i for i in range(1, n)) - 2*(n-1)/n


def isolation_forest(xs, count=128):
    """Random splits, full sample, depth cap and expected extra search length."""
    require(len(set(xs)) > 1 and count > 0, "cannot isolate")
    rng = Random(159)

    def tree(data, limit):
        if limit == 0 or min(data) == max(data):
            return lambda x: correction(len(data))
        cut = min(data)+(max(data)-min(data))*rng.random()
        left = tree([v for v in data if v <= cut], limit-1)
        right = tree([v for v in data if v > cut], limit-1)
        return lambda x: 1+(left(x) if x <= cut else right(x))

    forest = [tree(xs, ceil(log2(len(xs)))) for _ in range(count)]
    return [2**(-fmean(t(x) for t in forest)/correction(len(xs))) for x in xs]


def one_class_svm(xs, nu, width):
    """Minimize ½αᵀKα on a capped simplex by pairwise mass transfers."""
    require(0 < nu < 1 and width > 0, "invalid nu or kernel width")
    n = len(xs)
    bound = 1/(nu*n)
    alpha = [1/n]*n
    kernel = [[gaussian(x, y, width) for y in xs] for x in xs]
    gradient = [dot(row, alpha) for row in kernel]
    for _ in range(20000):
        i = max((t for t in range(n) if alpha[t] > 1e-12), key=gradient.__getitem__)
        j = min((t for t in range(n) if alpha[t] < bound-1e-12), key=gradient.__getitem__)
        gap = gradient[i]-gradient[j]
        if gap <= 1e-8:
            break
        step = min(alpha[i], bound-alpha[j], gap/(2-2*kernel[i][j]))
        alpha[i] -= step
        alpha[j] += step
        for t in range(n):
            gradient[t] += step*(kernel[t][j]-kernel[t][i])
    else:
        raise ValueError("one-class solver did not converge")
    near(fsum(alpha), 1)
    require(min(alpha) >= -1e-12 and max(alpha) <= bound+1e-12, "infeasible dual")
    inner = [v for v, a in zip(gradient, alpha) if 1e-12 < a < bound-1e-12]
    require(inner, "intercept needs an interior support vector")
    rho = fmean(inner)

    def score(z):
        return dot(alpha, [gaussian(z, x, width) for x in xs])-rho

    for x, a in zip(xs, alpha):
        if a > 1e-12:
            require(score(x) <= 1e-7, "mass on positive margin")
        if a < bound-1e-12:
            require(score(x) >= -1e-7, "free capacity on negative margin")
    return score, gap


def lof(xs, k):
    """Tie-inclusive k-neighborhoods. Exclude self but include equal-valued peers."""
    require(0 < k < len(xs), "invalid neighbor count")
    d = [[abs(x-y) for y in xs] for x in xs]
    radii = [sorted(row)[k] for row in d]
    neighbors = [[j for j, v in enumerate(row) if j != i and v <= radii[i]]
                 for i, row in enumerate(d)]
    reach = [fmean(max(radii[j], d[i][j]) for j in group) for i, group in enumerate(neighbors)]
    require(min(reach) > 0, "zero reachability")
    return [fmean(reach[i]/reach[j] for j in group) for i, group in enumerate(neighbors)]


def study(train, test):
    # Two groups of nine, unit spacing ratio 1:3. Include both endpoints in each.
    xs = [i/8 for i in range(-4, 5)] + [8+3*i/8 for i in range(-4, 5)]
    truth = [0]*9 + [1]*9
    labels, sse = lloyd(xs, [-0.5, 0.5])
    medoids, cost = kmedoids(xs, 2)
    single, heights = hierarchical(xs, 2)
    noisy = xs+[25]
    density = dbscan(noisy, 0.4, 3)

    def pairs(labels):
        return sum((labels[i] == labels[j]) == (truth[i] == truth[j])
                   for i, j in combinations(range(len(truth)), 2))

    for partition in (labels, medoids, single, density[:-1]):
        require(pairs(partition) == 153, "incorrect grouping")
    near(sse, sum((x-8*c)**2 for x, c in zip(xs, truth)))
    near(cost, sum(abs(x-8*c) for x, c in zip(xs, truth)))
    near(max(heights), 0.375)
    require(heights == sorted(heights), "inverted merges")
    narrow = dbscan(noisy, 0.2, 3)
    require(density.count(-1) == 1 and density[-1] == -1 and narrow.count(-1) == 10,
            "expected sparse cluster loss")
    rejects(lloyd, xs, [8, 8])
    rejects(kmedoids, xs, 0)
    rejects(hierarchical, xs, 0)
    rejects(dbscan, xs, -1, 3)
    rejects(isolation_forest, [1, 1])
    rejects(lof, noisy, len(noisy))
    rejects(lof, [1, 1, 1], 2)
    rejects(one_class_svm, xs, 0, 0.5)
    near(correction(2), 1)
    for value in lof([0, 2, 4], 1):
        near(value, 1)
    svm, gap = one_class_svm(xs, 0.2, 1.2)
    require(svm(25) < 0 < min(svm(8.15), svm(0.1)), "unexpected SVM support")
    # Independent closed form for equal mass on symmetric training points.
    symmetric, _ = one_class_svm([-1, 1], 0.5, 1)
    near(symmetric(0), gaussian(0, 1)-(1+gaussian(-1, 1))/2)
    results = {
        "lloyd": {"pairs_correct": pairs(labels), "sse": sse,
                  "one_center_sse": sum((x-fmean(xs))**2 for x in xs)},
        "kmedoids": {"pairs_correct": pairs(medoids), "l1": cost, "one_medoid_l1": kmedoids(xs, 1)[1]},
        "hierarchical": {"pairs_correct": pairs(single), "max_merge": max(heights)},
        "dbscan": {"pairs_correct": pairs(density[:-1]), "noise": density.count(-1),
                   "narrow_radius_noise": narrow.count(-1)},
        "one_class_svm": {"outlier_score": svm(25), "inlier_score": svm(8.15), "dual_gap": gap},
    }
    for name, values in (("isolation_forest", isolation_forest(noisy)), ("lof", lof(noisy, 3))):
        require(values[-1] > max(values[:-1]), "missed outlier")
        results[name] = {"outlier_score": values[-1], "max_group_score": max(values[:-1])}
    return results
