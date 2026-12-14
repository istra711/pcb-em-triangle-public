"""Four-port even/odd TRL correction using coupled solver standards.

This is an optional validation utility.  It runs coupled 4-port Thru, Reflect
and Line standards, transforms them to even/odd 2-ports, calibrates the supplied
4-port DUT, renormalises each mode from the calibrated line impedance to 50 ohm,
and compares against a supplied pad-free reference.

    pip install scikit-rf
    $env:PYTHONPATH='src'
    python tools/trl_4port.py --dut padded.s4p --reference padfree.s4p
"""

from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path

import numpy as np

from mom2d.deembed import renormalize, s_to_abcd
from mom2d.job import run_job
from mom2d.sparams import read_touchstone, write_touchstone


def std_job(length: float, kind: str) -> dict:
    pad = 6.0
    gap = 1.0
    c = length / 2.0
    if kind == "thru":
        copper = [
            {"x0_mm": 0, "y0_mm": 0.81, "x1_mm": c-gap/2, "y1_mm": 6.81},
            {"x0_mm": 0, "y0_mm": -6.81, "x1_mm": c-gap/2, "y1_mm": -0.81},
            {"x0_mm": c+gap/2, "y0_mm": 0.81, "x1_mm": length, "y1_mm": 6.81},
            {"x0_mm": c+gap/2, "y0_mm": -6.81,
             "x1_mm": length, "y1_mm": -0.81},
            {"x0_mm": c-gap/2, "y0_mm": 2.54,
             "x1_mm": c+gap/2, "y1_mm": 5.08},
            {"x0_mm": c-gap/2, "y0_mm": -5.08,
             "x1_mm": c+gap/2, "y1_mm": -2.54},
        ]
    elif kind == "reflect":
        copper = [
            {"x0_mm": 0, "y0_mm": 0.81, "x1_mm": c-gap/2, "y1_mm": 6.81},
            {"x0_mm": 0, "y0_mm": -6.81, "x1_mm": c-gap/2, "y1_mm": -0.81},
            {"x0_mm": c+gap/2, "y0_mm": 0.81, "x1_mm": length, "y1_mm": 6.81},
            {"x0_mm": c+gap/2, "y0_mm": -6.81,
             "x1_mm": length, "y1_mm": -0.81},
        ]
    else:
        copper = [
            {"x0_mm": 0, "y0_mm": 0.81, "x1_mm": pad, "y1_mm": 6.81},
            {"x0_mm": 0, "y0_mm": -6.81, "x1_mm": pad, "y1_mm": -0.81},
            {"x0_mm": length-pad, "y0_mm": 0.81,
             "x1_mm": length, "y1_mm": 6.81},
            {"x0_mm": length-pad, "y0_mm": -6.81,
             "x1_mm": length, "y1_mm": -0.81},
            {"x0_mm": pad, "y0_mm": 2.54,
             "x1_mm": length-pad, "y1_mm": 5.08},
            {"x0_mm": pad, "y0_mm": -5.08,
             "x1_mm": length-pad, "y1_mm": -2.54},
        ]
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 1.651, "eps_r": 4.7,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 0.0,
                 "extent_mm": [0.0, -7.0, length, 7.0]},
        "copper": {"0": copper},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0, "y_mm": 3.81},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": length, "y_mm": 3.81},
            {"name": "P3", "type": "line", "layer": 0, "x_mm": 0, "y_mm": -3.81},
            {"name": "P4", "type": "line", "layer": 0,
             "x_mm": length, "y_mm": -3.81},
        ],
        "sweep": {"f_hz": [1e9]},
        "solver": {"z0": 50, "tol": 1e-9, "maxiter": 1500,
                   "restart": 1000, "n_z": 11, "order": 2,
                   "horizontal": "fft", "direct_max": 0, "nseg": 2},
    }


def modes(s):
    u = np.array([[1, 0, 1, 0], [1, 0, -1, 0],
                  [0, 1, 0, 1], [0, 1, 0, -1]], float) / np.sqrt(2)
    eo = u @ s @ u.T
    return u, eo[np.ix_([0, 2], [0, 2])], eo[np.ix_([1, 3], [1, 3])]


def combine(u, e, o):
    eo = np.zeros((4, 4), complex)
    eo[np.ix_([0, 2], [0, 2])] = e
    eo[np.ix_([1, 3], [1, 3])] = o
    return u.T @ eo @ u


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dut", type=Path, required=True)
    ap.add_argument("--reference", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--z-even", type=float, default=None,
                    help="independent even-mode line impedance for renormalisation")
    ap.add_argument("--z-odd", type=float, default=None,
                    help="independent odd-mode line impedance for renormalisation")
    args = ap.parse_args()
    try:
        import skrf as rf
    except ImportError as exc:
        raise SystemExit("scikit-rf is required") from exc
    with tempfile.TemporaryDirectory(prefix="mom2d_trl4_") as tmp:
        tmp = Path(tmp)

        def run(name, length, kind):
            p = tmp / f"{name}.json"
            p.write_text(json.dumps(std_job(length, kind)), encoding="utf-8")
            out = tmp / f"{name}.s4p"
            rep = run_job(p, out=out, workers=1, log_level="off")
            print(f"{name}: {rep['unknowns']} unknowns, "
                  f"residual={rep['residual']}", flush=True)
            _, s, _ = read_touchstone(str(out))
            return s[0]

        standards = {name: run(name, length, kind) for name, length, kind in (
            ("thru", 12.0, "thru"),
            ("reflect", 12.0, "reflect"),
            ("line", 36.0, "line"))}
        f = rf.Frequency(1, 1, 1, unit="GHz")
        std_modes = {k: modes(v) for k, v in standards.items()}
        _, dut, _ = read_touchstone(str(args.dut))
        dut = dut[0]
        u, de, do = modes(dut)
        corrected, mode_z = [], []
        for mode, index in (("even", 1), ("odd", 2)):
            measured = [rf.Network(frequency=f, s=np.array([std_modes[n][index]]))
                        for n in ("thru", "reflect", "line")]
            cal = rf.calibration.TRL(
                measured=measured, ideals=[None, +1.0, None],
                estimate_line=True)
            dn = rf.Network(frequency=f,
                            s=np.array([de if mode == "even" else do]))
            corrected.append(cal.apply_cal(dn).s[0])
            ln = rf.Network(frequency=f,
                            s=np.array([std_modes["line"][index]]))
            lc = cal.apply_cal(ln).s[0]
            ab = s_to_abcd(lc, 50.0)
            mode_z.append(np.sqrt(ab[0, 1] / ab[1, 0]))
        if args.z_even is not None and args.z_odd is not None:
            mode_z = [args.z_even, args.z_odd]
        corrected = combine(
            u, renormalize(corrected[0], mode_z[0], 50.0),
            renormalize(corrected[1], mode_z[1], 50.0))
        _, reference, _ = read_touchstone(str(args.reference))
        reference = reference[0]
        diff = float(np.abs(corrected - reference).max())
        print("mode impedances", mode_z)
        print("corrected first column", corrected[:, 0])
        print("reference first column", reference[:, 0])
        print(f"max |dS| = {diff:.6e}")
        if args.out:
            write_touchstone(args.out, np.array([1e9]),
                             corrected[None, :, :])
        return 0 if diff < 0.05 else 1


if __name__ == "__main__":
    raise SystemExit(main())
