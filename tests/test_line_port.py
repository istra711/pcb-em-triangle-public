"""A line port: source and load on the strip's own end ramp, no via.

`Port(..., horizontal=True)` puts the source/load on the terminal unknown
itself, so the port is the line end and not a via.  That needs
`assemble_block(..., [])` to accept a purely planar structure (no vertical
block, no cross block, no cylinder table).

The physical check is that a one-row line between two 50 ohm line ports is
reciprocal and (nearly) lossless, and that the wave reaches the far end.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.basis import RooftopSpace, X                    # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec        # noqa: E402
from mom2d.greens.layered import LayeredGreen             # noqa: E402
from mom2d.local_patch import PatchBox, local_patch_s    # noqa: E402
from mom2d.multiport import Port, s_matrix                # noqa: E402
from mom2d.stackup import Layer, Stackup                  # noqa: E402
from mom2d.via_assembly import assemble_block             # noqa: E402

F = 1.0e9


def _strip(ncell=10, cell=0.5e-3, b=0.508e-3, eps_r=3.66):
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, cell))
    mask = np.zeros((1, ncell), dtype=bool)
    mask[0, :] = True
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: mask}),
                         terminals=((0, X, 0, 0), (0, X, ncell, 0)))
    green = LayeredGreen(Stackup((Layer("d", b, eps_r=eps_r),)),
                         top="open", bottom="pec")
    return grid, space, green


class LinePort(unittest.TestCase):
    def test_no_via_block_and_matched_line(self):
        grid, space, green = _strip()
        block = assemble_block(space, [], green, F, layer_z_m={0: 0.0}, order=2)
        self.assertEqual(block.n_vertical, 0)
        self.assertEqual(block.n_horizontal, space.n_unknowns)
        self.assertEqual(block.size, space.n_unknowns)

        left = [k for k, u in enumerate(space.unknowns)
                if u.terminal and u.ix == -1]
        right = [k for k, u in enumerate(space.unknowns)
                 if u.terminal and u.ix != -1]
        self.assertEqual((len(left), len(right)), (1, 1))
        ports = [Port("left", left[0], horizontal=True),
                 Port("right", right[0], horizontal=True)]
        pm = s_matrix(block, ports, z0=50.0, freq_hz=F)

        self.assertLess(pm.reciprocity(), 1e-9)
        self.assertLess(pm.passivity(), 1e-6)
        self.assertLess(pm.unitarity(), 2e-3)
        self.assertGreater(abs(pm.s[1, 0]), 0.5)

        keep = list(range(0, block.size, 2))
        pm_schur = s_matrix(block, ports, z0=50.0, freq_hz=F,
                            schur_keep=keep)
        self.assertLess(float(np.abs(pm_schur.s - pm.s).max()), 1e-10)

        cell = space.cells.grid.cell_m
        patch = PatchBox(2 * cell, 0.0, 8 * cell, cell)
        pm_patch = local_patch_s(block, space, ports, patch,
                                 z0=50.0, freq_hz=F)
        self.assertLess(float(np.abs(pm_patch.s - pm.s).max()), 1e-10)


if __name__ == "__main__":
    unittest.main()
