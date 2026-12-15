"""EngineBench edge masks and an independent adaptive gappy POD reconstruction."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from time import monotonic
from typing import TYPE_CHECKING, NamedTuple

# Keep the module importable and its help available without optional packages.
if TYPE_CHECKING:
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


def load(path):
    """Read the exact file validated by run.py without computing test statistics."""
    with path.open("rb") as stream:
        run.verify_source(stream)
        import numpy as np

        fields = {}
        for angle, offset in run.OFFSETS.items():
            stream.seek(offset)
            block = np.fromfile(stream, dtype="<f8", count=FRAMES*ROWS*COLS*4)
            uv = block.reshape(FRAMES, ROWS, COLS, 4)[..., 2:].copy()
            require(np.isfinite(uv).all(), "invalid velocity component")
            fields[angle] = uv
    return fields


def standardize(uv):
    """Retrospective comparison only. Full-phase statistics include the targets."""
    mean, std = uv.mean(axis=(0, 1, 2)), uv.std(axis=(0, 1, 2))
    scaled = (uv-mean)/std
    scaled[(uv == 0).any(axis=-1)] = 0
    return scaled, (mean, std)


def strips(valid, percent):
    """Recreate the pinned test script's widths on a zero-padded 128×128 grid."""
    import numpy as np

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


def verify_masks(valid):
    """Compare the order statistic to a direct sweep of the padded sensor grid."""
    import numpy as np

    measured = np.zeros((128, 128), dtype=bool)
    measured[39:89, 39:88] = valid
    require(measured.sum() == 1750, "unexpected spatial support")
    for percent, expected in SITES.items():
        masks = strips(valid, percent)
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
    import numpy as np

    aa = np.linalg.norm(truth, axis=1)
    bb = np.linalg.norm(guess, axis=1)
    diff = np.linalg.norm(truth-guess, axis=1)
    require(np.all(aa > 0) and np.all(bb > 0), "undefined similarity")
    return np.stack(((truth*guess).sum(axis=1)/(aa*bb), 1-diff/(aa+bb), diff/aa)).sum(axis=1)


def gaps(valid, percent, support, switch):
    """Each split has a true gap plus an adjacent convergence-check band."""
    import numpy as np

    hidden = strips(valid, percent)
    expanded = strips(valid, percent+10)
    for part, mask, wide in zip((slice(None, switch), slice(switch, None)), hidden, expanded):
        require(np.all(~wide | support) and np.all(~mask | wide), "invalid edge masks")
        yield part, np.repeat(mask[support], 2), np.repeat((wide & ~mask)[support], 2)


def neighbors(support, missing):
    """Eight surrounding samples per missing scalar, without crossing components."""
    import numpy as np

    ids = np.full((ROWS, COLS, 2), -1)
    ids[support] = np.arange(support.sum()*2).reshape(-1, 2)
    y, x, channel = np.nonzero(np.isin(ids, np.flatnonzero(missing)))
    require(np.array_equal(ids[y, x, channel], np.flatnonzero(missing)), "neighbor index order")
    pad = np.pad(ids, ((1, 1), (1, 1), (0, 0)), constant_values=-1)
    return np.stack([pad[y+i, x+j, channel] for i in range(3) for j in range(3)
                     if (i, j) != (1, 1)], axis=1)


def median_residual(block, missing, stencil):
    import numpy as np

    # An additional zero column represents the sensors beyond the measured support.
    ext = np.pad(block, ((0, 0), (0, 1)))
    return abs(block[:, missing] - np.median(ext[:, stencil], axis=2))


def project(gram, fields, basis, rank, tol=.003):
    """Block power iteration on the combined scatter matrix with a warm start."""
    import numpy as np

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


class Band(NamedTuple):
    part: slice
    mask: np.ndarray
    values: np.ndarray


class FitInputs(NamedTuple):
    training: np.ndarray
    support: np.ndarray
    initial: np.ndarray
    missing: list
    checks: list[Band]
    scales: tuple


def prepare(fields, phases, percent, switch, retrospective=False):
    """Return model inputs and final answers separately, before any projection."""
    import numpy as np

    train = [fields[p] for p in phases]
    # The decomposition keeps every site ever seen in training. The two edge
    # masks are built only on sites present in a majority of training images.
    support = np.logical_or.reduce([np.any(x != 0, axis=(0, 3)) for x in train])
    counts = sum((x != 0).all(axis=-1).sum(axis=0) for x in train)
    valid = 2*counts > sum(map(len, train))
    test = fields[180]
    scales = (0., 1.)
    if retrospective:
        train = [standardize(x)[0] for x in train]
        test, scales = standardize(test)
        valid = (test[0] != 0).all(axis=-1)
    training = np.concatenate([x[:, support].reshape(len(x), -1) for x in train])
    mean = training.mean(axis=0)
    initial = test[:, support].reshape(len(test), -1)
    missing, checks, targets = [], [], []
    for part, hidden, check in gaps(valid, percent, support, switch):
        checks.append(Band(part, check, initial[part, check]))
        targets.append(Band(part, hidden, initial[part, hidden]))
        missing.append((part, hidden | check))
        initial[part, hidden | check] = mean[hidden | check]
    return FitInputs(training, support, initial, missing, checks, scales), targets, valid


def perturbation_test(fields, phases, percent, switch, inputs, targets, valid):
    """Rebuild all fit and rank-selection inputs after changing every edge scalar."""
    import numpy as np

    changed = fields[180].copy()
    pixels = changed[:, inputs.support]
    flat = pixels.reshape(len(pixels), -1)
    for part, hidden, truth in targets:
        # Include the first image. Zeroing most of its targets also catches a
        # regression to drawing masks from the zero pattern of the first image.
        flat[part, hidden] = np.where(truth == 0, 1., 0.)
    changed[:, inputs.support] = flat.reshape(pixels.shape)
    altered = {**fields, 180: changed}
    other, answers, mask = prepare(altered, phases, percent, switch)
    equal = np.testing.assert_array_equal
    equal(mask, valid)
    for name in ("training", "support", "initial", "scales"):
        equal(getattr(inputs, name), getattr(other, name))
    for (part, missing), (part2, missing2) in zip(inputs.missing, other.missing, strict=True):
        require(part == part2, "orientation split changed")
        equal(missing, missing2)
    for a, b in zip(inputs.checks, other.checks, strict=True):
        require(a.part == b.part, "checking split changed")
        equal(a.mask, b.mask)
        equal(a.values, b.values)
    for a, b in zip(targets, answers, strict=True):
        require(a.part == b.part and np.all(a.values != b.values), "targets unchanged")
        equal(a.mask, b.mask)
    require(np.count_nonzero(changed != fields[180]) == sum(a.values.size for a in targets),
            "values changed outside the held edge")
    return other


def indices(field, bands, scales):
    """Score one set of bands, averaging equally across images."""

    def phys(values):
        mean, std = scales
        pair = values.reshape(len(values), -1, 2)
        return (pair*std + mean).reshape(len(values), -1)

    return sum(metrics(phys(truth), phys(field[part, mask]))
               for part, mask, truth in bands) / len(field)


def reconstruct(inputs, top, reference, verbose=False):
    """Fit and select rank. This function never receives the target vectors."""
    import numpy as np

    start = monotonic()
    gram = inputs.training.T @ inputs.training
    current = inputs.initial.copy()
    geometry = [(part, missing, neighbors(inputs.support, missing))
                for part, missing in inputs.missing]
    rng = np.random.default_rng(10)
    basis = np.linalg.qr(rng.standard_normal((current.shape[1], 96)), mode="reduced")[0]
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
        loss = indices(current, inputs.checks, inputs.scales)[2]
        if verbose:
            print(f"rank {rank}, steps {step}, validation {loss:.7f}, {monotonic()-start:.2f}s",
                  flush=True)
        if loss < best:
            best, selected, chosen = loss, rank, current.copy()
        if rank == reference:
            fixed = current.copy()
    return selected, best, chosen, fixed


def experiment(fields, name, percent, switch, top, retrospective=False, verbose=False):
    phases = PHASES[name]
    inputs, targets, valid = prepare(fields, phases, percent, switch, retrospective)
    verify_masks(valid)
    if not retrospective:
        perturbation_test(fields, phases, percent, switch, inputs, targets, valid)
        n = sum(a.values.size for a in targets)
        print(f"{name} · changed {n} edge scalars, fit and selection inputs identical", flush=True)
    rank, loss, chosen, fixed = reconstruct(inputs, top, REFERENCE_RANK[percent], verbose)

    def score(field):
        return indices(field, targets, inputs.scales)

    return score(inputs.initial), rank, loss, score(chosen), (
        None if fixed is None else score(fixed))


def controls():
    """Differentiate averaging protocols and audit the two numerical kernels."""
    import numpy as np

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
    # A small replay tests the complete separation, including the solver.
    phases = PHASES["A"]
    data = {}
    for angle in (*phases, 180):
        frame = np.zeros((9, ROWS, COLS, 2))
        frame[:, 13:37, 13:37] = rng.normal(size=(9, 24, 24, 2))
        data[angle] = frame
    prepared = prepare(data, phases, 10, 5)
    altered = perturbation_test(data, phases, 10, 5, *prepared)
    original = reconstruct(prepared[0], 3, 2)
    changed = reconstruct(altered, 3, 2)
    for a, b in zip(original, changed, strict=True):
        np.testing.assert_array_equal(a, b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", help="original LSP small file")
    parser.add_argument("--perm", choices=list(PHASES)+["all"], default="all")
    parser.add_argument("--gap", choices=[10, 25], type=int)
    stop = parser.add_mutually_exclusive_group()
    stop.add_argument("--ranks", type=int, default=60, help="last candidate rank from 2 to 60 (default 60)")
    stop.add_argument("--fixed", action="store_true", help="stop at the journal's reference ranks")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--raw", action="store_true", help="raw velocities (default)")
    mode.add_argument("--retrospective", action="store_true",
                      help="use first-test support and phase scaling including hidden values")
    parser.add_argument("--halves", action="store_true", help="first 521 vertical, last 520 horizontal")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    if not 2 <= args.ranks <= 60:
        parser.error("--ranks must be an integer from 2 to 60")
    fields = load(args.path) if args.path is not None else None
    controls()
    if args.path is None:
        print("Synthetic controls passed. Supply a file to run the edge study.")
        return
    import numpy as np

    switch = FRAMES//2+1 if args.halves else (FRAMES//2//BATCH+1)*BATCH
    label = ("RETROSPECTIVE: hidden velocities affect support and scaling"
             if args.retrospective else "raw velocities, training-derived mask")
    print(f"EngineBench edge replay · NumPy {np.__version__}, switch at {switch}, "
          f"{label}", flush=True)
    for p in ([args.gap] if args.gap else [10, 25]):
        top = REFERENCE_RANK[p] if args.fixed else args.ranks
        print(f"Nominal {p}% · vertical/horizontal sites {SITES[p]}, ranks 2–{top}", flush=True)
        results, references = [], []
        for name in (list(PHASES) if args.perm == "all" else [args.perm]):
            score0, rank, held, score, fixed = experiment(fields, name, p, switch, top,
                                                          args.retrospective, args.verbose)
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
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except ImportError:
        sys.exit("EngineBench edge replay requires NumPy. In your virtual environment run "
                 "python3 -m pip install numpy")
    except (OSError, ValueError) as exc:
        sys.exit(f"EngineBench edge replay stopped. {exc}. "
                 f"See engine_physics/ml/flow/Edge.md for setup and the original {run.MEMBER}.")
