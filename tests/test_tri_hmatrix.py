"""H-matrix assembly for the triangle backend."""

from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.greens.free_space import FreeSpaceGreen          # noqa: E402
from mom2d.job import JobError, build, load_job              # noqa: E402
from mom2d.multiport import Port, s_matrix                   # noqa: E402
from mom2d.rwg import RWGSpace                               # noqa: E402
from mom2d.tri_assembly import (assemble_triangle,           # noqa: E402
                                assemble_triangle_hmatrix)
from mom2d.tri_meshgen import rectangle_mesh                 # noqa: E402

F = 1.0e9


def _job_spec():
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 0.5},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.25,
                          "x1_mm": 2.0, "y1_mm": 0.75}]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 0.5},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": 2.0, "y_mm": 0.5},
        ],
        "sweep": {"f_hz": [F]},
        "solver": {"z0": 50.0, "mesh": "triangle",
                   "triangle_max_edge_mm": 0.5,
                   "triangle_min_angle_deg": 5.0},
    }


def _line_problem():
    mesh = rectangle_mesh(0.0, 0.0, 2e-3, 0.5e-3, 0.5e-3)
    left = mesh.boundary_chain_at_x(0.0, 0.25e-3)
    right = mesh.boundary_chain_at_x(2e-3, 0.25e-3)
    terminals = [(0, int(e)) for e in left] + [(0, int(e)) for e in right]
    return mesh, RWGSpace([mesh], terminals=terminals), left, right


def _permutation_matrix(block):
    perm = block.permutation
    matrix = np.zeros((perm.size, perm.size), dtype=complex)
    matrix[perm, np.arange(perm.size)] = 1.0
    return matrix


class HMatrixTriangle(unittest.TestCase):
    def test_hmatrix_matches_dense_matrix(self):
        _, space, _, _ = _line_problem()
        dense = assemble_triangle(space, FreeSpaceGreen(), F,
                                  layer_z_m={0: 0.0}).block.z
        result = assemble_triangle_hmatrix(
            space, FreeSpaceGreen(), F, layer_z_m={0: 0.0},
            leaf_size=4, tol=1e-8, max_rank=16)
        permutation = _permutation_matrix(result.block)
        reordered = (permutation @ result.hmatrix.to_dense()
                     @ permutation.T)
        relative = (np.abs(reordered - dense).max()
                    / np.abs(dense).max())
        self.assertLess(relative, 1e-4)
        self.assertEqual(result.acceleration, "aca")
        self.assertGreater(result.low_rank_blocks, 0)
        self.assertIsNone(result.block.transform)
        self.assertEqual(result.block.permutation.size, space.n_unknowns)

    def test_hmatrix_s_matrix_matches_dense(self):
        _, space, left, right = _line_problem()
        ports = [
            Port("P1", tuple(int(space.edge_index(0, e)) for e in left),
                 horizontal=True),
            Port("P2", tuple(int(space.edge_index(0, e)) for e in right),
                 horizontal=True),
        ]
        dense = assemble_triangle(space, FreeSpaceGreen(), F,
                                  layer_z_m={0: 0.0}).block
        result = assemble_triangle_hmatrix(
            space, FreeSpaceGreen(), F, layer_z_m={0: 0.0},
            leaf_size=4, tol=1e-8, max_rank=16)
        ref = s_matrix(dense, ports, z0=50.0, freq_hz=F)
        got = s_matrix(result.block, ports, z0=50.0, freq_hz=F,
                       solver=result.solver)
        self.assertLess(float(np.abs(got.s - ref.s).max()), 1e-6)
        self.assertLess(result.solver.last_iterations, 100)

    def test_vectorized_entries_match_dense_on_separated_meshes(self):
        left_mesh = rectangle_mesh(0.0, 0.0, 5e-3, 1e-3, 0.5e-3)
        right_mesh = rectangle_mesh(10e-3, 0.0, 15e-3, 1e-3, 0.5e-3)
        space = RWGSpace([left_mesh, right_mesh], terminals=())
        dense = assemble_triangle(space, FreeSpaceGreen(), F,
                                  layer_z_m={0: 0.0}).block.z
        result = assemble_triangle_hmatrix(
            space, FreeSpaceGreen(), F, layer_z_m={0: 0.0},
            leaf_size=8, tol=1e-10, max_rank=64, near_factor=1.0)
        permutation = _permutation_matrix(result.block)
        reordered = (permutation @ result.hmatrix.to_dense()
                     @ permutation.T)
        relative = (np.abs(reordered - dense).max()
                    / np.abs(dense).max())
        self.assertLess(relative, 1e-10)

    def test_job_selects_the_hmatrix_path(self):
        spec = _job_spec()
        with tempfile.TemporaryDirectory() as tmp:
            dense_path = pathlib.Path(tmp) / "dense.json"
            dense_path.write_text(json.dumps(spec), encoding="utf-8")
            dense = build(load_job(dense_path), freq_hz=F)
            aca_spec = copy.deepcopy(spec)
            aca_spec["solver"].update({
                "triangle_acceleration": "aca",
                "triangle_aca_leaf_size": 4,
                "triangle_aca_tol": 1e-8,
                "triangle_aca_max_rank": 16,
                "triangle_aca_preconditioner": "ilu",
            })
            aca_path = pathlib.Path(tmp) / "aca.json"
            aca_path.write_text(json.dumps(aca_spec), encoding="utf-8")
            aca = build(load_job(aca_path), freq_hz=F)
        self.assertEqual(aca.report["triangle_acceleration"], "aca")
        self.assertGreater(aca.report["hmatrix_low_rank_blocks"], 0)
        self.assertEqual(aca.report["hmatrix_preconditioner"], "ilu")
        self.assertIsNotNone(aca.hmatrix_solver)
        self.assertLessEqual(aca.hmatrix_solver.last_iterations, 2)
        ref = s_matrix(dense.block, dense.ports, z0=50.0, freq_hz=F)
        got = s_matrix(aca.block, aca.ports, z0=50.0, freq_hz=F,
                       solver=aca.hmatrix_solver)
        self.assertLess(float(np.abs(got.s - ref.s).max()), 1e-6)

    def test_invalid_aca_preconditioner_is_rejected(self):
        spec = _job_spec()
        spec["solver"].update({
            "triangle_acceleration": "aca",
            "triangle_aca_preconditioner": "sor",
        })
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.json"
            path.write_text(json.dumps(spec), encoding="utf-8")
            with self.assertRaises(JobError):
                build(load_job(path), freq_hz=F)

    def test_leaf_size_and_tolerance_are_validated(self):
        _, space, _, _ = _line_problem()
        with self.assertRaises(ValueError):
            assemble_triangle_hmatrix(
                space, FreeSpaceGreen(), F, leaf_size=0)
        with self.assertRaises(ValueError):
            assemble_triangle_hmatrix(
                space, FreeSpaceGreen(), F, tol=-1.0)
        with self.assertRaises(ValueError):
            assemble_triangle_hmatrix(
                space, FreeSpaceGreen(), F, max_rank=0)


if __name__ == "__main__":
    unittest.main()
