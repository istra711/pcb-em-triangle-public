"""Free-space and layered far field and radiated power (postprocess)."""

from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.greens.free_space import FreeSpaceGreen  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.postprocess import (C0, ETA0, MU0, _trapz, far_field,  # noqa: E402
                                radiated_power)
from mom2d.stackup import Layer, Stackup  # noqa: E402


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


def test_layered_open_air_stack_matches_free_space():
    space, _ = _space(4, 2, 1e-3)
    rng = np.random.default_rng(9)
    cur = rng.normal(size=space.n_unknowns) + 1j * rng.normal(
        size=space.n_unknowns)
    f = 1.0e9
    th, ph = np.meshgrid(np.linspace(0.0, 0.5 * np.pi, 7),
                         np.linspace(0.0, 2.0 * np.pi, 5), indexing="ij")
    air = LayeredGreen(Stackup((Layer("air", 0.04, eps_r=1.0),)),
                       top="open", bottom="open", top_eps_r=1.0)
    E0 = far_field(cur, space, f, th, ph)
    E = far_field(cur, space, f, th, ph, green=air)
    np.testing.assert_allclose(E, E0, rtol=1e-12, atol=1e-18)
    P0 = radiated_power(cur, space, f)
    P = radiated_power(cur, space, f, green=air)
    assert P == pytest.approx(P0, rel=1e-12)


def test_layered_pec_image_factor_and_radiated_power():
    space, cell = _space(2, 1, 1e-3)
    cur = np.array([1.0 + 0.0j])
    f = 1.0e9
    k = 2.0 * np.pi * f / C0
    for frac in (0.25, 0.5):
        h = frac * C0 / f
        stack = Stackup((Layer("air", h, eps_r=1.0),))
        green = LayeredGreen(stack, top="open", bottom="pec", top_eps_r=1.0)
        th = np.array([0.0, 0.45, 1.1, 1.45])
        ph = np.array([0.0, 0.8, 2.2, 0.4])
        E0 = far_field(cur, space, f, th, ph)
        E = far_field(cur, space, f, th, ph, green=green)
        factor = 1.0 - np.exp(-2j * k * h * np.cos(th))  # horizontal image
        np.testing.assert_allclose(E, E0 * factor[:, None],
                                   rtol=1e-12, atol=1e-18)
        Es = far_field(cur, space, f, th, ph, stackup=stack)
        np.testing.assert_allclose(Es, E, rtol=1e-12, atol=1e-18)
        # The exact grazing point stays finite (regularised branch).
        graze = far_field(cur, space, f, 0.5 * np.pi, 0.4, green=green)
        assert np.all(np.isfinite(graze))
        # Radiated-power ratio against an independent quadrature of the short
        # dipole pattern times |1 - exp(-2j k h cos(theta))|^2.
        P_free = radiated_power(cur, space, f, n_theta=181, n_phi=91)
        P = radiated_power(cur, space, f, n_theta=181, n_phi=91,
                           green=green)
        thq = np.linspace(0.0, 0.5 * np.pi, 361)
        phq = np.linspace(0.0, 2.0 * np.pi, 181)
        tt, pp = np.meshgrid(thq, phq, indexing="ij")
        weight = (1.0 - (np.sin(tt) * np.cos(pp)) ** 2) * np.sin(tt)
        img = np.abs(1.0 - np.exp(-2j * k * h * np.cos(tt))) ** 2
        ref = (_trapz(_trapz(weight * img, phq, axis=1), thq, axis=0)
               / _trapz(_trapz(weight, phq, axis=1), thq, axis=0))
        assert P / P_free == pytest.approx(ref, rel=1e-3)
        # A PEC bottom has no lower half-space field.
        assert radiated_power(cur, space, f, green=green,
                              hemisphere=False) == pytest.approx(P, rel=1e-12)


def test_layered_grounded_slab_broadside_reflection():
    space, _ = _space(2, 1, 1e-3)
    cur = np.array([1.0 + 0.0j])
    f = 2.0e9
    t = 1.6e-3
    eps_r = 4.4
    green = LayeredGreen(Stackup((Layer("ro4350b", t, eps_r=eps_r,
                                        tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    E0 = far_field(cur, space, f, 0.0, 0.0)
    E = far_field(cur, space, f, 0.0, 0.0, green=green)
    k = 2.0 * np.pi * f / C0
    kd = k * np.sqrt(eps_r)
    zd = ETA0 / np.sqrt(eps_r)
    zin = 1j * zd * np.tan(kd * t)      # PEC-shorted slab input impedance
    R = (zin - ETA0) / (zin + ETA0)
    np.testing.assert_allclose(E, E0 * (1.0 + R), rtol=1e-12, atol=1e-18)
    P = radiated_power(cur, space, f, green=green)
    P_free = radiated_power(cur, space, f)
    assert P > 0.0 and np.isfinite(P) and P != pytest.approx(P_free)


def test_layered_far_field_validation_and_buried_refusal():
    space, _ = _space(2, 1, 1e-3)
    cur = np.array([1.0 + 0.0j])
    f = 1.0e9
    stack = Stackup((Layer("air", 0.01, eps_r=1.0),))
    green = LayeredGreen(stack, top="open", bottom="open", top_eps_r=1.0)
    with pytest.raises(ValueError):
        far_field(cur, space, f, 0.6 * np.pi, 0.0, green=green)
    with pytest.raises(ValueError):
        far_field(cur, space, f, 0.0, 0.0, green=green, stackup=stack)
    with pytest.raises(TypeError):
        far_field(cur, space, f, 0.0, 0.0, green=FreeSpaceGreen())
    top_pec = LayeredGreen(stack, top="pec", bottom="pec",
                           top_eps_r=1.0)
    with pytest.raises(ValueError):
        far_field(cur, space, f, 0.0, 0.0, green=top_pec)
    with pytest.raises(NotImplementedError):
        radiated_power(cur, space, f, green=green, hemisphere=False)

    # Buried horizontal currents are refused, not silently placed at z = 0.
    grid = GridSpec(1e-3, BBox(0.0, 0.0, 2e-3, 1e-3))
    buried = RooftopSpace(CellSet(grid=grid,
                                  occupancy={1: np.ones((1, 2), dtype=bool)}))
    with pytest.raises(NotImplementedError):
        far_field(np.array([1.0 + 0.0j]), buried, f, 0.0, 0.0,
                  green=green)
    with pytest.raises(NotImplementedError):
        far_field(cur, space, f, 0.0, 0.0, green=green,
                  layer_z_m={0: 0.4e-3})
