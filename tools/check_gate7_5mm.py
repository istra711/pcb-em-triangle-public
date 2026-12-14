"""AP 0 of the Gate 7 closing plan: the 5 mm reference-plane table.

One script for the 5 mm model (5 mm stripline + transition + 5 mm microstrip,
local ground pads on both ports), with the 2x2 port admittance saved per
frequency under ``validation/gate7/`` so AP 1/AP 4 can re-analyse without a
new field solve.  The reference is ``ems_strip2msl_5mm.csv`` (planes Â±5 mm);
the older ``ems_strip2msl.csv`` has its planes at Â±10 mm and is selected with
``--reference`` for the 10 mm model.

    $env:PYTHONPATH='src'
    python tools/check_gate7_5mm.py
    python tools/check_gate7_5mm.py --freqs 1e9 5e9 --via surface
    python tools/check_gate7_5mm.py --freqs 5e9 --via surface --surface-excess surface --surface-hybrid
    python tools/check_gate7_5mm.py --freqs 5e9 --via-link-l-nh 0.059
    python tools/check_gate7_5mm.py --freqs 5e9 --junction-c-pf -0.9

The ``--via-link-l-nh`` lumped link and the ``--junction-c-pf`` return
reactance (negative C = shunt inductance) are documented negative prototypes,
not Gate 7 models; see ``validation/gate7/SUMMARY.md``.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

from mom2d.ground_transition import transition_ground_plane

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv"
OUT = ROOT / "validation" / "gate7"
Z0 = 50.0


def s_to_y(s: np.ndarray, z0: float) -> np.ndarray:
    eye = np.eye(2, dtype=complex)
    return (eye - s) @ np.linalg.inv(eye + s) / z0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[1e9, 2e9, 3e9, 5e9, 10e9])
    ap.add_argument("--cell-mm", type=float, default=0.25)
    ap.add_argument("--ncell", type=int, default=20,
                    help="cells per side (20 = 5 mm at 0.25 mm)")
    ap.add_argument("--margin", type=int, default=12)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--stitch-step", type=int, default=4,
                    help="stitching-via spacing in cells (openEMS PEC wall = 1)")
    ap.add_argument("--local-stitch", action="store_true",
                    help="4 ground vias at +/-1 mm around the signal via")
    ap.add_argument("--ports", choices=("local", "full"), default="local")
    ap.add_argument("--via", choices=("thin", "surface"), default="thin")
    ap.add_argument("--surface-excess", choices=("axis", "surface"),
                    default="axis")
    ap.add_argument("--surface-rho-cut-mm", type=float, default=None)
    ap.add_argument("--surface-hybrid", action="store_true",
                    help="apply the surface excess only to the attached rows")
    ap.add_argument("--surface-no-self", dest="surface_self",
                    action="store_false",
                    help="keep the thin-wire via self term (junction cross only)")
    ap.add_argument("--via-link-l-nh", type=float, default=None,
                    help="AP 5: replace the via by a fixed series L (nH)")
    ap.add_argument("--via-link-r-ohm", type=float, default=0.0)
    ap.add_argument("--junction-c-pf", type=float, default=0.0,
                    help="calibrated shunt C at both junction nodes (pF)")
    ap.add_argument("--via-filaments", type=int, default=1)
    ap.add_argument("--via-body-radius-mm", type=float, default=None)
    ap.add_argument("--overlap-cells", type=int, default=0,
                    help="experimental strip overlap (negative: 0.75 at 5 GHz)")
    ap.add_argument("--area-contact", action="store_true",
                    help="weld the via onto the adjacent full rooftop as well "
                         "(area contact instead of a single strip edge)")
    ap.add_argument("--ap-r-mm", type=float, default=0.625,
                    help="antipad radius (default 0.625 mm)")
    ap.add_argument("--air-gap-mm", type=float, default=0.0,
                    help="air gap below the stripline substrate (openEMS 0.750)")
    ap.add_argument("--tag", default="5mm")
    ap.add_argument("--reference", type=pathlib.Path, default=REF,
                    help="openEMS CSV (default: 5 mm planes)")
    args = ap.parse_args(argv)

    OUT.mkdir(parents=True, exist_ok=True)
    ref = np.loadtxt(args.reference, delimiter=",")
    nrow = 2 + 2 * args.margin
    stitch = ([(ix, 0) for ix in range(2, 2 * args.ncell, args.stitch_step)]
              + [(ix, nrow - 1)
                 for ix in range(2, 2 * args.ncell, args.stitch_step)])
    if args.local_stitch:
        xv = int(args.ncell)
        yv = int(args.margin) + 1
        for dx in (-4, 4):
            for dy in (-4, 4):
                stitch.append((xv + dx, yv + dy))

    print(f"{'f/GHz':>6} {'|S11|':>9} {'ref11':>9} {'dS11':>8} "
          f"{'|S21|':>9} {'ref21':>9} {'dS21/dB':>9} {'power':>8} "
          f"{'res':>9}  result")
    rows = []
    for f in args.freqs:
        t0 = time.perf_counter()
        r = transition_ground_plane(
            f, cell=args.cell_mm * 1e-3,
            ncell_msl=args.ncell, ncell_sl=args.ncell, ny=2,
            margin=args.margin, nseg=args.nseg,
            ap_r=args.ap_r_mm * 1e-3,
            horizontal="fft", fft_direct=True,
            local_msl_port=(args.ports == "local"),
            local_sl_port=(args.ports == "local"),
            surface_via=(args.via == "surface"),
            surface_excess=args.surface_excess,
            surface_rho_cut=(args.surface_rho_cut_mm * 1e-3
                             if args.surface_rho_cut_mm is not None else None),
            surface_hybrid=args.surface_hybrid,
            surface_self=args.surface_self,
            via_link_l_nh=args.via_link_l_nh,
            via_link_r_ohm=args.via_link_r_ohm,
            junction_c_pf=args.junction_c_pf,
            air_gap_m=args.air_gap_mm * 1e-3,
            via_filaments=args.via_filaments,
            via_body_radius_m=(args.via_body_radius_mm * 1e-3
                               if args.via_body_radius_mm is not None else None),
            via_overlap_cells=args.overlap_cells,
            via_area_contact=args.area_contact,
            stitch=stitch)
        elapsed = time.perf_counter() - t0
        i = int(np.argmin(np.abs(ref[:, 0] - f)))
        s11_ref = complex(ref[i, 1], ref[i, 2])
        s21_ref = complex(ref[i, 3], ref[i, 4])
        s = np.asarray(r.s, dtype=complex)
        y = s_to_y(s, Z0)
        y_ref = s_to_y(np.array([[s11_ref, s21_ref], [s21_ref, s11_ref]]),
                       Z0)
        d11 = abs(s[0, 0]) - abs(s11_ref)
        d21 = (20.0 * np.log10(abs(s[1, 0]) / abs(s21_ref))
               if abs(s21_ref) and abs(s[1, 0]) else float("nan"))
        power = float(abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2)
        ok = abs(d11) < 0.05 and abs(d21) < 0.5 and power <= 1.02
        rows.append({
            "freq_hz": float(f), "cell_mm": args.cell_mm,
            "ncell": args.ncell, "ports": args.ports, "via": args.via,
            "surface_excess": args.surface_excess,
            "surface_rho_cut_mm": args.surface_rho_cut_mm,
            "surface_hybrid": args.surface_hybrid,
            "via_link_l_nh": args.via_link_l_nh,
            "via_link_r_ohm": args.via_link_r_ohm,
            "junction_c_pf": args.junction_c_pf,
            "via_filaments": args.via_filaments,
            "via_body_radius_mm": args.via_body_radius_mm,
            "via_overlap_cells": args.overlap_cells,
            "via_area_contact": args.area_contact,
            "reference": str(args.reference),
            "s_re": s.real.tolist(), "s_im": s.imag.tolist(),
            "y_re": y.real.tolist(), "y_im": y.imag.tolist(),
            "ref_s11": [s11_ref.real, s11_ref.imag],
            "ref_s21": [s21_ref.real, s21_ref.imag],
            "ref_y_re": y_ref.real.tolist(), "ref_y_im": y_ref.imag.tolist(),
            "d_s11": float(d11), "d_s21_db": float(d21),
            "power": power,
            "passivity": float(np.linalg.svd(s, compute_uv=False).max()),
            "residual": float(r.residual), "unknowns": int(r.n_unknowns),
            "cells": list(r.cells), "elapsed_s": elapsed, "pass": bool(ok),
        })
        path = OUT / f"{args.tag}_{f / 1e9:g}ghz_{args.ports}_{args.via}.json"
        path.write_text(json.dumps(rows[-1], indent=2), encoding="utf-8")
        print(f"{f/1e9:6.2f} {abs(s[0, 0]):9.4f} {abs(s11_ref):9.4f} "
              f"{d11:8.4f} {abs(s[1, 0]):9.4f} {abs(s21_ref):9.4f} "
              f"{d21:9.3f} {power:8.5f} {r.residual:9.2e}  "
              f"{'PASS' if ok else 'FAIL'}")

    print(f"\nsaved under {OUT}")
    return 0 if all(r["pass"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

