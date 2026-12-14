"""50 mm coupled-line section of IEEE-EMC benchmark 5.3.4.4.

Two 2.54 mm traces, 5.08 mm edge gap, 1.651 mm FR-4 (eps_r 4.7), four line
ports at the launch pads.  This is the fast section of the 200 mm coupon:

    $env:PYTHONPATH='src'
    python tools/benchmark_coupled_50mm.py --log-level full
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mom2d.job import run_job                     # noqa: E402
from mom2d.sparams import read_touchstone         # noqa: E402

CELL = 0.5
LENGTH = 50.0
PAD = 6.0
TRACE_W = 2.54
GAP = 5.08
TRACE_Y = GAP / 2 + TRACE_W / 2       # 3.81 mm
PAD_X = (5.0, 55.0)                    # 50 mm coupled section
X0 = PAD_X[0] - PAD / 2                # 2 mm
X1 = PAD_X[1] + PAD / 2                # 58 mm


def geometry(cell=CELL, freqs=(1e9,)):
    copper = [
        {"x0_mm": PAD_X[0], "y0_mm": TRACE_Y - TRACE_W / 2,
         "x1_mm": PAD_X[1], "y1_mm": TRACE_Y + TRACE_W / 2},
        {"x0_mm": PAD_X[0], "y0_mm": -TRACE_Y - TRACE_W / 2,
         "x1_mm": PAD_X[1], "y1_mm": -TRACE_Y + TRACE_W / 2},
        {"x0_mm": PAD_X[0] - PAD / 2, "y0_mm": TRACE_Y - PAD / 2,
         "x1_mm": PAD_X[0] + PAD / 2, "y1_mm": TRACE_Y + PAD / 2},
        {"x0_mm": PAD_X[1] - PAD / 2, "y0_mm": TRACE_Y - PAD / 2,
         "x1_mm": PAD_X[1] + PAD / 2, "y1_mm": TRACE_Y + PAD / 2},
        {"x0_mm": PAD_X[0] - PAD / 2, "y0_mm": -TRACE_Y - PAD / 2,
         "x1_mm": PAD_X[0] + PAD / 2, "y1_mm": -TRACE_Y + PAD / 2},
        {"x0_mm": PAD_X[1] - PAD / 2, "y0_mm": -TRACE_Y - PAD / 2,
         "x1_mm": PAD_X[1] + PAD / 2, "y1_mm": -TRACE_Y + PAD / 2},
    ]
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 1.651, "eps_r": 4.7, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell, "margin_mm": 1.0},
        "copper": {"0": copper},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": X0, "y_mm": TRACE_Y},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": X1, "y_mm": TRACE_Y},
            {"name": "P3", "type": "line", "layer": 0,
             "x_mm": X0, "y_mm": -TRACE_Y},
            {"name": "P4", "type": "line", "layer": 0,
             "x_mm": X1, "y_mm": -TRACE_Y},
        ],
        "sweep": {"f_hz": list(freqs)},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 11,
                   "nseg": 2, "direct_max": 0},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cell", type=float, default=CELL, help="mm")
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--log-level", choices=("off", "normal", "verbose", "full"),
                    default="normal")
    ap.add_argument("--log-file", default=None)
    ap.add_argument("--out", default=str(ROOT / "docs" / "figures"
                                         / "coupled_50mm.s4p"))
    args = ap.parse_args(argv)
    job = geometry(args.cell, args.freqs)
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "coupled_50mm.json"
        p.write_text(json.dumps(job), encoding="utf-8")
        t0 = time.perf_counter()
        rep = run_job(p, out=args.out, log_level=args.log_level,
                      log_file=args.log_file)
        dt = time.perf_counter() - t0
        f, s, _ = read_touchstone(args.out)
    print(f"cell={args.cell} mm cells={rep['cells']} "
          f"unknowns={rep['unknowns']} wall={dt:.1f}s")
    print(f"{'f/GHz':>7} {'|S11|':>9} {'|S21|':>9} {'|S31|':>9} {'|S41|':>9}")
    for k, fk in enumerate(f):
        print(f"{fk/1e9:7.2f} {abs(s[k,0,0]):9.5f} {abs(s[k,1,0]):9.5f} "
              f"{abs(s[k,2,0]):9.5f} {abs(s[k,3,0]):9.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
