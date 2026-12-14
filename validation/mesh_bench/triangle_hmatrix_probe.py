"""Probe the H-matrix on the real 0.635 mm three-line filter matrix.

The dense 821-unknown matrix is built once.  The RWG edge midpoints are
partitioned into spatial leaves and the unknowns are permuted so each leaf is a
contiguous slice.  Admissible leaf pairs are compressed with ACA; near pairs
stay dense.  Storage, rank, matvec and solve are compared with the dense
matrix.

This measures the algebra on the actual mixed-potential matrix.  It does not
speed up the assembly yet: that needs the on-the-fly entry evaluator and a
permutation-aware BlockSystem.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.aca import HMatrix, aca, cluster_partition  # noqa: E402
from mom2d.job import build, load_job                  # noqa: E402

HERE = Path(__file__).resolve().parent
DEFAULT_JOB = HERE / "results" / "filter_coupled3" / "tri_0p635.json"
FREQ = 5e9


def _points(space):
    pts = np.zeros((space.n_unknowns, 2), dtype=float)
    for k, basis in enumerate(space.unknowns):
        mesh = space.meshes[basis.mesh]
        edge = mesh.edges[basis.edge]
        pts[k] = mesh.vertices[edge].mean(axis=0)
    return pts


def _bbox(points, idx, pad):
    p = points[idx]
    return p.min(axis=0) - pad, p.max(axis=0) + pad


def _separated(a, b):
    lo_a, hi_a = a
    lo_b, hi_b = b
    return bool(np.any(lo_a > hi_b) or np.any(lo_b > hi_a))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--job", default=str(DEFAULT_JOB))
    ap.add_argument("--leaf", type=int, default=64)
    ap.add_argument("--tol", type=float, default=1e-6)
    ap.add_argument("--pad-factor", type=float, default=2.0,
                    help="admissibility pad in longest-edge lengths")
    ap.add_argument("--max-rank", type=int, default=40)
    ap.add_argument("--no-solve", action="store_true")
    args = ap.parse_args(argv)

    job = load_job(args.job)
    t0 = time.perf_counter()
    model = build(job, freq_hz=FREQ)
    print(f"dense build {time.perf_counter() - t0:.1f}s "
          f"n={model.block.size}")
    z = np.asarray(model.block.z)
    space = model.space
    points = _points(space)
    pad = args.pad_factor * float(model.report["longest_edge_mm"]) * 1e-3
    leaves = cluster_partition(points, leaf_size=args.leaf)
    order = np.concatenate(leaves)
    z_perm = z[np.ix_(order, order)]
    starts = np.cumsum([0] + [len(leaf) for leaf in leaves])
    print(f"leaves={len(leaves)} pad={pad*1e3:.3f} mm leaf={args.leaf} "
          f"tol={args.tol:.0e} max_rank={args.max_rank}")

    h = HMatrix(z.shape[0])
    ranks = []
    dense_scalars = 0
    t0 = time.perf_counter()
    for a, ia in enumerate(leaves):
        ba = _bbox(points, ia, pad)
        rs = slice(int(starts[a]), int(starts[a + 1]))
        for b, ib in enumerate(leaves):
            cs = slice(int(starts[b]), int(starts[b + 1]))
            block = z_perm[rs, cs]
            far = a != b and _separated(ba, _bbox(points, ib, pad))
            if far:
                approx = aca(lambda i: block[i, :], lambda j: block[:, j],
                             block.shape[0], block.shape[1],
                             tol=args.tol, max_rank=args.max_rank)
                h.add_low_rank(rs, cs, approx)
                ranks.append(approx.rank)
            else:
                h.add_dense(rs, cs, block)
                dense_scalars += block.size
    compress_s = time.perf_counter() - t0

    dense_err = (np.linalg.norm(h.to_dense() - z_perm)
                 / np.linalg.norm(z_perm))
    rng = np.random.default_rng(3)
    x = rng.normal(size=z.shape[0]) + 1j * rng.normal(size=z.shape[0])
    ref = z_perm @ x
    matvec_err = np.linalg.norm(h.matvec(x) - ref) / np.linalg.norm(ref)

    ranks = np.asarray(ranks)
    print(f"compress {compress_s:.1f}s  low-rank blocks={len(ranks)}  "
          f"dense blocks={len(h.dense)}")
    print(f"rank min/median/max = {ranks.min()}/{np.median(ranks):.0f}/"
          f"{ranks.max()}  mean={ranks.mean():.1f}")
    print(f"storage {h.storage} vs {z.size} "
          f"({z.size / h.storage:.2f}x)  dense-block scalars={dense_scalars}")
    print(f"dense error {dense_err:.3e}  matvec error {matvec_err:.3e}")
    if not args.no_solve:
        b = rng.normal(size=z.shape[0]) + 1j * rng.normal(size=z.shape[0])
        t0 = time.perf_counter()
        x_h = h.solve(b, tol=1e-7)
        solve_s = time.perf_counter() - t0
        residual = np.linalg.norm(z_perm @ x_h - b) / np.linalg.norm(b)
        direct = np.linalg.solve(z_perm, b)
        solution_err = (np.linalg.norm(x_h - direct)
                        / np.linalg.norm(direct))
        print(f"solve {solve_s:.1f}s  residual {residual:.3e}  "
              f"vs direct {solution_err:.3e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
