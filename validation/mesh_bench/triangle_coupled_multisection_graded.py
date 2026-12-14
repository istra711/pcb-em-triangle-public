"""Graded local refinement of the three-line coupled filter.

The three traces are axis-aligned rectangles, so a tensor-product grid can be
refined exactly where the physics needs it: fine ``x`` bands at the open ends
and fine ``y`` bands along the gap-facing edges.  The interior stays at the
0.635 mm coarse spacing.  This keeps the port chains exact and avoids a new
mesher dependency.

The mesh is compared with the 0.3175 mm and 0.2117 mm rasters at 5 GHz.  If the
sharp passband error is mesh-driven, this should recover most of the gap at a
small fraction of the 7863-unknown global 0.2117 mm run.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import shift_reference_planes      # noqa: E402
from mom2d.greens.layered import LayeredGreen         # noqa: E402
from mom2d.multiport import Port, s_matrix            # noqa: E402
from mom2d.rwg import RWGSpace                        # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from mom2d.stackup import Layer, Stackup              # noqa: E402
from mom2d.tri_assembly import assemble_triangle      # noqa: E402
from mom2d.tri_meshgen import graded_rectangle_mesh   # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "filter_coupled3"
FREQ = 5e9
LENGTH_MM = 15.875
COARSE_MM = 0.635
X_FINE_MM = 0.15
X_WIDTH_MM = 0.4
Y_FINE_MM = 0.15
Y_WIDTH_MM = 0.3
DELAY_PS = 0.362
TRACES = ((6.35, 8.89), (9.525, 12.065), (12.7, 15.24))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--coarse-mm", type=float, default=COARSE_MM)
    ap.add_argument("--x-fine-mm", type=float, default=X_FINE_MM)
    ap.add_argument("--x-width-mm", type=float, default=X_WIDTH_MM)
    ap.add_argument("--y-fine-mm", type=float, default=Y_FINE_MM)
    ap.add_argument("--y-width-mm", type=float, default=Y_WIDTH_MM)
    ap.add_argument("--open-delta-mm", type=float, default=0.0,
                    help="shorten every open end by this effective length")
    args = ap.parse_args(argv)

    delta = args.open_delta_mm * 1e-3
    if delta < 0.0 or 2.0 * delta >= LENGTH_MM * 1e-3:
        raise SystemExit("--open-delta-mm must be >= 0 and shorter than L/2")

    meshes = []
    for k, (y0, y1) in enumerate(TRACES):
        # Lower: port at 0, open at L.  Middle: open at both ends.  Upper:
        # open at 0, port at L.  Only the open ends move.
        x0 = delta if k in (1, 2) else 0.0
        x1 = LENGTH_MM * 1e-3 - (delta if k in (0, 1) else 0.0)
        meshes.append(graded_rectangle_mesh(
            x0, y0 * 1e-3, x1, y1 * 1e-3, args.coarse_mm * 1e-3,
            x_fine=args.x_fine_mm * 1e-3,
            x_width=args.x_width_mm * 1e-3,
            y_fine=args.y_fine_mm * 1e-3,
            y_width=args.y_width_mm * 1e-3))
    chain1 = meshes[0].boundary_chain_at_x(0.0, 7.62e-3)
    chain2 = meshes[2].boundary_chain_at_x(LENGTH_MM * 1e-3, 13.97e-3)
    terminals = [(0, int(e)) for e in chain1] + [(2, int(e)) for e in chain2]
    space = RWGSpace(meshes, terminals)
    ports = []
    for name, mi, chain in (("P1", 0, chain1), ("P2", 2, chain2)):
        olds = tuple(space.edge_index(mi, int(e)) for e in chain)
        ports.append(Port(name, olds, horizontal=True, sign=1.0))

    green = LayeredGreen(
        Stackup((Layer("d0", 1.651e-3, eps_r=4.7, tan_delta=0.02),)),
        top="open", bottom="pec")
    print(f"triangles={sum(m.n_triangles for m in meshes)} "
          f"unknowns={space.n_unknowns} "
          f"area={sum(m.area_m2 for m in meshes)*1e6:.4f} mm2")
    print("longest edge", max(m.max_edge_length for m in meshes) * 1e3,
          "min angle", min(m.quality().min_angle_deg for m in meshes))
    t0 = time.perf_counter()
    result = assemble_triangle(space, green, FREQ, layer_z_m={0: 0.0})
    wall = time.perf_counter() - t0
    print(f"assembly {result.seconds:.1f}s wall={wall:.1f}s")

    s = np.asarray(s_matrix(result.block, ports, z0=50.0,
                            freq_hz=FREQ).s)
    cal = shift_reference_planes(s, DELAY_PS * 1e-12, FREQ)
    print(f"|S11|={abs(s[0,0]):.4f} ang={np.angle(s[0,0], deg=True):.3f}  "
          f"|S21|={abs(s[1,0]):.4f} ang={np.angle(s[1,0], deg=True):.3f}")

    refs = {}
    _, raster, _ = read_touchstone(str(OUT / "raster.s2p"))
    refs["0.3175 raster"] = raster[2]
    _, fine, _ = read_touchstone(str(OUT / "raster_0p2117_5g.s2p"))
    refs["0.2117 raster"] = fine[0]
    for label, ref in refs.items():
        raw = float(np.abs(s - ref).max())
        calibrated = float(np.abs(cal - ref).max())
        print(f"  vs {label}: raw={raw:.4e} calibrated={calibrated:.4e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
