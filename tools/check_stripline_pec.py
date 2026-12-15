"""Test 2 of the Gate 7 review: the same stripline between two analytic PEC planes.

Test 1 (``tools/check_stripline_mode.py``) returned `eps_eff` = 4.61 / 4.83 /
6.63 at 1/2/3 GHz for a stripline that lies entirely in `eps_r = 3.66` - and
the value *grows* with frequency.  Test 2 removes the one component that Test 1
still contains besides the core: the **meshed** top ground.  Both boundaries
are now the analytic PEC of the layered Green (``top="pec"``, ``bottom="pec"``),
the strip sits inside the dielectric, and the line is fed by a series gap in its
middle (no pads, no vias).

    eps_eff == eps_r == 3.66   exactly   -> the core is sound, the meshed
                                             ground is the culprit
    eps_eff != 3.66                         -> the core itself is wrong

    $env:PYTHONPATH='src'
    python tools/check_stripline_pec.py
"""

from __future__ import annotations

import argparse
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace, X  # noqa: E402
from mom2d.eps_bounds import effective_permittivity, require_physical_eps_eff  # noqa: E402
from mom2d.fft_ports import fft_solver  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.mode_port import beta_from_profile, current_profile  # noqa: E402
from mom2d.multiport import Port, s_matrix  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.via_assembly import assemble_block  # noqa: E402

CELL = 0.25e-3
EPS_R = 3.66
H_MSL = 0.254e-3
H_SL = 0.512e-3


def build(f, ncell=80, ny=2, margin=6, order=5, tan_delta=0.0):
    t_total = H_MSL + 2.0 * H_SL
    z_sl = t_total - H_SL
    nrow = ny + 2 * margin
    y0 = -margin * CELL
    grid = GridSpec(CELL, BBox(0.0, y0, ncell * CELL, y0 + nrow * CELL))
    rows = list(range(margin, margin + ny))
    g = ncell // 2
    strip = np.zeros((nrow, ncell), dtype=bool)
    strip[rows, 1:g] = True
    strip[rows, g + 1:ncell - 1] = True
    occ = {0: np.zeros_like(strip), 1: np.zeros_like(strip), 2: strip}
    terms = [(2, X, edge, iy)
             for iy in rows for edge in (1, g, g + 1, ncell - 1)]
    space = RooftopSpace(CellSet(grid=grid, occupancy=occ),
                         terminals=tuple(terms))
    green = LayeredGreen(Stackup((Layer("d", t_total, eps_r=EPS_R,
                                       tan_delta=float(tan_delta)),)),
                         top="pec", bottom="pec")
    block = assemble_block(space, [], green, f,
                           layer_z_m={0: 0.0, 1: H_MSL, 2: z_sl},
                           merges={}, n_z=11, order=order, horizontal="fft")
    solver = fft_solver(block, space, green, f,
                        layer_z_m={0: 0.0, 1: H_MSL, 2: z_sl})
    # every terminal ramp on the left side of the gap is positive, on the right
    # side negative; the port spans the one-cell gap
    pos = [k for k, u in enumerate(space.unknowns)
           if u.terminal and u.axis == X and u.terminal > 0 and u.iy in rows
           and u.ix == g - 1]
    neg = [k for k, u in enumerate(space.unknowns)
           if u.terminal and u.axis == X and u.terminal < 0 and u.iy in rows
           and u.ix == g]
    if not pos or not neg:
        raise RuntimeError(f"gap terminals not found: pos={pos} neg={neg}")
    port = Port("gap", tuple(pos), horizontal=True, sign=1.0,
                negative_olds=tuple(neg))
    pm = s_matrix(block, [port], z0=50.0, freq_hz=f, solver=solver)
    return space, block, pm


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 3e9])
    ap.add_argument("--ncell", type=int, default=80)
    ap.add_argument("--order", type=int, default=5)
    args = ap.parse_args(argv)

    print(f"{'f/GHz':>6} {'eps_eff':>9} {'eps_r':>6} {'err':>8}  result")
    ok = True
    for f in args.freqs:
        space, block, pm = build(f, ncell=args.ncell, order=args.order)
        cur = block.currents(pm.x[0])
        prof = current_profile(space, cur, CELL)
        lo, hi = 4, args.ncell // 2 - 5
        beta = beta_from_profile(prof, CELL, lo, hi)
        eps = effective_permittivity(beta, f)
        err = eps / EPS_R - 1.0
        try:
            require_physical_eps_eff(eps, EPS_R)
            good = abs(err) <= 0.01
        except ValueError:
            good = False
        if not good:
            ok = False
        print(f"{f/1e9:6.1f} {eps:9.4f} {EPS_R:6.2f} {err:+8.2%}  "
              f"{'PASS' if good else 'FAIL'}")
    print()
    if ok:
        print("PASS: with two analytic PEC planes the stripline returns 3.66 "
              "-> the core is sound and the meshed ground is the culprit")
    else:
        print("FAIL: even between two analytic PEC planes the stripline does "
              "not return 3.66 -> the core itself is wrong")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
