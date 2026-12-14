"""Gmsh mesher benchmark: U-shape, circle, ring and a local refinement box.

Mesher-only; no assembly.  Run with the optional gmsh package installed.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gmsh_mesh import (                          # noqa: E402
    RefineBox, gmsh_polygon_mesh,
)


def _report(name, poly, mesh):
    quality = mesh.quality()
    print(f"{name:8s} triangles={mesh.n_triangles:4d} "
          f"area_ratio={mesh.area_m2 / poly.area:.9f} "
          f"min_angle={quality.min_angle_deg:6.2f} "
          f"max_edge={mesh.max_edge_length * 1e3:6.3f} mm "
          f"chains={len(mesh.boundary_chains())}")


def main() -> int:
    from shapely.geometry import Point, Polygon

    u = Polygon([(0.0, 0.0), (10e-3, 0.0), (10e-3, 10e-3),
                 (8e-3, 10e-3), (8e-3, 2e-3), (2e-3, 2e-3),
                 (2e-3, 10e-3), (0.0, 10e-3)])
    circle = Point(0.0, 0.0).buffer(5e-3, resolution=64)
    ring = Polygon(
        [(0.0, 0.0), (10e-3, 0.0), (10e-3, 10e-3), (0.0, 10e-3)],
        [[(3e-3, 3e-3), (7e-3, 3e-3), (7e-3, 7e-3), (3e-3, 7e-3)]])
    for name, poly in (("U", u), ("circle", circle), ("ring", ring)):
        _report(name, poly, gmsh_polygon_mesh(poly, 0.5e-3,
                                              min_angle_deg=20.0))

    box = RefineBox(1.5e-3, 1.5e-3, 3.5e-3, 3.5e-3, 0.15e-3, 0.5e-3)
    refined = gmsh_polygon_mesh(u, 0.5e-3, refine_boxes=[box],
                                min_angle_deg=20.0)
    _report("U+box", u, refined)
    mid = refined.vertices[refined.edges].mean(axis=1)
    inside = ((mid[:, 0] >= box.x0) & (mid[:, 0] <= box.x1)
              & (mid[:, 1] >= box.y0) & (mid[:, 1] <= box.y1))
    print(f"         box edge max={refined.edge_lengths[inside].max()*1e3:.3f} mm"
          f"  outside max={refined.edge_lengths[mid[:, 0] > 6e-3].max()*1e3:.3f} mm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
