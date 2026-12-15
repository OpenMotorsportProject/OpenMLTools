"""EngineBench edge masks and an independent adaptive gappy POD reconstruction."""

import argparse
from pathlib import Path
from time import monotonic

import numpy as np

if __package__:
    from . import run
else:
    import run

from studies.classical.algebra import require

PHASES = {"A": (90, 135, 225), "B": (135, 225, 270), "C": (90, 225, 270)}
ROWS, COLS, FRAMES = 50, 49, 1041
BATCH = 64
REFERENCE_RANK = {10: 26, 25: 9}
REFERENCE_L2 = {10: .610, 25: .654}
SITES = {10: (124, 168), 20: (302, 292), 25: (370, 432), 35: (596, 586)}


def load(path, raw):
    """Read the exact file validated by run.py. Scale phases per the release."""
    with path.open("rb") as stream:
        run.verify_source(stream)
        fields = {}
        for angle, offset in run.OFFSETS.items():
            stream.seek(offset)
            block = np.fromfile(stream, dtype="<f8", count=FRAMES*ROWS*COLS*4)
            uv = block.reshape(FRAMES, ROWS, COLS, 4)[..., 2:].copy()
            require(np.isfinite(uv).all(), "invalid velocity component")
            if not raw:
                # Source metadata uses ALL frames, including the test field.
                # This comparison cannot be used as a leakage-free forecast.
                mean, std = uv.mean(axis=(0, 1, 2)), uv.std(axis=(0, 1, 2))
                bad = (uv == 0).any(axis=-1)
                uv -= mean
                uv /= std
                uv[bad] = 0
                if angle == 180:
                    scales = mean, std
            fields[angle] = uv
    return fields, (0.0, 1.0) if raw else scales


def strips(first, percent):
    """Recreate the pinned test script's widths on a zero-padded 128×128 grid."""
    valid = (first != 0).all(axis=-1)
    require(valid.shape == (ROWS, COLS) and valid.any() and 0 < percent < 100,
            "invalid support or gap percentage")
    y, x = np.indices(valid.shape)
    masks = []
    for coord in (x, y):
        padded = coord + 39
        distance = np.minimum(padded, 127-padded)
        n = sorted(distance[valid])[(int(valid.sum())*percent-1)//100]
        masks.append(valid & (distance < n))
    return masks


def verify_masks(first):
    """Compare the order statistic to a direct sweep of the padded sensor grid."""
    measured = np.zeros((128, 128), dtype=bool)
    measured[39:89, 39:88] = (first != 0).all(axis=-1)
    require(measured.sum() == 1750, "unexpected spatial support")
    for percent, expected in SITES.items():
        masks = strips(first, percent)
        require(tuple(int(m.sum()) for m in masks) == expected, "edge mask size changed")
        for axis, mask in zip((1, 0), masks):
            previous = np.zeros_like(measured)
            for width in range(1, 65):
                trial = measured.copy()
                middle = [slice(None), slice(None)]
                middle[axis] = slice(width, -width)
                trial[tuple(middle)] = False
                if 100*trial.sum() >= percent*measured.sum():
                    break
                previous = trial
            np.testing.assert_array_equal(previous[39:89, 39:88], mask)


def metrics(truth, guess):
    """Return sums of per-image relevance, magnitude and relative L2 indices."""
    aa = np.linalg.norm(truth, axis=1)
    bb = np.linalg.norm(guess, axis=1)
    diff = np.linalg.norm(truth-guess, axis=1)
    require(np.all(aa > 0) and np.all(bb > 0), "undefined similarity")
    return np.stack(((truth*guess).sum(axis=1)/(aa*bb), 1-diff/(aa+bb), diff/aa)).sum(axis=1)


def gaps(first, percent, support, switch):
    """Each split has a true gap plus an adjacent convergence-check band."""
    hidden = strips(first, percent)
    expanded = strips(first, percent+10)
    for part, mask, wide in zip((slice(None, switch), slice(switch, None)), hidden, expanded):
        require(np.all(~wide | support) and np.all(~mask | wide), "invalid edge masks")
        yield part, np.repeat(mask[support], 2), np.repeat((wide & ~mask)[support], 2)


def neighbors(support, missing):
    """Eight surrounding samples per missing scalar, without crossing components."""
    ids = np.full((ROWS, COLS, 2), -1)
    ids[support] = np.arange(support.sum()*2).reshape(-1, 2)
    y, x, channel = np.nonzero(np.isin(ids, np.flatnonzero(missing)))
    require(np.array_equal(ids[y, x, channel], np.flatnonzero(missing)), "neighbor index order")
    pad = np.pad(ids, ((1, 1), (1, 1), (0, 0)), constant_values=-1)
    return np.stack([pad[y+i, x+j, channel] for i in range(3) for j in range(3)
                     if (i, j) != (1, 1)], axis=1)


def median_residual(block, missing, stencil):
    # An additional zero column represents the sensors beyond the measured support.
    ext = np.pad(block, ((0, 0), (0, 1)))
    return abs(block[:, missing] - np.median(ext[:, stencil], axis=2))


def project(gram, fields, basis, rank, tol=.003):
    """Block power iteration on the combined scatter matrix with a warm start."""
    for _ in range(80):
        z = gram@basis + fields.T@(fields@basis)
        projected = basis.T@z
        eig, rotation = np.linalg.eigh((projected+projected.T)/2)
        values = eig[:-rank-1:-1]
        require(len(values) == rank and np.all(values > 0), "not enough positive modes")
        vectors = rotation[:, :-rank-1:-1]
        axes = basis@vectors
        residual = np.linalg.norm(z@vectors-axes*values, axis=0) / values
        if residual.max() < tol:
            return axes, values, basis
        basis = np.linalg.qr(z, mode="reduced")[0]
    raise ValueError(f"eigenspace did not converge at rank {rank}: {residual.max():.4g}")


def reconstruct(training, test, support, percent, switch, top, scales, verbose=False):
    """Impute both bands and choose a rank using only the checking band."""
    start = monotonic()
    gram = training.T @ training
    initial = training.mean(axis=0)
    blocks = list(gaps(test[0], percent, support, switch))
    test = test[:, support].reshape(FRAMES, -1)
    current = test.copy()
    geometry = []
    for part, hidden, check in blocks:
        missing = hidden | check
        current[part, missing] = initial[missing]
        stencil = neighbors(support, missing)
        geometry.append((part, missing, stencil))

    def phys(values):
        mean, std = scales
        pair = values.reshape(len(values), -1, 2)
        return (pair*std + mean).reshape(len(values), -1)

    def indices(field, check=False):
        return sum(metrics(phys(test[part, band if check else hidden]),
                           phys(field[part, band if check else hidden]))
                   for part, hidden, band in blocks) / len(test)

    starting = current.copy()
    rng = np.random.default_rng(10)
    basis = np.linalg.qr(rng.standard_normal((len(initial), 96)), mode="reduced")[0]
    best, selected, chosen = float("inf"), 0, None
    fixed = None
    for rank in range(2, top+1):
        previous = current.copy()
        last = None
        for step in range(1, 101):
            axes, values, basis = project(gram, current, basis, rank)
            coords = current@axes
            for part, missing, _ in geometry:
                current[part, missing] = coords[part]@axes[missing].T
            # Measure movement of the retained spectrum as a whole. Relative
            # changes in a near-degenerate trailing mode can otherwise dominate.
            if last is not None and np.linalg.norm(values-last) < .001*np.linalg.norm(last):
                break
            last = values
        else:
            raise ValueError(f"gap imputation did not converge at rank {rank}")
        # The first rank supplies the previous POD reconstruction for the filter.
        if rank > 2:
            for part, missing, stencil in geometry:
                before = median_residual(previous[part], missing, stencil)
                after = median_residual(current[part], missing, stencil)
                current[part, missing] = np.where(after < before, current[part, missing],
                                                  previous[part, missing])
        loss = indices(current, check=True)[2]
        if verbose:
            print(f"rank {rank}, steps {step}, validation {loss:.7f}, {monotonic()-start:.2f}s",
                  flush=True)
        if loss < best:
            best, selected, chosen = loss, rank, current.copy()
        if rank == REFERENCE_RANK[percent]:
            fixed = current.copy()
    # The true edge values are scored after the whole rank sweep.
    return indices(starting), selected, best, indices(chosen), (
        None if fixed is None else indices(fixed))


def experiment(fields, name, percent, switch, top, scales, verbose=False):
    phases = PHASES[name]
    # A released vector outside all training supports cannot become a target here.
    support = np.logical_or.reduce([np.any(fields[p] != 0, axis=(0, 3)) for p in phases])
    training = np.concatenate([fields[p][:, support].reshape(FRAMES, -1) for p in phases])
    return reconstruct(training, fields[180], support, percent, switch, top, scales, verbose)


def controls():
    """Differentiate averaging protocols and audit the two numerical kernels."""
    truth = np.array([[1., 0], [0, 10.]])
    pred = np.array([[1., 0], [0, 20.]])
    np.testing.assert_allclose(metrics(truth, pred)/2, [1., 5/6, .5])
    require(np.linalg.norm(truth-pred)/np.linalg.norm(truth) > .99, "lost weighting control")
    support = np.zeros((ROWS, COLS), dtype=bool)
    support[9:12, 7:10] = True
    block = np.tile([2., -3.], (1, 9))
    missing = np.zeros(18, dtype=bool)
    missing[8:10] = True
    block[:, missing] = [3., 9.]
    residual = median_residual(block, missing, neighbors(support, missing))
    np.testing.assert_array_equal(residual, [[1., 12.]])
    # The leading subspace should agree with a direct SVD on this small fixture.
    rng = np.random.default_rng(2026)
    stacked = rng.normal(size=(50, 12)) * np.linspace(1., .1, 12)
    training, fields = stacked[:30], stacked[30:]
    basis = np.linalg.qr(rng.normal(size=(12, 9)), mode="reduced")[0]
    axes, values, _ = project(training.T@training, fields, basis, 3, tol=1e-9)
    _, sigma, vt = np.linalg.svd(stacked, full_matrices=False)
    np.testing.assert_allclose(values, sigma[:3]**2, rtol=1e-9)
    np.testing.assert_allclose(axes@axes.T, vt[:3].T@vt[:3], atol=1e-8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", help="original LSP small file")
    parser.add_argument("--perm", choices=list(PHASES)+["all"], default="all")
    parser.add_argument("--gap", choices=[10, 25], type=int)
    stop = parser.add_mutually_exclusive_group()
    stop.add_argument("--ranks", type=int, default=60, help="last candidate rank (default 60)")
    stop.add_argument("--fixed", action="store_true", help="stop at the journal's reference ranks")
    parser.add_argument("--raw", action="store_true", help="skip full-phase standardization")
    parser.add_argument("--halves", action="store_true", help="first 521 vertical, last 520 horizontal")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    require(2 <= args.ranks <= 60, "choose 2 to 60 modes")
    controls()
    if args.path is None:
        print("Synthetic controls passed. Supply a file to run the edge study.")
        return
    switch = FRAMES//2+1 if args.halves else (FRAMES//2//BATCH+1)*BATCH
    fields, scales = load(args.path, args.raw)
    print(f"EngineBench edge replay · NumPy {np.__version__}, switch at {switch}, "
          f"{'raw' if args.raw else 'full-phase scaling'}",
          flush=True)
    verify_masks(fields[180][0])
    for p in ([args.gap] if args.gap else [10, 25]):
        top = REFERENCE_RANK[p] if args.fixed else args.ranks
        print(f"Nominal {p}% · vertical/horizontal sites {SITES[p]}, ranks 2–{top}", flush=True)
        results, references = [], []
        for name in (list(PHASES) if args.perm == "all" else [args.perm]):
            score0, rank, held, score, fixed = experiment(fields, name, p, switch, top,
                                                          scales, args.verbose)
            print(f"{name} · initialization {score0}", flush=True)
            if not args.fixed:
                print(f"{name} · CC rank {rank}, check L2 {held:.7f}, edge {score}", flush=True)
                results.append(score)
            if fixed is not None:
                print(f"{name} · fixed rank {REFERENCE_RANK[p]}, edge {fixed}", flush=True)
                references.append(fixed)
        if len(results) > 1:
            print(f"CC mean RI, MI, L2 {np.mean(results, axis=0)}", flush=True)
        if len(references) > 1:
            fixed_mean = np.mean(references, axis=0)
            print(f"Fixed mean RI, MI, L2 {fixed_mean} · paper L2 {REFERENCE_L2[p]:.3f} · "
                  f"difference {fixed_mean[2]-REFERENCE_L2[p]:+.6f}", flush=True)


if __name__ == "__main__":
    main()
