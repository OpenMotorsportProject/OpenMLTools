"""Optional independent h5py + NumPy replay of the pinned flow benchmark."""

import argparse
from pathlib import Path
import sys

if __package__:
    from . import run
else:
    import run

from studies.classical.algebra import near, require


def arrays(h5, raw, split):
    import numpy as np

    phases, indices = split
    uv = []
    for angle in phases:
        ds = h5[f"r1300_p40/cad{angle:03d}"]
        require(ds.shape == (1041, 2450, 4) and ds.dtype.str == "<f8"
                and ds.id.get_offset() == run.OFFSETS[angle] and ds.chunks is None,
                f"unexpected HDF5 layout for {angle}°")
        a = ds[indices.start:indices.stop].reshape(-1, 50, 49, 4)
        xy = a[:, :, :, :2]
        ref = xy[0]
        require(np.all(xy == ref) and np.allclose(np.diff(ref[:, :, 0], axis=1), 1.417, atol=.001)
                and np.allclose(np.diff(ref[:, :, 1], axis=0), -1.417, atol=.001),
                "expected fixed grid running rightward then downward")
        uv.append(a[:, 20:30, 19:29, 2:].copy())
    patch = np.concatenate(uv)
    np.testing.assert_array_equal(patch, list(run.read_patches(raw, split)))
    require(np.isfinite(patch).all() and not np.any(np.all(patch == 0, axis=-1)),
            "nonfinite or zero velocity pair inside the selected region")
    mask = np.ones((10, 10), dtype=bool)
    mask[1:9, 1:9] = False
    x = patch[:, mask]
    x = (x-x.mean(axis=1, keepdims=True)).reshape(len(patch), -1)
    # Separate convex combinations of each opposing pair of known edges.
    t = np.arange(1, 9).reshape(1, 8, 1, 1)/9
    s = t.swapaxes(1, 2)
    base = ((1-s)*patch[:, 1:9, :1] + s*patch[:, 1:9, -1:]
            + (1-t)*patch[:, :1, 1:9] + t*patch[:, -1:, 1:9])/2
    truth = patch[:, 1:9, 1:9]
    return x, (truth-base).reshape(len(x), -1), np.linalg.norm(truth)


def audit(path):
    with path.open("rb") as raw:
        run.verify_source(raw)
        import h5py
        import numpy as np

        with h5py.File(path, "r") as h5:
            x, y, _ = arrays(h5, raw, ((90, 135, 225), range(700)))
            z, v, vnorm = arrays(h5, raw, ((270,), range(700, 850)))
            u, t, tnorm = arrays(h5, raw, ((180,), range(850, 1041)))
    # SVD evaluates the regularized inverse independently of the Cholesky solve.
    left, sigma, right_t = np.linalg.svd(x, full_matrices=False)
    scale = (sigma@sigma) / len(sigma)
    responses = left.T @ y

    def coeff(p):
        return right_t.T @ ((sigma / (sigma**2+p*scale))[:, None]*responses)

    losses = [(np.linalg.norm(v-z@coeff(p))/vnorm, p) for p in (1e-4, 1e-2, 1e-1, 1.)]
    _, p = min(losses)
    error = t - u@coeff(p)
    baseline = np.linalg.norm(t)/tnorm
    corrected = np.linalg.norm(error)/tnorm
    wins = np.count_nonzero(np.sum(error**2, axis=1) < np.sum(t**2, axis=1))
    print(f"NumPy {np.__version__} / h5py {h5py.__version__} · matched {len(x)+len(z)+len(u)} patches")
    print(f"SVD replay · penalty {p:g}, interpolation {baseline:.10f}, ridge {corrected:.10f}, wins {wins}")
    expected = run.replay(path)
    for estimate, value in zip((p, baseline, corrected, wins), expected, strict=True):
        near(estimate, value, tol=1e-9)
    print("Matched both pooled errors, selected penalty and field wins.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, help="original EngineBench LSP small v1 .h5 file")
    args = cli.parse_args()
    try:
        audit(args.path)
    except ImportError:
        sys.exit("EngineBench flow audit requires NumPy and h5py. In your virtual environment run "
                 "python3 -m pip install numpy h5py")
    except (OSError, ValueError) as exc:
        sys.exit(f"EngineBench flow audit stopped. {exc}. "
                 f"See engine_physics/ml/flow/README.md for setup and the original {run.MEMBER}.")
