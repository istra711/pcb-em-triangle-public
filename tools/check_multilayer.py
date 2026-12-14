"""The two-material board against the 2-D layered reference.

This is the independent gate the multi-dielectric path was missing.  The same
geometry is solved twice:

* **job path**: two copper layers (a trace on each) with two dielectric layers,
  one lumped port at each trace end, a true S-matrix at 1 GHz;
* **2-D**: the finite-difference cross-section with the same stackup
  (``eps_layers``) and the quasi-TEM line model.

    $env:PYTHONPATH='src'
    python tools/check_multilayer.py

The comparison is the column driven at P1: NEXT (S21), through (S31) and FEXT
(S41).  Both sides are true S-matrices, so no convention conversion is needed.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from coupled_line import capacitance_matrix, s_parameters   # noqa: E402
from mom2d.fft_ports import fft_solver                      # noqa: E402
from mom2d.job import build, load_job                       # noqa: E402
from mom2d.multiport import s_matrix                        # noqa: E402


def build_job(cell_mm, length_mm, width_mm, sep_mm, h1_mm, h2_mm, eps1, eps2,
              freq):
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": h1_mm, "eps_r": eps1, "tan_d": 0.0},
                               {"h_mm": h2_mm, "eps_r": eps2, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 1.0},
        "copper": {
            "0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                   "x1_mm": length_mm, "y1_mm": width_mm}],
            "1": [{"x0_mm": 0.0, "y0_mm": sep_mm,
                   "x1_mm": length_mm, "y1_mm": sep_mm + width_mm}],
        },
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 0.5 * width_mm},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": length_mm, "y_mm": 0.5 * width_mm},
            {"name": "P3", "type": "line", "layer": 1,
             "x_mm": 0.0, "y_mm": sep_mm + 0.5 * width_mm},
            {"name": "P4", "type": "line", "layer": 1,
             "x_mm": length_mm, "y_mm": sep_mm + 0.5 * width_mm},
        ],
        "sweep": {"f_hz": [freq]},
        "solver": {"z0": 50.0},
    }


def db(x):
    return 20.0 * np.log10(max(abs(x), 1e-12))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--cell", type=float, default=0.5)
    ap.add_argument("--length", type=float, default=20.0)
    ap.add_argument("--width", type=float, default=0.5)
    ap.add_argument("--sep", type=float, default=10.0, help="edge-to-edge")
    ap.add_argument("--h1", type=float, default=0.254)
    ap.add_argument("--h2", type=float, default=0.254)
    ap.add_argument("--eps1", type=float, default=3.66)
    ap.add_argument("--eps2", type=float, default=9.80)
    ap.add_argument("--z0", type=float, default=50.0)
    args = ap.parse_args(argv)

    spec = build_job(args.cell, args.length, args.width, args.sep,
                     args.h1, args.h2, args.eps1, args.eps2, args.freq)
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "job.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        job = load_job(path)
        model = build(job)
        solver = fft_solver(model.block, model.space, model.green, args.freq,
                            layer_z_m=model.layer_z_m)
        pm = s_matrix(model.block, model.ports, z0=args.z0,
                      freq_hz=args.freq, solver=solver)
    col = pm.s[:, 0]

    b = args.h1 + args.h2
    c, vac = capacitance_matrix(args.width * 1e-3, b * 1e-3,
                                args.h1 * 1e-3,
                                (args.sep + args.width) * 1e-3,
                                args.eps1, n=24, span=4.0,
                                eps_layers=[(args.h1 * 1e-3, args.eps1),
                                            (args.h2 * 1e-3, args.eps2)])
    r = s_parameters(c, vac, args.length * 1e-3, [args.freq],
                     z0=args.z0)[0]
    ref = np.array(r[1:])
    print(f"two materials eps {args.eps1:.2f} / {args.eps2:.2f}, "
          f"{args.length:.1f} mm, widths {args.width:.2f} mm, "
          f"{args.sep + args.width:.1f} mm centres, {model.report['unknowns']} "
          f"unknowns")
    names = ("S11", "through S21", "NEXT S31", "FEXT S41")
    # The 2-D reference orders the ports [line1-left, line2-left, line1-right,
    # line2-right]; the job orders [line1-left, line1-right, line2-left,
    # line2-right].  Match them explicitly.
    ref_index = (0, 2, 1, 3)
    print(f"{'':>12}{'job':>10}{'2-D':>10}{'diff':>10}")
    for k, name in enumerate(names):
        print(f"{name:>12}{db(col[k]):10.2f}{db(ref[ref_index[k]]):10.2f}"
              f"{db(col[k]) - db(ref[ref_index[k]]):10.2f}")
    recip = float(np.abs(pm.s - pm.s.T).max())
    power = float(np.max(np.sum(np.abs(pm.s) ** 2, axis=0)))
    resid = max(solver.residuals) if solver.residuals else float("nan")
    print(f"job reciprocity {recip:.2e}  residual {resid:.2e}  "
          f"column power {power:.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
