"""AP 1 of the Gate 7 closing plan: equivalent circuit of the transition.

De-embeds the 5 mm line sections from the saved AP 0 admittance matrices and
fits a symmetric pi (series Z, shunt Y) to the remaining transition ABCD.  The
model uses its own line data (stripline 52.96 ohm / microstrip 56.44 ohm,
0.25 mm), the openEMS reference its 52 ohm microstrip.  The reference is
``validation/reference/ems_strip2msl_5mm.csv`` (planes ±5 mm); the older
``ems_strip2msl.csv`` is the ±10 mm plane and gives a spurious ``dC``.  The output is dL and
dC between model and reference and the pi-fit residual.

    $env:PYTHONPATH='src'
    python tools/check_gate7_equiv.py
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

from mom2d.deembed import _line_abcd, s_to_abcd

ROOT = pathlib.Path(__file__).resolve().parents[1]
G7 = ROOT / "validation" / "gate7"
REF = ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv"
Z0 = 50.0
C0 = 299792458.0
L = 5e-3
ZC_STRIP = 52.96
ZC_MSL_MODEL = 56.44
ZC_MSL_REF = 52.0
EE_STRIP = 3.66
EE_MSL = 2.94


def line(zc, ee, f):
    beta = 2.0 * np.pi * f * np.sqrt(ee) / C0
    return _line_abcd(zc, 1j * beta, L)


def transition(s, msl_zc, f):
    a = s_to_abcd(np.asarray(s, dtype=complex), Z0)
    return np.linalg.inv(line(ZC_STRIP, EE_STRIP, f)) @ a @ np.linalg.inv(
        line(msl_zc, EE_MSL, f))


def lc(t, f):
    z = complex(t[0, 1])
    y = (complex(t[0, 0]) - 1.0) / z if z != 0 else 0j
    w = 2.0 * np.pi * f
    resid = complex(t[1, 0]) - (2.0 * y + z * y * y)
    return (z.imag / w * 1e9, y.imag / w * 1e12, abs(resid))


def main() -> int:
    ref = np.loadtxt(REF, delimiter=",")
    print(f"{'f/GHz':>6} {'Lmod/nH':>9} {'Lref/nH':>9} {'dL/nH':>8} "
          f"{'Cmod/pF':>9} {'Cref/pF':>9} {'dC/pF':>8} {'fit':>9}")
    for f in (1e9, 2e9, 3e9, 5e9):
        path = G7 / f"5mm_{f / 1e9:g}ghz_local_thin.json"
        d = json.loads(path.read_text(encoding="utf-8"))
        s = np.array(d["s_re"], dtype=float) + 1j * np.array(d["s_im"],
                                                             dtype=float)
        i = int(np.argmin(np.abs(ref[:, 0] - f)))
        sr = np.array([[ref[i, 1] + 1j * ref[i, 2],
                        ref[i, 3] + 1j * ref[i, 4]],
                       [ref[i, 3] + 1j * ref[i, 4],
                        ref[i, 1] + 1j * ref[i, 2]]])
        tm = transition(s, ZC_MSL_MODEL, f)
        tr = transition(sr, ZC_MSL_REF, f)
        lm, cm, rm = lc(tm, f)
        lr, cr, rr = lc(tr, f)
        print(f"{f/1e9:6.1f} {lm:9.3f} {lr:9.3f} {lm-lr:8.3f} "
              f"{cm:9.3f} {cr:9.3f} {cm-cr:8.3f} "
              f"{max(rm, rr):9.2e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
