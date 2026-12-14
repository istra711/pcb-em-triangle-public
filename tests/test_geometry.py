"""Gate 1 tests: discretisation."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, Polygon, is_simple, minimum_width, rasterize, rect

CELL = 1e-3


def shoelace(v):
    x, y = v[:, 0], v[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def grid_for(vertices, margin_cells=2.0):
    x0, y0 = vertices.min(axis=0)
    x1, y1 = vertices.max(axis=0)
    m = margin_cells * CELL
    return GridSpec(CELL, BBox(x0 - m, y0 - m, x1 + m, y1 + m))


class TestRasterBasics(unittest.TestCase):
    def test_empty_input_returns_empty_cellset(self):
        cs = rasterize([], GridSpec(CELL, BBox(0, 0, 10 * CELL, 10 * CELL)))
        self.assertEqual(cs.occupancy, {})
        self.assertEqual(cs.unknown_count(), 0)
        self.assertEqual(cs.area_m2(), 0.0)

    def test_axis_aligned_rect_area_within_one_percent(self):
        rng = np.random.default_rng(3)
        worst = 0.0
        for _ in range(10):
            w = int(rng.integers(160, 220)) * CELL
            h = int(rng.integers(160, 220)) * CELL
            x0 = float(rng.uniform(0.0, 3 * CELL))
            y0 = float(rng.uniform(0.0, 3 * CELL))
            poly = rect(x0, y0, x0 + w, y0 + h)
            cs = rasterize([poly], grid_for(poly.vertices))
            worst = max(worst, abs(cs.area_m2() - w * h) / (w * h))
        self.assertLess(worst, 0.01)

    def test_unknown_count_matches_rooftop_space(self):
        grid = GridSpec(CELL, BBox(0, 0, 5 * CELL, 4 * CELL))
        cs = rasterize([rect(0, 0, 5 * CELL, 4 * CELL)], grid)
        self.assertEqual(int(cs.occupancy[0].sum()), 20)
        self.assertEqual(cs.unknown_count(), 31)
        self.assertEqual(RooftopSpace(cs).n_unknowns, cs.unknown_count())

    def test_layers_are_independent(self):
        grid = GridSpec(CELL, BBox(0, 0, 20 * CELL, 20 * CELL))
        cs = rasterize([rect(0, 0, 10 * CELL, 10 * CELL, layer=0),
                        rect(0, 0, 5 * CELL, 5 * CELL, layer=1)], grid)
        self.assertEqual(set(cs.occupancy), {0, 1})
        self.assertEqual(int(cs.occupancy[0].sum()), 100)
        self.assertEqual(int(cs.occupancy[1].sum()), 25)

    def test_overlapping_polygons_union_not_double_counted(self):
        grid = GridSpec(CELL, BBox(0, 0, 150 * CELL, 100 * CELL))
        cs = rasterize([rect(0, 0, 100 * CELL, 100 * CELL),
                        rect(50 * CELL, 0, 150 * CELL, 100 * CELL)], grid)
        self.assertEqual(int(cs.occupancy[0].sum()), 150 * 100)

    def test_rect_helper_matches_polygon(self):
        a = rect(0, 0, 3 * CELL, 2 * CELL)
        b = Polygon(np.array([[0, 0], [3 * CELL, 0], [3 * CELL, 2 * CELL], [0, 2 * CELL]]), 0)
        np.testing.assert_allclose(a.vertices, b.vertices)


class TestThinFeatureRejection(unittest.TestCase):
    def test_thin_trace_rejected(self):
        poly = rect(0, 0, 0.4 * CELL, 50 * CELL)
        with self.assertRaises(ValueError) as ctx:
            rasterize([poly], grid_for(poly.vertices))
        self.assertIn("thinner", str(ctx.exception))
        self.assertIn("refine the grid", str(ctx.exception))

    def test_exactly_one_cell_is_accepted(self):
        poly = rect(0, 0, 1.0 * CELL, 50 * CELL)
        self.assertGreater(rasterize([poly], grid_for(poly.vertices)).area_m2(), 0.0)

    def test_two_cell_trace_is_accepted(self):
        poly = rect(0, 0, 2 * CELL, 50 * CELL)
        self.assertGreater(rasterize([poly], grid_for(poly.vertices)).area_m2(), 0.0)

    def test_check_can_be_disabled(self):
        poly = rect(0, 0, 0.4 * CELL, 50 * CELL)
        cs = rasterize([poly], grid_for(poly.vertices), min_feature_cells=0.0)
        self.assertGreaterEqual(cs.area_m2(), 0.0)

    def test_thin_gap_between_traces_still_allowed(self):
        grid = GridSpec(CELL, BBox(0, 0, 40 * CELL, 20 * CELL))
        cs = rasterize([rect(0, 0, 10 * CELL, 20 * CELL),
                        rect(12 * CELL, 0, 40 * CELL, 20 * CELL)], grid)
        self.assertEqual(int(cs.occupancy[0].sum()), 38 * 20)


class TestGeometryValidation(unittest.TestCase):
    def test_polygon_outside_bbox_rejected(self):
        grid = GridSpec(CELL, BBox(0, 0, 10 * CELL, 10 * CELL))
        with self.assertRaises(ValueError) as ctx:
            rasterize([rect(-5 * CELL, 0, 5 * CELL, 5 * CELL)], grid)
        self.assertIn("outside the grid bbox", str(ctx.exception))

    def test_self_intersecting_polygon_rejected(self):
        bowtie = Polygon(np.array([[0, 0], [10, 10], [10, 0], [0, 10]], dtype=float) * CELL, 0)
        self.assertFalse(is_simple(bowtie.vertices))
        with self.assertRaises(ValueError) as ctx:
            rasterize([bowtie], grid_for(bowtie.vertices))
        self.assertIn("self-intersecting", str(ctx.exception))

    def test_degenerate_polygon_rejected(self):
        flat = Polygon(np.array([[0, 0], [10, 0], [20, 0]], dtype=float) * CELL, 0)
        with self.assertRaises(ValueError):
            rasterize([flat], grid_for(flat.vertices))

    def test_polygon_needs_three_vertices(self):
        with self.assertRaises(ValueError):
            Polygon(np.array([[0.0, 0.0], [1.0, 1.0]]), 0)

    def test_polygon_rejects_bad_shape_and_nan(self):
        with self.assertRaises(ValueError):
            Polygon(np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]), 0)
        with self.assertRaises(ValueError):
            Polygon(np.array([[0.0, 0.0], [1.0, np.nan], [1.0, 1.0]]), 0)


class TestMinimumWidth(unittest.TestCase):
    def test_square(self):
        v = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], dtype=float) * CELL
        self.assertAlmostEqual(minimum_width(v), 10 * CELL, places=12)

    def test_sliver(self):
        v = np.array([[0, 0], [0.5, 0], [0.5, 20], [0, 20]], dtype=float) * CELL
        self.assertAlmostEqual(minimum_width(v), 0.5 * CELL, places=12)

    def test_rotated_square_is_winding_independent(self):
        s = 10 * CELL
        cw = np.array([[0, 0], [0, s], [s, s], [s, 0]], dtype=float)
        self.assertAlmostEqual(minimum_width(cw), s, places=12)
        self.assertAlmostEqual(minimum_width(cw[::-1].copy()), s, places=12)


class TestDivergence(unittest.TestCase):
    def _patch(self, nx, ny):
        grid = GridSpec(CELL, BBox(0, 0, nx * CELL, ny * CELL))
        cs = rasterize([rect(0, 0, nx * CELL, ny * CELL)], grid)
        return cs, RooftopSpace(cs)

    def test_uniform_current_is_divergence_free_in_the_interior(self):
        cs, space = self._patch(3, 3)
        totals = {}
        for k in range(space.n_unknowns):
            if space.unknowns[k].axis != 0:
                continue
            for cell, div in space.divergence(k):
                totals[cell] = totals.get(cell, 0.0) + div
        cell = 1.0 / CELL
        for iy in range(3):
            self.assertAlmostEqual(totals.get((1, iy), 0.0), 0.0, places=6)
            self.assertAlmostEqual(totals.get((0, iy), 0.0), cell, places=6)
            self.assertAlmostEqual(totals.get((2, iy), 0.0), -cell, places=6)

    def test_total_divergence_of_closed_patch_is_zero(self):
        cs, space = self._patch(4, 4)
        total = sum(sum(d for _, d in space.divergence(k)) for k in range(space.n_unknowns))
        self.assertLess(abs(total), 1e-14 * (1.0 / CELL))

    def test_every_interior_edge_has_exactly_one_rooftop(self):
        cs, space = self._patch(4, 4)
        self.assertEqual(space.n_unknowns, 3 * 4 + 4 * 3)
        self.assertEqual(cs.unknown_count(), space.n_unknowns)


class TestAccuracy(unittest.TestCase):
    def test_rotated_square_area(self):
        side = 250 * CELL
        ang = math.radians(45.0)
        c = np.array([math.cos(ang), math.sin(ang)]) * side / 2
        p = np.array([-math.sin(ang), math.cos(ang)]) * side / 2
        centre = np.array([6.0, 6.0]) * 1e-3
        v = np.array([centre + c + p, centre - c + p, centre - c - p, centre + c - p])
        cs = rasterize([Polygon(v, 0)], grid_for(v))
        self.assertLess(abs(cs.area_m2() - shoelace(v)) / shoelace(v), 0.015)

    def test_disc_area_and_refinement_convergence(self):
        radius = 70 * CELL
        ang = np.linspace(0.0, 2 * math.pi, 32, endpoint=False)
        v = np.column_stack([radius * np.cos(ang), radius * np.sin(ang)]) + 100 * CELL
        exact = shoelace(v)

        def run(cell):
            x0, y0 = v.min(axis=0) - 2 * cell
            x1, y1 = v.max(axis=0) + 2 * cell
            cs = rasterize([Polygon(v, 0)], GridSpec(cell, BBox(x0, y0, x1, y1)))
            return abs(cs.area_m2() - exact) / exact

        coarse = run(CELL)
        self.assertLess(coarse, 0.03)
        self.assertLess(run(CELL / 2), coarse)


if __name__ == "__main__":
    unittest.main(verbosity=2)
