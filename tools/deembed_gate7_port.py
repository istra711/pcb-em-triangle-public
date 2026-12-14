"""De-embed the Gate 7 local port pad and compare at the ±5 mm planes.

The MoM transition uses a local ground pad at each port (``local_msl_port`` /
``local_sl_port``).  That pad is a *fixture*: the openEMS reference is
de-embedded with a modal port far away, so its launch is not in the data,
while the MoM's pad sits exactly at the reference plane and its series L and
shunt C land in the measurement.

``mom2d.pad_fixture.line_with_local_pads`` builds the same pad on a straight
line.  Two lengths give the line's own ``gamma``/``zc`` and the pad ABCD; then

    T_pad^-1 . T_measured . T_pad^-1

is the DUT without the launch.  Re-embedding the half cell of line that the
pad occupies puts the reference plane back at ±5 mm.

    $env:PYTHONPATH='src'
    python tools/deembed_gate7_port.py --freqs 5e9
    python tools/deembed_gate7_port.py --freqs 1e9 2e9 3e9 5e9
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import (abcd_to_s, ideal_line_s, line_line,  # noqa: E402
                           s_to_abcd)
from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

Z0 = 50.0
CELL = 0.25e-3
L_SHORT = 4.0e-3
L_LONG = 8.0e-3
PAD_CELLS = 2.0  # pad + gap, in cells, per port


def pad_abcd(t_fix, t_line):
    """Solve ``t_fix = t_pad @ t_line @ t_pad`` for a symmetric pad.

    A symmetric two-port has ``ABCD = [[a, b], [c, a]]``.  The product gives
    ``F12 = 2ab``, ``F21 = 2ac`` and ``F11 = a^2 + bc``, so ``a^2`` is a root
    of ``u^2 - F11 u + F12 F21 / 4 = 0``.
    """
    f11, f12, f21 = t_fix[0, 0], t_fix[0, 1], t_fix[1, 0]
    disc = np.sqrt(f11 * f11 - f12 * f21 + 0j)
    best = None
    for u in (0.5 * (f11 + disc), 0.5 * (f11 - disc)):
        a2 = u
        a = np.sqrt(a2)
        for sign in (1.0, -1.0):
            aa = sign * a
            if abs(aa) < 1e-12:
                continue
            b = f12 / (2.0 * aa)
            c = f21 / (2.0 * aa)
            cand = np.array([[aa, b], [c, aa]], dtype=complex)
            resid = np.abs(cand @ t_line @ cand - t_fix).max()
            if best is None or resid < best[0]:
                best = (resid, cand)
    if best is None:
        raise RuntimeError("pad solve failed")
    return best[1], best[0]


def fixture(kind, f, ncell):
    r = line_with_local_pads(f, kind=kind, ncell=ncell, cell=CELL)
    return np.asarray(r["s"], dtype=complex)


def line_params(kind, f):
    s4 = fixture(kind, f, 20)
    s8 = fixture(kind, f, 36)
    gamma, zc, alpha, beta = line_line(s4, s8, L_SHORT, L_LONG, Z0)
    return gamma, zc, beta, s4, s8


def default_cst_csv() -> pathlib.Path:
    """Local-only CST CSV: env MOM2D_CST_DIR or the sibling folder."""
    env = os.environ.get("MOM2D_CST_DIR")
    if env:
        return pathlib.Path(env) / "transition_10um.csv"
    ext = (ROOT.parent / "PCB_MoM_Triangle_external" / "CST" / "gate7"
           / "transition_10um.csv")
    if ext.exists():
        return ext
    return ROOT / "validation" / "gate7" / "cst" / "transition_10um.csv"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 3e9, 5e9])
    ap.add_argument("--mom", type=pathlib.Path, default=None,
                    help="MoM transition JSON (default: post_split at each f)")
    ap.add_argument("--cst", type=pathlib.Path, default=default_cst_csv())
    ap.add_argument("--reference", type=pathlib.Path,
                    default=ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv")
    args = ap.parse_args(argv)

    ref = np.loadtxt(args.reference, delimiter=",")
    cst = None
    if args.cst and args.cst.exists():
        import csv
        cst = {}
        for row in csv.DictReader(open(args.cst)):
            fg = float(row["f_GHz"])
            cst[fg] = np.array([
                [complex(float(row["S11_real"]), float(row["S11_imag"])),
                 complex(float(row["S12_real"]), float(row["S12_imag"]))],
                [complex(float(row["S21_real"]), float(row["S21_imag"])),
                 complex(float(row["S22_real"]), float(row["S22_imag"]))],
            ])

    print(f"{'f/GHz':>6} {'kind':>4} {'eps_eff':>8} {'zc/ohm':>8} "
          f"{'pad|b|':>8} {'resid':>8}")
    lines = {}
    for f in args.freqs:
        for kind in ("sl", "msl"):
            gamma, zc, beta, s4, s8 = line_params(kind, f)
            eps = (beta * 299792458.0 / (2 * math.pi * f)) ** 2
            t_line4 = np.array([
                [np.cosh(gamma * L_SHORT), zc * np.sinh(gamma * L_SHORT)],
                [np.sinh(gamma * L_SHORT) / zc, np.cosh(gamma * L_SHORT)]])
            t_pad, resid = pad_abcd(s_to_abcd(s4, Z0), t_line4)
            lines[(f, kind)] = dict(gamma=gamma, zc=zc, beta=beta,
                                    t_pad=t_pad, resid=resid, eps=eps)
            print(f"{f/1e9:6.1f} {kind:>4} {eps:8.4f} {zc.real:8.2f} "
                  f"{abs(t_pad[0,1]):8.4f} {resid:8.2e}")

    print()
    print(f"{'f/GHz':>6} {'|S11|':>8} {'ref11':>8} {'dS11':>8} "
          f"{'|S21|':>8} {'ref21':>8} {'dS21/dB':>9}  {'|S11|raw':>9}")
    rows = []
    for f in args.freqs:
        cfg = pathlib.Path(args.mom) if args.mom else (
            ROOT / "validation" / "gate7" /
            f"post_split_{f/1e9:g}ghz_local_thin.json")
        if not cfg.exists():
            print(f"  (skip {f/1e9:g} GHz: no MoM file {cfg.name})")
            continue
        d = json.load(open(cfg))
        sr, si = d["s_re"], d["s_im"]
        s = np.array([[complex(sr[i][j], si[i][j]) for j in range(2)]
                      for i in range(2)])
        t = s_to_abcd(s, Z0)
        t = np.linalg.inv(lines[(f, "sl")]["t_pad"]) @ t @ np.linalg.inv(
            lines[(f, "msl")]["t_pad"])

        def half_line(kind):
            g = lines[(f, kind)]["gamma"]
            zc = lines[(f, kind)]["zc"]
            d = PAD_CELLS * CELL
            return np.array([[np.cosh(g * d), zc * np.sinh(g * d)],
                             [np.sinh(g * d) / zc, np.cosh(g * d)]])

        # Put the reference plane back where the pad's outer edge was: the
        # stripline half cell on the left, the microstrip half cell on the
        # right.
        t = half_line("sl") @ t @ half_line("msl")
        s_corr = abcd_to_s(t, Z0)
        i = int(np.argmin(np.abs(ref[:, 0] - f)))
        s11 = complex(ref[i, 1], ref[i, 2])
        s21 = complex(ref[i, 3], ref[i, 4])
        d11 = abs(s_corr[0, 0]) - abs(s11)
        d21 = 20 * math.log10(abs(s_corr[1, 0]) / abs(s21))
        ok = abs(d11) < 0.05 and abs(d21) < 0.5
        print(f"{f/1e9:6.1f} {abs(s_corr[0,0]):8.4f} {abs(s11):8.4f} "
              f"{d11:8.4f} {abs(s_corr[1,0]):8.4f} {abs(s21):8.4f} "
              f"{d21:9.3f}  {abs(s[0,0]):9.4f}  "
              f"{'PASS' if ok else 'FAIL'}")
        rows.append({"freq_hz": f, "s11": abs(s_corr[0, 0]),
                     "s21": abs(s_corr[1, 0]), "d_s11": d11, "d_s21_db": d21,
                     "pass": bool(ok)})

    if rows:
        out = ROOT / "validation" / "gate7" / "deembed_port.json"
        out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"\nsaved {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
