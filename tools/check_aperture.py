"""Gate 2'b: the aperture MoM, as a regression against Babinet in free space.

Free space is self-dual, so this is the dipole operator scaled: **Babinet is an
algebraic identity here**, and the point of the run is to check the machinery
end to end and to state the two-sided factor rather than leave it implicit. The
*physical* gate is 2'c (the layered aperture), where the identity breaks.

Measured outputs:

* `Z_slot * Z_dipole / eta0^2` -- a constant, and which constant;
* the resonant length, which must match the dipole's (both are duals of the
  same operator, so a shift would mean the port or the basis is wrong).

    $env:PYTHONPATH='src'
    python tools/check_aperture.py
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.analysis import solve_ports
from mom2d.aperture import slot_impedance
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0, MU0

ETA0 = np.sqrt(MU0 / EPS0)
C0 = 299792458.0


def air():
    """A homogeneous air layer; the dual of air is air, so `dual()` is exact."""
    return LayeredGreen(Stackup((Layer("air", 1.0e-3, eps_r=1.0),)),
                        top="open", bottom="open")


def dipole_z(nx: int, cell: float, f_hz: float, green) -> complex:
    grid = GridSpec(cell, BBox(0.0, 0.0, nx * cell, cell))
    cells = rasterize([rect(0, 0, nx * cell, cell)], grid)
    space = RooftopSpace(cells)
    spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, cell, cell), axis=0, z0_ohm=50.0)
    k = find_rooftop(space, 0, 0.5 * nx * cell, 0.5 * cell, axis=0)
    sol = solve_ports(space, green, [DeltaGapPort(spec, k)], f_hz, layer_z_m={0: 0.0})
    return sol.z_matrix[0, 0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lengths", type=int, nargs="+", default=[20, 24, 28, 30, 32])
    ap.add_argument("--cell", type=float, default=1e-3)
    ap.add_argument("--freq", type=float, default=5e9)
    args = ap.parse_args(argv)

    g = air()
    lam_cells = C0 / args.freq / args.cell
    print(f"free space, f = {args.freq/1e9:.2f} GHz, cell = {args.cell*1e3:.2f} mm, "
          f"lambda = {lam_cells:.1f} cells, eta0 = {ETA0:.2f}")

    print(f"{'n':>4} {'Z_dip':>10} {'Babinet':>10} {'Z_slot':>12} "
          f"{'Z*Zdip/eta0^2':>14} {'Im Z_slot':>11}")
    products = []
    rows = []
    for n in args.lengths:
        z_dip = dipole_z(n, args.cell, args.freq, g)
        bab = ETA0 ** 2 / (4 * z_dip)
        z_slot = slot_impedance([g], n, 1, args.cell, args.freq)
        prod = z_slot * z_dip / ETA0 ** 2
        products.append(prod.real)
        rows.append((n, z_slot))
        print(f"{n:4d} {z_dip.real:10.2f} {bab.real:10.2f} {z_slot.real:12.2f} "
              f"{prod.real:14.4f} {z_slot.imag:11.2f}")

    prod = np.array(products)
    spread = (prod.max() - prod.min()) / abs(prod.mean())
    print(f"\nZ_slot * Z_dip / eta0^2 = {prod.mean():.4f} "
          f"(spread {spread*100:.2e} %)  [Babinet would be 0.25]")

    # resonance: where Im Z_slot changes sign
    ns = np.array([r[0] for r in rows], dtype=float)
    ims = np.array([r[1].imag for r in rows])
    cross = np.where(np.sign(ims[:-1]) != np.sign(ims[1:]))[0]
    res_ok = False
    if cross.size:
        i = int(cross[0])
        n_res = ns[i] + (0.0 - ims[i]) * (ns[i + 1] - ns[i]) / (ims[i + 1] - ims[i])
        z_res = slot_impedance([g], int(round(n_res)), 1, args.cell, args.freq)
        print(f"slot resonance at {n_res:.1f} cells = {n_res/lam_cells:.3f} lambda, "
              f"R = {z_res.real:.1f} ohm")
        res_ok = 0.4 < n_res / lam_cells < 0.55

    const_ok = spread < 1e-6
    print(f"\nthe product is constant (the identity holds): "
          f"{'PASS' if const_ok else 'FAIL'}")
    print(f"the slot resonates near half a wavelength: "
          f"{'PASS' if res_ok else 'FAIL'}")
    passed = const_ok and res_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
