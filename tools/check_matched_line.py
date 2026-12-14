"""Gate: does a shunt load terminate the line, and is its Z0 the line's own?

A matched termination of a microstrip is a shunt to ground. The planar rooftop
basis cannot carry a vertical current, so the load is built the way the via path
is: a vertical chain welded to the strip's end ramp, with a lumped resistance
added to the welded unknown (the unknowns of ``BlockSystem.z`` are physical
currents, so ``Z[w, w] += R`` is exactly a series resistor at that junction).

The gate needs no Z0 in the loop:

* ``R = 0`` is a short -> ``|Gamma| = 1`` and ``arg Gamma = pi - 2 beta L``;
* ``R = inf`` is the open -> ``|Gamma| = 1`` and ``arg Gamma = -2 beta L``;
* the **minimum of ``|Gamma|`` over R is the line's own Z0**, found by a
  parabolic fit through the three smallest samples.

Measured 2026-10-30, 1-row strip (0.125 mm wide on 0.254 mm RO4350B), 32 cells
(4 mm), 1 GHz, via radius 0.04 mm, 4 segments, Hammerstad Z0 = 103.89 ohm:

    R / ohm   |Gamma|   arg Gamma / deg
    0         1.0000    164.45      (short: pi - 15.5)
    50        0.3667    164.63
    95        0.0637    166.77
    105       0.0140    176.29
    110       0.0101    -32.90
    150       0.1633    -16.95
    1e6       0.9998    -16.23      (open: -15.5)

    minimum by parabolic fit: R = 106.87 ohm   (Hammerstad 103.89, +2.9 %)

The residual ``|Gamma| = 0.010`` at the optimum is the via's series reactance and
the end fringing, not a mismatch of the line.

    $env:PYTHONPATH='src'
    python tools/check_matched_line.py
    python tools/check_matched_line.py --ncell 32 --freq 1e9 --nseg 4
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.load import parabolic_minimum
from mom2d.mode_port import mode_amplitudes, reflection
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.via_sparams import _chain

C0 = 299792458.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ncell", type=int, default=32)
    ap.add_argument("--cell", type=float, default=0.125e-3)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.04e-3)
    ap.add_argument("--nseg", type=int, default=4)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--tolerance", type=float, default=0.05,
                    help="allowed |R_opt/Z0 - 1|")
    args = ap.parse_args(argv)

    nx, cell, h = args.ncell, args.cell, args.height
    green = LayeredGreen(Stackup((Layer("ro4350b", h, eps_r=args.eps_r, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    _, z0, ee = hammerstad_microstrip(cell, h, args.eps_r)
    beta = 2 * np.pi * args.freq * np.sqrt(ee) / C0
    gamma = 1j * beta

    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((1, nx), dtype=bool)})
    space = RooftopSpace(cells, terminals=((0, X, 0, 0), (0, X, nx, 0)))
    left = next(k for k, u in enumerate(space.unknowns) if u.terminal and u.ix == -1)
    right = next(k for k, u in enumerate(space.unknowns) if u.terminal and u.ix == nx - 1)

    chain = _chain(nx * cell, 0.5 * cell, h, args.radius, args.nseg)
    block = assemble_block(space, chain, green, args.freq, layer_z_m={0: 0.0},
                           merges={0: right})
    col = block.index(block.n_horizontal + 0)
    z_base = block.z.copy()
    drive = block.rhs(horizontal={left: 1.0})

    def measure(r: float):
        z = z_base.copy()
        z[col, col] += r
        x = np.linalg.solve(z, drive)
        cur = block.currents(x)
        prof: dict[int, complex] = {}
        for k, u in enumerate(space.unknowns):
            if u.axis != X:
                continue
            prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
        ka, kb = 3, nx - 4
        a, b = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
        gam = reflection(a, b, 0.0, gamma)
        return gam, abs(b / a)

    print(f"1-row strip: w = {cell*1e3:.3f} mm, h = {h*1e3:.3f} mm, "
          f"Z0(Hammerstad) = {z0:.2f} ohm, eps_eff = {ee:.3f}, "
          f"beta*L = {beta*nx*cell:.4f}")
    print(f"{'R':>9} {'|Gamma|':>9} {'argG/deg':>9} {'|B/A|':>8}")

    rs = np.array([0.0, 25.0, 50.0, 75.0, 90.0, 100.0, 102.0, 104.0, 106.0,
                   108.0, 110.0, 112.0, 114.0, 116.0, 120.0, 150.0, 250.0, 1e6])
    mags, phases = [], []
    for r in rs:
        gam, ba = measure(r)
        mags.append(abs(gam))
        phases.append(np.degrees(np.angle(gam)))
        print(f"{r:9.1f} {abs(gam):9.4f} {np.degrees(np.angle(gam)):9.2f} {ba:8.4f}")
    mags = np.array(mags)

    r_opt = parabolic_minimum(rs, mags)

    want_open = -2 * beta * nx * cell
    want_short = np.pi - 2 * beta * nx * cell
    short_ok = abs(mags[0] - 1.0) < 0.02 and abs(np.radians(phases[0] - np.degrees(want_short))) < 0.1
    open_ok = abs(mags[-1] - 1.0) < 0.02 and abs(np.radians(phases[-1] - np.degrees(want_open))) < 0.1
    match_ok = mags.min() < 0.05
    z0_ok = abs(r_opt / z0 - 1.0) < args.tolerance

    print(f"\nshort  |Gamma| {mags[0]:.4f}, arg {phases[0]:+.2f} deg "
          f"(want {np.degrees(want_short):+.2f}): {'PASS' if short_ok else 'FAIL'}")
    print(f"open   |Gamma| {mags[-1]:.4f}, arg {phases[-1]:+.2f} deg "
          f"(want {np.degrees(want_open):+.2f}): {'PASS' if open_ok else 'FAIL'}")
    print(f"matched min |Gamma| {mags.min():.4f} at R = {r_opt:.2f} ohm: "
          f"{'PASS' if match_ok else 'FAIL'}")
    print(f"Z0 from the minimum: {r_opt:.2f} vs Hammerstad {z0:.2f} "
          f"({(r_opt / z0 - 1) * 100:+.1f} %): {'PASS' if z0_ok else 'FAIL'}")
    passed = short_ok and open_ok and match_ok and z0_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
