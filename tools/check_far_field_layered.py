"""Layered far-field check: PEC image theory and grounded-slab reflection.

Extends the free-space short-rooftop far-field gate to a ``LayeredGreen``
stack.  Three independent checks:

* an open homogeneous air stack must reproduce free space (no reflection);
* a short horizontal rooftop above a PEC ground (air layer of thickness
  ``h = lambda/4`` and ``lambda/2``, bottom PEC) must match the image factor
  ``1 - exp(-2j k h cos(theta))``, and its radiated-power ratio must match an
  independent quadrature of the short-dipole pattern times the image factor;
* a grounded dielectric slab (RO4350B, 1.6 mm, eps_r = 4.4) at broadside must
  match the analytic PEC-shorted slab reflection ``1 + (Zin - eta0)/(Zin + eta0)``.

The layered fields are the space-wave fields in the open top half-space;
guided surface waves are not part of this angular integration.

    $env:PYTHONPATH='src'
    python tools/check_far_field_layered.py --out validation/gate6/far_field_layered.json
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
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.postprocess import (C0, ETA0, MU0, _trapz, far_field,  # noqa: E402
                                radiated_power)
from mom2d.stackup import Layer, Stackup  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--cell-mm", type=float, default=1.0)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)
    cell = args.cell_mm * 1e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 2.0 * cell, cell))
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: np.ones((1, 2), bool)}))
    cur = np.array([1.0 + 0.0j])
    f = float(args.freq)
    k = 2.0 * np.pi * f / C0

    th = np.linspace(0.0, 1.5, 31)
    ph = np.linspace(0.0, 2.0 * np.pi, 17)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    E_free = far_field(cur, space, f, TH, PH)

    # 1. Open homogeneous air stack has zero reflection.
    air_stack = Stackup((Layer("air", 0.04, eps_r=1.0),))
    air = LayeredGreen(air_stack, top="open", bottom="open", top_eps_r=1.0)
    E_air = far_field(cur, space, f, TH, PH, green=air)
    hom_rel = float(np.max(np.abs(E_air - E_free))
                    / max(np.max(np.abs(E_free)), 1e-300))
    P_free = radiated_power(cur, space, f, n_theta=181, n_phi=91)
    P_air = radiated_power(cur, space, f, n_theta=181, n_phi=91, green=air)
    hom_power_rel = abs(P_air / P_free - 1.0)

    # 2. PEC image theory at quarter- and half-wave height.
    pec_cases = {}
    for frac in (0.25, 0.5):
        h = frac * C0 / f
        stack = Stackup((Layer("air", h, eps_r=1.0),))
        green = LayeredGreen(stack, top="open", bottom="pec", top_eps_r=1.0)
        E = far_field(cur, space, f, TH, PH, green=green)
        factor = 1.0 - np.exp(-2j * k * h * np.cos(TH))
        E_ref = E_free * factor[..., None]
        e_abs = float(np.max(np.abs(E - E_ref)))
        e_rel = e_abs / max(float(np.max(np.abs(E_ref))), 1e-300)
        P = radiated_power(cur, space, f, n_theta=181, n_phi=91, green=green)
        ratio = P / P_free
        thq = np.linspace(0.0, 0.5 * np.pi, 721)
        phq = np.linspace(0.0, 2.0 * np.pi, 361)
        TT, PP = np.meshgrid(thq, phq, indexing="ij")
        weight = (1.0 - (np.sin(TT) * np.cos(PP)) ** 2) * np.sin(TT)
        img = np.abs(1.0 - np.exp(-2j * k * h * np.cos(TT))) ** 2
        ref = float(
            _trapz(_trapz(weight * img, phq, axis=1), thq, axis=0)
            / _trapz(_trapz(weight, phq, axis=1), thq, axis=0))
        pec_cases[f"{frac:g}lambda"] = {
            "height_m": h,
            "pattern_max_abs_diff": e_abs,
            "pattern_max_rel_diff": e_rel,
            "power_ratio_to_free_upper": float(ratio),
            "power_ratio_quadrature_ref": ref,
            "power_ratio_rel_error": float(ratio / ref - 1.0),
        }

    # 3. Grounded dielectric slab broadside reflection vs analytic 1 + R.
    f_slab = 2.0e9
    t_slab = 1.6e-3
    eps_r = 4.4
    slab_green = LayeredGreen(
        Stackup((Layer("ro4350b", t_slab, eps_r=eps_r, tan_delta=0.0),)),
        top="open", bottom="pec", top_eps_r=1.0)
    E0b = far_field(cur, space, f_slab, 0.0, 0.0)
    Es = far_field(cur, space, f_slab, 0.0, 0.0, green=slab_green)
    ks = 2.0 * np.pi * f_slab / C0
    kd = ks * np.sqrt(eps_r)
    zd = ETA0 / np.sqrt(eps_r)
    zin = 1j * zd * np.tan(kd * t_slab)
    R = (zin - ETA0) / (zin + ETA0)
    ratio_complex = complex(Es[0] / E0b[0])
    slab_ref_err = abs(ratio_complex - (1.0 + R))
    P_slab = radiated_power(cur, space, f_slab, n_theta=181, n_phi=91,
                            green=slab_green)
    P_free_slab = radiated_power(cur, space, f_slab, n_theta=181, n_phi=91)

    gates = {
        "homogeneous_open_matches_free_space": bool(hom_rel < 1e-12
                                                    and hom_power_rel < 1e-12),
        "pec_image_pattern": bool(all(
            c["pattern_max_rel_diff"] < 1e-10 for c in pec_cases.values())),
        "pec_image_power": bool(all(
            abs(c["power_ratio_rel_error"]) < 1e-3
            for c in pec_cases.values())),
        "slab_broadside_reflection": bool(slab_ref_err < 1e-10),
        "slab_power_positive_finite": bool(
            np.isfinite(P_slab) and P_slab > 0.0),
    }
    passed = all(gates.values())
    print(f"cell={cell*1e3:g} mm, f={f/1e9:g} GHz, short x-rooftop, "
          f"P_free_upper={P_free:.6e} W")
    print(f"open homogeneous air: E rel diff={hom_rel:.3e}, "
          f"P rel diff={hom_power_rel:.3e}")
    for label, c in pec_cases.items():
        print(f"PEC h={label}: pattern rel diff={c['pattern_max_rel_diff']:.3e}, "
              f"P ratio={c['power_ratio_to_free_upper']:.6f} vs "
              f"quadrature {c['power_ratio_quadrature_ref']:.6f} "
              f"(err {c['power_ratio_rel_error']:+.2e})")
    print(f"slab RO4350B {t_slab*1e3:g} mm eps={eps_r} at {f_slab/1e9:g} GHz: "
          f"E/E_free={ratio_complex.real:.6f}{ratio_complex.imag:+.6f}j, "
          f"1+R={(1+R).real:.6f}{(1+R).imag:+.6f}j, |diff|={slab_ref_err:.2e}")
    print(f"slab P={P_slab:.6e} W vs free P={P_free_slab:.6e} W")
    print(f"\ngate: {'PASS' if passed else 'FAIL'} ({gates})")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {"platform": platform.platform(),
                     "python": platform.python_version(),
                     "numpy": np.__version__},
            "frequency_hz": f,
            "cell_mm": args.cell_mm,
            "homogeneous_open": {
                "E_max_rel_diff_vs_free": hom_rel,
                "P_rel_diff_vs_free": hom_power_rel,
                "P_air_W": P_air,
                "P_free_upper_W": P_free,
            },
            "pec_image": pec_cases,
            "slab": {
                "frequency_hz": f_slab,
                "thickness_m": t_slab,
                "eps_r": eps_r,
                "E_over_E_free": [ratio_complex.real, ratio_complex.imag],
                "one_plus_R_analytic": [float(1.0 + R.real),
                                        float((1.0 + R).imag)],
                "abs_diff": slab_ref_err,
                "P_slab_W": P_slab,
                "P_free_upper_W": P_free_slab,
            },
            "gates": gates,
            "pass": passed,
        }
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
