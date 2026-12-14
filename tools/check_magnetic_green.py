"""Gate 2'a: the magnetic Green's function is the dual stack, scaled by eps0/mu0.

Two checks, one exact and one that must *not* be exact:

* **free space is self-dual**, so `Z_M = Z_E/eta0^2` identically to round-off;
* **a dielectric stack is not**, so the same ratio must deviate -- and the
  deviation is what proves the dual reflections are actually being used. If
  the deviation is zero there too, the wrapper is silently returning the
  electric kernel and every later aperture result would be meaningless.

    $env:PYTHONPATH='src'
    python tools/check_magnetic_green.py
    python tools/check_magnetic_green.py --eps-r 4.4 --freq 1e9
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.assembly import assemble_dense
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.greens.magnetic import MagneticGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

ETA0 = np.sqrt(MU0 / EPS0)        # 376.73 ohm; 1/sqrt(eps0 mu0) would be c


def build(nx=8, ny=2, cell=0.5e-3):
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, ny * cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
    return RooftopSpace(cells)


def green(eps_r, height, bottom="pec"):
    return LayeredGreen(Stackup((Layer("d", height, eps_r=eps_r),)),
                        top="open", bottom=bottom)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--eps-r", type=float, default=4.4)
    ap.add_argument("--height", type=float, default=0.8e-3)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--bottom", choices=["pec", "open"], default="pec")
    args = ap.parse_args(argv)

    space = build()
    print(f"patch {space.n_unknowns} unknowns, h = {args.height*1e3:.2f} mm, "
          f"bottom = {args.bottom}, f = {args.freq/1e9:.2f} GHz, eta0 = {ETA0:.2f}")

    def deviation(eps_r, bottom):
        g = green(eps_r, args.height, bottom)
        z_e = assemble_dense(space, g, args.freq, {0: 0.0}).z
        z_m = assemble_dense(space, MagneticGreen(g), args.freq, {0: 0.0}).z
        rel = np.linalg.norm(z_m - z_e / ETA0 ** 2) / np.linalg.norm(z_e)
        return z_e, z_m, rel

    _, _, dev_air = deviation(1.0, args.bottom)
    # a half-space is where the dual reflections differ in sign (Fresnel), so a
    # thin slab over PEC would hide the difference behind tan(kz h)
    _, _, dev_slab = deviation(args.eps_r, "open")

    # the direct evidence: the dual's reflection is the original's, negated
    g = green(args.eps_r, args.height, "open")
    _, r_o = g.plane_reflections("tm", np.array([0.0]), args.freq, 0.0)
    _, r_d = g.dual().plane_reflections("tm", np.array([0.0]), args.freq, 0.0)
    r_gap = abs(r_o[0] - r_d[0])
    dev_open_air = None
    if args.bottom == "pec":
        # the PEC bottom makes air self-dual too; a half-space is where the
        # reflection lives, so check it separately
        g = green(1.0, args.height, "open")
        z_e0 = assemble_dense(space, g, args.freq, {0: 0.0}).z
        z_m0 = assemble_dense(space, MagneticGreen(g), args.freq, {0: 0.0}).z
        dev_open_air = np.linalg.norm(z_m0 - z_e0 / ETA0 ** 2) / np.linalg.norm(z_e0)

    print(f"\nair, PEC bottom     : |Z_M - Z_E/eta0^2| / |Z_E| = {dev_air:.3e}")
    if dev_open_air is not None:
        print(f"air, open bottom    : |Z_M - Z_E/eta0^2| / |Z_E| = {dev_open_air:.3e}")
    print(f"eps_r = {args.eps_r:g}, half-space: "
          f"|Z_M - Z_E/eta0^2| / |Z_E| = {dev_slab:.3e}")
    print(f"half-space reflection: original {r_o[0].real:+.4f}, dual {r_d[0].real:+.4f} "
          f"(|difference| = {r_gap:.4f})")

    air_ok = dev_air < 1e-12 and (dev_open_air is None or dev_open_air < 1e-12)
    dual_ok = r_gap > 0.1
    slab_ok = dev_slab > 1e-8
    print(f"\nfree space is self-dual (ratio exact): "
          f"{'PASS' if air_ok else 'FAIL'} ({dev_air:.2e})")
    print(f"the dual reflections are used: {'PASS' if dual_ok else 'FAIL'} "
          f"(|r_o - r_d| = {r_gap:.4f})")
    print(f"the assembled matrix sees them: {'PASS' if slab_ok else 'FAIL'} "
          f"({dev_slab:.2e} -- small because the direct term dominates a thin "
          f"slab's impedance)")
    passed = air_ok and dual_ok and slab_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
