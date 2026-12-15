"""ADR 0014: multi-dielectric via gates 2 and 3.

Gate 1 (charge-normalised tree/loop basis) is measured by
``tools/check_via_charge_basis.py``.  This tool measures the full-stack
vertical kernel added to ``LayeredGreen``:

* **Gate 2 — 2-eps via inductance.**  Stack 0.4 mm eps 4.4 over 0.4 mm eps 2.2
  (top open, bottom PEC), via radius 0.1 mm, 1 GHz.  ``L`` is read from the
  vertical block port ``1 / (Z^-1)[0,0]`` over ``nseg = 2/4/8`` and
  ``n_z = 10/18/26``.  It must stay positive, converge, and lie within 5 % of
  the analytic partial via-to-plane value
  ``mu0 H/(2 pi) [ln(2H/a) - 1] = 0.2836 nH`` (the tree/loop basis leaves the
  physical result invariant).
* **Gate 3 — 2-eps S-matrix.**  A small two-port microstrip job on the same
  two-layer stack with a via from the top strip to the bottom PEC:
  reciprocity < 1e-9 and passivity (column power) <= 1.02.

    $env:PYTHONPATH='src'
    python tools/check_multidielectric_via.py --out validation/adr0014/multidielectric_via.json
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import platform
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.job import run_job  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402
from mom2d.transition import _chain  # noqa: E402
from mom2d.vertical import tree_loop_basis  # noqa: E402
from mom2d.via_assembly import assemble_vertical  # noqa: E402

F = 1.0e9
H = 0.8e-3
A = 0.1e-3
MU0 = 4.0e-7 * np.pi


def analytic_partial_inductance() -> float:
    return MU0 * H / (2.0 * np.pi) * (np.log(2.0 * H / A) - 1.0) * 1e9


def inductance_nH(z):
    return (1.0 / np.linalg.inv(z)[0, 0]).imag / (2.0 * np.pi * F) * 1e9


def gate2_green():
    return LayeredGreen(
        Stackup((Layer("top", 0.4e-3, eps_r=4.4, tan_delta=0.0),
                 Layer("bottom", 0.4e-3, eps_r=2.2, tan_delta=0.0))),
        top="open", bottom="pec")


def run_gate2(nzs, nsegs):
    green = gate2_green()
    rows = []
    for nz in nzs:
        green.prepare_vertical(F, n_z=nz, radius_m=A, rho_m=[A])

        def kernel(rho, z1, z2, g=green):
            return g.vertical_kernel_rho(
                np.asarray(rho, dtype=float).reshape(-1, 1), z1, z2, F)

        for nseg in nsegs:
            chain = _chain(0.0, H, 0.5e-3, 0.5e-3, A, nseg)
            z = assemble_vertical(chain, green, F, n_z=nz, kernel=kernel)
            l = float(inductance_nH(z))
            b = tree_loop_basis(len(chain), 30.0)
            zt = b.T @ z @ b
            e = np.zeros(len(chain), dtype=complex)
            e[0] = 1.0
            lt = float((1.0 / (e @ b @ np.linalg.solve(zt, b.T @ e)))
                       .imag / (2.0 * np.pi * F) * 1e9)
            rows.append({
                "n_z": int(nz), "nseg": int(nseg),
                "cond": float(np.linalg.cond(z)), "L_nH": l,
                "tree_cond": float(np.linalg.cond(zt)),
                "tree_L_nH": lt,
            })
            print(f"n_z={nz:2d} nseg={nseg} cond={rows[-1]['cond']:.1f} "
                  f"L={l:.6f} nH  tree_cond={rows[-1]['tree_cond']:.2f} "
                  f"tree_L={lt:.6f} nH")
    ref = analytic_partial_inductance()
    values = [r["L_nH"] for r in rows]
    spread = (max(values) - min(values)) / ref
    worst = max(abs(v / ref - 1.0) for v in values)
    ok = all(v > 0.0 for v in values) and worst <= 0.05 and spread <= 0.03
    print(f"analytic partial via-to-plane L = {ref:.4f} nH")
    print(f"gate 2: min L={min(values):.6f} max L={max(values):.6f}; "
          f"spread={spread:.2%}, worst error={worst:.2%} -> "
          f"{'PASS' if ok else 'FAIL'}")
    return rows, ref, spread, worst, ok


def gate3_job():
    return {
        "version": 1,
        "stackup": {"layers": [
            {"h_mm": 0.4, "eps_r": 4.4, "tan_d": 0.0},
            {"h_mm": 0.4, "eps_r": 2.2, "tan_d": 0.0}],
            "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.0,
                          "x1_mm": 6.0, "y1_mm": 2.0}]},
        "vias": [{"layer": 0, "x_mm": 3.0, "y_mm": 1.5, "r_mm": 0.1}],
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 0,
             "x_mm": 6.0, "y_mm": 1.5}],
        "sweep": {"f_hz": [F]},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 5, "nseg": 2,
                   "direct_max": 0, "toeplitz_direct": "off"},
    }


def run_gate3():
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        job_path = d / "via2eps.json"
        job_path.write_text(json.dumps(gate3_job()), encoding="utf-8")
        out = d / "s.s2p"
        report = run_job(job_path, out=out,
                         report_path=d / "r.json")
        _, s, _ = read_touchstone_file(str(out))
    recip = float(report["reciprocity"])
    power = float(max(report["column_power"]))
    residual = float(max(report["residual"]))
    ok = recip < 1e-9 and power <= 1.02 and residual < 1e-6
    print(f"gate 3: 2-eps 2-port: N={report['unknowns']}, "
          f"residual={residual:.2e}, reciprocity={recip:.2e}, "
          f"max column power={power:.6f} -> {'PASS' if ok else 'FAIL'}")
    return {
        "unknowns": int(report["unknowns"]),
        "residual": residual,
        "reciprocity": recip,
        "max_column_power": power,
        "s_real": [[float(x) for x in row] for row in np.real(s[0])],
        "s_imag": [[float(x) for x in row] for row in np.imag(s[0])],
        "pass": bool(ok),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nz", type=int, nargs="+", default=[10, 18, 26])
    ap.add_argument("--nseg", type=int, nargs="+", default=[2, 4, 8])
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)
    rows, ref, spread, worst, ok2 = run_gate2(args.nz, args.nseg)
    g3 = run_gate3()
    ok = bool(ok2 and g3["pass"])
    print(f"\nADR 0014 gates 2+3: {'PASS' if ok else 'FAIL'}")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {"platform": platform.platform(),
                     "python": platform.python_version(),
                     "numpy": np.__version__},
            "stackup": {"layers_mm": [0.4, 0.4], "eps_r": [4.4, 2.2],
                        "via_radius_mm": 0.1, "height_mm": 0.8,
                        "frequency_hz": F},
            "gate2": {
                "analytic_partial_inductance_nH": ref,
                "rows": rows,
                "spread_relative": spread,
                "worst_relative_error": worst,
                "pass": bool(ok2),
            },
            "gate3": g3,
            "pass": ok,
        }
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
