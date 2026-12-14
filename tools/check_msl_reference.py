"""Gate 7: the plain microstrip line against the openEMS reference.

`validation/reference/ems_msl.csv` is a 0.5 mm line on 0.254 mm RO4350B, 15 mm
long, lossless, two MSL ports, reference planes 5 mm in from each end, 1 MHz -
10 GHz. This runs this solver's own two-port on the same line and compares
``|S11|`` and ``|S21|``.

Port construction: drive port 1 (full-width delta gap), terminate port 2 with a
shunt load, ``S11`` from the modal decomposition at the reference plane and
``S21`` from the load voltage. At each frequency the load resistance is chosen
by the reflection minimum (the same measurement `check_matched_line.py` makes),
so no Z0 is fed in.

The gate is the one written down before the port existed:

    |dS11| < 0.05        (linear magnitude)
    |dS21| < 0.5 dB

Caveat recorded with the result: at 0.5 mm cells the line is one cell wide, so
the transverse current is *uniform by construction*. That is the constraint the
Z0 work already identified; the comparison is a magnitude check on a coarse
mesh, and the phase comparison needs the reference planes aligned first.

    $env:PYTHONPATH='src'
    python tools/check_msl_reference.py
    python tools/check_msl_reference.py --freqs 1e9 2e9 5e9 --nrows 2 --cell 0.25e-3
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.load import parabolic_minimum
from mom2d.stackup import Layer, Stackup
from mom2d.two_port import matched_line_two_port

REF = pathlib.Path(__file__).resolve().parents[1] / "validation" / "reference" / "ems_msl.csv"


def load_reference(path: pathlib.Path):
    data = np.loadtxt(path, delimiter=",")
    f = data[:, 0]
    s11 = data[:, 1] + 1j * data[:, 2]
    s21 = data[:, 3] + 1j * data[:, 4]
    return f, s11, s21


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 5e9])
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--ncell", type=int, default=None,
                    help="cells along the line (default: 15 mm / cell)")
    ap.add_argument("--nrows", type=int, default=1)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--horizontal", choices=("dense", "fft"), default="dense")
    ap.add_argument("--tol-s11", type=float, default=0.05)
    ap.add_argument("--tol-s21-db", type=float, default=0.5)
    args = ap.parse_args(argv)

    length = 15e-3
    nx = args.ncell or int(round(length / args.cell))
    width = args.nrows * args.cell
    green = LayeredGreen(Stackup((Layer("ro4350b", args.height, eps_r=args.eps_r,
                                        tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    _, z0, ee = hammerstad_microstrip(width, args.height, args.eps_r)

    f_ref, s11_ref, s21_ref = load_reference(REF)
    print(f"reference: {len(f_ref)} points, {f_ref[0]/1e6:.0f} Hz - {f_ref[-1]/1e9:.1f} GHz")
    print(f"model: {nx} cells x {args.nrows} rows, {nx * args.cell * 1e3:.1f} mm x "
          f"{width * 1e3:.2f} mm, h = {args.height * 1e3:.3f} mm, "
          f"Z0(Hammerstad) = {z0:.2f} ohm")

    # The load sweep: each row gets its own via resistor, so the effective
    # shunt load is ``R_row / nrows``.  Scale the sweep by the row count or a
    # multi-row line looks like a much higher impedance line (the 2-row sweep
    # used to peak at its upper bound, 85.8 ohm, because 53.6*2 was outside).
    guesses = np.array([0.7, 0.85, 1.0, 1.1, 1.3, 1.6]) * z0 * args.nrows
    print(f"\n{'f/GHz':>6} {'R_opt':>8} {'|S11|':>9} {'|S21|':>9} {'argS21':>9} "
          f"{'ref|S11|':>9} {'ref|S21|':>9} {'dS11':>7} {'dS21/dB':>8}")

    rows = []
    for f in args.freqs:
        i = int(np.argmin(np.abs(f_ref - f)))
        mags = []
        for r in guesses:
            tp = matched_line_two_port(green, nx, args.cell, args.height, args.radius,
                                       f, float(r), n_rows=args.nrows, nseg=args.nseg,
                                       eps_r=args.eps_r,
                                       horizontal=args.horizontal)
            mags.append(abs(tp.s11))
        mags = np.array(mags)
        r_opt = float(parabolic_minimum(guesses, mags))
        tp = matched_line_two_port(green, nx, args.cell, args.height, args.radius,
                                   f, r_opt, n_rows=args.nrows, nseg=args.nseg,
                                   eps_r=args.eps_r,
                                   horizontal=args.horizontal)
        d_s11 = abs(tp.s11) - abs(s11_ref[i])
        d_s21 = 20 * np.log10(abs(tp.s21) / abs(s21_ref[i])) if abs(tp.s21) > 0 else float("nan")
        rows.append((f, r_opt, tp, d_s11, d_s21))
        print(f"{f/1e9:6.2f} {r_opt:8.2f} {abs(tp.s11):9.4f} {abs(tp.s21):9.4f} "
              f"{np.degrees(np.angle(tp.s21)):9.2f} {abs(s11_ref[i]):9.4f} "
              f"{abs(s21_ref[i]):9.4f} {d_s11:7.4f} {d_s21:8.3f}")

    ok_s11 = all(abs(r[3]) < args.tol_s11 for r in rows)
    ok_s21 = all(abs(r[4]) < args.tol_s21_db for r in rows)
    print(f"\n|dS11| < {args.tol_s11}: {'PASS' if ok_s11 else 'FAIL'}")
    print(f"|dS21| < {args.tol_s21_db} dB: {'PASS' if ok_s21 else 'FAIL'}")
    print("\nNote: the line is one cell wide at this mesh, so the transverse current is")
    print("uniform by construction -- a magnitude check, not a phase one.")
    passed = ok_s11 and ok_s21
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
