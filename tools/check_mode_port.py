"""Gate: does the modal decomposition turn the current into a line?

An open stub of length ``L`` has ``Gamma = e^{-2j beta (L - x)}`` at plane ``x``
and ``|Gamma| = 1``. The decomposition reads ``A`` and ``B`` from two planes a
few cells from each end -- away from the source's local charge and from the
open end's fringing -- and extrapolates to the physical edge.

The gate is ``|Gamma| = 1`` and ``arg Gamma = -2 beta L`` at 1, 2 and 4 mm. If
``|Z_in|`` then falls as ``1/L``, the port is a line; if not, the decomposition
is reading a standing wave that is not there.

    $env:PYTHONPATH='src'
    python tools/check_mode_port.py
    python tools/check_mode_port.py --lengths 1 2 4 --freq 1e9
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.mode_port import current_profile, impedance, mode_amplitudes, reflection
from mom2d.ports import ModalPort, PortSpec, find_rooftops_on_edge
from mom2d.stackup import Layer, Stackup

C0 = 299792458.0
H_M = 0.254e-3
EPS_R = 3.66
CELL = 0.125e-3
N_Y = 4


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lengths", type=float, nargs="+", default=[1.0, 2.0, 4.0],
                    help="stub lengths in mm")
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--planes", type=int, nargs=2, default=None,
                    help="cell indices of the two decomposition planes")
    args = ap.parse_args(argv)

    green = LayeredGreen(Stackup((Layer("ro4350b", H_M, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    w = N_Y * CELL
    _, z0, ee = hammerstad_microstrip(w, H_M, EPS_R)
    beta = 2 * np.pi * args.freq * np.sqrt(ee) / C0
    print(f"w = {w*1e3:.2f} mm, h = {H_M*1e3:.3f} mm, Z0 = {z0:.2f} ohm, "
          f"eps_eff = {ee:.3f}, beta = {beta:.2f} rad/m, f = {args.freq/1e9:.2f} GHz")
    print(f"{'L/mm':>6} {'cells':>6} {'planes':>9} {'|Gamma|':>9} {'argG/deg':>9} "
          f"{'want/deg':>9} {'|Z_in|':>9} {'analytic':>9} {'ratio':>7}")

    rows = []
    for length_mm in args.lengths:
        length_m = length_mm * 1e-3
        nx = int(round(length_m / CELL))
        grid = GridSpec(CELL, BBox(0.0, 0.0, nx * CELL, w))
        cells = CellSet(grid=grid, occupancy={0: np.ones((N_Y, nx), dtype=bool)})
        space = RooftopSpace(cells)
        drive = find_rooftops_on_edge(space, 0, CELL, axis=0)
        port = ModalPort(PortSpec("p", 0, BBox(0, 0, CELL, w), axis=0), drive)
        sol = solve_ports(space, green, [port], args.freq)
        prof = current_profile(space, sol.currents[:, 0], CELL)

        ka, kb = (3, nx - 4) if args.planes is None else tuple(args.planes)
        ka = max(2, min(ka, nx - 2))
        kb = max(ka + 1, min(kb, nx - 1))
        xa, xb = ka * CELL, kb * CELL
        gamma = 1j * beta
        a, b = mode_amplitudes(prof[ka], prof[kb], xa, xb, gamma)
        gam = reflection(a, b, 0.0, gamma)
        z_in = impedance(a, b, 0.0, z0, gamma)

        want = -2 * beta * nx * CELL
        ana = -1j * z0 / np.tan(beta * nx * CELL)
        rows.append((length_mm, abs(gam), np.degrees(np.angle(gam)), z_in))
        print(f"{length_mm:6.1f} {nx:6d} {ka:4d},{kb:<4d} {abs(gam):9.4f} "
              f"{np.degrees(np.angle(gam)):9.2f} {np.degrees(want):9.2f} "
              f"{abs(z_in):9.1f} {abs(ana):9.1f} {abs(z_in)/abs(ana):7.2f}")

    mags = np.array([r[1] for r in rows])
    phases = np.array([r[2] for r in rows])
    wants = np.array([-2 * beta * r[0] * 1e-3 for r in rows])
    zs = np.array([abs(r[3]) for r in rows])
    ls = np.array([r[0] for r in rows]) * 1e-3

    mag_ok = np.all(np.abs(mags - 1.0) < 0.10)
    phase_ok = np.all(np.abs(np.degrees(wants) - phases) < 15.0)
    # |Z| ~ 1/L: fit a slope in log-log space
    slope = np.polyfit(np.log(ls), np.log(zs), 1)[0]
    scale_ok = abs(slope + 1.0) < 0.25
    print(f"\n|Gamma| = 1: {'PASS' if mag_ok else 'FAIL'} "
          f"(spread {mags.min():.3f}..{mags.max():.3f})")
    print(f"arg Gamma = -2 beta L: {'PASS' if phase_ok else 'FAIL'}")
    print(f"|Z_in| ~ 1/L: {'PASS' if scale_ok else 'FAIL'} "
          f"(log-log slope {slope:+.3f}, want -1)")
    passed = mag_ok and phase_ok and scale_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
