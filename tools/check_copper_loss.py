"""Gate 6 (second half): does copper loss match the closed form?

The dielectric half passed (`check_loss_gate.py`, 0.3034 vs 0.3191 Np/m). This
adds a surface impedance ``Z_s = (1+j) R_s`` to the strip (``conductor.py``),
threaded through ``assemble_dense`` -> ``assemble_block`` -> ``via_line_two_port``,
and measures the *total* attenuation from the ratio of ``|S21|`` at two lengths,
normalised by the power that enters.

The ground is a PEC in the kernel; its loss is included the thin-substrate way
(the ground current is the strip's image, so the same integral) with
``--ground-factor 2``. ``1`` is strip only, and running both says whether the
doubling is right.

Gate: ``alpha_total`` within 10 % of ``alpha_d + alpha_c`` with

    alpha_c = R_s / (Z0 w)     [nepers/m, wide-strip form]

The wide-strip form is stated because this geometry is ``w/h = 0.5``: edge
crowding raises the true conductor loss above it, so a ratio a little above one
is expected and is reported, not hidden.

    $env:PYTHONPATH='src'
    python tools/check_copper_loss.py
    python tools/check_copper_loss.py --ground-factor 1 2 --freqs 1e9
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np

from mom2d.conductor import SIGMA_CU, surface_impedance
from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
CELL = 0.4e-3
RADIUS = 0.1e-3
ANTIPAD = 0.3e-3
EPS_R = 4.4
C0 = 299792458.0


def hammerstad_alpha_d(f_hz: float, eps_r: float, ee: float, tand: float) -> float:
    lam0 = C0 / f_hz
    return (np.pi / lam0) * (eps_r / np.sqrt(ee)) * ((ee - 1.0) / (eps_r - 1.0)) * tand


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1.0e9])
    ap.add_argument("--tand", type=float, default=0.02)
    ap.add_argument("--sigma", type=float, default=SIGMA_CU)
    ap.add_argument("--ground-factor", type=float, nargs="+", default=[1.0, 2.0])
    ap.add_argument("--ncell", type=int, nargs=2, default=[10, 25])
    ap.add_argument("--nz", type=int, default=41)
    ap.add_argument("--ground", choices=["pec", "impedance"], default="pec",
                    help="impedance puts the surface impedance on the ground too")
    args = ap.parse_args(argv)

    _, z0, ee = hammerstad_microstrip(CELL, T, EPS_R)
    l1, l2 = args.ncell[0] * CELL, args.ncell[1] * CELL
    def make_green(f):
        if args.ground == "impedance":
            return LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R,
                                               tan_delta=args.tand),)),
                                top="open", bottom="impedance", top_eps_r=1.0,
                                bottom_z_s=surface_impedance(f, sigma=args.sigma))
        return LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R,
                                          tan_delta=args.tand),)),
                            top="open", bottom="pec", top_eps_r=1.0)
    print(f"w/h = 0.5, tan d = {args.tand}, eps_r = {EPS_R}, eps_eff = {ee:.3f}, "
          f"Z0 = {z0:.2f}, lengths {l1*1e3:.1f}/{l2*1e3:.1f} mm")

    def alpha_total(f, sheet_z):
        green = make_green(f)
        a = via_line_two_port(green, args.ncell[0], CELL, T, RADIUS, f, z_ref=z0,
                              nseg=8, frill_b=ANTIPAD, eps_r=EPS_R, n_z=args.nz,
                              sheet_z=sheet_z)
        b = via_line_two_port(green, args.ncell[1], CELL, T, RADIUS, f, z_ref=z0,
                              nseg=8, frill_b=ANTIPAD, eps_r=EPS_R, n_z=args.nz,
                              sheet_z=sheet_z)
        ta = abs(a.s[1, 0]) / np.sqrt(max(1.0 - abs(a.s[0, 0]) ** 2, 1e-12))
        tb = abs(b.s[1, 0]) / np.sqrt(max(1.0 - abs(b.s[0, 0]) ** 2, 1e-12))
        return float(-np.log(tb / ta) / (l2 - l1))

    results = {}
    for f in args.freqs:
        rs = surface_impedance(f, sigma=args.sigma).real
        alpha_d = hammerstad_alpha_d(f, EPS_R, ee, args.tand)
        alpha_c = rs / (z0 * CELL)
        print(f"\nf = {f/1e9:.2f} GHz: R_s = {rs*1e3:.3f} mOhm/sq, "
              f"alpha_d(Ham) = {alpha_d:.4f}, alpha_c(Ham) = {alpha_c:.4f} Np/m")
        print(f"{'ground':>7} {'alpha_tot':>10} {'want':>8} {'ratio':>7} {'alpha_c':>8} "
              f"{'time/s':>7}")
        for gf in args.ground_factor:
            t0 = time.time()
            zs = gf * surface_impedance(f, sigma=args.sigma)
            if args.ground == "impedance":
                # the ground's share is in the Green's function now, so the
                # strip sheet must not be doubled on top of it
                zs = surface_impedance(f, sigma=args.sigma)
            a_tot = alpha_total(f, zs)
            want = alpha_d + alpha_c
            ratio = a_tot / want
            results[(f, gf)] = ratio
            print(f"{gf:7.1f} {a_tot:10.4f} {want:8.4f} {ratio:7.3f} "
                  f"{a_tot - alpha_d:8.4f} {time.time()-t0:7.0f}")

    # the gate is on the case the model actually computes: the strip (the ground
    # is a PEC in the kernel, so a doubled sheet is an upper bound, not physics)
    gate_gf = min(args.ground_factor)
    ok_all = all(abs(results[(f, gate_gf)] - 1.0) <= 0.10 for f in args.freqs)
    print(f"\ngate (strip only, ground factor {gate_gf:g}): total attenuation "
          f"within 10 % -> {'PASS' if ok_all else 'FAIL'}")
    if max(args.ground_factor) > gate_gf:
        print("The larger factor doubles the sheet for a ground return. It is an")
        print("upper bound, not a measurement: the ground is a PEC in the kernel,")
        print("so its own loss is missing from this model entirely.")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
