"""The STL/STEP exporter, checked without a CAD kernel.

The gates that matter are geometric, not lexical: a closed STL, a volume that
matches the analytic solid, and a STEP whose entity graph is complete.  The
independent check (FreeCAD actually reading it as a valid solid) lives in
``tools/check_export_step.py`` because it needs an external program.
"""

import re
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

from mom2d.basis import RooftopSpace  # noqa: F401  (import side effect: none)
from mom2d.export import (Box, Cylinder, board_bodies, board_solids, mesh,
                          solid_volume, write_step, write_stl)
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.stackup import Layer, Stackup

BOX = Box(0.0, 1.0e-3, 0.0, 0.5e-3, 0.0, 0.25e-3)
CYL = Cylinder(2.0e-3, 0.0, 0.0, 1.0e-3, 0.2e-3, segments=24)


def edge_counts(faces):
    counts = {}
    for tri in faces:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            k = (min(a, b), max(a, b))
            counts[k] = counts.get(k, 0) + 1
    return counts


class SolidTest(unittest.TestCase):
    def test_box_is_watertight_with_its_exact_volume(self):
        v, f = mesh([BOX])[0]
        self.assertEqual(len(f), 12)
        self.assertEqual(len(v), 8)
        self.assertTrue(all(c == 2 for c in edge_counts(f).values()))
        self.assertAlmostEqual(solid_volume(v, f) / BOX.volume(), 1.0, places=12)

    def test_cylinder_is_watertight(self):
        v, f = mesh([CYL])[0]
        self.assertTrue(all(c == 2 for c in edge_counts(f).values()))

    def test_cylinder_volume_matches_the_polygonal_prism(self):
        v, f = mesh([CYL])[0]
        # the written solid is a 24-gon prism, and volume() computes exactly
        # that; the only slack is the 1 nm vertex weld, which shifts r by up to
        # 0.5 nm -> ~1.4e-6 of the volume
        self.assertAlmostEqual(solid_volume(v, f) / CYL.volume(), 1.0, places=5)

    def test_degenerate_solids_are_refused(self):
        with self.assertRaises(ValueError):
            Box(0, 0, 0, 1e-3, 0, 1e-3).polygons()
        with self.assertRaises(ValueError):
            Cylinder(0, 0, 0, 1e-3, 0.0).polygons()
        with self.assertRaises(ValueError):
            Cylinder(0, 0, 0, 1e-3, 0.1e-3, segments=2).polygons()

    def test_copper_thickness_is_upwards(self):
        box = Box(0.0, 1e-3, 0.0, 1e-3, 0.254e-3, 0.254e-3 + 35e-6)
        v, _ = mesh([box])[0]
        self.assertAlmostEqual(v[:, 2].min(), 0.254e-3, places=12)
        self.assertAlmostEqual(v[:, 2].max(), 0.254e-3 + 35e-6, places=12)


class StlTest(unittest.TestCase):
    def test_binary_stl_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_stl(Path(d) / "b.stl", [BOX, CYL])
            raw = p.read_bytes()
            self.assertEqual(len(raw), 84 + 50 * (12 + 92))
            count = struct.unpack("<I", raw[80:84])[0]
            self.assertEqual(count, 12 + 92)
            # recompute the volume from the file, in mm
            tris = np.array([struct.unpack("<12fH", raw[84 + 50 * i:134 + 50 * i])[3:12]
                             for i in range(count)], dtype=float).reshape(-1, 3, 3)
            a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
            vol = np.sum(np.einsum("ij,ij->i", a, np.cross(b, c))) / 6.0
            want = (BOX.volume() + CYL.volume()) * 1e3 ** 3
            self.assertAlmostEqual(vol / want, 1.0, places=5)

    def test_ascii_stl_has_one_solid_and_matching_facets(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_stl(Path(d) / "b.stl", [BOX], binary=False)
            text = p.read_text()
            self.assertTrue(text.startswith("solid "))
            self.assertEqual(text.count("facet normal"), 12)
            self.assertEqual(text.count("endfacet"), 12)


class StepTest(unittest.TestCase):
    def _entities(self, text):
        ids = [int(m.group(1)) for m in re.finditer(r"^#(\d+)=", text, re.M)]
        return ids, text

    def test_entity_graph_is_complete(self):
        text = write_step(Path(tempfile.gettempdir()) / "t.step",
                          [BOX, CYL]).read_text()
        ids, _ = self._entities(text)
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), len(set(ids)))
        defined = set(ids)
        for m in re.finditer(r"#(\d+)", text):
            ref = int(m.group(1))
            self.assertIn(ref, defined, f"dangling reference #{ref}")

    def test_directions_are_unit_vectors(self):
        # DIRECTION is dimensionless.  Formatting it with the millimetre
        # helper multiplied every component by 1000 (a unit normal became
        # 1000 mm long).
        text = write_step(Path(tempfile.gettempdir()) / "dir.step",
                          [BOX]).read_text()
        dirs = re.findall(r"DIRECTION\('',\(([^)]*)\)\)", text)
        self.assertTrue(dirs)
        for values in dirs:
            v = [float(x) for x in values.split(",")]
            self.assertAlmostEqual(float(np.linalg.norm(v)), 1.0, places=9)

    def test_one_brep_per_solid_and_shared_edges(self):
        text = write_step(Path(tempfile.gettempdir()) / "t.step",
                          [BOX, CYL]).read_text()
        self.assertEqual(text.count("MANIFOLD_SOLID_BREP"), 2)
        self.assertEqual(text.count("CLOSED_SHELL"), 2)
        # box 6 faces + open box 2*(n-2) tri faces? no: polygons, so
        # 6 + (24 side + 2 caps) = 32
        self.assertEqual(text.count("ADVANCED_FACE"), 32)
        # box 12 edges; cylinder 2 rings of 24 + 24 verticals = 72; total 84
        self.assertEqual(text.count("EDGE_CURVE"), 84)
        self.assertEqual(text.count("VERTEX_POINT"), 8 + 48)

    def test_file_is_ap214(self):
        text = write_step(Path(tempfile.gettempdir()) / "t.step", [BOX]).read_text()
        self.assertIn("ISO-10303-21;", text)
        self.assertIn("AUTOMOTIVE_DESIGN", text)
        self.assertTrue(text.rstrip().endswith("END-ISO-10303-21;"))


class BoardSolidsTest(unittest.TestCase):
    def test_a_contiguous_region_becomes_one_box(self):
        # a full rectangle is one CAD body, not one box per solved cell
        stack = Stackup((Layer("d", 0.254e-3, eps_r=3.66),))
        grid = GridSpec(0.5e-3, BBox(0.0, 0.0, 2.0e-3, 1.0e-3))
        cells = CellSet(grid=grid, occupancy={0: np.ones((2, 4), dtype=bool)})
        solids = board_solids(stack, cells, {0: 0.0},
                              vias=[(1.0e-3, 0.5e-3, 0.05e-3, -0.254e-3, 0.0)])
        self.assertEqual(sum(isinstance(s, Box) for s in solids), 1 + 1)
        self.assertEqual(sum(isinstance(s, Cylinder) for s in solids), 1)
        copper = sum(s.volume() for s in solids[1:] if isinstance(s, Box))
        self.assertAlmostEqual(copper, 8 * (0.5e-3) ** 2 * 35e-6, places=18)

    def test_disjoint_regions_stay_separate(self):
        stack = Stackup((Layer("d", 0.254e-3, eps_r=3.66),))
        grid = GridSpec(0.5e-3, BBox(0.0, 0.0, 3.0e-3, 1.0e-3))
        mask = np.zeros((2, 6), dtype=bool)
        mask[0, :2] = True
        mask[1, 4:] = True
        cells = CellSet(grid=grid, occupancy={0: mask})
        boxes = [s for s in board_solids(stack, cells, {0: 0.0}) if isinstance(s, Box)]
        self.assertEqual(len(boxes), 1 + 2)

    def test_bodies_are_named_for_cad(self):
        stack = Stackup((Layer("d", 0.254e-3, eps_r=3.66),))
        grid = GridSpec(0.5e-3, BBox(0.0, 0.0, 1.0e-3, 0.5e-3))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, 2), dtype=bool)})
        named = board_bodies(stack, cells, {0: 0.0},
                             vias=[(0.5e-3, 0.25e-3, 0.05e-3, 0.0, 0.254e-3)])
        names = [n for n, _ in named]
        self.assertEqual(names, ["substrate", "L0_copper_0", "via_0"])

    def test_a_layer_with_cells_needs_a_plane(self):
        stack = Stackup((Layer("d", 0.254e-3, eps_r=3.66),))
        grid = GridSpec(0.5e-3, BBox(0.0, 0.0, 1.0e-3, 0.5e-3))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, 2), dtype=bool)})
        with self.assertRaises(KeyError):
            board_solids(stack, cells, {})

    def test_copper_grows_out_of_the_stack(self):
        # z runs into the stack: the strip on the top interface is above z = 0,
        # the ground on the bottom interface below z = total
        stack = Stackup((Layer("d", 0.254e-3, eps_r=3.66),))
        grid = GridSpec(0.5e-3, BBox(0.0, 0.0, 1.0e-3, 0.5e-3))
        mask = np.ones((1, 2), dtype=bool)
        t = 35e-6
        top = board_solids(stack, CellSet(grid=grid, occupancy={0: mask}),
                           {0: 0.0}, copper_t=t, dielectric=False)[0]
        self.assertAlmostEqual(top.z1, 0.0, places=15)
        self.assertAlmostEqual(top.z0, -t, places=15)
        bot = board_solids(stack, CellSet(grid=grid, occupancy={0: mask}),
                           {0: 0.254e-3}, copper_t=t, dielectric=False)[0]
        self.assertAlmostEqual(bot.z0, 0.254e-3, places=15)
        self.assertAlmostEqual(bot.z1, 0.254e-3 + t, places=15)
        mid = board_solids(stack, CellSet(grid=grid, occupancy={0: mask}),
                           {0: 0.127e-3}, copper_t=t, dielectric=False)[0]
        self.assertAlmostEqual(mid.z0 + mid.z1, 2 * 0.127e-3, places=15)


if __name__ == "__main__":
    unittest.main()
