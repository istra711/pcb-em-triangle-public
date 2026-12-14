"""Run the pad-free 200 mm coupled coupon and persist the full four-port S.

This is the launch-free reference for a 2.5 mm line / 7.5 mm centre spacing.
It is intentionally separate from the production job path: the geometry has
no 6 mm launch pads, so a comparison against a 2-D line isolates the port and
mesh errors from the launch.

    $env:PYTHONPATH='src'
    python validation/padfree_4port.py --cell 0.5 --out padfree.s4p
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import run_job  # noqa: E402
from mom2d.sparams import read_touchstone  # noqa: E402


def job(cell_mm: float, freq_hz: float, length_mm: float = 200.0) -> dict:
    length = float(length_mm)
    return {
        "version": 1,
        "stackup": {
            "layers": [{"h_mm": 1.651, "eps_r": 4.7, "tan_d": 0.0}],
            "top": "open", "bottom": "pec",
        },
        "grid": {"cell_mm": cell_mm, "margin_mm": 0.0,
                 "extent_mm": [0.0, -5.0, length, 5.0]},
        "copper": {"0": [
            {"x0_mm": 0.0, "y0_mm": 2.5, "x1_mm": length, "y1_mm": 5.0},
            {"x0_mm": 0.0, "y0_mm": -5.0, "x1_mm": length, "y1_mm": -2.5},
        ]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 3.75},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": length, "y_mm": 3.75},
            {"name": "P3", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": -3.75},
            {"name": "P4", "type": "line", "layer": 0,
             "x_mm": length, "y_mm": -3.75},
        ],
        "sweep": {"f_hz": [freq_hz]},
        "solver": {
            "z0": 50.0, "tol": 1e-9, "maxiter": 1500, "restart": 1000,
            "n_z": 11, "order": 2, "horizontal": "fft",
            "direct_max": 0, "nseg": 2,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", type=float, default=0.5)
    ap.add_argument("--length", type=float, default=200.0,
                    help="interior line length in mm")
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--out", type=Path,
                    default=ROOT / "validation" / "padfree_4port.s4p")
    ap.add_argument("--report", type=Path,
                    default=ROOT / "validation" / "padfree_4port.report.json")
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with __import__("tempfile").TemporaryDirectory(
            prefix="mom2d_padfree4_") as tmp:
        job_path = Path(tmp) / "padfree.json"
        job_path.write_text(json.dumps(
            job(args.cell, args.freq, args.length), indent=2) + "\n",
            encoding="utf-8")
        started = time.perf_counter()
        report = run_job(job_path, out=args.out, report_path=args.report,
                         workers=1, log_level="verbose", progress=True)
        elapsed = time.perf_counter() - started
    f, s, z0 = read_touchstone(str(args.out))
    matrix = s[0]
    reciprocity = float(np.abs(matrix - matrix.T).max())
    passivity = float(np.abs(np.sum(np.abs(matrix) ** 2, axis=0) - 1.0).max())
    print(f"cells={report['cells']} unknowns={report['unknowns']} "
          f"time={elapsed:.1f} s residual={report['residual']}")
    print(f"reciprocity={reciprocity:.3e} passivity={passivity:.3e}")
    print(f"wrote {args.out} and {args.report}")
    return 0 if reciprocity < 1e-6 and passivity < 1e-3 else 1


if __name__ == "__main__":
    raise SystemExit(main())
