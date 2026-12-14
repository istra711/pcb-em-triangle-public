"""The coupled-line pair with open ends -- the hairpin's first step.

Two parallel microstrip traces are driven at the near edge (x = 0) and left
open at the far edge (x = L).  The job's terminals are created only at the
ports, so the far edge is a genuine open circuit.  The 2-port S is compared
with the independent 2-D coupled-line reference in ``tools/coupled_line.py``:
a finite-difference capacitance matrix, the multiconductor line equations, and
the far ends terminated in an ideal open (``s_open_2port``).

The reference is quasi-TEM: it contains no open-end fringing and no port
launch.  Those are part of the measured difference, not hidden in a tolerance.

    $env:PYTHONPATH='src'
    python tools/check_open_coupled.py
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

from coupled_line import capacitance_matrix, s_open_2port   # noqa: E402
from mom2d.job import run_job                              # noqa: E402
from mom2d.sparams import read_touchstone                  # noqa: E402

C0 = 299792458.0


def _job(length_mm, width_mm, gap_mm, cell_mm, height_mm, eps_r, freqs):
    sep = width_mm + gap_mm
    cy1 = 1.5
    cy2 = cy1 + sep
    w2 = 0.5 * width_mm
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": height_mm, "eps_r": eps_r,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 1.0},
        "copper": {"0": [
            {"x0_mm": 0.0, "y0_mm": cy1 - w2, "x1_mm": length_mm,
             "y1_mm": cy1 + w2},
            {"x0_mm": 0.0, "y0_mm": cy2 - w2, "x1_mm": length_mm,
             "y1_mm": cy2 + w2},
        ]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": cy1},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": cy2},
        ],
        "sweep": {"f_hz": [float(f) for f in freqs]},
        "solver": {"z0": 50.0, "tol": 1e-9, "maxiter": 2000, "n_z": 11},
    }


def _dphase(a, b):
    return float(np.degrees(np.angle(a / b)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--length", type=float, default=15.0, help="mm")
    ap.add_argument("--width", type=float, default=0.5, help="mm")
    ap.add_argument("--gap", type=float, default=0.5, help="mm")
    ap.add_argument("--cell", type=float, default=0.25, help="mm")
    ap.add_argument("--height", type=float, default=0.254, help="mm")
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--n2d", type=int, default=40, help="FD cells across the width")
    ap.add_argument("--tol-s", type=float, default=0.05)
    ap.add_argument("--tol-phase-deg", type=float, default=5.0)
    args = ap.parse_args(argv)

    sep = args.width + args.gap
    c, vac = capacitance_matrix(args.width * 1e-3, args.height * 1e-3, 0.0,
                                sep * 1e-3, args.eps_r, n=args.n2d)
    print(f"2-D capacitance: C11 {c[0,0]*1e12:.3f} pF/m, "
          f"C12 {c[0,1]*1e12:+.3f} pF/m, "
          f"Cm/C11 {abs(c[0,1]/c[0,0]):.2e}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        jp = tmp / "open_coupled.json"
        jp.write_text(json.dumps(_job(args.length, args.width, args.gap,
                                      args.cell, args.height, args.eps_r,
                                      args.freqs)), encoding="utf-8")
        out = tmp / "open_coupled.s2p"
        rep = run_job(jp, out=out)
        f, s, z0 = read_touchstone(str(out))

    print("job:", {k: rep[k] for k in ("cells", "unknowns", "ports", "residual")})

    rows = []
    for k, fk in enumerate(args.freqs):
        s2 = s_open_2port(c, vac, args.length * 1e-3, fk, z0)
        sj = s[k]
        d11 = abs(sj[0, 0] - s2[0, 0])
        d21 = abs(sj[1, 0] - s2[1, 0])
        p11 = _dphase(sj[0, 0], s2[0, 0])
        p21 = _dphase(sj[1, 0], s2[1, 0])
        rows.append((fk, s2, sj, d11, d21, p11, p21))
        print(f"\nf = {fk/1e9:.3f} GHz")
        print(f"  S11  2-D {s2[0,0].real:+.6f}{s2[0,0].imag:+.6f}j   "
              f"job {sj[0,0].real:+.6f}{sj[0,0].imag:+.6f}j   "
              f"|d| {d11:.4f}   dphase {p11:+.3f} deg")
        print(f"  S21  2-D {s2[1,0].real:+.6f}{s2[1,0].imag:+.6f}j   "
              f"job {sj[1,0].real:+.6f}{sj[1,0].imag:+.6f}j   "
              f"|d| {d21:.4f}   dphase {p21:+.3f} deg")
        se2, so2 = s2[0, 0] + s2[1, 0], s2[0, 0] - s2[1, 0]
        sej, soj = sj[0, 0] + sj[1, 0], sj[0, 0] - sj[1, 0]
        print(f"  even 2-D |{abs(se2):.6f}| {np.degrees(np.angle(se2)):+.3f} deg   "
              f"job |{abs(sej):.6f}| {np.degrees(np.angle(sej)):+.3f} deg   "
              f"d {abs(sej-se2):.4f}")
        print(f"  odd  2-D |{abs(so2):.6f}| {np.degrees(np.angle(so2)):+.3f} deg   "
              f"job |{abs(soj):.6f}| {np.degrees(np.angle(soj)):+.3f} deg   "
              f"d {abs(soj-so2):.4f}")

    ok_s = all(max(r[3], r[4]) < args.tol_s for r in rows)
    ok_p = all(max(abs(r[5]), abs(r[6])) < args.tol_phase_deg for r in rows)
    print(f"\n|dS11|, |dS21| < {args.tol_s}: {'PASS' if ok_s else 'FAIL'}")
    print(f"|dphase| < {args.tol_phase_deg} deg: {'PASS' if ok_p else 'FAIL'}")
    print(f"max |dS| = {max(max(r[3], r[4]) for r in rows):.4f}, "
          f"max |dphase| = {max(max(abs(r[5]), abs(r[6])) for r in rows):.3f} deg")
    return 0 if (ok_s and ok_p) else 1


if __name__ == "__main__":
    raise SystemExit(main())
