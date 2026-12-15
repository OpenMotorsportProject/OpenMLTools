"""Numerical references for the small five-language examples in index.json."""

from statistics import fmean, median

import clusters
import geometry
import linear
import probability
import tree
from algebra import dot, gaussian


def evaluate(x, y, z):
    ys = [x, y, z]
    locations = [-1, 0, 1]
    # Huber reweighting starts with a zero prediction.
    weights = [1/abs(v) if abs(v) > 1 else 1 for v in ys]
    error = z-x*y
    mixture = [(0.5, -1, 1), (0.5, 1, 1)]
    density = probability.mixture_pdf(mixture, x)
    kernel = probability.gaussian_process([x], [y], 0.25, gaussian)
    # Split x off on its own. y and z remain in the right child.
    rows = [((0,), x, 1), ((1,), y, 1), ((1,), z, 1)]
    split_gain = tree.leaf(rows).sse - tree.leaf(rows[1:]).sse
    pruned, _ = tree.prune(tree.cart(rows, 1), 0.5)
    bags = [(x, x, y), (y, y, x), (z, z, y)]
    votes = list(map(tree.sign, ys))
    axis = geometry.unit([3, 4])
    # Fix the eigenvector sign by taking the first anchor at -1.
    kernel_axis = geometry.kernel_pca([-1, 1])
    assigned = clusters.assign(ys, [0, 1])
    left = [v for v, i in zip(ys, assigned) if i == 0]
    svm, _ = clusters.one_class_svm([-1, 1], 0.5, 1)
    densities = [1/(1+abs(t)) for t in ys]
    return {
        "qr": linear.qr(locations, ys)[1],
        "svd": linear.svd([2, 2, 2], ys)[1],
        "elastic_net": linear.elastic_net(locations, ys, 1, 1)[1],
        "irls": dot(weights, ys)/sum(weights),
        "quantile_regression": median(ys),
        "rls": (0.85*y+x*z)/(0.85+x*x),
        "lms": y-0.2*x*(x*y-z),
        "robust_regression": error/max(abs(error), 1),
        "bernoulli_nb": (votes.count(1)+1)/(len(votes)+2),
        "multinomial_nb": (1+abs(x))/sum(1+abs(t) for t in ys),
        "bayesian_regression": z*(x*y)/(1+x**2),
        "gmm": density,
        "em": 0.5*probability.normal(x, 1, 1)/density,
        "gaussian_process": kernel(z)[0],
        "kde": probability.kde([x, y], 1)(z),
        "cart": split_gain,
        "pruning_tree": int(bool(pruned.children)),
        "bagging": fmean(map(fmean, bags)),
        "random_forest": int(sum(votes) > 0),
        "adaboost": dot(votes, [2, 1, 1]),
        "gradient_boosting": x+0.25*fmean([y-x, z-x]),
        "stacking": dot([0.25, 0.75], [x, y]),
        "pca": dot(axis, [x, y]),
        "whitening": dot(axis, [x, y])/2,
        "ica": y*dot([1, 0], [x, y])**3,
        "nmf": dot([abs(x), abs(y)], [1, 2])/dot([1, 2], [1, 2]),
        "sparse_coding": geometry.sparse_coding([x], [[1]], 0.2)[0],
        "kernel_pca": kernel_axis(x)[0],
        "manifold": min(abs(x), sum(map(abs, [y, z]))),
        "lloyd": fmean(left) if left else 0,
        "kmedoids": clusters.kmedoids(ys, 1)[1],
        "hierarchical": min(abs(t-x) for t in [y, z]),
        "dbscan": sum(abs(t-x) <= 1 for t in ys),
        "isolation_forest": 2**(-(1+abs(x))/clusters.correction(4)),
        "one_class_svm": svm(x),
        "lof": fmean(densities[1:])/densities[0],
    }
