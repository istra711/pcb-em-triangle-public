"""Free-space far-field check: short horizontal rooftop against analytic power.

Builds one x-directed rooftop (two 1 mm cells, coefficient 1 A/m) and compares
``postprocess.radiated_power`` with the analytic electric-dipole power of the
current moment ``M = INT J dA = cell^2``:

    P = eta0 k0^2 |M|^2 / (12 pi)

and also checks the transverse broadside/null orientation of ``far_field``.

    $env:PYTHONPATH='src'
    python tools/check_far_field.py --out validation/gate6/far_field.json
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import platform
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.postprocess import (C0, ETA0, far_field,  # noqa: E402
                                radiated_power)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)
    cell = 1.0e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 2.0 * cell, cell))
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: np.ones((1, 2), bool)}))
    cur = np.array([1.0 + 0.0j])
    k = 2.0 * np.pi * args.freq / C0
    moment = cell * cell
    analytic = ETA0 * k * k * moment * moment / (12.0 * np.pi)
    full = radiated_power(cur, space, args.freq, n_theta=181, n_phi=91,
                          hemisphere=False)
    hemi = radiated_power(cur, space, args.freq)
    broad = far_field(cur, space, args.freq, 0.0, 0.0)
    along = far_field(cur, space, args.freq, 0.5 * np.pi, 0.0)
    null_ratio = float(np.abs(along).max() / np.abs(broad).max())
    ratio = full / analytic
    hemi_ratio = hemi / full
    ok = (abs(ratio - 1.0) < 1e-3 and abs(hemi_ratio - 0.5) < 1e-3
          and null_ratio < 1e-12)
    print(f"short x-rooftop, cell={cell*1e3:g} mm, f={args.freq/1e9:g} GHz, "
          f"moment={moment:.3e} A m")
    print(f"radiated power full sphere = {full:.6e} W, analytic = "
          f"{analytic:.6e} W, ratio = {ratio:.6f}")
    print(f"hemisphere / full = {hemi_ratio:.6f}; null/broadside E = "
          f"{null_ratio:.2e}")
    print(f"\ngate: power within 0.1 % of analytic short dipole and hemisphere "
          f"is half -> {'PASS' if ok else 'FAIL'}")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {"platform": platform.platform(),
                     "python": platform.python_version(),
                     "numpy": np.__version__},
            "cell_mm": 1.0, "frequency_hz": args.freq,
            "moment_A_m": moment,
            "analytic_power_W": analytic,
            "full_sphere_power_W": full,
            "hemisphere_power_W": hemi,
            "ratio_to_analytic": ratio,
            "hemisphere_to_full": hemi_ratio,
            "null_to_broadside": null_ratio,
            "pass": bool(ok),
        }
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
