"""Export a solved board to STL and STEP.

Presets, all of them geometries this project has actually solved:

    first_board   the 15 mm x 0.5 mm microstrip on 0.254 mm RO4350B
    stripline     the 4 mm x 0.5 mm strip at z = 0.512 mm between two planes
    board         the literal 50 mm board: two 0.5 mm traces, 10 mm centres,
                  four via ports (L1 / L2 / L3, 0.508 mm core)
    g4            the G4 4-port: 6 mm long, 3 mm traces, 2 mm gap
    crosstalk     a 20 mm two-trace topology with a 2 mm side offset

The copper is one box per solved cell, so the export shows the mesh that was
used, not an idealised rectangle.  Lengths are millimetres in the files.

    $env:PYTHONPATH='src'
    python tools/export_board.py --preset board --out exports/board
    python tools/export_board.py --preset g4 --out exports/g4
    python tools/render_board.py --out exports/test_circuits.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from mom2d.export import Box, Cylinder, board_bodies, bodies, mesh, \
    solid_volume, write_step, write_stl
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.stackup import Layer, Stackup

C0 = 299792458.0


def crosstalk(copper_t=35e-6):
    """3-layer board: L1 trace, L2 trace 2 mm to the side, L3 ground."""
    b, cell, ncell, rows, sep_rows = 0.508e-3, 0.5e-3, 20, 5, 4
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, rows * cell))
    m0 = np.zeros((rows, ncell), dtype=bool)
    m1 = np.zeros((rows, ncell), dtype=bool)
    m0[0, :] = True
    m1[sep_rows, :] = True
    cells = CellSet(grid=grid, occupancy={0: m0, 1: m1})
    stack = Stackup((Layer("core", b, eps_r=3.66),))
    outline = (-0.5e-3, -0.5e-3, ncell * cell + 0.5e-3, rows * cell + 0.5e-3)
    y0, y1 = 0.5 * cell, (sep_rows + 0.5) * cell
    vias = [(ncell * cell, y0, 0.05e-3, 0.0, b),
            (ncell * cell, y1, 0.05e-3, 0.254e-3, b),
            (0.0, y1, 0.05e-3, 0.254e-3, b)]
    solids = board_bodies(stack, cells, {0: 0.0, 1: 0.254e-3},
                          copper_t=copper_t, outline=outline, vias=vias)
    x0, yb, x2, y2 = outline
    solids.append(("ground_L3", Box(x0, x2, yb, y2, b, b + copper_t)))
    return solids


def _two_trace_board(ncell, rows, sep_rows, cell, b, h2, margin, copper_t,
                     via_rows=None):
    """The solved two-trace geometry as named bodies (L1, L2, ground, vias)."""
    n_rows = 2 * rows + sep_rows
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, n_rows * cell))
    m0 = np.zeros((n_rows, ncell), dtype=bool)
    m1 = np.zeros((n_rows, ncell), dtype=bool)
    m0[:rows, :] = True
    m1[rows + sep_rows:, :] = True
    cells = CellSet(grid=grid, occupancy={0: m0, 1: m1})
    stack = Stackup((Layer("core", b, eps_r=3.66),))
    x0, x1 = -margin, ncell * cell + margin
    y0, y1 = -margin, n_rows * cell + margin
    outline = (x0, y0, x1, y1)

    vias = []
    for edge in (0.0, ncell * cell):
        for iy in range(rows):
            vias.append((edge, (iy + 0.5) * cell, 0.05e-3, 0.0, b))
        for iy in range(rows + sep_rows, n_rows):
            vias.append((edge, (iy + 0.5) * cell, 0.05e-3, h2, b))

    solids = board_bodies(stack, cells, {0: 0.0, 1: h2},
                          copper_t=copper_t, outline=outline, vias=vias)
    # names: the solver's layer ids are 0/1; the board calls them L1/L2
    named = []
    for name, solid in solids:
        if name.startswith("L0_"):
            name = "L1_trace"
        elif name.startswith("L1_"):
            name = "L2_trace"
        named.append((name, solid))
    named.append(("L3_ground", Box(x0, x1, y0, y1, b, b + copper_t)))
    return named


def board(copper_t=35e-6):
    """The literal board: 50 mm, 0.5 mm wide, 10 mm centres, four via ports."""
    return _two_trace_board(ncell=100, rows=1, sep_rows=19, cell=0.5e-3,
                            b=0.508e-3, h2=0.254e-3, margin=2.0e-3,
                            copper_t=copper_t)


def g4(copper_t=35e-6):
    """The G4 4-port: 6 mm, 3 mm wide traces, 2 mm gap (5 mm centres)."""
    return _two_trace_board(ncell=12, rows=6, sep_rows=4, cell=0.5e-3,
                            b=0.508e-3, h2=0.254e-3, margin=1.0e-3,
                            copper_t=copper_t)


def first_board(copper_t=35e-6):
    """15 mm microstrip, 30 cells x 1 row of 0.5 mm, via at the far end."""
    h, cell = 0.254e-3, 0.5e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 30 * cell, cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((1, 30), dtype=bool)})
    stack = Stackup((Layer("ro4350b", h, eps_r=3.66),))
    solids = board_bodies(stack, cells, {0: 0.0}, copper_t=copper_t,
                          outline=(-0.5e-3, -2.0e-3, 15.0e-3 + 0.5e-3, 2.0e-3),
                          vias=[(15.0e-3, 0.25e-3, 0.05e-3, 0.0, h)])
    # the bottom PEC the solver used, as a real copper plane (z grows into the
    # stack, so the ground sits at z = h and thickens to h + t)
    solids.append(("ground", Box(-0.5e-3, 15.5e-3, -2.0e-3, 2.0e-3, h, h + copper_t)))
    return solids


def stripline(copper_t=35e-6):
    """4 mm x 0.5 mm strip at z = 0.512 mm inside a 1.024 mm slab."""
    b, cell, ncell, nrows = 1.024e-3, 0.125e-3, 32, 4
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, nrows * cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((nrows, ncell), dtype=bool)})
    stack = Stackup((Layer("d", b, eps_r=3.66),))
    solids = board_bodies(stack, cells, {0: 0.5 * b}, copper_t=copper_t,
                          outline=(-cell, -cell, ncell * cell + cell,
                                   nrows * cell + cell))
    # top and bottom planes
    solids.append(("ground_top", Box(-cell, ncell * cell + cell, -cell,
                                     nrows * cell + cell, -copper_t, 0.0)))
    solids.append(("ground_bottom", Box(-cell, ncell * cell + cell, -cell,
                                        nrows * cell + cell, b, b + copper_t)))
    return solids


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=("first_board", "stripline", "crosstalk",
                                         "board", "g4"),
                    default="first_board")
    ap.add_argument("--out", default=None, help="output stem (no extension)")
    ap.add_argument("--copper-t", type=float, default=35e-6)
    ap.add_argument("--ascii-stl", action="store_true")
    args = ap.parse_args(argv)

    maker = {"first_board": first_board, "stripline": stripline,
             "crosstalk": crosstalk, "board": board, "g4": g4}[args.preset]
    solids = maker(args.copper_t)
    out = Path(args.out or f"exports/{args.preset}")
    out.parent.mkdir(parents=True, exist_ok=True)

    total = 0.0
    for _, s in bodies(solids):
        v, f = mesh([s])[0]
        total += solid_volume(v, f)

    stl = write_stl(out.with_suffix(".stl"), solids, binary=not args.ascii_stl,
                    name=args.preset)
    step = write_step(out.with_suffix(".step"), solids, name=args.preset)

    grp = bodies(solids)
    print(f"{args.preset}: {len(grp)} bodies")
    print(f"  boxes     {sum(isinstance(s, Box) for _, s in grp)}")
    print(f"  cylinders {sum(isinstance(s, Cylinder) for _, s in grp)}")
    print("  names     " + ", ".join(nm for nm, _ in grp[:8]) +
          (" ..." if len(grp) > 8 else ""))
    print(f"  volume    {total * 1e9:.4f} mm^3 (mesh, exact for the tessellation)")
    for p in (stl, step):
        print(f"  wrote     {p}  ({p.stat().st_size / 1024:.1f} kB)")
    print("  import    eps_r 3.66 / tan_d 0, check L2_trace survived, union the "
          "vias; see docs/step_exports.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
