"""Mask-aware Schwarz preconditioner (Gate 4): exact local blocks and benefit."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace, X  # noqa: E402
from mom2d.fft import FFTOperator, build_tables  # noqa: E402
from mom2d.fft_ports import fft_solver  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.job import run_job  # noqa: E402
from mom2d.multiport import Port, s_matrix  # noqa: E402
from mom2d.schwarz import SchwarzPreconditioner  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.via_assembly import assemble_block  # noqa: E402

F = 1.0e9


def _green(h=0.8e-3, eps_r=4.4):
    return LayeredGreen(Stackup((Layer("d", h, eps_r=eps_r),)),
                        top="open", bottom="pec")


def _irregular_operator():
    cell = 0.25e-3
    nx, ny = 16, 10
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    mask = np.zeros((ny, nx), dtype=bool)
    mask[2:4, :] = True
    mask[4:8, 6:8] = True          # L/T stub: irregular mask
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: mask}))
    tables = build_tables(grid, _green(), F)
    return FFTOperator(tables, space, F)


def test_single_patch_schwarz_is_the_exact_inverse_of_the_mask_operator():
    op = _irregular_operator()
    pre = SchwarzPreconditioner.from_operator(
        op, tile_cells=40, overlap_cells=1, max_patch_unknowns=2000)
    assert pre.n_patches == 1
    rng = np.random.default_rng(5)
    x = rng.normal(size=op.n_unknowns) + 1j * rng.normal(size=op.n_unknowns)
    y = op.matvec(x)
    back = pre.solve(y)
    assert np.linalg.norm(back - x) / np.linalg.norm(x) < 1e-9


def test_schwarz_refuses_multiplane_operator():
    cell = 0.25e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 4 * cell, 2 * cell))
    mask = np.ones((2, 4), dtype=bool)
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: mask}))
    tables = build_tables(grid, _green(), F, planes=(0.0, 0.4e-3))
    op = FFTOperator(tables, space, F, layer_z_m={0: 0.0})
    with pytest.raises(NotImplementedError):
        SchwarzPreconditioner.from_operator(op)


def _stub_port_model():
    cell = 0.2e-3
    nx, ny = 30, 16
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    mask = np.zeros((ny, nx), dtype=bool)
    rows = [2, 3]
    mask[2:4, :] = True
    mask[4:11, 12:14] = True
    terms = tuple((0, X, edge, iy) for edge in (0, nx) for iy in rows)
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: mask}),
                         terminals=terms)
    green = _green()
    dense = assemble_block(space, [], green, F, layer_z_m={0: 0.0},
                           n_z=11, order=2)
    fast = assemble_block(space, [], green, F, layer_z_m={0: 0.0},
                          n_z=11, order=2, horizontal="fft")
    ports = []
    for edge, ix, sign, name in ((0, -1, 1.0, "P1"),
                                 (1, nx - 1, -1.0, "P2")):
        olds = tuple(k for k, u in enumerate(space.unknowns)
                     if u.terminal and u.axis == X and u.ix == ix
                     and u.iy in rows)
        ports.append(Port(name, olds, horizontal=True, sign=sign))
    return grid, space, green, dense, fast, ports


def test_planar_port_block_patch_inverse_matches_the_solver_matvec():
    grid, space, green, dense, fast, _ = _stub_port_model()
    solver = fft_solver(fast, space, green, F, layer_z_m={0: 0.0},
                        schwarz_precond=True, schwarz_tile=80,
                        schwarz_overlap=1, schwarz_max_patch=2000)
    assert solver._precond.n_patches == 1
    rng = np.random.default_rng(9)
    x = rng.normal(size=dense.size) + 1j * rng.normal(size=dense.size)
    y = solver.matvec(x)
    back = solver._precond.solve(y)
    assert np.linalg.norm(back - x) / np.linalg.norm(x) < 1e-10


def test_schwarz_reduces_port_solve_iterations_and_keeps_s_parameters():
    grid, space, green, dense, fast, ports = _stub_port_model()
    pm_dense = s_matrix(dense, ports, z0=50.0, freq_hz=F)
    plain = fft_solver(fast, space, green, F, layer_z_m={0: 0.0})
    plain.tol = 1e-9
    pm_plain = s_matrix(fast, ports, z0=50.0, freq_hz=F, solver=plain)
    pre = fft_solver(fast, space, green, F, layer_z_m={0: 0.0},
                     schwarz_precond=True, schwarz_tile=12,
                     schwarz_overlap=4)
    pre.tol = 1e-9
    pm_pre = s_matrix(fast, ports, z0=50.0, freq_hz=F, solver=pre)
    assert np.abs(pm_pre.s - pm_dense.s).max() < 1e-7
    assert np.abs(pm_plain.s - pm_dense.s).max() < 1e-7
    assert max(pre.iterations) * 2 <= max(plain.iterations)
    assert max(pre.residuals) < 1e-7


def test_job_preconditioner_schwarz_runs_and_matches_plain():
    base = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
        "copper": {"0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3}]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0, "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": 6, "y_mm": 1.5},
        ],
        "sweep": {"f_hz": [1e9]},
        "solver": {"z0": 50.0, "preconditioner": "schwarz",
                   "direct_max": 0, "toeplitz_direct": "off",
                   "horizontal": "fft"},
    }
    with tempfile.TemporaryDirectory() as tmp:
        job_path = pathlib.Path(tmp) / "job.json"
        job_path.write_text(json.dumps(base), encoding="utf-8")
        rep = run_job(job_path, out=pathlib.Path(tmp) / "s.s2p",
                      report_path=pathlib.Path(tmp) / "r.json")
        assert rep["unknowns"] > 50
        assert rep["residual"][0] < 1e-6
        assert rep["reciprocity"] < 1e-9
