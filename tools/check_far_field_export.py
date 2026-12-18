"""Far-field export check (``run --far-field``): operator, vertical part, jobs.

Four independent checks, written to ``validation/gate6/far_field_export.json``:

1. **Reaction of the far-field operator.**  A delta-gap strip dipole is solved
   with ``solve_ports``; the radiated power of its own rooftop currents
   (``radiated_power``) must equal the MoM input power ``0.5 Re(V I*)``.  Free
   space (full sphere) and air over PEC at ``h = lambda/4``, ``lambda/2``
   (layered, upper half-space).  Lossless, no surface wave, so the two are the
   same reaction.  Tolerance 1 %.
2. **Vertical currents against image theory.**  Tent elements in an air layer
   over PEC (``vertical_far_field``) against the explicit source + in-phase
   image integral.  Tolerance 1e-9.
3. **Slab field consistency.**  The TM slab field used for vertical currents
   in a dielectric must satisfy ``eps_r E_up(0-) = E_up(0+)`` with the stack's
   own ``R_TM``.  Tolerance 1e-9.
4. **Job level.**  An air via-fed open stub over PEC (lossless, no surface
   wave): with a charge-neutral weld (via at either strip end, ADR 0016)
   ``P_rad / P_accepted`` must be 1 within 5 % (solve, via port and export
   energy-consistent) and the left- and right-end stubs, mirror images, must
   give the same ``Zin`` to 1e-9.  The same for an interior via with the
   default (``auto`` = neutral split-edge) weld and its mirror image.  The
   legacy interior weld (full rooftops, ``|q| = 1``) is recorded as a
   diagnostic.  A ``line``-port microstrip must be refused by the export.

    $env:PYTHONPATH='src'
    python tools/check_far_field_export.py --out validation/gate6/far_field_export.json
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

from mom2d.analysis import solve_ports  # noqa: E402
from mom2d.basis import RooftopSpace  # noqa: E402
from mom2d.geometry import BBox, GridSpec, rasterize, rect  # noqa: E402
from mom2d.greens.free_space import FreeSpaceGreen  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop  # noqa: E402
from mom2d.postprocess import (C0, MU0, _layered_reflections,  # noqa: E402
                                radiated_power, vertical_far_field)
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.vertical import ZSegment  # noqa: E402

CELL = 1e-3


def dipole_reaction(f_hz: float) -> list[dict]:
    rows = []
    lam = C0 / f_hz
    cases = [("free space", FreeSpaceGreen(), False)]
    for frac in (0.25, 0.5):
        g = LayeredGreen(Stackup((Layer("air", frac * lam, eps_r=1.0),)),
                         top="open", bottom="pec")
        cases.append((f"air over PEC, h = {frac} lambda", g, True))
    for label, green, layered in cases:
        for n in (10, 20, 28):
            grid = GridSpec(CELL, BBox(0.0, 0.0, n * CELL, CELL))
            space = RooftopSpace(rasterize([rect(0, 0, n * CELL, CELL)], grid))
            spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, CELL, CELL),
                            axis=0, z0_ohm=50.0)
            k = find_rooftop(space, 0, 0.5 * n * CELL, 0.5 * CELL, axis=0)
            port = DeltaGapPort(spec, k)
            sol = solve_ports(space, green, [port], f_hz, layer_z_m={0: 0.0})
            cur = sol.currents[:, 0]
            i_port = port.current(space, cur)
            p_mom = 0.5 * float(np.real(np.conj(i_port)))
            if layered:
                p_ff = radiated_power(cur, space, f_hz, green=green)
            else:
                p_ff = radiated_power(cur, space, f_hz, hemisphere=False)
            zin = sol.z_matrix[0, 0]
            rows.append({"case": label, "cells": n,
                         "zin_ohm": [float(zin.real), float(zin.imag)],
                         "p_mom_w": p_mom, "p_far_field_w": float(p_ff),
                         "ratio": float(p_ff / p_mom)})
    return rows


def vertical_image(f_hz: float) -> list[dict]:
    k = 2.0 * np.pi * f_hz / C0
    omega = 2.0 * np.pi * f_hz
    rows = []
    th = np.linspace(0.0, 0.5 * np.pi * 0.999, 30)
    ph = np.linspace(0.0, 2.0 * np.pi, 13)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    xg, wg = np.polynomial.legendre.leggauss(40)
    for t in (1.6e-3, 10e-3, 25e-3):
        g = LayeredGreen(Stackup((Layer("air", t, eps_r=1.0),)),
                         top="open", bottom="pec")
        els = [ZSegment(0.0, 0.5 * t, 0.0, x_m=2e-3, y_m=-1e-3),
               ZSegment(0.0, t, 0.4 * t, x_m=2e-3, y_m=-1e-3),
               ZSegment(0.5 * t, t, t, x_m=2e-3, y_m=-1e-3)]
        cur = np.array([0.3 + 0.1j, 1.0, -0.4j])
        E = vertical_far_field(els, cur, f_hz, TH, PH, g)
        ref = np.zeros(TH.shape, dtype=complex)
        kz0 = k * np.cos(TH)
        for el, c in zip(els, cur):
            for a, b in ((el.z_bottom_m, el.z_peak_m),
                         (el.z_peak_m, el.z_top_m)):
                if b <= a:
                    continue
                z = 0.5 * (b - a) * xg + 0.5 * (a + b)
                w = 0.5 * (b - a) * wg
                img = (np.exp(-1j * kz0[..., None] * z)
                       + np.exp(-1j * kz0[..., None] * (2.0 * t - z)))
                ref += (c * np.tensordot(img, w * el.shape(z),
                                         axes=([-1], [0]))
                        * np.exp(1j * k * np.sin(TH)
                                 * (np.cos(PH) * el.x_m
                                    + np.sin(PH) * el.y_m)))
        pref = -1j * omega * MU0 * np.exp(-1j * k) / (4.0 * np.pi)
        eth_ref = pref * np.sin(TH) * ref
        th_hat = np.stack((np.cos(TH) * np.cos(PH), np.cos(TH) * np.sin(PH),
                           -np.sin(TH)), axis=-1)
        eth = np.sum(E * th_hat, axis=-1)
        err = float(np.max(np.abs(eth - eth_ref)) / np.max(np.abs(eth_ref)))
        rows.append({"t_mm": t * 1e3, "rel_err": err})
    return rows


def slab_continuity(f_hz: float) -> list[dict]:
    k = 2.0 * np.pi * f_hz / C0
    rows = []
    for eps in (4.4, 3.66):
        t = 1.6e-3
        g = LayeredGreen(Stackup((Layer("d", t, eps_r=eps),)),
                         top="open", bottom="pec")
        th = np.linspace(0.05, 1.5, 20)
        _, rtm = _layered_reflections(g, f_hz, th, k)
        krho = k * np.sin(th)
        kz1 = np.sqrt(k ** 2 * eps - krho ** 2 + 0j)
        c = np.cos(th) * (1.0 + rtm) / np.sin(kz1 * t)
        below = 1j * krho * c / kz1 * np.cos(kz1 * t)
        above = np.sin(th) * (rtm - 1.0)
        err = float(np.max(np.abs(eps * below - above) / np.abs(above)))
        rows.append({"eps_r": eps, "rel_err": err})
    return rows


def _job(tmp: pathlib.Path, name: str, ports, copper, vias, freqs,
         via_weld=None) -> pathlib.Path:
    j = {"version": 1,
         "stackup": {"layers": [{"h_mm": 2.0, "eps_r": 1.0, "tan_d": 0.0}],
                     "top": "open", "bottom": "pec"},
         "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
         "copper": {"0": copper}, "vias": vias, "ports": ports,
         "sweep": {"f_hz": freqs},
         "solver": {"z0": 50.0, "tol": 1e-9, "n_z": 11, "order": 2,
                    "nseg": 2}}
    if via_weld is not None:
        j["solver"]["via_weld"] = via_weld
    p = tmp / f"{name}.json"
    p.write_text(json.dumps(j), encoding="utf-8")
    return p


def job_level() -> dict:
    from mom2d.job import run_job
    from mom2d.sparams import read_touchstone
    out = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        zin = {}
        for name, xv, weld in (
                ("via_stub_air_left_edge", 0.0, None),
                ("via_stub_air_right_edge", 30.0, None),
                ("via_stub_air_interior", 1.25, None),
                ("via_stub_air_interior_mirrored", 28.75, None),
                ("via_stub_air_interior_legacy", 1.25, "legacy")):
            stub = _job(tmp, name,
                        [{"name": "P1", "type": "via", "via": 0}],
                        [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 30, "y1_mm": 4}],
                        [{"layer": 0, "x_mm": xv, "y_mm": 2.25,
                          "r_mm": 0.25}],
                        [2e9, 4e9, 6e9], via_weld=weld)
            rep = run_job(stub, out=tmp / f"{name}.s1p", workers=1,
                          far_field_path=tmp / f"{name}.ff.npz")
            out[name] = rep["far_field"]
            out[name]["weld_charge_max_report"] = rep.get("weld_charge_max")
            out[name]["via_positions_mm"] = rep.get("via_positions_mm")
            out[name]["via_weld"] = rep.get("via_weld")
            _, s, _ = read_touchstone(str(tmp / f"{name}.s1p"))
            s11 = np.asarray(s)[:, 0, 0]
            zin[name] = 50.0 * (1 + s11) / (1 - s11)
            out[name]["zin_ohm"] = [[float(z.real), float(z.imag)]
                                    for z in zin[name]]

        def rel(a, b):
            return float(np.max(np.abs(zin[a] - zin[b]) / np.abs(zin[b])))

        out["mirror_left_right_zin_rel_diff"] = rel(
            "via_stub_air_left_edge", "via_stub_air_right_edge")
        out["mirror_interior_zin_rel_diff"] = rel(
            "via_stub_air_interior", "via_stub_air_interior_mirrored")
        line = _job(tmp, "line_msl_air",
                    [{"name": "P1", "type": "line", "layer": 0,
                      "x_mm": 0.0, "y_mm": 5.0},
                     {"name": "P2", "type": "line", "layer": 0,
                      "x_mm": 40.0, "y_mm": 5.0}],
                    [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 40, "y1_mm": 10}],
                    [], [2e9])
        rep = run_job(line, out=tmp / "line.s2p", workers=1,
                      far_field_path=tmp / "line.ff.npz")
        out["line_msl_air"] = {"available": rep["far_field"]["available"],
                               "reason": rep["far_field"]["reason"]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    ap.add_argument("--skip-jobs", action="store_true")
    args = ap.parse_args(argv)
    result = {"tool": "tools/check_far_field_export.py",
              "date": _dt.date.today().isoformat(),
              "python": platform.python_version(),
              "numpy": np.__version__}
    react = dipole_reaction(5e9)
    image = vertical_image(3e9)
    slab = slab_continuity(3e9)
    result["dipole_reaction"] = react
    result["vertical_image"] = image
    result["slab_continuity"] = slab
    gates = {
        "dipole_reaction_1pct": all(abs(r["ratio"] - 1.0) <= 0.01 for r in react),
        "vertical_image_1e-9": all(r["rel_err"] <= 1e-9 for r in image),
        "slab_continuity_1e-9": all(r["rel_err"] <= 1e-9 for r in slab),
    }
    for r in react:
        print(f"reaction {r['case']:<28} n={r['cells']:>2}  Zin={r['zin_ohm'][0]:8.3f}"
              f"{r['zin_ohm'][1]:+9.3f}j  P_ff/P_mom={r['ratio']:.4f}")
    for r in image:
        print(f"vertical image t={r['t_mm']:5.1f} mm  rel err {r['rel_err']:.2e}")
    for r in slab:
        print(f"slab continuity eps_r={r['eps_r']}  rel err {r['rel_err']:.2e}")
    if not args.skip_jobs:
        jobs = job_level()
        result["jobs"] = jobs
        for name in ("via_stub_air_left_edge", "via_stub_air_right_edge",
                     "via_stub_air_interior", "via_stub_air_interior_mirrored",
                     "via_stub_air_interior_legacy"):
            stub = jobs[name]
            for row in stub.get("results", []):
                print(f"{name:<24} f={row['freq_hz'] / 1e9:.0f} GHz"
                      f"  weld|q|={stub.get('weld_charge_max')}"
                      f"  P_rad={row['p_rad_w']:.4e}"
                      f"  P_acc={row['p_accepted_w']:.4e}"
                      f"  balance={row['balance']:.4f} ({row['balance_check']})")
        print(f"mirror left/right Zin rel diff "
              f"{jobs['mirror_left_right_zin_rel_diff']:.2e}")
        print(f"mirror interior Zin rel diff "
              f"{jobs['mirror_interior_zin_rel_diff']:.2e}")
        print("line ports refused:", not jobs["line_msl_air"]["available"])
        gates["line_ports_refused"] = not jobs["line_msl_air"]["available"]
        gates["edge_via_balance_exact_5pct"] = all(
            jobs[n].get("balance_validated") and jobs[n].get("weld_neutral")
            for n in ("via_stub_air_left_edge", "via_stub_air_right_edge"))
        gates["edge_via_mirror_1e-9"] = (
            jobs["mirror_left_right_zin_rel_diff"] <= 1e-9)
        gates["interior_via_balance_exact_5pct"] = all(
            jobs[n].get("balance_validated") and jobs[n].get("weld_neutral")
            for n in ("via_stub_air_interior",
                      "via_stub_air_interior_mirrored"))
        gates["interior_via_mirror_1e-9"] = (
            jobs["mirror_interior_zin_rel_diff"] <= 1e-9)
        legacy = jobs["via_stub_air_interior_legacy"]
        result["diagnostic_interior_via_legacy_weld"] = {
            "weld_neutral": legacy.get("weld_neutral"),
            "balance_validated": legacy.get("balance_validated"),
            "balance": [r["balance"] for r in legacy.get("results", [])]}
    result["gates"] = gates
    ok = all(gates.values())
    result["result"] = "PASS" if ok else "FAIL"
    print("gates:", gates)
    print("RESULT:", result["result"])
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
