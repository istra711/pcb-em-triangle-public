"""Benchmark the optional triangle ACA H-matrix against dense storage.

The geometry is a straight 0.5 mm microstrip line.  For the default sizes the
target edge is 0.25 mm, so the unknown count is close to 1000/2000/4000.

    python validation/mesh_bench/triangle_hmatrix_bench.py --sizes 1000 2000
    python validation/mesh_bench/triangle_hmatrix_bench.py --sizes 4000 --no-solve
"""

from __future__ import annotations

import argparse
import csv
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.greens.free_space import FreeSpaceGreen          # noqa: E402
from mom2d.multiport import Port, s_matrix                   # noqa: E402
from mom2d.rwg import RWGSpace                               # noqa: E402
from mom2d.tri_assembly import (assemble_triangle,           # noqa: E402
                                assemble_triangle_hmatrix)
from mom2d.tri_meshgen import rectangle_mesh                 # noqa: E402


def _line(target: int, edge_mm: float = 0.25):
    # 0.25 mm edge gives about 20 unknowns per mm of a 0.5 mm wide strip.
    length_m = max(5e-3, float(target) * 0.05e-3)
    mesh = rectangle_mesh(0.0, 0.0, length_m, 0.5e-3, edge_mm * 1e-3)
    left = mesh.boundary_chain_at_x(0.0, 0.25e-3)
    right = mesh.boundary_chain_at_x(length_m, 0.25e-3)
    space = RWGSpace(
        [mesh],
        terminals=[(0, int(e)) for e in left] + [(0, int(e)) for e in right])
    ports = [
        Port("P1", tuple(int(space.edge_index(0, e)) for e in left),
             horizontal=True),
        Port("P2", tuple(int(space.edge_index(0, e)) for e in right),
             horizontal=True),
    ]
    return space, ports


def run_one(target: int, args) -> dict:
    space, ports = _line(target, args.edge_mm)
    print(f"\nN_target={target}  N={space.n_unknowns}  "
          f"triangles={space.meshes[0].n_triangles}", flush=True)
    out = {"target": target, "unknowns": space.n_unknowns,
           "triangles": space.meshes[0].n_triangles}

    if args.dense:
        t0 = time.perf_counter()
        dense = assemble_triangle(space, FreeSpaceGreen(), args.freq_hz,
                                  layer_z_m={0: 0.0})
        out["dense_seconds"] = time.perf_counter() - t0
        out["dense_storage"] = dense.storage
        if args.solve:
            t0 = time.perf_counter()
            ref = s_matrix(dense.block, ports, z0=50.0, freq_hz=args.freq_hz)
            out["dense_solve_seconds"] = time.perf_counter() - t0
        else:
            ref = None
    else:
        ref = None

    t0 = time.perf_counter()
    h = assemble_triangle_hmatrix(
        space, FreeSpaceGreen(), args.freq_hz, layer_z_m={0: 0.0},
        leaf_size=args.leaf_size, tol=args.tol, max_rank=args.max_rank,
        near_factor=args.eta, preconditioner=args.preconditioner)
    out["hmatrix_seconds"] = time.perf_counter() - t0
    out["hmatrix_storage"] = h.storage
    out["storage_ratio"] = h.storage / max(1, space.n_unknowns ** 2)
    perm = getattr(h.block, "permutation", None)
    out["permutation_entries"] = int(perm.size) if perm is not None else 0
    out["total_storage"] = h.storage + out["permutation_entries"]
    out["total_storage_ratio"] = (
        out["total_storage"] / max(1, space.n_unknowns ** 2))
    out["dense_blocks"] = h.dense_blocks
    out["low_rank_blocks"] = h.low_rank_blocks
    out["preconditioner"] = args.preconditioner

    if args.solve:
        t0 = time.perf_counter()
        got = s_matrix(h.block, ports, z0=50.0, freq_hz=args.freq_hz,
                       solver=h.solver)
        out["hmatrix_solve_seconds"] = time.perf_counter() - t0
        out["iterations"] = max(h.solver.iterations or [0])
        out["residual"] = max(h.solver.residuals or [0.0])
        if ref is not None:
            out["s_difference"] = float(np.abs(got.s - ref.s).max())
    print("  " + "  ".join(f"{k}={v}" for k, v in out.items()
                           if k not in ("target", "unknowns", "triangles")),
          flush=True)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", type=int, nargs="+",
                        default=[1000, 2000, 4000])
    parser.add_argument("--edge-mm", type=float, default=0.25)
    parser.add_argument("--freq-hz", type=float, default=1.0e9)
    parser.add_argument("--leaf-size", type=int, default=32)
    parser.add_argument("--tol", type=float, default=1.0e-8)
    parser.add_argument("--max-rank", type=int, default=128)
    parser.add_argument("--eta", type=float, default=1.0)
    parser.add_argument("--preconditioner", default="block_jacobi",
                        choices=("block_jacobi", "ilu"))
    parser.add_argument("--dense", action="store_true",
                        help="also assemble the dense reference")
    parser.add_argument("--no-solve", action="store_true")
    parser.add_argument("--csv", default=None,
                        help="optional CSV output path")
    args = parser.parse_args()
    args.solve = not args.no_solve

    rows = [run_one(n, args) for n in args.sizes]
    if args.csv:
        path = pathlib.Path(args.csv)
        path.parent.mkdir(parents=True, exist_ok=True)
        fields = sorted({key for row in rows for key in row})
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
