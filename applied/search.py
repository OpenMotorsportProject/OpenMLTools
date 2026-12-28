"""Search nine technical titles using the counts in US 4,839,853, Table 2."""

import argparse
from functools import cache
from hashlib import sha256
from itertools import combinations
from math import atan2, cos, fsum, hypot, isfinite, sin


TITLES = ("c1", "c2", "c3", "c4", "c5", "m1", "m2", "m3", "m4")
COUNTS = {
    "human":     "100100000",
    "interface": "101000000",
    "computer":  "110000000",
    "user":      "011010000",
    "system":    "011200000",
    "response":  "010010000",
    "time":      "010010000",
    "EPS":       "001100000",
    "survey":    "010000001",
    "tree":      "000001110",
    "graph":     "000000111",
    "minor":     "000000011",
}
MATRIX = tuple(tuple(map(int, row)) for row in COUNTS.values())
QUERY = "human computer interaction"
Q = tuple(int(term in QUERY.split()) for term in COUNTS)


def _dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


@cache
def _svd():
    """One-sided Jacobi SVD for this fixed matrix. Return (sigma, u, v) triples."""
    cols = list(zip(*MATRIX, strict=True))
    n = len(cols)
    right = [tuple(float(i == j) for i in range(n)) for j in range(n)]
    for _ in range(50):
        changed = False
        for i, j in combinations(range(n), 2):
            a, b = cols[i], cols[j]
            overlap = _dot(a, b)
            if abs(overlap) < 1e-14:
                continue
            changed = True
            angle = atan2(2*overlap, _dot(a, a) - _dot(b, b)) / 2
            c, s = cos(angle), sin(angle)
            # Rotating the columns of Y and I in lockstep gives YV = U S.
            for basis in (cols, right):
                x, y = basis[i], basis[j]
                basis[i] = tuple(c*r + s*t for r, t in zip(x, y))
                basis[j] = tuple(c*t - s*r for r, t in zip(x, y))
        if not changed:
            triples = []
            for col, v in zip(cols, right):
                sigma = hypot(*col)
                if not sigma > 0:
                    raise ValueError("Expected nine nonzero singular values")
                triples.append((sigma, tuple(z/sigma for z in col), v))
            return tuple(sorted(triples, reverse=True))
    raise ValueError("SVD did not converge in 50 sweeps")


def scores(rank, *, scaled=True):
    """Nine document cosines in Table 2 order. scaled=False tests the diagram."""
    if type(rank) is not int or not 1 <= rank <= len(TITLES):
        raise ValueError("rank must be an integer from 1 through 9")
    axes = _svd()[:rank]
    # Eq. 5 projects q onto U and divides by S. Multiplying by S for the
    # document comparison in Eq. 4 cancels that division for the query.
    query = tuple(_dot(Q, u) for _, u, _ in axes)
    result = []
    for j in range(len(TITLES)):
        doc = tuple(v[j]*(sigma if scaled else 1) for sigma, _, v in axes)
        score = _dot(query, doc)/(hypot(*query)*hypot(*doc))
        # Avoid a spurious match from roundoff when the threshold is zero.
        result.append(0.0 if abs(score) < 1e-12 else score)
    return tuple(result)


def matches(rank, threshold=0.90):
    if not isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("threshold must be finite and in [0, 1]")
    return tuple(name for name, s in zip(TITLES, scores(rank)) if s > threshold)


def check():
    """Check independent reconstruction identities, published results and controls."""
    def require(ok, what):
        if not ok:
            raise ValueError(f"Search check failed: {what}")

    raw = bytes(x for row in MATRIX for x in row)
    require(sha256(raw).hexdigest() ==
            "3413a98b6d0d373c67f1bc72856f0641baab7905ed64744ec04d0521533ab9d3",
            "Table 2 counts")
    keywords = tuple(t for t, col in zip(TITLES, zip(*MATRIX)) if _dot(Q, col))
    require(keywords == ("c1", "c2", "c4"), "keyword baseline")
    axes = _svd()
    # The seventh singular value rounds to .85. Table 5 prints .84.
    printed = (3.34, 2.54, 2.35, 1.64, 1.50, 1.31, .84, .56, .36)
    for i, ((sigma, u, v), ref) in enumerate(zip(axes, printed, strict=True)):
        require(abs(sigma - ref) <= (.006 if i == 6 else .005), f"Table 5 value {i+1}")
        for j, (_, w, z) in enumerate(axes):
            require(abs(_dot(u, w) - (i == j)) < 1e-12 and
                    abs(_dot(v, z) - (i == j)) < 1e-12, "orthonormal factors")
    for i, row in enumerate(MATRIX):
        for j, count in enumerate(row):
            rebuilt = fsum(s*u[i]*v[j] for s, u, v in axes)
            require(abs(rebuilt - count) < 1e-12, f"reconstruction at {i}, {j}")
    for k in range(1, 10):
        values = scores(k)
        require(all(-1 <= s <= 1 for s in values), f"rank {k} cosine bounds")
        previous = set(TITLES)
        for percent in range(101):
            found = set(matches(k, percent/100))
            require(found <= previous, "raising the cutoff cannot add titles")
            previous = found
        require(not previous, "no cosine exceeds one")
    require(matches(1) == TITLES and not matches(1, 1.0), "rank one and strict cutoff")
    require(matches(2) == TITLES[:5], "published two-dimensional retrieval")
    require(matches(3) == ("c1", "c3", "c4"), "rank three control")
    require(matches(9, 0.0) == keywords, "full-rank overlap")
    require(abs(scores(2)[4] - .90755944) < 1e-8 and
            abs(scores(2, scaled=False)[4] - .87008) < 5.1e-6, "c5 scaling")
    for rank, cutoff in ((0, .9), (10, .9), (True, .9), (1.5, .9),
                         (2, -.1), (2, 1.1), (2, float("nan")), (2, float("inf"))):
        try:
            matches(rank, cutoff)
        except ValueError:
            continue
        raise ValueError(f"Accepted invalid rank {rank} or cutoff {cutoff}")
    return "Search   Nine reference titles, no holdout · keyword 3/5, rank-2 SVD 5/5, 0 false hits at cosine > 0.90"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rank", type=int, default=2, choices=range(1, 10),
                        help="singular directions retained (default 2)")
    parser.add_argument("--threshold", type=float, default=.90,
                        help="return cosines strictly above this value in [0, 1] (default 0.90)")
    args = parser.parse_args()
    try:
        hits = matches(args.rank, args.threshold)
    except ValueError as error:
        parser.error(str(error))
    print("Reference checked.", check())
    print(f'Query "{QUERY}" | rank {args.rank} | cosine > {args.threshold}')
    print("Title    Keyword     Scaled   Unscaled   Returned")
    for title, col, score, simple in zip(TITLES, zip(*MATRIX), scores(args.rank),
                                         scores(args.rank, scaled=False)):
        keyword = "yes" if _dot(Q, col) else "no"
        print(f"{title:8} {keyword:6} {score:10.6f} {simple:10.6f}   "
              f"{'yes' if title in hits else 'no'}")
    good = sum(t in TITLES[:5] for t in hits)
    print(f"Selected settings: {good}/5 relevant, {len(hits)-good}/4 unrelated")


if __name__ == "__main__":
    main()
