"""Port orientation must scale voltage and current consistently."""

from __future__ import annotations

import pathlib
import sys
import unittest
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.analysis import solve_ports  # noqa: E402
from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.geometry import BBox, GridSpec, rasterize, rect  # noqa: E402
from mom2d.greens.free_space import FreeSpaceGreen  # noqa: E402
from mom2d.ports import (DeltaGapPort, ModalPort, PortSpec,  # noqa: E402
                         find_rooftop)


def _space(cell_m=0.5e-3):
    return SimpleNamespace(n_unknowns=4,
                           cells=SimpleNamespace(
                               grid=SimpleNamespace(cell_m=cell_m)))


class PortDirection(unittest.TestCase):
    def test_delta_gap_flips_both_wave_quantities(self):
        spec = PortSpec("P1", 0, BBox(0.0, 0.0, 1.0, 1.0))
        plus = DeltaGapPort(spec, 3, direction=+1.0)
        minus = DeltaGapPort(spec, 3, direction=-1.0)
        space = _space()
        currents = np.array([0.0, 0.0, 0.0, 2.0 - 1.0j])
        # The source is physical and does not change with the reference
        # direction; only the measured voltage and current flip.
        np.testing.assert_allclose(minus.excitation(space),
                                   plus.excitation(space))
        self.assertAlmostEqual(minus.voltage(space, currents),
                               -plus.voltage(space, currents))
        self.assertAlmostEqual(minus.current(space, currents),
                               -plus.current(space, currents))
        self.assertAlmostEqual(minus.impedance(space, currents),
                               plus.impedance(space, currents))

    def test_modal_port_flips_both_wave_quantities(self):
        spec = PortSpec("P1", 0, BBox(0.0, 0.0, 1.0, 1.0))
        plus = ModalPort(spec, [0, 1], direction=+1.0)
        minus = ModalPort(spec, [0, 1], direction=-1.0)
        space = _space(1.0e-3)
        currents = np.array([1.0 + 2.0j, 3.0 - 1.0j])
        np.testing.assert_allclose(minus.excitation(space),
                                   plus.excitation(space))
        self.assertAlmostEqual(minus.voltage(space, currents),
                               -plus.voltage(space, currents))
        self.assertAlmostEqual(minus.current(space, currents),
                               -plus.current(space, currents))
        self.assertAlmostEqual(minus.impedance(space, currents),
                               plus.impedance(space, currents))

    def test_solve_ports_z_is_invariant_under_a_port_flip(self):
        # Z = V / I; both measured quantities flip, so a one-port Z must not.
        # The old solve built Z from currents only and returned -Z.
        cell = 1.0e-3
        grid = GridSpec(cell, BBox(0.0, 0.0, 3.0 * cell, cell))
        cells = rasterize([rect(0.0, 0.0, 3.0 * cell, cell)], grid)
        space = RooftopSpace(cells)
        k = find_rooftop(space, 0, 1.5 * cell, 0.5 * cell, axis=0)
        spec = PortSpec("feed", 0, BBox(0.0, 0.0, cell, cell))

        def z(direction):
            port = DeltaGapPort(spec, k, direction=direction)
            sol = solve_ports(space, FreeSpaceGreen(), [port], 1e9,
                              layer_z_m={0: 0.0})
            return sol.z_matrix[0, 0]

        self.assertAlmostEqual(z(-1.0), z(+1.0), places=12)


if __name__ == "__main__":
    unittest.main()
