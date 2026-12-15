"""The Gate 7 table must follow from the raw wave JSON files.

This guards the stored validation data against silent drift: the published
table is reconstructed from validation/gate7/waves/*.json and the openEMS
reference, without running a solver.
"""

from __future__ import annotations

import cmath
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
WAVES = ROOT / "validation" / "gate7" / "waves"
REF = ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv"
FREQS = (1, 2, 3, 4, 5, 6, 8, 10)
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


def test_gate7_table_reproduces_from_raw_json():
    ref = np.loadtxt(REF, delimiter=",")
    phases_mom, phases_ref, rows = [], [], []
    for f in FREQS:
        raw = json.loads((WAVES / f"{f}GHz_n40_m12_r0_neutral.json")
                         .read_text(encoding="utf-8"))
        s11 = complex(*raw["s11"])
        s21, s12 = complex(*raw["s21"]), complex(*raw["s12"])
        mag = math.sqrt(abs(s21) * abs(s12))
        a21, a12 = cmath.phase(s21), cmath.phase(s12)
        if a12 - a21 > math.pi:
            a12 -= 2 * math.pi
        elif a21 - a12 > math.pi:
            a12 += 2 * math.pi
        phases_mom.append(0.5 * (a21 + a12))
        i = int(np.argmin(np.abs(ref[:, 0] - f * 1e9)))
        phases_ref.append(cmath.phase(complex(ref[i, 3], ref[i, 4])))
        rows.append((f, abs(s11), abs(complex(ref[i, 1], ref[i, 2])),
                     mag, abs(complex(ref[i, 3], ref[i, 4]))))
    dph = np.degrees(np.unwrap(np.array(phases_mom))
                     - np.unwrap(np.array(phases_ref)))
    for k, (f, m11, r11, m21, r21) in enumerate(rows):
        d21 = 20.0 * math.log10(m21 / r21)
        p11, pr11, p21, pph = PUBLISHED[f]
        assert abs(m11 - p11) < 5e-5
        assert abs(r11 - pr11) < 5e-5
        assert abs(d21 - p21) < 5e-4
        assert abs(dph[k] - pph) < 0.15
        assert abs(m11 - r11) < 0.05
        assert abs(d21) < 0.5
