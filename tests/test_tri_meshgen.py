"""Mesher contracts: exact rectangles, polygon unions, prototype polygons."""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.tri_meshgen import (MeshError, graded_axis,       # noqa: E402
                               graded_rectangle_mesh, mesh_polygons,
                               polygon_mesh, rectangle_mesh)


class RectangleMesh(unittest.TestCase):
    def test_exact_area_and_max_edge(self):
        m = rectangle_mesh(0.0, 0.0, 2e-3, 1e-3, 0.5e-3)
        self.assertAlmostEqual(m.area_m2, 2e-6, places=15)
        self.assertEqual(m.n_triangles, 16)
        self.assertEqual(m.n_boundary_edges, 12)
        # The structured split's diagonal is the longest edge; it cannot
        # exceed the cell diagonal even though the axis edges honour max_edge.
        self.assertLessEqual(m.max_edge_length, 0.5e-3 * np.sqrt(2) + 1e-15)

    def test_near_integer_ratio_does_not_add_a_row(self):
        # (8.89 - 6.35) / 0.635 rounds to 4.000000000000001, which used to
        # produce five rows and an unnecessary extra strip of triangles.
        m = rectangle_mesh(0.0, 6.35, 20.32, 8.89, 0.635)
        self.assertEqual(m.n_triangles, 256)
        self.assertEqual(m.n_vertices, 165)
        self.assertAlmostEqual(m.max_edge_length, 0.635 * np.sqrt(2.0),
                               places=12)

    def test_bad_arguments_are_refused(self):
        with self.assertRaises(MeshError):
            rectangle_mesh(0.0, 0.0, 0.0, 1.0, 0.5)
        with self.assertRaises(MeshError):
            rectangle_mesh(0.0, 0.0, 1.0, 1.0, 0.0)


class GradedRectangle(unittest.TestCase):
    def test_axis_refines_both_ends_and_keeps_the_ends(self):
        coords = graded_axis(0.0, 10.0, 1.0, fine=0.2, width=1.0)
        self.assertEqual(coords[0], 0.0)
        self.assertEqual(coords[-1], 10.0)
        self.assertTrue(np.all(np.diff(coords) > 0.0))
        steps = np.diff(coords)
        near = (coords[:-1] < 1.0) | (coords[:-1] > 9.0)
        self.assertLessEqual(steps[near].max(), 0.2 + 1e-12)
        self.assertGreater(steps.max(), 0.9)

    def test_short_interval_still_has_a_positive_grid(self):
        coords = graded_axis(0.0, 1.0, 0.5, fine=0.1, width=0.6)
        self.assertEqual(coords[0], 0.0)
        self.assertEqual(coords[-1], 1.0)
        self.assertTrue(np.all(np.diff(coords) > 0.0))

    def test_graded_rectangle_area_quality_and_chain(self):
        coarse = 0.5e-3
        x_fine, x_width = 0.2e-3, 1.0e-3
        y_fine, y_width = 0.2e-3, 0.4e-3
        m = graded_rectangle_mesh(0.0, 0.0, 10e-3, 2e-3, coarse,
                                  x_fine=x_fine, x_width=x_width,
                                  y_fine=y_fine, y_width=y_width)
        self.assertAlmostEqual(m.area_m2, 20e-6, places=15)
        self.assertEqual(m.quality().inverted, 0)
        self.assertGreaterEqual(m.quality().min_angle_deg, 10.0)
        self.assertLessEqual(m.max_edge_length, coarse * np.sqrt(2.0) + 1e-15)
        ys = graded_axis(0.0, 2e-3, coarse, fine=y_fine, width=y_width)
        self.assertEqual(m.boundary_chain_at_x(0.0, 1e-3).size, len(ys) - 1)
        self.assertGreater(len(ys) - 1, max(1, int(round(2e-3 / coarse))))

    def test_fine_spacing_must_not_exceed_coarse(self):
        with self.assertRaises(MeshError):
            graded_axis(0.0, 1.0, 0.2, fine=0.3)


class PolygonUnion(unittest.TestCase):
    def test_touching_rectangles_become_one_conductor(self):
        from shapely.geometry import box

        meshes = mesh_polygons([box(0.0, 0.0, 2.0, 1.0),
                                box(2.0, 0.0, 4.0, 1.0)], 0.5)
        self.assertEqual(len(meshes), 1)
        self.assertAlmostEqual(meshes[0].area_m2, 4.0, places=12)
        self.assertEqual(meshes[0].bbox, (0.0, 0.0, 4.0, 1.0))

    def test_disjoint_rectangles_are_separate_meshes(self):
        from shapely.geometry import box

        meshes = mesh_polygons([box(0.0, 0.0, 1.0, 1.0),
                                box(2.0, 0.0, 3.0, 1.0)], 0.5)
        self.assertEqual(len(meshes), 2)
        self.assertAlmostEqual(sum(m.area_m2 for m in meshes), 2.0, places=12)

    def test_empty_input_is_refused(self):
        with self.assertRaises(MeshError):
            mesh_polygons([], 0.5)

    def test_convex_polygon_prototype(self):
        from shapely.geometry import Polygon

        poly = Polygon([(0.0, 0.0), (2.0, 1.0), (0.0, 2.0), (-2.0, 1.0)])
        mesh = polygon_mesh(poly, 0.5, min_angle_deg=1.0)
        self.assertAlmostEqual(mesh.area_m2, poly.area, places=8)
        self.assertGreater(mesh.n_triangles, 8)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertGreaterEqual(mesh.quality().min_angle_deg, 1.0)

    def test_u_shape_is_meshed_without_lost_area(self):
        from shapely.geometry import Polygon

        # A 10 x 10 U with 2 mm arms and a 6 x 8 notch.  This is the shape a
        # hairpin or a U-bend presents; uniform refinement must not fill the
        # notch or lose the inner corners.
        poly = Polygon([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0),
                        (8.0, 10.0), (8.0, 2.0), (2.0, 2.0),
                        (2.0, 10.0), (0.0, 10.0)])
        mesh = polygon_mesh(poly, 0.5, min_angle_deg=5.0)
        self.assertAlmostEqual(mesh.area_m2 / poly.area, 1.0, places=10)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertGreaterEqual(mesh.quality().min_angle_deg, 5.0)
        self.assertGreater(mesh.n_boundary_edges, 8)

    def test_circular_polygon_is_meshed(self):
        from shapely.geometry import Point

        # A 64-gon approximation of a circle; the boundary densification and
        # the centroid filter must keep the area and a usable minimum angle.
        poly = Point(0.0, 0.0).buffer(5.0, resolution=64)
        mesh = polygon_mesh(poly, 0.5, min_angle_deg=5.0)
        self.assertAlmostEqual(mesh.area_m2 / poly.area, 1.0, places=10)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertGreaterEqual(mesh.quality().min_angle_deg, 5.0)


if __name__ == "__main__":
    unittest.main()
