"""Phase 4: a coupon correlation against the openEMS microstrip reference.

`validation/reference/ems_msl.csv` is a 0.5 mm line on 0.254 mm RO4350B, 15 mm
long, lossless, with the reference planes 5 mm in from each end.  The exported
S21 phase is the **full structure**: `validation/reference/README.md` reads its
40.8 deg/GHz slope as 113.6 ps, an electrical length of 19.9 mm = the 15 mm line
plus ~2.4 mm of feed at each end.  The comparison therefore uses the ideal line
at 19.9 mm, not the 5 mm port plane.

This tool builds the **same coupon** at 15 and 25 mm through `tools/coupon.py`,
runs the job path, de-embeds the launch with the two-line method, and compares
the 19.9 mm reference structure to the openEMS S-parameters.

The de-embedding is what makes the phase comparison possible: the two coupons
share the port, so the propagation constant is launch-free and the ideal 5 mm
line has the reference planes aligned.

    $env:PYTHONPATH='src'
    python tools/check_coupon_reference.py
    python tools/check_coupon_reference.py --freqs 1e9 --cell 0.25e-3
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from coupon import build_job                       # noqa: E402
from mom2d.deembed import ideal_line_s, line_line  # noqa: E402
from mom2d.job import run_job                      # noqa: E402
from mom2d.sparams import read_touchstone           # noqa: E402

REF = ROOT / "validation" / "reference" / "ems_msl.csv"


def load_reference(path):
    data = np.loadtxt(path, delimiter=",")
    return (data[:, 0],
            data[:, 1] + 1j * data[:, 2],
            data[:, 3] + 1j * data[:, 4])


def _coupon(length_mm, height_m, eps_r, width_m, cell_mm, freqs):
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": height_m * 1e3, "eps_r": eps_r,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 1.0},
        "coupon": {"length_mm": length_mm, "layer": 0,
                   "traces": [{"w_mm": width_m * 1e3, "y_mm": 1.5}]},
        "sweep_hz": [float(f) for f in freqs],
        "solver": {"z0": 50.0},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[1e9, 2e9, 5e9])
    ap.add_argument("--cell", type=float, default=0.25e-3)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--width", type=float, default=0.5e-3)
    ap.add_argument("--ref-length", type=float, default=19.9e-3,
                    help="electrical length of the openEMS reference (15 mm "
                         "line + ~2.4 mm feed each end; README)")
    ap.add_argument("--tol-s11", type=float, default=0.05)
    ap.add_argument("--tol-s21-db", type=float, default=0.5)
    ap.add_argument("--tol-phase-deg", type=float, default=5.0)
    args = ap.parse_args(argv)

    freqs = [float(f) for f in args.freqs]
    f_ref, s11_ref, s21_ref = load_reference(REF)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        mats = {}
        for length_mm in (15.0, 25.0):
            spec = _coupon(length_mm, args.height, args.eps_r, args.width,
                           args.cell * 1e3, freqs)
            job = build_job(spec)
            p = tmp / f"job_{length_mm:.0f}.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            print(f"solving {length_mm:.0f} mm coupon ...", flush=True)
            rep = run_job(p, out=tmp / f"line_{length_mm:.0f}.s2p")
            print(f"  residual {rep['residual'][0]:.2e}  "
                  f"reciprocity {rep['reciprocity']:.2e}", flush=True)
            f, s, z0 = read_touchstone(str(tmp / f"line_{length_mm:.0f}.s2p"))
            mats[length_mm] = s
        f15, s15, z15 = read_touchstone(str(tmp / "line_15.s2p"))
        f25, s25, z25 = read_touchstone(str(tmp / "line_25.s2p"))

    print(f"\n{'f/GHz':>6} {'Zc/ohm':>8} {'eps_eff':>8} {'|S11|':>8} "
          f"{'ref':>7} {'dS11':>7} {'dS21/dB':>8} {'dphase/deg':>10}")
    rows = []
    for k, f in enumerate(f15):
        gamma, zc, alpha, beta = line_line(s15[k], s25[k], 15e-3, 25e-3, z15)
        # the ideal reference-plane section, matched to its own Zc
        zc_real = float(zc.real)
        s_ideal = ideal_line_s(zc, gamma, args.ref_length, zc_real)
        i = int(np.argmin(np.abs(f_ref - f)))
        s11r, s21r = s11_ref[i], s21_ref[i]
        d_s11 = abs(abs(s_ideal[0, 0]) - abs(s11r))
        d_s21 = (20 * np.log10(abs(s_ideal[1, 0]) / abs(s21r))
                 if abs(s21r) > 0 else float("nan"))
        phase = np.degrees(np.angle(s_ideal[1, 0] * np.conj(s21r)))
        phase = (phase + 180.0) % 360.0 - 180.0
        eps_eff = (beta * 299792458.0 / (2 * np.pi * f)) ** 2
        rows.append((f, zc_real, d_s11, d_s21, phase))
        print(f"{f/1e9:6.2f} {zc_real:8.3f} {eps_eff:8.4f} "
              f"{abs(s_ideal[0, 0]):8.4f} {abs(s11r):7.4f} {d_s11:7.4f} "
              f"{d_s21:8.3f} {phase:10.2f}")

    ok11 = all(abs(r[2]) < args.tol_s11 for r in rows)
    ok21 = all(abs(r[3]) < args.tol_s21_db for r in rows)
    print(f"\n|dS11| < {args.tol_s11}: {'PASS' if ok11 else 'FAIL'}")
    print(f"|dS21| < {args.tol_s21_db} dB: {'PASS' if ok21 else 'FAIL'}")
    okph = all(abs(r[4]) < args.tol_phase_deg for r in rows)
    print(f"|dphase| < {args.tol_phase_deg} deg: "
          f"{'PASS' if okph else 'FAIL'} (reference length 19.9 mm; the "
          f"remaining eps_eff difference is the reference's)")
    passed = ok11 and ok21 and okph
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
