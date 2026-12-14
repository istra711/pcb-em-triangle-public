"""Quantify the charge at the strip/via corner of the Gate 7 transition.

The merged junction column is the sum of one horizontal ramp and one vertical
tent.  The scalar-potential (charge) block uses ``-div J``, so the corner's
charge weight is the *sum* of the two divergences.  For a current that turns a
corner without accumulating charge the two should partly cancel; if they carry
the same sign the discrete corner charge is inflated.

This prints, per row, the horizontal and vertical divergence at the junction and
their sum, so the size of the defect is a number rather than a suspicion.

    $env:PYTHONPATH='src'
    python tools/check_corner_charge.py
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.ground_transition import transition_ground_plane  # noqa: E402

# Rebuild the same model the Gate 7 tool builds and read its basis.
CELL = 0.25e-3
NCELL = 20
MARGIN = 12
NSEG = 2
H_MSL = 0.254e-3
H_SL = 0.512e-3
T_TOTAL = H_MSL + 2.0 * H_SL
Z_GND = H_MSL
Z_SL = T_TOTAL - H_SL

from mom2d.basis import RooftopSpace, X  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.ground_transition import ground_mask  # noqa: E402
from mom2d.transition import _chain  # noqa: E402


def main() -> int:
    nrow = 2 + 2 * MARGIN
    y0 = -MARGIN * CELL
    nx_tot = 2 * NCELL
    grid = GridSpec(CELL, BBox(0.0, y0, nx_tot * CELL, y0 + nrow * CELL))
    rows = list(range(MARGIN, MARGIN + 2))
    msl = np.zeros((nrow, nx_tot), dtype=bool)
    sl = np.zeros((nrow, nx_tot), dtype=bool)
    for iy in rows:
        msl[iy, NCELL:] = True
        sl[iy, :NCELL] = True
    for iy in rows:
        msl[iy, NCELL:nx_tot - 2] = True
        msl[iy, nx_tot - 2] = False
        msl[iy, nx_tot - 1] = True
        sl[iy, 0] = True
        sl[iy, 1] = False
        sl[iy, 2:NCELL] = True
    gnd = ground_mask(grid, (NCELL * CELL, (MARGIN + 1.0) * CELL + y0), 0.625e-3)

    msl_terms = ([(0, X, nx_tot - 2, iy) for iy in rows]
                 + [(0, X, nx_tot - 1, iy) for iy in rows])
    sl_terms = ([(2, X, 1, iy) for iy in rows]
                + [(2, X, 2, iy) for iy in rows])
    terms = (msl_terms + sl_terms
             + [(0, X, NCELL, iy) for iy in rows]
             + [(2, X, NCELL, iy) for iy in rows])
    space = RooftopSpace(CellSet(grid=grid,
                                 occupancy={0: msl, 1: gnd, 2: sl}),
                         terminals=tuple(terms))

    x_v = NCELL * CELL
    y_v = (MARGIN + 1.0) * CELL + y0
    chain = _chain(0.0, Z_SL, x_v, y_v, 0.25e-3, NSEG)

    h_cell = 1.0 / CELL
    print(f"cell = {CELL*1e3:.3f} mm -> 1/cell = {h_cell:.1f} 1/m")
    print(f"via  = {Z_SL*1e3:.3f} mm in {NSEG} segments")
    print()

    for label, layer, edge in (("msl (layer 0)", 0, NCELL),
                               ("sl  (layer 2)", 2, NCELL)):
        hits = [k for k, u in enumerate(space.unknowns)
                if u.terminal and u.layer == layer and u.axis == X
                and u.iy == rows[0]
                and (u.ix == edge - 1 or u.ix == edge)]
        if len(hits) != 1:
            print(f"{label}: expected one terminal, got {hits}")
            continue
        u = space.unknowns[hits[0]]
        qh = space.divergence(hits[0])
        print(f"{label}: terminal={u.terminal:+d} ix={u.ix}")
        for (cx, cy), val in qh:
            print(f"    horizontal div on cell ({cx},{cy}) = {val:+.1f}")

    first, last = chain[0], chain[-1]
    print()
    for name, e, z_probe in (("first element (welded to msl, z=0)",
                              first, 1e-6),
                             ("last element (welded to sl, z=%.3f mm)"
                              % (Z_SL * 1e3), last, Z_SL - 1e-6)):
        zs = np.array([z_probe])
        q = float(e.divergence(zs)[0])
        print(f"{name}: z in [{e.z_bottom_m*1e3:.4f}, {e.z_top_m*1e3:.4f}] mm "
              f"-> vertical div = {q:+.1f} 1/m")
    print()
    q_msl = float(space.divergence(
        [k for k, u in enumerate(space.unknowns)
         if u.terminal and u.layer == 0 and u.axis == X and u.iy == rows[0]
         and (u.ix == NCELL - 1 or u.ix == NCELL)][0])[0][1])
    q_sl = float(space.divergence(
        [k for k, u in enumerate(space.unknowns)
         if u.terminal and u.layer == 2 and u.axis == X and u.iy == rows[0]
         and (u.ix == NCELL - 1 or u.ix == NCELL)][0])[0][1])
    qv_msl = float(first.divergence(np.array([1e-6]))[0])
    qv_sl = float(last.divergence(np.array([Z_SL - 1e-6]))[0])
    print(f"corner sums: msl {q_msl:+.1f} {qv_msl:+.1f} -> "
          f"{q_msl + qv_msl:+.1f} 1/m "
          f"(charge energy x{((q_msl + qv_msl)/q_msl)**2:.2f})")
    print(f"             sl  {q_sl:+.1f} {qv_sl:+.1f} -> "
          f"{q_sl + qv_sl:+.1f} 1/m "
          f"(charge energy x{((q_sl + qv_sl)/q_sl)**2:.2f})")
    print()
    print("If the two terms carry the SAME sign the discrete corner charge is")
    print("inflated; a charge-neutral corner basis needs them to oppose.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
