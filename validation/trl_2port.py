"""Measured 2-port TRL check on the 0.5 mm launch geometry.

The standards are solver runs on the same 6 mm pad geometry:

* Thru: 12 mm board, 1 mm wide-line connection between the two pads
* Reflect: 12 mm board, 1 mm open gap at the reference plane
* Line: 42 mm board, 30 mm line between the pads

The DUT is a 30 mm board with an 18 mm line.  The calibrated result is compared
with a pad-free 18 mm line.  scikit-rf is optional; this script is a validation
utility, not part of the runtime dependencies or the headless test suite.

    pip install scikit-rf
    $env:PYTHONPATH='src'
    python validation/trl_2port.py
"""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

import numpy as np

from mom2d.job import run_job
from mom2d.sparams import read_touchstone


def board_job(length: float, kind: str) -> dict:
    pad = 6.0
    if kind == "thru":
        gap = 1.0
        c = length / 2.0
        copper = [
            {"x0_mm": 0.0, "y0_mm": 0.0,
             "x1_mm": c - gap / 2, "y1_mm": 5.0},
            {"x0_mm": c + gap / 2, "y0_mm": 0.0,
             "x1_mm": length, "y1_mm": 5.0},
            {"x0_mm": c - gap / 2, "y0_mm": 1.25,
             "x1_mm": c + gap / 2, "y1_mm": 3.75},
        ]
    elif kind == "reflect":
        gap = 1.0
        c = length / 2.0
        copper = [
            {"x0_mm": 0.0, "y0_mm": 0.0,
             "x1_mm": c - gap / 2, "y1_mm": 5.0},
            {"x0_mm": c + gap / 2, "y0_mm": 0.0,
             "x1_mm": length, "y1_mm": 5.0},
        ]
    else:
        copper = [
            {"x0_mm": 0.0, "y0_mm": 0.0,
             "x1_mm": pad, "y1_mm": 5.0},
            {"x0_mm": length - pad, "y0_mm": 0.0,
             "x1_mm": length, "y1_mm": 5.0},
            {"x0_mm": pad, "y0_mm": 1.25,
             "x1_mm": length - pad, "y1_mm": 3.75},
        ]
    return {
        "version": 1,
        "stackup": {
            "layers": [{"h_mm": 1.651, "eps_r": 4.7, "tan_d": 0.0}],
            "top": "open", "bottom": "pec",
        },
        "grid": {"cell_mm": 0.5, "margin_mm": 0.0,
                 "extent_mm": [0.0, 0.0, length, 5.0]},
        "copper": {"0": copper},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 2.5},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": length, "y_mm": 2.5},
        ],
        "sweep": {"f_hz": [1e9]},
        "solver": {"z0": 50.0, "tol": 1e-9, "maxiter": 1500,
                   "restart": 1000, "n_z": 11, "order": 2,
                   "horizontal": "fft", "direct_max": 0, "nseg": 2},
    }


def padless_job(length: float) -> dict:
    job = board_job(length, "line")
    job["copper"]["0"] = [
        {"x0_mm": 0.0, "y0_mm": 1.25,
         "x1_mm": length, "y1_mm": 3.75},
    ]
    return job


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="mom2d_trl_") as tmp:
        tmp = Path(tmp)

        def run(name: str, job: dict) -> Path:
            path = tmp / f"{name}.json"
            path.write_text(json.dumps(job), encoding="utf-8")
            out = tmp / f"{name}.s2p"
            started = time.perf_counter()
            report = run_job(path, out=out, workers=1, log_level="off")
            print(f"{name}: unknowns={report['unknowns']} "
                  f"time={time.perf_counter() - started:.1f} s "
                  f"residual={report['residual']}", flush=True)
            return out

        thru = run("thru", board_job(12.0, "thru"))
        reflect = run("reflect", board_job(12.0, "reflect"))
        line = run("line", board_job(42.0, "line"))
        dut = run("dut", board_job(30.0, "line"))
        ref = run("padless", padless_job(18.0))

        try:
            import skrf as rf
        except ImportError as exc:
            raise SystemExit(
                "scikit-rf is required for this optional validation") from exc

        measured = [rf.Network(str(x)) for x in (thru, reflect, line)]
        dut_n = rf.Network(str(dut))
        calibration = rf.calibration.TRL(
            measured=measured, ideals=[None, +1.0, None],
            estimate_line=True)
        calibrated = calibration.apply_cal(dut_n)
        _, reference, _ = read_touchstone(str(ref))
        corrected = calibrated.s[0]
        expected = reference[0]
        difference = float(np.abs(corrected - expected).max())
        print("corrected DUT S:")
        print(corrected)
        print("pad-free reference S:")
        print(expected)
        print(f"max |S_corrected - S_padfree| = {difference:.6e}")
        print("PASS" if difference < 0.05 else "FAIL")
        return 0 if difference < 0.05 else 1


if __name__ == "__main__":
    raise SystemExit(main())
