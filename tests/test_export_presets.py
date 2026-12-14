"""The export presets keep logical bodies apart, not one compound.

`board` and `g4` are the geometries the solver actually ran; this pins the
split (dielectric, L1, L2, ground, one body per via) so a later merge cannot
quietly turn the STEP back into a single solid.

Since 2026-11-05 the dielectric is also **split around the buried copper**: a
buried trace written as a solid inside the substrate is an overlap, and a CAD
import resolves that by material priority -- if the dielectric wins, the trace
is not metal.  That happened with `exports/board.step`, so the pieces are
checked for disjointness here.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from export_board import board, g4                       # noqa: E402
from mom2d.export import (Box, Cylinder, bodies,          # noqa: E402
                          board_bodies)
from mom2d.geometry import BBox, CellSet, GridSpec       # noqa: E402
from mom2d.stackup import Layer, Stackup                 # noqa: E402


def _overlap(a, b):
    """True when two axis-aligned boxes share a volume of positive measure."""
    return (min(a.x1, b.x1) - max(a.x0, b.x0) > 1e-15
            and min(a.y1, b.y1) - max(a.y0, b.y0) > 1e-15
            and min(a.z1, b.z1) - max(a.z0, b.z0) > 1e-15)


class ExportPresets(unittest.TestCase):
    def test_board_has_logical_bodies(self):
        items = bodies(board())
        names = [n for n, _ in items]
        self.assertEqual(len(names), len(set(names)), "duplicate body names")
        self.assertIn("L1_trace", names)
        self.assertIn("L2_trace", names)
        self.assertIn("L3_ground", names)
        self.assertEqual(sorted(n for n in names if n.startswith("via_")),
                         ["via_0", "via_1", "via_2", "via_3"])
        self.assertEqual(sum(isinstance(s, Cylinder) for _, s in items), 4)
        # the dielectric is a set of pieces, named substrate_<k>
        sub = sorted(n for n in names if n.startswith("substrate"))
        self.assertEqual(sub, [f"substrate_{k}" for k in range(len(sub))])
        self.assertGreater(len(sub), 1, "buried copper should split the slab")

    def test_g4_has_logical_bodies(self):
        items = bodies(g4())
        names = [n for n, _ in items]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(sum(isinstance(s, Cylinder) for _, s in items), 24)
        self.assertIn("L1_trace", names)
        self.assertIn("L2_trace", names)
        self.assertIn("L3_ground", names)

    def test_box_bodies_do_not_overlap(self):
        # the defect that broke the STEP import: the buried trace sat inside
        # the substrate.  Cylinders (vias) are excluded -- they are inserts.
        for maker in (board, g4):
            boxes = [s for _, s in bodies(maker()) if isinstance(s, Box)]
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    self.assertFalse(_overlap(boxes[i], boxes[j]),
                                     f"boxes {i} and {j} overlap")

    def test_copper_on_a_dielectric_interface_does_not_overlap(self):
        # A trace centred on the boundary between two 0.5 mm layers used to
        # straddle both substrates: [0.4825, 0.5175] mm inside [0, 0.5] and
        # [0.5, 1.0].  Both slabs must be carved around it.
        h, cell = 0.5e-3, 0.5e-3
        grid = GridSpec(cell, BBox(0.0, 0.0, 2.0e-3, 1.0e-3))
        mask = np.zeros((2, 4), dtype=bool)
        mask[0, :] = True
        cells = CellSet(grid=grid, occupancy={1: mask})
        stack = Stackup((Layer("a", h, eps_r=3.66),
                         Layer("b", h, eps_r=3.66)))
        items = board_bodies(stack, cells, {1: h}, copper_t=35e-6)
        boxes = [s for _, s in items if isinstance(s, Box)]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                self.assertFalse(_overlap(boxes[i], boxes[j]),
                                 f"boxes {i} and {j} overlap")
        sub = [s for n, s in items if n.startswith("substrate")]
        copper = [s for n, s in items if n.startswith("L1_copper")]
        self.assertTrue(copper)
        slab = 2.0 * h * 3.0e-3 * 2.0e-3
        filled = sum(s.volume() for s in sub) + sum(s.volume() for s in copper)
        self.assertAlmostEqual(filled, slab, places=15)

    def test_dielectric_volume_is_the_slab_minus_the_buried_copper(self):
        # the substrate pieces plus the buried L2 copper must fill the slab:
        # nothing lost in the split, nothing counted twice
        for maker in (board, g4):
            items = bodies(maker())
            sub = [s for n, s in items if n.startswith("substrate")]
            slab = ((max(s.x1 for s in sub) - min(s.x0 for s in sub))
                    * (max(s.y1 for s in sub) - min(s.y0 for s in sub))
                    * (max(s.z1 for s in sub) - min(s.z0 for s in sub)))
            filled = (sum(s.volume() for s in sub)
                      + sum(s.volume() for n, s in items if n.startswith("L2_")))
            self.assertGreater(len(sub), 1)
            self.assertAlmostEqual(filled, slab, places=15)

    def test_copper_is_inside_the_outline(self):
        for maker in (board, g4):
            items = bodies(maker())
            sub = [s for n, s in items if n.startswith("substrate")]
            xlo = min(s.x0 for s in sub)
            xhi = max(s.x1 for s in sub)
            ylo = min(s.y0 for s in sub)
            yhi = max(s.y1 for s in sub)
            for name, s in items:
                if isinstance(s, Box):
                    self.assertGreaterEqual(s.x0, xlo - 1e-15, name)
                    self.assertLessEqual(s.x1, xhi + 1e-15, name)
                    self.assertGreaterEqual(s.y0, ylo - 1e-15, name)
                    self.assertLessEqual(s.y1, yhi + 1e-15, name)


if __name__ == "__main__":
    unittest.main()
