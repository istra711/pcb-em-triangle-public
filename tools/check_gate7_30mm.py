"""Gate 7: 30 mm openEMS stripline -> MSL transition, full-width gap ports.

Runs `transition_ground_plane` on the published 15 + 15 mm geometry at one
frequency, saves the 2x2 port admittance so the S can be renormalised without
another 22-minute solve, and compares to `ems_strip2msl.csv`.

    $env:PYTHONPATH='src'
    python tools/check_gate7_30mm.py --freq 1e9
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

from mom2d.ground_transition import transition_ground_plane

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = ROOT / "validation" / "reference" / "ems_strip2msl.csv"
OUT = pathlib.Path(r"C:\Users\istra\AppData\Local\Temp\opencode")


def s_from_y(y: np.ndarray, z0: float) -> np.ndarray:
    eye = np.eye(2, dtype=complex)
    s = (eye - z0 * y) @ np.linalg.inv(eye + z0 * y)
    return np.diag([1.0, -1.0]) @ s @ np.diag([1.0, -1.0])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--cell-mm", type=float, default=0.25)
    ap.add_argument("--ncell", type=int, default=60)
    ap.add_argument("--margin", type=int, default=12)
    ap.add_argument("--nseg", type=int, default=6)
    ap.add_argument("--no-stitch", action="store_true")
    ap.add_argument("--tag", default="30mm_1g")
    args = ap.parse_args(argv)

    cell = args.cell_mm * 1e-3
    nrow = 2 + 2 * args.margin
    stitch = []
    if not args.no_stitch:
        stitch = ([(ix, 0) for ix in range(2, 2 * args.ncell, 4)]
                  + [(ix, nrow - 1) for ix in range(2, 2 * args.ncell, 4)])
    t0 = time.perf_counter()
    r = transition_ground_plane(
        args.freq, cell=cell, ncell_msl=args.ncell, ncell_sl=args.ncell,
        ny=2, margin=args.margin, nseg=args.nseg, z0_ref=50.0,
        horizontal="fft", fft_direct=True, stitch=stitch)
    elapsed = time.perf_counter() - t0

    data = np.loadtxt(REF, delimiter=",")
    i = int(np.argmin(np.abs(data[:, 0] - args.freq)))
    s11_ref = data[i, 1] + 1j * data[i, 2]
    s21_ref = data[i, 3] + 1j * data[i, 4]
    payload = {
        "freq_hz": float(args.freq), "cell_mm": args.cell_mm,
        "ncell": args.ncell, "margin": args.margin, "nseg": args.nseg,
        "stitch": len(stitch), "unknowns": int(r.n_unknowns),
        "elapsed_s": elapsed, "y_re": r.y.real.tolist(),
        "y_im": r.y.imag.tolist(), "cells": list(r.cells),
        "reference": {"s11_re": float(s11_ref.real),
                      "s11_im": float(s11_ref.imag),
                      "s21_re": float(s21_ref.real),
                      "s21_im": float(s21_ref.imag)},
    }
    (OUT / f"gate7_{args.tag}.json").write_text(json.dumps(payload, indent=2),
                                                encoding="utf-8")

    print(r.summary())
    print(f"elapsed {elapsed:.0f} s  unknowns {r.n_unknowns}")
    print(f"{'z0':>7} {'|S11|':>9} {'|S21|':>9} {'argS11':>9} {'argS21':>9} "
          f"{'power':>8} {'dS11':>8} {'dS21/dB':>9}")
    for z0 in (50.0, 52.0, 56.44):
        s = s_from_y(r.y, z0)
        d11 = abs(s[0, 0]) - abs(s11_ref)
        d21 = 20.0 * np.log10(abs(s[1, 0]) / abs(s21_ref))
        print(f"{z0:7.2f} {abs(s[0, 0]):9.5f} {abs(s[1, 0]):9.5f} "
              f"{np.degrees(np.angle(s[0, 0])):9.2f} "
              f"{np.degrees(np.angle(s[1, 0])):9.2f} "
              f"{abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2:8.5f} "
              f"{d11:8.4f} {d21:9.4f}")
    print(f"reference |S11| {abs(s11_ref):.5f}  |S21| {abs(s21_ref):.5f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
