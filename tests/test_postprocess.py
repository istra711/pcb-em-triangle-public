"""Free-space far field and radiated power (postprocess)."""

from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.postprocess import (C0, ETA0, MU0, far_field,  # noqa: E402
                                radiated_power)


def _space(nx=2, ny=1, cell=1e-3, occupancy=None):
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    if occupancy is None:
        occupancy = np.ones((ny, nx), dtype=bool)
    return RooftopSpace(CellSet(grid=grid, occupancy={0: occupancy})), cell


def test_far_field_matches_direct_surface_quadrature():
    space, cell = _space(4, 2, 1e-3)
    rng = np.random.default_rng(7)
    cur = rng.normal(size=space.n_unknowns) + 1j * rng.normal(
        size=space.n_unknowns)
    f = 1.0e9
    k = 2.0 * np.pi * f / C0
    grid = space.cells.grid
    from mom2d.assembly import shape_value
    # independent direct quadrature of the rooftop surfaces at one direction
    theta, phi = 0.7, 0.4
    khat = np.array([np.sin(theta) * np.cos(phi),
                     np.sin(theta) * np.sin(phi), np.cos(theta)])
    qx, qw = np.polynomial.legendre.leggauss(6)
    qx = 0.5 * (qx + 1.0)
    qw = 0.5 * qw
    F = np.zeros(3, dtype=complex)
    for idx, u in enumerate(space.unknowns):
        c = cur[idx]
        if c == 0.0:
            continue
        # support cells, same mask logic as shape_cells
        from mom2d.assembly import shape_cells
        for cx, cy in shape_cells(
                u.axis, u.ix, u.iy,
                space.cells.occupancy.get(u.layer)):
            x0 = grid.bbox.x0 + cx * cell
            y0 = grid.bbox.y0 + cy * cell
            xs = x0 + qx * cell
            ys = y0 + qx * cell
            X, Y = np.meshgrid(xs, ys, indexing="ij")
            W = np.outer(qw, qw) * cell * cell
            fv, _ = shape_value(u.axis, u.ix, u.iy, X, Y, grid)
            phase = np.exp(1j * k * (khat[0] * X + khat[1] * Y))
            F[u.axis] += c * np.sum(W * fv * phase)
    F_t = F - np.dot(F, khat) * khat
    omega = 2.0 * np.pi * f
    want = (-1j * omega * MU0 * np.exp(-1j * k) / (4.0 * np.pi)) * F_t
    got = far_field(cur, space, f, theta, phi)
    np.testing.assert_allclose(got, want, rtol=2e-5, atol=1e-15)


def test_short_dipole_power_matches_analytic_formula():
    space, cell = _space(2, 1, 1e-3)
    cur = np.array([1.0 + 0.0j])
    f = 1.0e9
    k = 2.0 * np.pi * f / C0
    moment = cell * cell             # INT J dA for coefficient 1 A/m
    analytic = ETA0 * k * k * moment * moment / (12.0 * np.pi)
    full = radiated_power(cur, space, f, n_theta=181, n_phi=91,
                          hemisphere=False)
    hemi = radiated_power(cur, space, f)
    assert full == pytest.approx(analytic, rel=1e-3)
    assert hemi == pytest.approx(0.5 * full, rel=1e-3)


def test_far_field_pattern_orientation_and_validation():
    space, cell = _space(2, 1, 1e-3)
    cur = np.array([1.0 + 0.0j])
    # electric far field parallel to the x-directed source in the broadside
    # z direction and zero along the source axis (theta=pi/2, phi=0)
    broad = far_field(cur, space, 1e9, 0.0, 0.0)
    along = far_field(cur, space, 1e9, 0.5 * np.pi, 0.0)
    assert abs(broad[0]) > 1e-4
    assert abs(along).max() < 1e-12 * abs(broad[0])
    # y-directed rooftop swaps the null direction
    space_y, _ = _space(1, 2, 1e-3)
    cur_y = np.array([1.0 + 0.0j])
    along_y = far_field(cur_y, space_y, 1e9, 0.5 * np.pi, 0.5 * np.pi)
    assert abs(along_y).max() < 1e-12
    with pytest.raises(ValueError):
        far_field(np.ones(2), space, 1e9, 0.0, 0.0)
    with pytest.raises(ValueError):
        far_field(cur, space, 0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        radiated_power(cur, space, 1e9, n_theta=2)
