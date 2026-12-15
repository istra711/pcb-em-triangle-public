"""Job-level invariance and conditioning check for solver.vertical_basis.

Builds the two-epsilon 6 mm / 3-element via link used in the ADR 0014 job test
and compares the tent basis with the tree/loop basis on both the dense and FFT
paths.  Physical S-parameters must be identical (an invertible basis change
cannot alter the answer); the vertical sub-block condition and the reduced
mixed-block condition are reported explicitly.  On the mixed welded block the
tree scaling also multiplies the horizontal rooftop current attached at the
top node, so the full-block condition is measured rather than assumed to fall.

    $env:PYTHONPATH='src'
    python tools/check_tree_loop_job.py --out validation/adr0014/tree_loop_job.json
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import json
import pathlib
import platform
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.fft_ports import fft_solver  # noqa: E402
from mom2d.job import build, load_job  # noqa: E402
from mom2d.multiport import s_matrix  # noqa: E402
from mom2d.vertical import tree_loop_basis  # noqa: E402


def base_job(freq_hz: float):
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
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 6.0,
             "y_mm": 1.5}],
        "sweep": {"f_hz": [freq_hz]},
        "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 5, "nseg": 2,
                   "direct_max": 0, "toeplitz_direct": "off",
                   "vertical_basis": "tent"},
    }


def _run(base, tmpdir: pathlib.Path, horizontal: str, basis: str, freq_hz: float):
    raw = copy.deepcopy(base)
    raw["solver"]["horizontal"] = horizontal
    raw["solver"]["vertical_basis"] = basis
    path = tmpdir / f"{horizontal}_{basis}.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    model = build(load_job(path), freq_hz=freq_hz)
    block = model.block
    solver = None
    if horizontal == "fft":
        solver = fft_solver(block, model.space, model.green, freq_hz,
                            layer_z_m=model.layer_z_m)
    pm = s_matrix(block, model.ports, z0=50.0, freq_hz=freq_hz, solver=solver)
    cond = (float(np.linalg.cond(block.z))
            if horizontal == "dense" else None)
    residual = (max(solver.residuals) if solver is not None
                and solver.residuals else 0.0)
    out = {
        "s_real": np.asarray(pm.s.real).tolist(),
        "s_imag": np.asarray(pm.s.imag).tolist(),
        "cond_z": cond,
        "solver_residual": float(residual),
        "n_horizontal": int(block.n_horizontal),
        "n_vertical": int(block.n_vertical),
        "unknowns": int(block.size),
        "transform_nnz": int(block.transform.nnz),
    }
    if horizontal == "dense" and basis == "tent":
        n_h, n_v = block.n_horizontal, block.n_vertical
        vv = np.asarray(block.raw[n_h:, n_h:], dtype=complex)
        b = tree_loop_basis(n_v, tree_scale=30.0)
        out["vertical_vv_cond_tent"] = float(np.linalg.cond(vv))
        out["vertical_vv_cond_tree_loop"] = float(
            np.linalg.cond(b.T @ vv @ b))
    return out, np.asarray(pm.s, dtype=complex)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freq", type=float, default=1.0e9)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)
    base = base_job(args.freq)
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = pathlib.Path(tmp)
        for horizontal in ("dense", "fft"):
            ref, s_ref = _run(base, tmpdir, horizontal, "tent", args.freq)
            got, s_got = _run(base, tmpdir, horizontal, "tree_loop", args.freq)
            diff = np.abs(s_got - s_ref)
            max_abs = float(np.max(diff))
            max_rel = float(np.max(diff) / max(np.max(np.abs(s_ref)), 1e-300))
            results[f"{horizontal}_tent"] = ref
            results[f"{horizontal}_tree_loop"] = got
            results[f"{horizontal}_max_abs_s_diff"] = max_abs
            results[f"{horizontal}_max_rel_s_diff"] = max_rel
    inv_dense = results["dense_max_rel_s_diff"] < 1e-10
    inv_fft = results["fft_max_rel_s_diff"] < 1e-8
    vv_cond_tent = results["dense_tent"]["vertical_vv_cond_tent"]
    vv_cond_tree = results["dense_tent"]["vertical_vv_cond_tree_loop"]
    cond_mixed_tent = results["dense_tent"]["cond_z"]
    cond_mixed_tree = results["dense_tree_loop"]["cond_z"]
    cond_vertical_ok = vv_cond_tree < 0.1 * vv_cond_tent
    ok = bool(inv_dense and inv_fft and cond_vertical_ok)
    print(f"two-epsilon via job, f={args.freq/1e9:g} GHz, "
          f"unknowns={results['dense_tent']['unknowns']}, "
          f"vertical elements={results['dense_tent']['n_vertical']}")
    print(f"dense S max |diff| = {results['dense_max_abs_s_diff']:.3e} "
          f"(rel {results['dense_max_rel_s_diff']:.3e})")
    print(f"FFT   S max |diff| = {results['fft_max_abs_s_diff']:.3e} "
          f"(rel {results['fft_max_rel_s_diff']:.3e}), "
          f"residual tree={results['fft_tree_loop']['solver_residual']:.2e}")
    print(f"vertical vv block cond: tent={vv_cond_tent:.3e} -> "
          f"tree/loop={vv_cond_tree:.3e} (ratio {vv_cond_tree/vv_cond_tent:.3e})")
    print(f"reduced mixed block cond: tent={cond_mixed_tent:.3e} -> "
          f"tree/loop={cond_mixed_tree:.3e} (ratio "
          f"{cond_mixed_tree/cond_mixed_tent:.3f}; reported, not gated: "
          "tree scaling also scales the welded horizontal node current)")
    print(f"gate (dense/FFT S invariant and vertical block cond >=10x lower): "
          f"{'PASS' if ok else 'FAIL'}")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated": _dt.datetime.now().isoformat(timespec="seconds"),
            "host": {"platform": platform.platform(),
                     "python": platform.python_version(),
                     "numpy": np.__version__},
            "config": base,
            "frequency_hz": args.freq,
            "results": results,
            "gates": {
                "dense_invariance": inv_dense,
                "fft_invariance": inv_fft,
                "vertical_block_condition_10x": cond_vertical_ok,
                "pass": ok,
            },
            "note": ("Dense and FFT S-parameters are invariant under the "
                     "tree/loop basis change.  The vertical vv block condition "
                     "drops by >10x; the reduced mixed block condition depends "
                     "on the tree scaling relative to the horizontal node "
                     "attached by the weld and is measured/reported, not gated."),
        }
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
