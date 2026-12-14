"""Gate 2 tests: free-space full wave.

A delta-gap is a point feed: valid for a thin radiator, invalid for a wide line.
Hence the microstrip-Z0 criterion lives in Gate 5 and dipole resonance stands in
its place here.
"""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np
from scipy.special import j0

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.analysis import solve_ports
from mom2d.assembly import QuadratureConfig, assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.greens.pec_ground import PecGroundGreen
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop

CELL = 1e-3


def sommerfeld_g0(green, rho, dz, f_hz, n1=4000, n2=200000, s_max=9.0):
    """Hankel transform of the spectral kernel, by sin/cosh substitution."""
    k = green._k(f_hz)
    assert abs(k.imag) < 1e-12
    k = k.real

    phi = (np.arange(n1) + 0.5) * (np.pi / 2) / n1
    i1 = np.sum(np.exp(-1j * k * dz * np.cos(phi)) * (k * np.sin(phi) / 2j)
                * j0(k * np.sin(phi) * rho)) * (np.pi / 2 / n1)

    s = (np.arange(n2) + 0.5) * s_max / n2
    i2 = np.sum(np.exp(-k * dz * np.sinh(s)) * (k * np.cosh(s) / 2)
                * j0(k * np.cosh(s) * rho)) * (s_max / n2)
    return (i1 + i2) / (2 * np.pi)


def _patch(nx, ny, cell=CELL):
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    cells = rasterize([rect(0, 0, nx * cell, ny * cell)], grid)
    return grid, cells, RooftopSpace(cells)


def _dipole(n_cells, f_hz, cell=CELL):
    grid = GridSpec(cell, BBox(0.0, 0.0, n_cells * cell, cell))
    cells = rasterize([rect(0, 0, n_cells * cell, cell)], grid)
    space = RooftopSpace(cells)
    spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, cell, cell), axis=0, z0_ohm=50.0)
    k = find_rooftop(space, 0, 0.5 * n_cells * cell, 0.5 * cell, axis=0)
    sol = solve_ports(space, FreeSpaceGreen(), [DeltaGapPort(spec, k)], f_hz,
                      layer_z_m={0: 0.0})
    return sol.z_matrix[0, 0]


class TestSommerfeld(unittest.TestCase):
    def test_spectral_reproduces_spatial(self):
        green = FreeSpaceGreen(eps_r=1.0)
        f, dz = 1e9, 1e-3
        k = green._k(f).real
        for rho in (2e-3, 5e-3, 10e-3):
            numeric = sommerfeld_g0(green, rho, dz, f)
            R = math.hypot(rho, dz)
            exact = np.exp(-1j * k * R) / (4 * math.pi * R)
            self.assertLess(abs(numeric - exact) / abs(exact), 1e-6)

    def test_evanescent_decay_and_reciprocity(self):
        green = FreeSpaceGreen(eps_r=4.3, tan_delta=0.02)
        f = 10e9
        k_rho = 3.0 * green._k(f)
        at_surface = green.spectral(k_rho, 0.0, 0.0, f)
        at_1mm = green.spectral(k_rho, 0.0, 1e-3, f)
        self.assertLess(abs(at_1mm.Gq), abs(at_surface.Gq))
        self.assertAlmostEqual(at_1mm.Gq, green.spectral(k_rho, 1e-3, 0.0, f).Gq, places=18)


class TestGroundImage(unittest.TestCase):
    def test_image_kernel_matches_analytic(self):
        h = 2e-3
        green, free, f = PecGroundGreen(height_m=h), FreeSpaceGreen(), 2e9
        rho = np.array([1e-3, 5e-3, 2e-2])
        ga, _ = green.spatial(rho, h, h, f)
        np.testing.assert_allclose(ga, free.spatial(rho, 0.0, 0.0, f)[0]
                                   - free.spatial(rho, 0.0, 2 * h, f)[0], rtol=1e-12)

    def test_ground_rejects_points_below_plane(self):
        with self.assertRaises(ValueError):
            PecGroundGreen(height_m=1e-3).spatial(np.array([1e-3]), 0.0, 0.0, 1e9)


class TestAssembly(unittest.TestCase):
    def test_reciprocity(self):
        grid, cells, space = _patch(3, 3)
        z = assemble_dense(space, FreeSpaceGreen(), 5e9, layer_z_m={0: 0.0}).z
        self.assertLess(np.max(np.abs(z - z.T)) / np.max(np.abs(z)), 1e-12)
        self.assertGreater(np.min(np.abs(np.diag(z))), 0.0)

    def test_quadrature_convergence(self):
        grid, cells, space = _patch(3, 3)
        res = assemble_dense(space, FreeSpaceGreen(), 5e9, layer_z_m={0: 0.0},
                             cfg=QuadratureConfig(verify=True))
        self.assertLess(res.max_quadrature_delta, 1e-3)
        self.assertGreater(res.max_quadrature_delta, 0.0)

    def test_matrix_rejects_zero_frequency(self):
        grid, cells, space = _patch(2, 2)
        with self.assertRaises(ValueError):
            assemble_dense(space, FreeSpaceGreen(), 0.0)


class TestPhysics(unittest.TestCase):
    def test_short_dipole_is_capacitive(self):
        self.assertLess(_dipole(10, 300e6).imag, 0.0)

    def test_dipole_resonance_near_half_wavelength(self):
        f = 5e9
        lam_cells = 3e8 / f / CELL
        lengths = [26, 28, 30]
        xs = np.array([_dipole(n, f).imag for n in lengths])
        self.assertLess(xs[0], 0.0)
        self.assertGreater(xs[-1], 0.0)

        i = int(np.where(np.sign(xs[:-1]) != np.sign(xs[1:]))[0][0])
        n_res = lengths[i] + (0.0 - xs[i]) * (lengths[i + 1] - lengths[i]) / (xs[i + 1] - xs[i])
        self.assertGreater(n_res / lam_cells, 0.45)
        self.assertLess(n_res / lam_cells, 0.50)

        z_res = _dipole(int(round(n_res)), f)
        self.assertGreater(z_res.real, 45.0)
        self.assertLess(z_res.real, 110.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
