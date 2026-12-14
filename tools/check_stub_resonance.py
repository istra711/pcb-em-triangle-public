"""Gate 5: the open stub at resonance, which the termination made reachable.

A lossless open stub is a short at ``beta L = pi/2``, i.e. ``|Z_in|`` passes
through zero. That is a test of the *propagation constant across the band*,
which the microstrip comparison only checked as a slope at three points.

The impedance is read by the modal decomposition (``mode_port``) at two planes
away from the source, so the lumped port's 34 fF does not enter. ``beta`` in the
decomposition is Hammerstad's, so the resonance frequency is a prediction and the
minimum is the measurement.

Gate: the ``|Z_in|`` minimum within 5 % of ``c / (4 L sqrt(eps_eff))``, and
``|Gamma| = 1`` at every frequency (the model is lossless).

    $env:PYTHONPATH='src'
    python tools/check_stub_resonance.py
    python tools/check_stub_resonance.py --freqs 8e9 9e9 10e9 11e9 12e9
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
from mom2d.load import parabolic_minimum
from mom2d.mode_port import current_profile, impedance, mode_amplitudes, reflection
from mom2d.ports import ModalPort, PortSpec, find_rooftops_on_edge
from mom2d.stackup import Layer, Stackup

C0 = 299792458.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ncell", type=int, default=32)
    ap.add_argument("--nrows", type=int, default=4)
    ap.add_argument("--cell", type=float, default=0.125e-3)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[8e9, 9e9, 10e9, 10.5e9, 11e9, 11.5e9, 12e9])
    ap.add_argument("--tolerance", type=float, default=0.05)
    args = ap.parse_args(argv)

    nx, ny, cell = args.ncell, args.nrows, args.cell
    length = nx * cell
    width = ny * cell
    green = LayeredGreen(Stackup((Layer("ro4350b", args.height, eps_r=args.eps_r,
                                        tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    _, z0, ee = hammerstad_microstrip(width, args.height, args.eps_r)
    f_pred = C0 / (4.0 * length * np.sqrt(ee))
    print(f"stub {length*1e3:.2f} mm x {width*1e3:.2f} mm, Z0 = {z0:.2f}, "
          f"eps_eff = {ee:.3f}; quarter-wave resonance predicted at "
          f"{f_pred/1e9:.3f} GHz")

    grid = GridSpec(cell, BBox(0.0, 0.0, length, width))
    cells = CellSet(grid=grid, occupancy={0: np.ones((ny, nx), dtype=bool)})
    space = RooftopSpace(cells)
    drive = find_rooftops_on_edge(space, 0, cell, axis=0)
    port = ModalPort(PortSpec("p", 0, BBox(0, 0, cell, width), axis=0), drive)

    print(f"\n{'f/GHz':>7} {'betaL':>7} {'|Gamma|':>9} {'argG/deg':>9} "
          f"{'|Z|/ohm':>9} {'ReZ':>8} {'ImZ':>9}")
    rows = []
    for f in args.freqs:
        beta = 2 * np.pi * f * np.sqrt(ee) / C0
        gamma = 1j * beta
        sol = solve_ports(space, green, [port], f)
        prof = current_profile(space, sol.currents[:, 0], cell)
        ka, kb = 3, nx - 4
        a, b = mode_amplitudes(prof[ka], prof[kb], ka * cell, kb * cell, gamma)
        gam = reflection(a, b, 0.0, gamma)
        z = impedance(a, b, 0.0, z0, gamma)
        rows.append((f, beta * length, abs(gam), gam, z))
        print(f"{f/1e9:7.2f} {beta*length:7.3f} {abs(gam):9.4f} "
              f"{np.degrees(np.angle(gam)):9.2f} {abs(z):9.2f} {z.real:8.2f} "
              f"{z.imag:9.2f}")

    fs = np.array([r[0] for r in rows])
    mags = np.array([abs(r[4]) for r in rows])
    f_res = parabolic_minimum(fs, mags)
    gammas = np.array([abs(r[2]) for r in rows])

    res_ok = abs(f_res / f_pred - 1.0) < args.tolerance
    lossless_ok = np.all(np.abs(gammas - 1.0) < 0.02)
    print(f"\n|Z_in| minimum at {f_res/1e9:.3f} GHz, predicted {f_pred/1e9:.3f} "
          f"({(f_res/f_pred - 1)*100:+.2f} %): {'PASS' if res_ok else 'FAIL'}")
    print(f"|Gamma| = 1 at every frequency (lossless): "
          f"{'PASS' if lossless_ok else 'FAIL'} (min {gammas.min():.4f})")
    passed = res_ok and lossless_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
