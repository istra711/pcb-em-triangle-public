"""Gate 5 tests: ports and S-parameters.

Status recorded here
--------------------
The full-width port works: current flows the whole length of the strip and
decays smoothly towards the open end. What the tests assert is therefore the
measured behaviour, not a hoped-for one.

At 2 GHz a 12x4-cell strip 2 cells above a PEC ground is 0.07 wavelengths long,
so it is electrically a capacitor: |S11| = 1.000 and |S21| = 0.012 against a
50 ohm reference. That is correct physics. Two earlier explanations for it (a
wrong feed orientation, then a failure to launch a mode) were both wrong and are
retracted in validation/acceptance.md.

Gate 5 remains OPEN because a quantitative Z0 needs structure that does not
exist yet: a real cut in the metal at each port plane, a 50 ohm termination, a
line of at least a quarter wavelength, and a mesh near 20 cells per substrate
height (these tests run at 2).
"""

from __future__ import annotations

import math
import pathlib
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.analysis import line_z0, solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.pec_ground import PecGroundGreen
from mom2d.ports import ModalPort, PortSpec, find_rooftops_on_edge
from mom2d.sparams import read_touchstone, write_touchstone

CELL = 1e-3
ETA0 = 376.730313668


def hammerstad_air(u: float) -> float:
    if u <= 1.0:
        f = 6.0 + (2 * math.pi - 6.0) * math.exp(-(30.666 / u) ** 0.7528)
        return (ETA0 / (2 * math.pi)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))
    return ETA0 / (u + 1.393 + 0.667 * math.log(u + 1.444))


def build_line(width_cells: int, length_cells: int, height_cells: int):
    w, L, h = width_cells * CELL, length_cells * CELL, height_cells * CELL
    grid = GridSpec(CELL, BBox(0.0, 0.0, L, w))
    cells = rasterize([rect(0, 0, L, w)], grid)
    space = RooftopSpace(cells)
    green = PecGroundGreen(height_m=h)
    left = find_rooftops_on_edge(space, 0, CELL, axis=0)
    right = find_rooftops_on_edge(space, 0, L - CELL, axis=0)
    p1 = ModalPort(PortSpec("p1", 0, BBox(0, 0, CELL, w), axis=0), left, direction=+1.0)
    p2 = ModalPort(PortSpec("p2", 0, BBox(0, 0, CELL, w), axis=0), right, direction=+1.0)
    return space, green, [p1, p2], h


class TestTouchstone(unittest.TestCase):
    def test_round_trip(self):
        rng = np.random.default_rng(5)
        freqs = np.array([1e9, 2e9, 3e9])
        s = rng.normal(size=(3, 2, 2)) + 1j * rng.normal(size=(3, 2, 2))
        path = str(pathlib.Path(tempfile.gettempdir()) / "mom2d_roundtrip.s2p")
        write_touchstone(path, freqs, s, z0=50.0)
        f2, s2, z0 = read_touchstone(path)
        np.testing.assert_allclose(f2, freqs, rtol=1e-12)
        np.testing.assert_allclose(s2, s, rtol=1e-11, atol=1e-13)
        self.assertAlmostEqual(z0, 50.0)

    def test_column_major_order(self):
        s = np.array([[[0.1, 0.2], [0.3, 0.4]]], dtype=complex)
        path = str(pathlib.Path(tempfile.gettempdir()) / "mom2d_order.s2p")
        write_touchstone(path, np.array([1e9]), s)
        _, back, _ = read_touchstone(path)
        np.testing.assert_allclose(back, s, atol=1e-15)

    def test_rejects_bad_shape(self):
        with self.assertRaises(ValueError):
            write_touchstone("x.s2p", np.array([1e9]), np.zeros((2, 2)))


class TestPorts(unittest.TestCase):
    def test_port_spans_the_strip_width(self):
        space, green, ports, h = build_line(4, 12, 2)
        self.assertEqual(len(ports[0].basis_indices), 4)
        self.assertEqual(len(ports[1].basis_indices), 4)

    def test_port_requires_rooftops(self):
        space, green, ports, h = build_line(4, 12, 2)
        with self.assertRaises(ValueError):
            find_rooftops_on_edge(space, 0, 99.0, axis=0)


class TestLineProperties(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.space, cls.green, cls.ports, cls.h = build_line(4, 12, 2)
        cls.sol = solve_ports(cls.space, cls.green, cls.ports, 2e9, layer_z_m={0: cls.h})

    def test_reciprocity(self):
        """The operator is reciprocal, so the port matrix must be symmetric."""
        s = self.sol.s_matrix
        self.assertLess(abs(s[0, 1] - s[1, 0]), 1e-9)

    def test_passivity(self):
        s = self.sol.s_matrix
        total = abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2
        self.assertLessEqual(total, 1.02, f"|S11|^2+|S21|^2 = {total}")

    def test_open_ended_short_line_reflects(self):
        """Correct physics: 11 mm at 2 GHz is a capacitor, not a broken feed."""
        s = self.sol.s_matrix
        self.assertGreater(abs(s[0, 0]), 0.99)
        self.assertLess(abs(s[1, 0]), 0.05)

    def test_current_reaches_the_open_end(self):
        """A broken feed would show current dying within a cell or two."""
        i1 = self.sol.currents[:, 0]
        per_column: dict[int, float] = {}
        for k, u in enumerate(self.space.unknowns):
            if u.axis == 0:
                per_column[u.ix] = per_column.get(u.ix, 0.0) + abs(i1[k])
        self.assertGreater(per_column[0], 1.0, per_column)
        self.assertGreater(per_column[5], 0.3, per_column)
        self.assertLess(per_column[max(per_column)], 0.3, per_column)

    def test_z0_extraction_is_ill_conditioned_here(self):
        """Z11^2 - Z12^2 cancels to a negative number on a short open line.

        Recorded rather than asserted away: this is why no Z0 figure is quoted.
        """
        z0 = line_z0(self.sol.z_matrix)
        self.assertTrue(np.isfinite(z0))
        self.assertLess(abs(np.real(z0)), 1.0, f"unexpected real Z0: {z0}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
