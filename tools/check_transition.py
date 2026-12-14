"""The stripline -> via -> microstrip transition: what is assembled, and what is not.

This tool exists to make one measurement reproducible, because that measurement
is the reason `ems_strip2msl.csv` is still unused:

    the aperture-to-strip (return-current) coupling is ~1e-14 of the
    aperture-to-via coupling, so the dominant antipad effect is absent.

The cause is not a scaling slip.  The equivalence principle needs the magnetic
Green's function of **one** region, with the aperture plane *open* on the
aperture side (the region radiates into that region only).  This kernel cannot
express that:

* ``top="pec"`` puts the magnetic current *on* a PEC, where its image is
  co-located with opposite sign, so the four-image transfer
  ``_transfer(r1=-1, r1*r2, z'=0)`` is **identically zero** for every observer
  plane.  Measured below: `ga` at 100 um and 254 um is ~1e-14 against
  `mu0*direct = 9.7e-5`.
* ``top="open"`` adds a half-space on the aperture side, which is the *other*
  region -- a double count, not the one-sided response.

So the two-region decomposition is assembled, solves, and is lossless, but the
return current that the antipad interrupts is missing.  The module and this
tool therefore print the coupling ratio as a **failed gate**, not a result.

    $env:PYTHONPATH='src'
    python tools/check_transition.py              # coupling ratio (fast)
    python tools/check_transition.py --solve      # plus one S solve (~150 s)
    python tools/check_transition.py --solve --strip   # with strip coupling (~650 s)
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.aperture_coupling import coupling_block
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.greens.magnetic import MagneticGreen
from mom2d.stackup import Layer, Stackup
from mom2d.transition import _chain, annulus_space, aperture_strip_coupling

MU0 = 1.25663706212e-06


def one_sided_green_probe(f_hz: float) -> None:
    """Show that a magnetic current on a PEC boundary radiates nothing."""
    k0 = 2.0 * np.pi * f_hz / 299792458.0
    rho = np.array([1e-3])
    R = np.hypot(rho, 0.0)
    scale = MU0 * np.exp(-1j * k0 * R) / (4.0 * np.pi * R)
    print("one-sided aperture Green  (0.254 mm, eps_r 3.66, z' = 0)")
    print(f"  reference mu0*direct(1 mm) = {scale[0]:.4e}")
    rows = []
    for top, bottom in (("pec", "open"), ("open", "pec"), ("open", "open")):
        g = LayeredGreen(Stackup((Layer("m", 0.254e-3, eps_r=3.66),)),
                         top=top, bottom=bottom)
        vals = []
        for z in (0.0, 1.0e-4, 2.54e-4):
            ga, _ = g.spatial(rho, z, 0.0, f_hz)
            vals.append(abs(complex(np.asarray(ga)[0])))
        rows.append((f"top={top:4s} bottom={bottom:4s}", vals))
    for name, vals in rows:
        txt = "  ".join(f"z={z:4.0f}um |ga|={v:.3e}"
                        for z, v in zip((0.0, 100.0, 254.0), vals))
        print(f"  {name}  {txt}")
    print("  -> top=pec is ~0 everywhere: the current sits on its own image.")
    print()


def build(f_hz: float, cell=0.25e-3, ncell=6, ny=2, margin=3,
          via_r=0.25e-3, ap_r=0.625e-3):
    nrow = ny + 2 * margin
    y0 = -margin * cell
    grid = GridSpec(cell, BBox(0.0, y0, 2 * ncell * cell, y0 + nrow * cell))
    rows = range(margin, margin + ny)
    mask = np.zeros((nrow, 2 * ncell), dtype=bool)
    for iy in rows:
        mask[iy, ncell:] = True
    sp = RooftopSpace(CellSet(grid=grid, occupancy={0: mask}))
    xv = ncell * cell
    yv = (margin + 0.5 * ny) * cell + y0
    ap = annulus_space(grid, (xv, yv), via_r, ap_r)
    return grid, sp, ap, xv, yv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--ncell", type=int, default=6)
    ap.add_argument("--margin", type=int, default=3)
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--strip", action="store_true",
                    help="include the strip coupling in the solve")
    ap.add_argument("--order", type=int, default=2)
    args = ap.parse_args(argv)

    ok = True
    one_sided_green_probe(args.freq)

    grid, sp, ap, xv, yv = build(args.freq, ncell=args.ncell,
                                 margin=args.margin)
    print(f"aperture: {ap.n_unknowns} unknowns, "
          f"strips: {sp.n_unknowns} unknowns, grid "
          f"{grid.nx}x{grid.ny} x {grid.cell_m*1e3:.2f} mm")

    g_ap = LayeredGreen(Stackup((Layer("m", 0.254e-3, eps_r=3.66),)),
                        top="pec", bottom="open")
    g_ap.prepare_vertical(args.freq, n_z=11, radius_m=0.25e-3)
    mg = MagneticGreen(g_ap)

    chain = _chain(0.0, 0.254e-3, xv, yv, 0.25e-3, 4)
    c_via = coupling_block(ap, (xv, yv), chain, g_ap, args.freq, order=args.order)
    c_str = aperture_strip_coupling(ap, sp, 0.254e-3, mg, args.freq,
                                    order=args.order)
    ratio = np.linalg.norm(c_str) / np.linalg.norm(c_via)
    print(f"  |C_via|   = {np.linalg.norm(c_via):.4e}")
    print(f"  |C_strip| = {np.linalg.norm(c_str):.4e}")
    print(f"  ratio     = {ratio:.3e}")
    print()
    if ratio < 1e-3:
        ok = False
        print("FAIL (gate |C_strip|/|C_via| >= 1e-3): the antipad interrupts the")
        print("ground return current, and that path is absent from the model.")
        print("The transition S-parameters are therefore NOT a physical result.")
    else:
        print("PASS: the strip path carries the return-current coupling.")

    if args.solve:
        from mom2d.transition import transition_two_port
        t0 = time.time()
        res = transition_two_port(args.freq, ncell_msl=args.ncell,
                                  ncell_sl=args.ncell, margin=args.margin,
                                  n_z=11, order=args.order,
                                  with_strip_coupling=args.strip)
        print()
        print(f"  solve: {res.summary()}   ({time.time()-t0:.0f} s, "
              f"{res.n_unknowns} unknowns)")
        print("  |S11|^2+|S21|^2 is a losslessness check on the conversion,")
        print("  NOT a validation of the missing return path.")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
