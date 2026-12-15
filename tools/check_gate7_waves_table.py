"""Reconstruct the Gate 7 table from the raw waves JSON files.

The stored JSON files keep the raw two-excitation matrix entries ``s21`` and
``s12``.  The Gate 7 table uses the reciprocity-symmetrised transmission:
``|S21| = sqrt(|s21| * |s12|)`` and the mean phase of s21/s12 (the physical
network is reciprocal; the assumed line impedances cancel in the geometric
mean).  This script reads only the raw JSON files and the openEMS reference
and prints/checks the published table.

    $env:PYTHONPATH='src'
    python tools/check_gate7_waves_table.py
"""

from __future__ import annotations

import cmath
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
WAVES = ROOT / "validation" / "gate7" / "waves"
REF = ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv"
FREQS = (1, 2, 3, 4, 5, 6, 8, 10)

# Values published in validation/acceptance.md and validation/gate7/SUMMARY.md.
PUBLISHED = {
    1: (0.0072, 0.0171, 0.005, -0.5),
    2: (0.0062, 0.0157, 0.001, -1.0),
    3: (0.0080, 0.0157, 0.000, -1.4),
    4: (0.0113, 0.0183, -0.007, -2.0),
    5: (0.0152, 0.0222, -0.013, -2.6),
    6: (0.0182, 0.0263, -0.020, -3.0),
    8: (0.0189, 0.0349, -0.039, -3.8),
    10: (0.0325, 0.0576, -0.060, -4.6),
}


def gate7_table():
    ref = np.loadtxt(REF, delimiter=",")
    rows = []
    phases_mom = []
    phases_ref = []
    for f in FREQS:
        path = WAVES / f"{f}GHz_n40_m12_r0_neutral.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        s11 = complex(*raw["s11"])
        s21 = complex(*raw["s21"])
        s12 = complex(*raw["s12"])
        mag21 = math.sqrt(abs(s21) * abs(s12))
        a21, a12 = cmath.phase(s21), cmath.phase(s12)
        if a12 - a21 > math.pi:
            a12 -= 2 * math.pi
        elif a21 - a12 > math.pi:
            a12 += 2 * math.pi
        phases_mom.append(0.5 * (a21 + a12))
        i = int(np.argmin(np.abs(ref[:, 0] - f * 1e9)))
        r11 = complex(ref[i, 1], ref[i, 2])
        r21 = complex(ref[i, 3], ref[i, 4])
        phases_ref.append(cmath.phase(r21))
        rows.append([f, abs(s11), abs(r11), mag21, abs(r21)])
    dphase = np.degrees(np.unwrap(np.array(phases_mom))
                        - np.unwrap(np.array(phases_ref)))
    out = []
    for k, row in enumerate(rows):
        f, m11, r11, m21, r21 = row
        d21 = 20.0 * math.log10(m21 / r21)
        ok = abs(m11 - r11) < 0.05 and abs(d21) < 0.5
        out.append((f, m11, r11, d21, float(dphase[k]), ok))
    return out


def main() -> int:
    print(f"{'f/GHz':>6} {'MoM|S11|':>9} {'ref|S11|':>9} {'dS21/dB':>9} "
          f"{'darg/deg':>9}  gate")
    ok_all = True
    match = True
    for f, m11, r11, d21, dph, ok in gate7_table():
        ok_all &= ok
        p11, pr11, p21, pph = PUBLISHED[f]
        if (abs(m11 - p11) > 5e-5 or abs(r11 - pr11) > 5e-5
                or abs(d21 - p21) > 5e-4 or abs(dph - pph) > 0.15):
            match = False
        print(f"{f:6d} {m11:9.4f} {r11:9.4f} {d21:+9.3f} {dph:+9.1f}  "
              f"{'PASS' if ok else 'FAIL'}")
    print(f"\nall Gate 7 criteria: {'PASS' if ok_all else 'FAIL'}")
    print(f"matches published table: {'PASS' if match else 'FAIL'}")
    return 0 if (ok_all and match) else 1


if __name__ == "__main__":
    raise SystemExit(main())
