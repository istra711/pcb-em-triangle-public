"""Coupon front-end: a coupon JSON -> the job JSON (ADR 0013).

This is phase 2 of `docs/notes/stackup-coupon-flow.md`.  The coupon is the only
geometry the 2.5D solver can represent: straight traces that span the full x
range, edge ports, and a full ground plane.  Anything else is refused here, with
a reason, before the job is written -- a caller must not be able to hand the
solver a geometry it will silently approximate.

    $env:PYTHONPATH='src'
    python tools/coupon.py coupon.json -o job.json
    python tools/coupon.py --selftest
"""

from __future__ import annotations

import argparse
import json
import pathlib

__all__ = ["build_job", "selftest"]


def _pos(v, name):
    v = float(v)
    if not v > 0.0:
        raise ValueError(f"{name} must be positive")
    return v


def build_job(spec) -> dict:
    """Coupon spec -> job dict.  Raises ``ValueError`` for the envelope."""
    if spec.get("version", 1) != 1:
        raise ValueError(f"unsupported coupon version {spec.get('version')!r}")
    stack = spec.get("stackup", {})
    layers = stack.get("layers", [])
    if not layers:
        raise ValueError("stackup.layers is empty")
    for k, layer in enumerate(layers):
        if float(layer["h_mm"]) <= 0.0:
            raise ValueError(f"layers[{k}].h_mm must be positive")
        if float(layer["eps_r"]) < 1.0:
            raise ValueError(f"layers[{k}].eps_r must be >= 1")
    top = stack.get("top", "open")
    bottom = stack.get("bottom", "pec")
    if top not in ("open", "pec") or bottom not in ("open", "pec"):
        raise ValueError("top/bottom must be 'open' or 'pec'")

    grid = spec.get("grid", {})
    cell = _pos(grid.get("cell_mm", 0.5), "grid.cell_mm")
    margin = _pos(grid.get("margin_mm", 1.0), "grid.margin_mm")
    coupon = spec.get("coupon", {})
    if coupon.get("vias"):
        raise ValueError("vias are not part of phase 2; a coupon is planar")
    length = _pos(coupon.get("length_mm"), "coupon.length_mm")
    ncell = length / cell
    if abs(ncell - round(ncell)) > 1e-9:
        raise ValueError(
            f"coupon.length_mm={length} is not a whole number of "
            f"grid.cell_mm={cell} cells; the trace must span the grid exactly")
    layer = int(coupon.get("layer", 0))
    if layer != 0:
        raise ValueError("only the top signal layer is supported in phase 2")
    traces = coupon.get("traces", [])
    if not traces:
        raise ValueError("coupon.traces is empty")

    copper = []
    ports = []
    placed = []
    for k, tr in enumerate(traces):
        w = _pos(tr.get("w_mm"), f"trace {k}.w_mm")
        y = float(tr.get("y_mm", 0.0))
        if w < cell - 1e-12:
            raise ValueError(
                f"trace {k}: width {w} mm is under one cell ({cell} mm); "
                f"refine the grid or widen the trace")
        copper.append({"x0_mm": 0.0, "y0_mm": y - 0.5 * w,
                       "x1_mm": length, "y1_mm": y + 0.5 * w})
        ports.append({"name": f"P{2 * k + 1}", "type": "line", "layer": layer,
                      "x_mm": 0.0, "y_mm": y})
        ports.append({"name": f"P{2 * k + 2}", "type": "line", "layer": layer,
                      "x_mm": length, "y_mm": y})
        placed.append((y, w))
    placed.sort()
    for (y1, w1), (y2, w2) in zip(placed, placed[1:]):
        gap = (y2 - 0.5 * w2) - (y1 + 0.5 * w1)
        if gap < cell - 1e-12:
            raise ValueError(
                f"trace gap {gap:.3f} mm is under one cell ({cell} mm); "
                f"refine the grid or move the traces apart")

    return {
        "version": 1,
        "stackup": {"layers": layers, "top": top, "bottom": bottom},
        "grid": {"cell_mm": cell, "margin_mm": margin},
        "copper": {str(layer): copper},
        "vias": [],
        "ports": ports,
        "sweep": {"f_hz": [float(f) for f in spec.get("sweep_hz", [1e9])]},
        "solver": spec.get("solver", {"z0": 50.0}),
    }


def selftest() -> int:
    spec = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.2, "margin_mm": 1.0},
        "coupon": {"length_mm": 6.0, "layer": 0,
                   "traces": [{"w_mm": 0.4, "y_mm": 1.5},
                              {"w_mm": 0.4, "y_mm": 2.5}]},
        "sweep_hz": [1e9],
        "solver": {"z0": 50.0},
    }
    job = build_job(spec)
    print(f"traces={len(job['copper']['0'])} ports={len(job['ports'])} "
          f"cells={6.0 / 0.2:.0f}")
    checks = 0
    for bad, want in (
        ({"coupon": {"length_mm": 6.1, "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}},
         "whole number"),
        ({"coupon": {"length_mm": 6.0, "traces": [{"w_mm": 0.1, "y_mm": 1.5}]}},
         "under one cell"),
        ({"coupon": {"length_mm": 6.0, "layer": 1,
                     "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}}, "top signal layer"),
        ({"coupon": {"length_mm": 6.0, "vias": [0],
                     "traces": [{"w_mm": 0.4, "y_mm": 1.5}]}}, "planar"),
    ):
        test = json.loads(json.dumps(spec))
        test.update(bad)
        try:
            build_job(test)
        except ValueError as exc:
            if want not in str(exc):
                print(f"  wrong refusal: {exc!r}")
                return 1
            checks += 1
        else:
            print(f"  missing refusal: {want}")
            return 1
    print(f"refusals: {checks}/4; gate: PASS")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("coupon", nargs="?", help="coupon JSON file")
    ap.add_argument("-o", "--out", help="job JSON output (default stdout)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.coupon:
        ap.error("give a coupon JSON, or --selftest")
    spec = json.loads(pathlib.Path(args.coupon).read_text(encoding="utf-8"))
    job = build_job(spec)
    text = json.dumps(job, indent=2)
    if args.out:
        pathlib.Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
