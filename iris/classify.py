"""Three exact classifiers for four integer features and three classes."""

from fractions import Fraction


def fit(training):
    """Keep the examples for neighbors. Compute each class mean once."""
    classes = range(3)
    centers = []
    for label in classes:
        group = [x for x, y in training if y == label]
        centers.append(tuple(Fraction(sum(col), len(group)) for col in zip(*group)))

    def predict(query):
        def distance(point):
            return sum((a - b) ** 2 for a, b in zip(query, point))

        center = min(classes, key=lambda c: distance(centers[c]))
        ranked = sorted(training, key=lambda row: distance(row[0]))
        votes = [y for _, y in ranked[:3]]
        return center, votes[0], max(classes, key=votes.count)

    return predict
