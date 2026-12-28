"""Reconstruct a hidden patch of two-component engine flow from its perimeter."""

import argparse
from hashlib import sha256
from math import fsum, isfinite, sqrt
from pathlib import Path
from struct import Struct
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from studies.classical.algebra import dot, factor, near, rejects, require, solve

# Exact HDF5 v1, contiguous little-endian arrays. Verified against h5py.
DIGEST = "7e292d9fe5d3c227c2331e1881e8d60464a9d1080edb8bb3994f4aa0e216da6f"
SOURCE = ("https://www.kaggle.com/api/v1/datasets/download/"
          "samueljbaker/enginebench-lsp-small?datasetVersionNumber=1")
MEMBER = "LSP_r1300_p40_small.h5"
OFFSETS = {90: 2432, 135: 81618880, 180: 163233280, 225: 244847680, 270: 326462080}
VECTOR = Struct("<4d")  # x, y, u, v
FIT = ((90, 135, 225), range(700))
TUNE = ((270,), range(700, 850))
TEST = ((180,), range(850, 1041))
PENALTIES = (0.0001, 0.01, 0.1, 1.0)


def baseline(left, right, top, bottom, s, t):
    return (left + s*(right-left) + top + t*(bottom-top)) / 2


def centered(value, mean):
    return value - mean


def gain(target, estimate, correction):
    return correction * (2*(target-estimate)-correction)


def probes():
    return [(baseline(-3, 7, 1, 5, 0.25, 0.5), "Flow.baseline (-3) 7 1 5 (1/4) (1/2)"),
            (centered(2.5, 7), "Flow.centered (5/2) 7"),
            (gain(5, 1, 3), "Flow.gain 5 1 3"),
            (gain(1, 3, 2), "Flow.gain 1 3 2")]


def inputs(patch):
    """Read only the perimeter, even if the caller supplied complete fields."""
    n = len(patch) - 1
    require(n >= 2 and all(len(row) == n+1 for row in patch), "expected a square patch")
    ring = [patch[i][j] for i in range(n+1) for j in range(n+1)
            if i in (0, n) or j in (0, n)]
    require(all(len(pair) == 2 and all(map(isfinite, pair)) for pair in ring),
            "invalid perimeter vector")
    means = [fsum(col)/len(ring) for col in zip(*ring)]
    features = [centered(pair[k], means[k]) for pair in ring for k in (0, 1)]
    estimates = [baseline(patch[i][0][k], patch[i][n][k],
                          patch[0][j][k], patch[n][j][k], j/n, i/n)
                 for i in range(1, n) for j in range(1, n) for k in (0, 1)]
    return features, estimates


def sample(patch):
    x, base = inputs(patch)
    interior = [v for row in patch[1:-1] for pair in row[1:-1] for v in pair]
    require(len(interior) == len(base) and all(map(isfinite, interior)), "invalid target")
    return x, base, interior


def moments(training):
    """Sufficient statistics for multi-output ridge, fitting residuals only."""
    require(len(training) > 0, "empty training data")
    cols = list(zip(*(x for x, _, _ in training), strict=True))
    errors = zip(*([y-b for y, b in zip(actual, base, strict=True)]
                   for _, base, actual in training), strict=True)
    gram = [[dot(x, z) for z in cols] for x in cols]
    rhs = [[dot(x, err) for x in cols] for err in errors]
    scale = fsum(row[i] for i, row in enumerate(gram)) / len(gram)
    require(isfinite(scale) and scale > 0, "no variation on the perimeter")
    return gram, rhs, scale


def ridge(stats, penalty):
    require(isfinite(penalty) and penalty > 0, "expected a positive penalty")
    gram, rhs, scale = stats
    system = [row.copy() for row in gram]
    for i, row in enumerate(system):
        row[i] += penalty * scale
    lower = factor(system)
    return [solve(lower, col) for col in rhs]


def scores(data, weights):
    """Compare relative L2 on the gap only. Count a win per complete field."""
    err0, err1, energy = [], [], []
    for x, base, actual in data:
        residual = [y-b for y, b in zip(actual, base, strict=True)]
        delta = [dot(x, w) for w in weights]
        learned = [r-d for r, d in zip(residual, delta, strict=True)]
        err0.append(dot(residual, residual))
        err1.append(dot(learned, learned))
        # Compare the direct discrepancy with the per-component Lean identity.
        improvement = fsum(gain(y, b, d) for y, b, d in zip(actual, base, delta, strict=True))
        near(improvement, err0[-1]-err1[-1])
        energy.append(dot(actual, actual))
    total = fsum(energy)
    require(total > 0, "relative error needs nonzero target energy")
    return (sqrt(fsum(err0)/total), sqrt(fsum(err1)/total),
            sum(new < old for new, old in zip(err1, err0)))


def split_check(splits):
    used_angles, used_indices = set(), set()
    for angles, indices in splits:
        require(used_angles.isdisjoint(angles) and used_indices.isdisjoint(indices),
                "a phase or cycle index appears on both sides of a split")
        used_angles.update(angles)
        used_indices.update(indices)


def read_patches(stream, split):
    """Index a known file by byte offsets. Call only after the digest check."""
    phases, indices = split
    for angle in phases:
        for frame in indices:
            start = OFFSETS[angle] + VECTOR.size * (2450*frame + 49*20)
            stream.seek(start)
            block = stream.read(49*10*VECTOR.size)
            require(len(block) == 49*10*VECTOR.size, "truncated measurement")
            yield [[VECTOR.unpack_from(block, VECTOR.size*(49*i+j))[2:]
                    for j in range(19, 29)] for i in range(10)]


def verify_source(stream):
    digest = sha256()
    for block in iter(lambda: stream.read(1 << 20), b""):
        digest.update(block)
    require(digest.hexdigest() == DIGEST, "expected the original EngineBench LSP small v1 HDF5")


def fetch():
    """Download only on request. Leave no copies of third-party data."""
    with TemporaryDirectory() as scratch:
        archive = Path(scratch) / "download.zip"
        path = Path(scratch) / MEMBER
        with urlopen(SOURCE, timeout=45) as response, archive.open("xb") as output:
            require(response.geturl().startswith("https://"), "non-HTTPS response")
            while block := response.read(1 << 20):
                require(output.tell() + len(block) <= 450_000_000, "unexpected archive size")
                output.write(block)
        with ZipFile(archive) as source:
            require(source.namelist() == [MEMBER] and source.getinfo(MEMBER).file_size == 408_076_480,
                    "unexpected EngineBench archive")
            with source.open(MEMBER) as data, path.open("xb") as output:
                while block := data.read(1 << 20):
                    output.write(block)
        return replay(path)


def replay(path):
    with path.open("rb") as stream:
        verify_source(stream)
        train = [sample(p) for p in read_patches(stream, FIT)]
        stats = moments(train)
        validation = [sample(p) for p in read_patches(stream, TUNE)]
        losses = [(scores(validation, ridge(stats, p))[1], p) for p in PENALTIES]
        _, selected = min(losses)
        weights = ridge(stats, selected)
        test = [sample(p) for p in read_patches(stream, TEST)]
        before, after, wins = scores(test, weights)
    print(f"Verified EngineBench LSP small v1 · SHA-256 {DIGEST}")
    print(f"Fields · fit {len(train)}, tune {len(validation)}, test {len(test)}")
    for loss, penalty in losses:
        print(f"Tuning · penalty {penalty:g}, relative L2 {loss:.8f}")
    print(f"180° test · selected {selected:g}, relative L2 {before:.8f} interpolation, "
          f"{after:.8f} corrected, {wins}/{len(test)} corrected wins")
    require((len(train), len(validation), len(test)) == (2100, 150, 191), "changed split")
    require(selected == 0.1 and wins == 158, "changed selection or field wins")
    near(before, 0.3075062666, tol=1e-9)
    near(after, 0.2666138230, tol=1e-9)
    return selected, before, after, wins


def controls():
    from io import BytesIO

    split_check((FIT, TUNE, TEST))
    rejects(split_check, (FIT, ((180,), range(5))))
    rejects(split_check, (TUNE, ((270,), range(5))))
    rejects(verify_source, BytesIO(b"not the pinned HDF5 file"))
    rejects(inputs, [[(0, 0)]])
    patch = [[(2*i-3*j, j+4*i) for j in range(10)] for i in range(10)]
    x, base, target = sample(patch)
    require(len(x) == 72 and len(target) == 128, "unexpected feature or target dimensions")
    for estimate, truth in zip(base, target, strict=True):
        near(estimate, truth)
    # Poison the entire hidden patch. Features and baseline must remain unchanged.
    for row in patch[1:-1]:
        row[1:-1] = [(float("nan"), 0)] * 8
    require(inputs(patch) == (x, base), "target leaked into the estimate")
    rejects(sample, patch)
    shifted = [[(u+7, v-5) for u, v in row] for row in patch]
    features, predictions = inputs(shifted)
    for a, b in zip(features, x, strict=True):
        near(a, b)
    for k, (a, b) in enumerate(zip(predictions, base, strict=True)):
        near(a-b, (7, -5)[k % 2])
    shifted[0][0] = (float("inf"), 1)
    rejects(inputs, shifted)
    # Scalar ridge has a closed form. Curved patches then exercise the full path.
    stats = moments([([1], [0], [4]), ([2], [0], [8])])
    near(ridge(stats, 1)[0][0], 2)
    rejects(ridge, stats, 0)
    rejects(moments, [([0], [1], [2])])

    def curved(a):
        return sample([[(a*j*j, -a*i*i) for j in range(4)] for i in range(4)])

    train = [curved(k) for k in (-1, 1, 2)]
    weights = ridge(moments(train), 0.1)
    before, after, wins = scores([curved(3)], weights)
    require(after < before/10 and wins == 1, "failed synthetic recovery")
    _, worse, wins = scores([curved(3)], [[-w for w in row] for row in weights])
    require(worse > before and wins == 0, "sign error went unnoticed")
    near(gain(5, 1, 3), 15)
    near(gain(1, 3, 2), -12)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--file", type=Path, help="original EngineBench LSP small v1 .h5 file")
    source.add_argument("--fetch", action="store_true",
                        help="temporarily download EngineBench LSP small v1 (154 MB, CC BY-NC-SA 4.0)")
    args = cli.parse_args()
    controls()
    print("Flow controls passed · synthetic fields, masked targets and split checks")
    if args.fetch:
        fetch()
    elif args.file is not None:
        replay(args.file)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (OSError, ValueError, BadZipFile) as exc:
        sys.exit(f"Flow study stopped. {exc}")
