"""ADR 0014 robustness matrix: unequal thicknesses, three dielectrics, inner via.

The initial gate-2/3 measurement used two equal 0.4 mm layers (4.4 / 2.2).  This
tool broadens the measured envelope of the per-layer full-stack vertical table:

* **unequal two-layer stack**: 0.25 mm eps 4.4 over 0.55 mm eps 2.2, via from
  top to bottom PEC, radius 0.1 mm, 1 GHz; inductance near the magnetostatic
  partial value 0.2836 nH;
* **three-layer unequal stack**: 0.20 mm eps 4.4 + 0.30 mm eps 3.0 + 0.30 mm
  eps 2.2, same via; inductance near 0.2836 nH;
* **signal via to an inner layer** in a three-layer stack: top microstrip
  (copper layer 0) to inner strip (copper layer 2) across two dielectric
  interfaces, two-port job: reciprocity < 1e-6 (the horizontal multi-material
  spatial kernel has ~1e-7 reciprocity), column power <= 1.02, signal through
  > 0.05.

    $env:PYTHONPATH='src'
    python tools/check_multidielectric_robustness.py --out validation/adr0014/robustness.json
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
from mom2d.via_assembly import assemble_vertical  # noqa: E402

F = 1.0e9
H = 0.8e-3
A = 0.1e-3
MU0 = 4.0e-7 * np.pi


def analytic_l() -> float:
    return MU0 * H / (2.0 * np.pi) * (np.log(2.0 * H / A) - 1.0) * 1e9


def via_inductance(layers, n_z, nseg, radius=A, height=H, freq=F):
    green = LayeredGreen(Stackup(tuple(layers)), top="open", bottom="pec")
    green.prepare_vertical(freq, n_z=n_z, radius_m=radius, rho_m=[radius])

    def kernel(rho, z1, z2):
        return green.vertical_kernel_rho(
            np.asarray(rho, dtype=float).reshape(-1, 1), z1, z2, freq)

    chain = _chain(0.0, height, 0.5e-3, 0.5e-3, radius, nseg)
    z = assemble_vertical(chain, green, freq, n_z=n_z, kernel=kernel)
    l_nh = (1.0 / np.linalg.inv(z)[0, 0]).imag / (2.0 * np.pi * freq) * 1e9
    return float(l_nh), float(np.linalg.cond(z))


def signal_via_job():
    # Three dielectric layers; copper layer 2 is the inner strip at z=0.50 mm.
    return {
        "version": 1,
        "stackup": {"layers": [
            {"h_mm": 0.25, "eps_r": 4.4, "tan_d": 0.0},
            {"h_mm": 0.25, "eps_r": 3.2, "tan_d": 0.0},
            {"h_mm": 0.25, "eps_r": 2.2, "tan_d": 0.0}],
            "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
        "copper": {
            "0": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0, "y1_mm": 1.75}],
            "2": [{"x0_mm": 0.0, "y0_mm": 1.25, "x1_mm": 6.0, "y1_mm": 1.75}],
        },
        "vias": [{"layer": 0, "to_layer": 2, "x_mm": 4.75, "y_mm": 1.5,
                  "r_mm": 0.1}],
        "ports": [
            {"name": "P1", "type": "line", "layer": 0,
             "x_mm": 0.0, "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 2,
             "x_mm": 0.0, "y_mm": 1.5}],
        "sweep": {"f_hz": [F]},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 5, "nseg": 2,
                   "direct_max": 0, "toeplitz_direct": "off"},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)
    ref = analytic_l()
    cases = {
        "unequal_two_layer": (
            [Layer("a", 0.25e-3, eps_r=4.4), Layer("b", 0.55e-3, eps_r=2.2)],
            10, 2),
        "three_layer": (
            [Layer("a", 0.20e-3, eps_r=4.4),
             Layer("b", 0.30e-3, eps_r=3.0),
             Layer("c", 0.30e-3, eps_r=2.2)],
            10, 2),
    }
    rows = {}
    ok = True
    print(f"analytic partial via-to-plane L = {ref:.4f} nH")
    for name, (layers, nz, nseg) in cases.items():
        l, cond = via_inductance(layers, nz, nseg)
        rel = abs(l / ref - 1.0)
        # The strict 5 % gate belongs to the reference 2-layer stack.  The
        # standalone vertical partial-L depends on the dielectric environment
        # (homogeneous eps 4.4 ~0.296 nH, eps 2.2 ~0.335 nH), so the robustness
        # cases only require positive, converged values inside a 15 % envelope.
        good = l > 0.0 and rel <= 0.15
        ok &= good
        rows[name] = {"L_nH": l, "cond": cond, "relative_error": rel,
                      "pass": bool(good)}
        print(f"{name:20s} n_z={nz} nseg={nseg} L={l:.6f} nH "
              f"({rel:.2%} vs analytic) cond={cond:.1f} -> "
              f"{'PASS' if good else 'FAIL'}")
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        job_path = d / "signal_via_3layer.json"
        job_path.write_text(json.dumps(signal_via_job()), encoding="utf-8")
        out = d / "s.s2p"
        report = run_job(job_path, out=out, report_path=d / "r.json")
        _, s, _ = read_touchstone_file(str(out))
    recip = float(report["reciprocity"])
    power = float(max(report["column_power"]))
    residual = float(max(report["residual"]))
    s21 = complex(s[0, 1, 0])
    # The horizontal multi-material spatial kernel itself has ~1e-7
    # reciprocity from interpolating two excess arrays (existing two-material
    # board test allows < 1e-6); the 2-layer gate keeps the stricter 1e-9.
    ok3 = (recip < 1e-6 and power <= 1.02 and residual < 1e-6
           and abs(s21) > 0.05)
    ok &= ok3
    print(f"signal_via_to_inner   N={report['unknowns']} residual={residual:.2e} "
          f"reciprocity={recip:.2e} column_power={power:.6f} |S21|={abs(s21):.4f} "
          f"-> {'PASS' if ok3 else 'FAIL'}")
    print(f"\nADR 0014 robustness: {'PASS' if ok else 'FAIL'}")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {"platform": platform.platform(),
                     "python": platform.python_version(),
                     "numpy": np.__version__},
            "analytic_partial_inductance_nH": ref,
            "inductance_cases": rows,
            "signal_via_to_inner": {
                "unknowns": int(report["unknowns"]),
                "residual": residual,
                "reciprocity": recip,
                "max_column_power": power,
                "s21_abs": abs(s21),
                "s_real": [[float(x) for x in row] for row in np.real(s[0])],
                "s_imag": [[float(x) for x in row] for row in np.imag(s[0])],
                "pass": bool(ok3),
            },
            "pass": bool(ok),
        }
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
