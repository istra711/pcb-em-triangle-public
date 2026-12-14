"""Open-end check: a single microstrip stub, driven at one edge, open at the far edge.

The job creates terminals only where a port needs them, so the far edge has no
terminal: it is a genuine open circuit, not an unintended port.  The measured
input reactance is compared with the ideal open stub

    X = -Zc cot(beta l)

using the line parameters that the coupon two-line extraction measured
(`Zc` 56.124 ohm, `eps_eff` 2.8324 at 1 GHz; `docs/notes/stackup-coupon-flow.md`).
The quarter-wave resonance is the gate: `|f_res / f_ideal - 1| < 1 %`.

The 15 mm point reports the effective open-end extension in millimetres; the
quarter-wave point turns the same effect into the resonance shift.  Both are
reported, not just the pass.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import run_job                      # noqa: E402
from mom2d.sparams import read_touchstone          # noqa: E402

C0 = 299792458.0
ZC = 56.124
EE = 2.8324


def _stub_z(length_mm, freq_hz, cell_mm, zc, eps_eff, height_mm, eps_r):
    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": height_mm, "eps_r": eps_r,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 1.0},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.25,
                          "x1_mm": length_mm, "y1_mm": 1.75}]},
        "ports": [{"name": "P1", "type": "line", "layer": 0,
                   "x_mm": 0.0, "y_mm": 1.5}],
        "sweep": {"f_hz": [freq_hz]},
        "solver": {"z0": 50.0, "tol": 1e-10, "maxiter": 2000},
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        jp = tmp / "stub.json"
        jp.write_text(json.dumps(job), encoding="utf-8")
        out = tmp / "stub.s1p"
        rep = run_job(jp, out=out)
        _, s, z0 = read_touchstone(str(out))
    s11 = complex(s[0, 0, 0])
    zin = z0 * (1 + s11) / (1 - s11)
    beta = 2 * math.pi * freq_hz * math.sqrt(eps_eff) / C0
    x_ideal = -zc / math.tan(beta * length_mm * 1e-3)
    arg = math.atan2(zc, -zin.imag)   # beta * l_eff, in (0, pi)
    if arg <= 0.0:
        arg += math.pi
    l_eff = arg / beta
    f_res = freq_hz * (math.pi / 2) / arg
    f_ideal = C0 / (4 * length_mm * 1e-3 * math.sqrt(eps_eff))
    return dict(length_mm=length_mm, freq_hz=freq_hz, s11=s11, zin=zin,
                x_ideal=x_ideal, l_eff_mm=l_eff * 1e3,
                f_res_hz=f_res, f_ideal_hz=f_ideal, residual=rep["residual"][0])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--cell", type=float, default=0.25e-3)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--tol-res", type=float, default=0.01,
                    help="quarter-wave resonance gate (default 1 %%)")
    args = ap.parse_args(argv)

    f = args.freq
    l_qw = C0 / (4 * f * math.sqrt(EE))
    l_qw_mm = round(l_qw * 1e3 / (args.cell * 1e3)) * (args.cell * 1e3)

    rows = []
    for l_mm in (15.0, l_qw_mm):
        r = _stub_z(l_mm, f, args.cell, ZC, EE, args.height, args.eps_r)
        rows.append(r)
        print(f"{l_mm:6.2f} mm  residual {r['residual']:.1e}  "
              f"S11 {r['s11'].real:+.6f}{r['s11'].imag:+.6f}j")
        print(f"        Zin {r['zin'].real:+.4f}{r['zin'].imag:+.4f}j ohm, "
              f"ideal {r['x_ideal']:+.4f}j ohm")
        print(f"        l_eff {r['l_eff_mm']:.4f} mm "
              f"({(r['l_eff_mm'] / l_mm - 1) * 100:+.3f} %)")

    qw = rows[-1]
    shift = qw["f_res_hz"] / qw["f_ideal_hz"] - 1.0
    print(f"quarter-wave: measured {qw['f_res_hz'] / 1e9:.6f} GHz, "
          f"ideal {qw['f_ideal_hz'] / 1e9:.6f} GHz, "
          f"shift {shift * 100:+.3f} %")
    ok = abs(shift) < args.tol_res
    print(f"|shift| < {args.tol_res * 100:.1f} %: "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
