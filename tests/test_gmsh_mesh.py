"""Gmsh backend: arbitrary polygons, holes and a local size field.

These tests are skipped when the optional ``gmsh`` package is absent.  They pin
the two cases the structured mesher cannot grade well: a U-shaped conductor and
a circular conductor, plus a hole and a Box refinement.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gmsh_mesh import (                          # noqa: E402
    RefineBox, gmsh_available, gmsh_mesh_polygons, gmsh_polygon_mesh,
)
from mom2d.tri_meshgen import MeshError               # noqa: E402

HAVE_GMSH = gmsh_available()


def _u_shape():
    from shapely.geometry import Polygon

    return Polygon([(0.0, 0.0), (10e-3, 0.0), (10e-3, 10e-3),
                    (8e-3, 10e-3), (8e-3, 2e-3), (2e-3, 2e-3),
                    (2e-3, 10e-3), (0.0, 10e-3)])


@unittest.skipUnless(HAVE_GMSH, "optional gmsh package is not installed")
class GmshShapes(unittest.TestCase):
    def test_u_shape_area_quality_and_port_chain(self):
        poly = _u_shape()
        mesh = gmsh_polygon_mesh(poly, 0.5e-3, min_angle_deg=20.0)
        self.assertAlmostEqual(mesh.area_m2 / poly.area, 1.0, places=10)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertGreaterEqual(mesh.quality().min_angle_deg, 20.0)
        self.assertEqual(len(mesh.boundary_chains()), 1)
        chain = mesh.boundary_chain_at_x(0.0, 5e-3)
        self.assertGreater(chain.size, 0)

    def test_circular_polygon(self):
        from shapely.geometry import Point

        poly = Point(0.0, 0.0).buffer(5e-3, resolution=64)
        mesh = gmsh_polygon_mesh(poly, 0.5e-3, min_angle_deg=20.0)
        self.assertAlmostEqual(mesh.area_m2 / poly.area, 1.0, places=10)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertGreaterEqual(mesh.quality().min_angle_deg, 20.0)

    def test_polygon_with_a_hole(self):
        from shapely.geometry import Polygon

        poly = Polygon(
            [(0.0, 0.0), (10e-3, 0.0), (10e-3, 10e-3), (0.0, 10e-3)],
            [[(3e-3, 3e-3), (7e-3, 3e-3), (7e-3, 7e-3), (3e-3, 7e-3)]])
        mesh = gmsh_polygon_mesh(poly, 0.5e-3, min_angle_deg=20.0)
        self.assertAlmostEqual(mesh.area_m2 / poly.area, 1.0, places=10)
        self.assertEqual(mesh.quality().inverted, 0)
        self.assertEqual(len(mesh.boundary_chains()), 2)

    def test_box_refinement_is_local(self):
        poly = _u_shape()
        uniform = gmsh_polygon_mesh(poly, 0.5e-3, min_angle_deg=20.0)
        box = RefineBox(1.5e-3, 1.5e-3, 3.5e-3, 3.5e-3, 0.15e-3, 0.5e-3)
        refined = gmsh_polygon_mesh(poly, 0.5e-3, refine_boxes=[box],
                                    min_angle_deg=20.0)
        self.assertGreater(refined.n_triangles, uniform.n_triangles)
        mid = refined.vertices[refined.edges].mean(axis=1)
        inside = ((mid[:, 0] >= 1.5e-3) & (mid[:, 0] <= 3.5e-3)
                  & (mid[:, 1] >= 1.5e-3) & (mid[:, 1] <= 3.5e-3))
        self.assertTrue(np.any(inside))
        self.assertLessEqual(refined.edge_lengths[inside].max(), 0.30e-3)
        outside = mid[:, 0] > 6e-3
        self.assertGreater(refined.edge_lengths[outside].max(), 0.35e-3)

    def test_refinement_box_must_be_finer_than_background(self):
        poly = _u_shape()
        box = RefineBox(0.0, 0.0, 1e-3, 1e-3, 1.0e-3)
        with self.assertRaises(MeshError):
            gmsh_polygon_mesh(poly, 0.5e-3, refine_boxes=[box])


@unittest.skipUnless(HAVE_GMSH, "optional gmsh package is not installed")
class GmshPolygonUnion(unittest.TestCase):
    def test_disjoint_polygons_are_separate_meshes(self):
        from shapely.geometry import box

        meshes = gmsh_mesh_polygons(
            [box(0.0, 0.0, 1e-3, 1e-3), box(2e-3, 0.0, 3e-3, 1e-3)],
            0.25e-3)
        self.assertEqual(len(meshes), 2)
        self.assertAlmostEqual(sum(m.area_m2 for m in meshes), 2e-6, places=15)

    def test_touching_polygons_are_one_mesh(self):
        from shapely.geometry import box

        meshes = gmsh_mesh_polygons(
            [box(0.0, 0.0, 1e-3, 1e-3), box(1e-3, 0.0, 2e-3, 1e-3)],
            0.25e-3)
        self.assertEqual(len(meshes), 1)
        self.assertAlmostEqual(meshes[0].area_m2, 2e-6, places=15)


if __name__ == "__main__":
    unittest.main()
