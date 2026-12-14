"""Broadside-coupled striplines: does the two-plane kernel get the coupling right?

Two strips at ``z_a`` and ``z_b`` between the same pair of ground planes.  Driven
in phase (even mode) the sheets shield each other and the answer is close to a
single strip; driven in antiphase (odd mode) the field *between* the sheets
dominates, so the odd mode is what actually tests the inter-plane coupling.
`check_two_planes.py` already showed the assembly is reciprocal and that the
mutual term decays with separation; this asks for the number.

Reference: `tools/stripline_cross_section.py`, a 2-D finite-difference Laplace
solve with no code in common with the MoM.  Even mode = both sheets at +1 V,
``C = Q1 + Q2``; odd mode = +1/-1, ``C = Q`` of the +1 sheet, ``Z0`` per strip.

Termination geometry, which is the part that needed care
--------------------------------------------------------
A via from the lower strip down to the bottom plane passes through the upper
strip's plane, so it may not sit under the upper strip; and two vias to opposite
grounds at the same ``(x, y)`` overlap in ``z`` and would short the pair.  Every
row must be terminated (terminating one row leaves the others open and the
reflection never dips -- a real failure this harness produced first), so:

* layer 0 terminates at ``x = length + 0.5 cell``, layer 1 at ``length + 1.5
  cell``, both outside both strips;
* each via is welded to its row's terminal rooftop, so the electrical connection
  is explicit even though the via sits half a cell away.

    $env:PYTHONPATH='src'
    python tools/check_broadside.py                    # even and odd
    python tools/check_broadside.py --single           # control: one layer
"""

from __future__ import annotations

import argparse
import os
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stripline_cross_section import reference as reference_single   # noqa: E402
from stripline_cross_section import reference_pair                   # noqa: E402

C0 = 299792458.0


def chain_between(z0_m: float, z1_m: float, x_m: float, y_m: float,
                  radius_m: float, nseg: int):
    nodes = np.linspace(z0_m, z1_m, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x_m, y_m=y_m, radius_m=radius_m)
            for k, z in enumerate(nodes)]


def build(b, z_a, z_b, *, ncell, nrows, cell, eps_r, radius, nseg,
          n_z, order, two_layers=True):
    """Assemble the block once; every mode reuses it."""
    length = ncell * cell
    width = nrows * cell
    # room for two via columns beyond the strips
    spare = 2 if two_layers else 0
    grid = GridSpec(cell, BBox(0.0, 0.0, length + spare * cell, width))
    mask = np.zeros((nrows, ncell + spare), dtype=bool)
    mask[:, :ncell] = True
    occ = {0: mask}
    if two_layers:
        occ[1] = mask.copy()
    terms = tuple((layer, X, edge, iy)
                  for layer in occ for edge in (0, ncell)
                  for iy in range(nrows))
    space = RooftopSpace(CellSet(grid=grid, occupancy=occ), terminals=terms)

    green = LayeredGreen(Stackup((Layer("substrate", b, eps_r=eps_r,
                                        tan_delta=0.0),)),
                         top="pec", bottom="pec")

    per_chain = nseg + 1
    x0 = length if not two_layers else length + 0.5 * cell
    verticals = []
    for iy in range(nrows):
        verticals += chain_between(z_a, b, x0, (iy + 0.5) * cell, radius, nseg)
    if two_layers:
        x1 = length + 1.5 * cell
        for iy in range(nrows):
            # built bottom-up so the strip end is the *last* element
            verticals += chain_between(0.0, z_b, x1, (iy + 0.5) * cell,
                                       radius, nseg)

    def right_of(layer, iy):
        hits = [k for k, u in enumerate(space.unknowns)
                if u.layer == layer and u.terminal and u.axis == X
                and u.ix == ncell - 1 and u.iy == iy]
        if len(hits) != 1:
            raise RuntimeError(f"layer {layer} row {iy}: {len(hits)} terminals")
        return hits[0]

    merges, loads_old = {}, []
    for iy in range(nrows):
        base = iy * per_chain
        merges[base] = right_of(0, iy)
        loads_old.append(base)
    if two_layers:
        for iy in range(nrows):
            base = (nrows + iy) * per_chain
            merges[base + nseg] = right_of(1, iy)
            loads_old.append(base + nseg)

    z_of = {0: z_a}
    if two_layers:
        z_of[1] = z_b
    block = assemble_block(space, verticals, green, 1.0e9, layer_z_m=z_of,
                           merges=merges, n_z=n_z, order=order)
    loads = [block.index(block.n_horizontal + k) for k in loads_old]
    return space, block, loads


def measure(space, block, loads, *, ncell, cell, eps_r, freq, mode,
            guess, nrows, layers=None, even_pair=True):
    """Reflection minimum for one mode; returns ``(Z0, |Gamma| at opt, min|Gamma|)``."""
    if layers is None:
        layers = ((0, 1.0), (1, 1.0 if mode == "even" else -1.0))
    horizontal = {}
    for layer, sign in layers:
        for k, u in enumerate(space.unknowns):
            if u.layer == layer and u.terminal and u.axis == X and u.ix == -1:
                horizontal[k] = sign
    drive = block.rhs(horizontal=horizontal)
    z_base = block.z.copy()
    gamma = 1j * 2 * np.pi * freq * np.sqrt(eps_r) / C0

    def one(r):
        z = z_base.copy()
        for col in loads:
            z[col, col] += r
        x = np.linalg.solve(z, drive)
        cur = block.currents(x)
        prof = {}
        for k, u in enumerate(space.unknowns):
            if u.layer != 0 or u.axis != X:
                continue
            prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
        ka, kb = 3, ncell - 4
        a, bb = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
        return reflection(a, bb, 0.0, gamma)

    # rows (and, in the even mode, both strips) are in parallel
    factor = (2.0 if (mode == "even" and even_pair) else 1.0) * nrows
    guesses = np.array([0.6, 0.8, 1.0, 1.25, 1.6]) * guess * factor
    mags = np.array([abs(one(float(r))) for r in guesses])
    r_opt = parabolic_minimum(guesses, mags)
    return r_opt / factor, float(abs(one(r_opt))), float(mags.min())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--b", type=float, default=1.024e-3)
    ap.add_argument("--s", type=float, default=0.256e-3,
                    help="separation between the two sheets")
    ap.add_argument("--ncell", type=int, default=24)
    ap.add_argument("--nrows", type=int, default=2)
    ap.add_argument("--cell", type=float, default=0.125e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.04e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--n-z", type=int, default=11)
    ap.add_argument("--order", type=int, default=2)
    ap.add_argument("--tolerance", type=float, default=0.03)
    ap.add_argument("--single", action="store_true",
                    help="control: one layer, against the single-sheet reference")
    args = ap.parse_args(argv)

    width = args.nrows * args.cell
    z_a = 0.5 * args.b - 0.5 * args.s
    z_b = 0.5 * args.b + 0.5 * args.s
    print(f"b = {args.b*1e3:.3f} mm, w = {width*1e3:.3f} mm, "
          f"s = {args.s*1e3:.3f} mm, w/b = {width/args.b:.3f}, eps_r = {args.eps_r}")
    print(f"sheets at z = {z_a*1e3:.4f} / {z_b*1e3:.4f} mm, "
          f"grid {args.ncell} x {args.nrows} cells of {args.cell*1e3:.3f} mm\n")

    space, block, loads = build(args.b, z_a, z_b, ncell=args.ncell,
                                nrows=args.nrows, cell=args.cell,
                                eps_r=args.eps_r, radius=args.radius,
                                nseg=args.nseg, n_z=args.n_z, order=args.order,
                                two_layers=not args.single)
    print(f"assembled {block.size} unknowns "
          f"({block.n_horizontal} horizontal, {block.n_vertical} vertical)")

    if args.single:
        fd = reference_single(width, args.b, z_a, args.eps_r, span=3.0,
                              n=20)["z0_richardson"]
        z0, gopt, gmin = measure(space, block, loads, ncell=args.ncell,
                                 cell=args.cell, eps_r=args.eps_r,
                                 freq=args.freq, mode="even", guess=fd,
                                 nrows=args.nrows, layers=((0, 1.0),),
                                 even_pair=False)
        print(f"  single sheet at z = {z_a*1e3:.4f} mm  FD {fd:7.3f} ohm   "
              f"MoM {z0:7.3f}   ({100*(z0/fd - 1):+6.2f} %)   "
              f"|Gamma| {gopt:.4f}")
        return 0

    rows = []
    for mode in ("even", "odd"):
        fd = reference_pair(width, args.b, z_a, z_b, mode, args.eps_r,
                            span=3.0, n=20)["z0_richardson"]
        z0, gopt, gmin = measure(space, block, loads, ncell=args.ncell,
                                 cell=args.cell, eps_r=args.eps_r,
                                 freq=args.freq, mode=mode, guess=fd,
                                 nrows=args.nrows)
        rows.append(dict(mode=mode, z0=z0, fd=fd, gmin=gopt))
        print(f"  {mode:5s}  FD {fd:7.3f} ohm   MoM {z0:7.3f}   "
              f"({100*(z0/fd - 1):+6.2f} %)   |Gamma|min {gopt:.4f}")

    ev, od = rows
    ratio_fd = od["fd"] / ev["fd"]
    ratio_mom = od["z0"] / ev["z0"]
    err = abs(ratio_mom - ratio_fd)
    print(f"\nodd/even:  FD {ratio_fd:.4f}   MoM {ratio_mom:.4f}   "
          f"error {100*err:+.2f} %  (gate {100*args.tolerance:.0f} %)")
    ok = err < args.tolerance
    print(f"\n{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
