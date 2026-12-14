"""Compare the CST and MoM transitions by de-embedding the same 5+5 mm lines.

Both S-matrices are measured at the same reference planes (±5 mm).  Removing
the two line sections with *one* set of line parameters leaves the junction's
equivalent pi network, so the difference between the solvers is the junction
alone -- no reference-impedance or plane mismatch can hide in it.
"""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def default_cst_csv() -> Path:
    """Local-only CST CSV: env MOM2D_CST_DIR or the sibling folder."""
    env = os.environ.get("MOM2D_CST_DIR")
    if env:
        return Path(env) / "transition_10um.csv"
    ext = (ROOT.parent / "PCB_MoM_Triangle_external" / "CST" / "gate7"
           / "transition_10um.csv")
    if ext.exists():
        return ext
    return ROOT / "validation" / "gate7" / "cst" / "transition_10um.csv"

C0 = 299792458.0
Z0 = 50.0
SL = dict(z0=52.28, ee=3.66, length=5.0e-3)
MSL = dict(z0=56.44, ee=2.94, length=5.0e-3)


def s_to_abcd(s):
    s11, s12, s21, s22 = s[0, 0], s[0, 1], s[1, 0], s[1, 1]
    den = 2.0 * s21
    return np.array([
        [(1 + s11) * (1 - s22) + s12 * s21, Z0 * ((1 + s11) * (1 + s22) - s12 * s21)],
        [((1 - s11) * (1 - s22) - s12 * s21) / Z0, (1 - s11) * (1 + s22) + s12 * s21],
    ], dtype=complex) / den


def abcd_to_s(a):
    A, B, C, D = a[0, 0], a[0, 1], a[1, 0], a[1, 1]
    den = A + B / Z0 + C * Z0 + D
    return np.array([
        [(A + B / Z0 - C * Z0 - D) / den, 2 * (A * D - B * C) / den],
        [2.0 / den, (-A + B / Z0 - C * Z0 + D) / den],
    ], dtype=complex)


def line_abcd(z0, ee, length, f):
    beta = 2.0 * math.pi * f * math.sqrt(ee) / C0
    ch, sh = np.cosh(1j * beta * length), np.sinh(1j * beta * length)
    return np.array([[ch, z0 * sh], [sh / z0, ch]], dtype=complex)


def deembed(s, f):
    dut = s_to_abcd(s)
    left = line_abcd(SL["z0"], SL["ee"], SL["length"], f)
    right = line_abcd(MSL["z0"], MSL["ee"], MSL["length"], f)
    j = np.linalg.inv(left) @ dut @ np.linalg.inv(right)
    # symmetric pi: A = D = 1 + Y2*Zseries ... use the standard pi extraction
    zs = j[0, 1]
    y1 = (j[1, 1] - 1.0) / zs
    y2 = y1
    is_series_y = abs(1.0 / zs) < abs(y1)
    return j, zs, y1


def load_cst(path):
    rows = list(csv.DictReader(open(path)))
    out = {}
    for r in rows:
        f = float(r["f_GHz"])
        out[f] = np.array([
            [complex(float(r["S11_real"]), float(r["S11_imag"])),
             complex(float(r["S12_real"]), float(r["S12_imag"]))],
            [complex(float(r["S21_real"]), float(r["S21_imag"])),
             complex(float(r["S22_real"]), float(r["S22_imag"]))],
        ])
    return out


def load_mom(path):
    import json
    d = json.load(open(path))
    sr, si = d["s_re"], d["s_im"]
    s = np.array([[complex(sr[i][j], si[i][j]) for j in range(2)]
                  for i in range(2)])
    return {d["freq_hz"] / 1e9: s}


def report(name, freqs, d):
    keys = sorted(d)
    print(f"=== {name}")
    for f_ghz in freqs:
        key = min(keys, key=lambda k: abs(k - f_ghz))
        s = d[key]
        f = key * 1e9
        j, zs, y1 = deembed(s, f)
        # equivalent series L and shunt C of the pi
        L = zs.imag / (2 * math.pi * f) * 1e9
        C = y1.imag / (2 * math.pi * f) * 1e12
        print(f"  {f_ghz:5.1f} GHz  |S21|={abs(s[1,0]):.4f} "
              f"ang={math.degrees(math.atan2(s[1,0].imag, s[1,0].real)):8.2f}  "
              f"Zs={zs.real:8.2f}{zs.imag:+8.2f}j  L={L:+7.3f} nH  "
              f"Ysh={y1.real*1e3:6.2f}{y1.imag*1e3:+7.2f}j mS  C={C:+7.4f} pF")


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1.0, 2.0, 3.0, 5.0])
    ap.add_argument("--sl-eps", type=float, default=None,
                    help="override the stripline eps_eff (nominal 3.66)")
    ap.add_argument("--msl-eps", type=float, default=None,
                    help="override the microstrip eps_eff (nominal 2.94)")
    ap.add_argument("--mom", default=r"validation/gate7/post_split_5ghz_local_thin.json")
    args = ap.parse_args()
    if args.sl_eps is not None:
        SL["ee"] = args.sl_eps
    if args.msl_eps is not None:
        MSL["ee"] = args.msl_eps
    print(f"line assumptions: sl eps_eff {SL['ee']:.4f}, "
          f"msl eps_eff {MSL['ee']:.4f}")
    cst_path = default_cst_csv()
    if not cst_path.exists():
        raise SystemExit(
            "CST reference transition_10um.csv is local only and was not "
            "found; set MOM2D_CST_DIR to the local CST gate7 directory ")
    cst = load_cst(cst_path)
    mom = load_mom(args.mom)
    report("CST full transition", args.freqs, cst)
    report("MoM full transition", [5.0], mom)
