"""Alternative calculations for the finite, signed-integer study in README.md."""

from math import copysign, dist, exp, fsum, hypot, log, sqrt, tanh
from statistics import fmean, linear_regression, median, pstdev, pvariance


def reference(x, y, z):
    values = (x, y, z)
    lo, hi = min(values), max(values)
    sd = pstdev(values)
    weights = [exp(v) / fsum(map(exp, values)) for v in values]
    slope = linear_regression([-1, 0, 1], values).slope
    votes = [v > 0 for v in values]
    hidden = 0
    for sample in values:
        hidden = tanh(sample + hidden / 2)

    def probability(log_odds):
        odds = exp(log_odds)
        return odds / (1 + odds)

    # The equal-prior Bayes classifier has two N(±1,I) distributions.
    d0 = (x+1)**2 + (y+1)**2
    d1 = (x-1)**2 + (y-1)**2
    return dict(
        total=fsum(values),
        dot=sum(a*b for a, b in zip(values, [1, -2, 1])),
        energy=sum(v**2 for v in values),
        mean=fmean(values),
        variance=pvariance(values),
        low=lo,
        high=hi,
        median=median(values),
        minmax=(z-lo)/(hi-lo) if hi != lo else 0,
        standard=(z-fmean(values))/sd if sd else 0,
        ema=(x+y+2*z)/4,
        mae=fmean(map(abs, values)),
        rmse=hypot(*values)/sqrt(3),
        huber=0.5*min(1, z*z) + max(0, abs(z)-1),
        hinge=1-z if z < 1 else 0,
        relu=(abs(z)+z)/2,
        sigmoid=probability(z),
        softmax=weights[-1],
        cross_entropy=-log(weights[-1]),
        ols=slope,
        ridge=slope*2/3,
        lasso=copysign(max(abs(slope)-0.5, 0), slope),
        gradient_step=x*(1-y*y/8) + y*z/8,
        hinge_step=x + (y/8 if 1-x*y > 0 else 0),
        perceptron=x + y*int(x*y <= 0),
        logistic=probability(1+x-2*y),
        centroid=int((x-2)**2 + (y+3)**2 < (x+4)**2 + (y-1)**2),
        rbf=exp(-dist((x, y), (y, z))**2 / 2),
        knn=int(x > -0.5),
        naive_bayes=probability((d0-d1)/2),
        kernel_svm=fsum(label * exp(-(x-label)**2/2) for label in (-1, 1)),
        pca=fsum(v / sqrt(2) for v in [x, y]),
        stump=int(votes[0]),
        tree=int((votes[0] and votes[1]) or (not votes[0] and votes[2])),
        forest=int(sum(votes) >= 2),
        boost=int(sum([votes[0], *votes]) >= 3),
        kmeans=fmean([-2, x]) if (x+2)**2 <= (x-2)**2 else -2,
        neuron=max(1+x-2*y, 0),
        mlp=abs(x-y),
        convolution=fmean([x, y, y, z]),
        rnn=hidden,
        attention=fsum(v*w for v, w in zip(values, weights)),
    )
