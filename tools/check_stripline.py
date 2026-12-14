"""The buried stripline: two ground planes, a strip at an interior z.

This is the staged half of the `ems_strip2msl.csv` comparison that the solver
*can* represent. A stripline is a strip at ``z = h1`` with a PEC at ``z = 0``
(the upper ground) and a PEC at ``z = h1 + h2`` (the lower ground); the layered
kernel evaluates the horizontal Green's function at the interior plane through
``prepare(..., planes=(h1,))``, which the two-plane work added.

The stack is **one** layer of ``2 h1``, not two layers of ``h1``.  Both halves
are the same dielectric, so the two are physically identical -- but only the
single-layer form puts the via chain (``z = h1 .. 2 h1``) inside layer 0, which
is the interior kernel's domain.  With two layers the vertical nodes were
silently *clipped* to ``t0 = h1`` (measured 2026-11-01: the layered excess was
constant from z = 0.7 mm down), so the vias were not represented at all and the
old ``+3.4 %`` was a line with a clamped lumped load.  The single-layer stack is
the honest version of the same geometry.

Gate: ``Z0`` from the reflection minimum against Cohn's stripline formula, and
``|S21| = 1`` for the lossless thru.

    $env:PYTHONPATH='src'
    python tools/check_stripline.py
    python tools/check_stripline.py --ncell 16 --nrows 2
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.basis import RooftopSpace, X
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.load import parabolic_minimum
from mom2d.mode_port import mode_amplitudes, reflection
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_block
from mom2d.vertical import ZSegment

C0 = 299792458.0


def cohn_stripline_z0(w_m: float, b_m: float, eps_r: float) -> float:
    """Cohn's centred-stripline ``Z0`` (``b`` = ground-to-ground spacing)."""
    u = w_m / b_m
    if u <= 0.35:
        return (60.0 / np.sqrt(eps_r)) * np.log(4.0 * b_m / (np.pi * w_m))
    return (94.15 / np.sqrt(eps_r)) / (u + 0.441)


def chain_between(z0_m: float, z1_m: float, x_m: float, y_m: float,
                  radius_m: float, nseg: int):
    nodes = np.linspace(z0_m, z1_m, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x_m, y_m=y_m, radius_m=radius_m)
            for k, z in enumerate(nodes)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ncell", type=int, default=32)
    ap.add_argument("--nrows", type=int, default=4)
    ap.add_argument("--cell", type=float, default=0.125e-3)
    ap.add_argument("--h1", type=float, default=0.512e-3,
                    help="strip-to-upper-ground spacing (each half of the stripline)")
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.04e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--tolerance", type=float, default=0.08)
    args = ap.parse_args(argv)

    nx, ny, cell = args.ncell, args.nrows, args.cell
    h1 = args.h1
    b = 2.0 * h1                       # ground-to-ground spacing
    width = ny * cell
    length = nx * cell
    green = LayeredGreen(Stackup((Layer("substrate", 2.0 * h1, eps_r=args.eps_r, tan_delta=0.0),)),
                         top="pec", bottom="pec")
    z0_want = cohn_stripline_z0(width, b, args.eps_r)
    beta = 2 * np.pi * args.freq * np.sqrt(args.eps_r) / C0
    gamma = 1j * beta
    print(f"stripline {length*1e3:.2f} mm x {width*1e3:.2f} mm, b = {b*1e3:.3f} mm, "
          f"w/b = {width/b:.3f}, Cohn Z0 = {z0_want:.2f} ohm")

    grid = GridSpec(cell, BBox(0.0, 0.0, length, width))
    cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
    space = RooftopSpace(cells, terminals=tuple((0, X, e, iy) for e in (0, nx)
                                                for iy in range(ny)))
    left = [k for k, u in enumerate(space.unknowns) if u.terminal and u.ix == -1]
    right = [k for k, u in enumerate(space.unknowns) if u.terminal and u.ix == nx - 1]
    left.sort(key=lambda k: space.unknowns[k].iy)
    right.sort(key=lambda k: space.unknowns[k].iy)

    per_chain = args.nseg + 1
    chains = [chain_between(h1, 2.0 * h1, nx * cell, (iy + 0.5) * cell,
                            args.radius, args.nseg) for iy in range(ny)]
    verticals = [e for c in chains for e in c]
    merges = {i * per_chain: right[i] for i in range(ny)}
    block = assemble_block(space, verticals, green, args.freq,
                           layer_z_m={0: h1}, merges=merges)
    z_base = block.z.copy()
    load_cols = [block.index(block.n_horizontal + i * per_chain) for i in range(ny)]
    drive = block.rhs(horizontal={k: 1.0 for k in left})

    def measure(r):
        z = z_base.copy()
        for col in load_cols:
            z[col, col] += r
        x = np.linalg.solve(z, drive)
        cur = block.currents(x)
        prof = {}
        for k, u in enumerate(space.unknowns):
            if u.axis != X:
                continue
            prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
        ka, kb = 3, nx - 4
        a, bb = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
        gam = reflection(a, bb, 0.0, gamma)
        i_load = np.mean([x[c] for c in load_cols])
        return gam, i_load * r

    # ny vias in parallel: each carries ny * Z0 so the combination is Z0
    guesses = np.array([0.7, 0.85, 1.0, 1.2, 1.5, 1.9]) * z0_want * ny
    print(f"{'R':>9} {'|Gamma|':>9} {'argG/deg':>9} {'|S21|':>9}")
    mags = []
    for r in guesses:
        gam, s21 = measure(float(r))
        mags.append(abs(gam))
        print(f"{r:9.2f} {abs(gam):9.4f} {np.degrees(np.angle(gam)):9.2f} {abs(s21):9.4f}")
    mags = np.array(mags)
    r_opt = parabolic_minimum(guesses, mags)
    gam, s21 = measure(r_opt)
    r_eff = r_opt / ny        # ny vias in parallel
    print(f"\nminimum |Gamma| at R = {r_opt:.2f} ohm per via "
          f"({r_eff:.2f} ohm in parallel), Cohn {z0_want:.2f} "
          f"({(r_eff/z0_want - 1)*100:+.1f} %)")
    print(f"at the optimum: |Gamma| = {abs(gam):.4f}, |S21| = {abs(s21):.4f}")
    ok = abs(r_eff / z0_want - 1.0) < args.tolerance and abs(abs(s21) - 1.0) < 0.05
    print(f"\n{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
