"""CART and ensembles on the two less separable species. Labels are -1 and +1."""

from dataclasses import dataclass
from math import exp, fsum, log
from random import Random
from statistics import fmean

from algebra import dot, near, rejects, require


def sign(score):
    return 1 if score > 0 else -1


@dataclass
class Node:
    mean: float
    sse: float
    feature: int = -1
    cut: float = 0
    children: tuple = ()

    def predict(self, p):
        if not self.children:
            return self.mean
        return self.children[int(p[self.feature] > self.cut)].predict(p)

    def size(self):
        return 1 + sum(child.size() for child in self.children)

    def depth(self):
        return 1 + max((child.depth() for child in self.children), default=-1)


def leaf(rows):
    total = fsum(w for _, _, w in rows)
    mean = fsum(w*y for _, y, w in rows)/total
    return Node(mean, fsum(w*(y-mean)**2 for _, y, w in rows))


def cart(rows, depth, rng=None):
    """Minimize weighted SSE. With ±1 labels this is proportional to Gini."""
    require(rows and depth >= 0 and all(w > 0 for _, _, w in rows), "invalid tree input")
    node = leaf(rows)
    if depth == 0 or node.sse < 1e-12:
        return node
    features = range(len(rows[0][0]))
    if rng is not None:
        features = sorted(rng.sample(features, 2))
    best = node.sse
    pieces = None
    for j in features:
        values = sorted({p[j] for p, _, _ in rows})
        for a, b in zip(values, values[1:]):
            cut = (a+b)/2
            split = ([], [])
            for row in rows:
                split[int(row[0][j] > cut)].append(row)
            cost = sum(leaf(part).sse for part in split)
            if cost < best-1e-12:
                best, pieces = cost, split
                node.feature, node.cut = j, cut
    if pieces:
        node.children = tuple(cart(part, depth-1, rng) for part in pieces)
    return node


def prune(node, alpha):
    """Minimize SSE + alpha per leaf among subtrees by dynamic programming."""
    require(alpha >= 0, "negative pruning cost")
    as_leaf = Node(node.mean, node.sse), node.sse+alpha
    if not node.children:
        return as_leaf
    parts, costs = zip(*(prune(c, alpha) for c in node.children))
    if as_leaf[1] <= sum(costs):
        return as_leaf
    return Node(node.mean, node.sse, node.feature, node.cut, parts), sum(costs)


def bag(rows, subspace):
    rng = Random(324)
    trees = []
    for _ in range(13):
        sample = [rng.choice(rows) for _ in rows]
        require(len(set(sample)) < len(rows), "bootstrap control expected repeated rows")
        trees.append(cart(sample, 4, rng if subspace else None))
    return trees, lambda p: fmean(sign(t.predict(p)) for t in trees)


def adaboost(rows, steps=8):
    weights = [1/len(rows)]*len(rows)
    trees, votes = [], []
    for _ in range(steps):
        model = cart([(p, y, w) for (p, y, _), w in zip(rows, weights)], 1)
        margin = [y*sign(model.predict(p)) for p, y, _ in rows]
        error = fsum(w for v, w in zip(margin, weights) if v < 0)
        if error >= 0.5:
            break
        vote = 0.5*log((1-error)/max(error, 1e-15))
        trees.append(model)
        votes.append(vote)
        if not error:
            break
        scaled = [w*exp(-vote*v) for v, w in zip(margin, weights)]
        weights = [w/fsum(scaled) for w in scaled]
        near(fsum(w for v, w in zip(margin, weights) if v < 0), 0.5)
    require(trees, "no weak learner beats chance")
    return trees, lambda p: dot(votes, [sign(t.predict(p)) for t in trees])


def gradient_boosting(rows):
    # Balanced labels give an initial prediction of zero.
    trees = []
    residuals = [y for _, y, _ in rows]
    for _ in range(8):
        model = cart([(p, r, 1) for (p, _, _), r in zip(rows, residuals)], 2)
        updated = [r-0.25*model.predict(p) for (p, _, _), r in zip(rows, residuals)]
        require(dot(updated, updated) <= dot(residuals, residuals)+1e-10, "loss rose")
        trees.append(model)
        residuals = updated
    return trees, lambda p: 0.25*fsum(t.predict(p) for t in trees)


def stack(training):
    """Fit a convex combiner using strictly out-of-fold predictions."""
    delta, target = [], []
    for fold in range(1, 5):
        fit = [(p, y, 1) for p, y, f in training if f != fold]
        a, b = cart(fit, 1), cart(fit, 4)
        for p, y, f in training:
            if f == fold:
                require(all(p != q for q, _, _ in fit), "inner-fold leakage")
                delta.append(a.predict(p)-b.predict(p))
                target.append(y-b.predict(p))
    require(len(delta) == len(training), "missing cross-fitted row")
    weight = max(0, min(1, dot(delta, target)/dot(delta, delta))) if any(delta) else 0

    def cost(w):
        return fsum((y-w*x)**2 for x, y in zip(delta, target))

    require(cost(weight) <= min(cost(0), cost(1))+1e-10, "bad stack coefficient")
    rows = [(p, y, 1) for p, y, _ in training]
    a, b = cart(rows, 1), cart(rows, 4)
    return [a, b], lambda p: weight*a.predict(p) + (1-weight)*b.predict(p), weight


def study(train, test):
    small = [((i,), y, 1) for i, y in enumerate([-1, -1, 1, 1])]
    ideal = cart(small, 2)
    near(ideal.cut, 1.5)
    near(ideal.predict([1.5]), -1)
    rejects(cart, [], 1)
    rejects(prune, ideal, -1)
    rejects(adaboost, [((1,), -1, 1), ((1,), 1, 1)])
    near(prune(ideal, 4)[1], 8)
    require(prune(ideal, 4)[0].size() == 1, "prune ties should favor smaller tree")

    def binary(data):
        return [(p, -1 if c == 1 else 1, f) for p, c, f in data if c != 0]

    training, heldout = binary(train), binary(test)
    rows = [(p, y, 1) for p, y, _ in training]
    full = cart(rows, 4)
    compact, obj = prune(full, 3)
    near(prune(full, 0)[0].size(), full.size())
    require(1 < compact.size() < full.size() and obj <= full.sse+3, "failed pruning")
    stacked, blend, weight = stack(training)
    methods = {"cart": ([full], full.predict), "pruning_tree": ([compact], compact.predict),
               "bagging": bag(rows, False), "random_forest": bag(rows, True),
               "adaboost": adaboost(rows), "gradient_boosting": gradient_boosting(rows),
               "stacking": (stacked, blend)}
    results = {}
    for name, (trees, score) in methods.items():
        results[name] = {
            "correct": sum(sign(score(p)) == y for p, y, _ in heldout),
            "majority_correct": sum(y == -1 for _, y, _ in heldout),
            "max_depth": max(t.depth() for t in trees),
            "nodes": sum(t.size() for t in trees),
            "packed_node_bytes": 8*sum(t.size() for t in trees),
        }
    results["stacking"]["stump_weight"] = weight
    return results
