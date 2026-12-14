"""Stackup calculator: quasi-static Z0 / eps_eff for a microstrip stackup.

This is phase 1 of the coupon flow (`docs/notes/stackup-coupon-flow.md`).  It
solves the 2-D cross-section with the same finite-difference capacitance engine
that produced the two-material gate, so the answer is independent of the 2.5D
solver:

    Z0 = 1 / (c0 sqrt(C_sub C_air)),   eps_eff = C_sub / C_air

The support is deliberately narrow: a microstrip on the top surface over a full
ground plane.  Stripline, a trace on an inner layer, and an aperture ground are
refused rather than approximated.

    $env:PYTHONPATH='src'
    python tools/stackup.py --w 0.4 --h 0.8 --eps 4.4
    python tools/stackup.py stackup.json
    python tools/stackup.py --selftest
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))

from coupled_line import capacitance_matrix            # noqa: E402
from mom2d.conductor import SIGMA_CU, surface_impedance   # noqa: E402
from mom2d.line import hammerstad_microstrip           # noqa: E402

C0 = 299792458.0


def hammerstad_alpha_d(f_hz: float, eps_r: float, ee: float, tand: float) -> float:
    """Dielectric loss [Np/m] of a quasi-TEM line, Hammerstad's form.

    Same expression as `tools/check_loss_gate.py::hammerstad_alpha`, which is
    gated against the 2.5D solver (0.303 vs 0.319 Np/m); kept here as a
    four-line copy so the calculator does not import a check tool.
    """
    lam0 = C0 / float(f_hz)
    return (np.pi / lam0) * (float(eps_r) / np.sqrt(float(ee))) * (
        (float(ee) - 1.0) / (float(eps_r) - 1.0)) * float(tand)


def losses(z0: float, eps_eff: float, layers, w_m: float, freqs):
    """Per-frequency `alpha_d`, `alpha_c`, `alpha_total` [Np/m].

    `alpha_d` is emitted only for a **single** dielectric layer: the
    energy-weighted multilayer form is not gated yet, and the calculator
    refuses to invent it.  `alpha_c = R_s / (Z0 w)` is the wide-strip form
    used by `tools/check_copper_loss.py` (R_s from the gated surface
    impedance); it carries that form's validity, not a current-crowding model.
    """
    out = []
    single = len(layers) == 1
    for f in freqs:
        f = float(f)
        rs = float(surface_impedance(f, sigma=SIGMA_CU).real)
        alpha_c = rs / (float(z0) * float(w_m))
        if single:
            alpha_d = hammerstad_alpha_d(
                f, layers[0]["eps_r"], eps_eff, layers[0].get("tan_d", 0.0))
            note = None
        else:
            alpha_d = None
            note = ("multilayer dielectric loss is not gated (energy-weighted "
                    "formula pending); alpha_c is still the wide-strip term")
        out.append({
            "f_hz": f,
            "alpha_d_np_per_m": alpha_d,
            "alpha_c_np_per_m": alpha_c,
            "alpha_total_np_per_m": None if alpha_d is None else alpha_d + alpha_c,
            "note": note,
        })
    return out


def solve_microstrip(layers, w_m: float, *, n: int = 40, span: float = 20.0,
                     margin: float = 20.0, sep_m: float | None = None):
    """``(Z0, eps_eff, C_sub, C_air)`` for a top-surface microstrip.

    ``layers`` is a list of ``(thickness_m, eps_r)`` from the top down; the
    ground is the bottom of the last layer.  The second trace of the 2-D FD is
    parked far away (``sep_m``, default ``3 * thickness``) and only its self
    term is read, which is the single-line capacitance.
    """
    layers = [(float(h), float(e)) for h, e in layers]
    if not layers:
        raise ValueError("the stackup has no layers")
    if any(h <= 0.0 for h, _ in layers):
        raise ValueError("every layer thickness must be positive")
    if any(e < 1.0 for _, e in layers):
        raise ValueError("every eps_r must be >= 1")
    if not w_m > 0.0:
        raise ValueError("trace width must be positive")
    b = float(sum(h for h, _ in layers))
    if sep_m is None:
        sep_m = max(2.0e-3, 3.0 * b)
    c, vac = capacitance_matrix(
        float(w_m), b, 0.0, float(sep_m), layers[0][1],
        eps_layers=layers, span=float(span), n=int(n), margin=float(margin))
    c_sub = float(c[0, 0].real)
    c_air = float(vac[0, 0].real)
    if c_sub <= 0.0 or c_air <= 0.0:
        raise ValueError("the capacitance solve returned a non-positive value")
    z0 = 1.0 / (C0 * np.sqrt(c_sub * c_air))
    eps_eff = c_sub / c_air
    return z0, eps_eff, c_sub, c_air


def _layers_from_flags(h_mm, eps_r, tan_d):
    if len(h_mm) != len(eps_r):
        raise ValueError("--h and --eps must have the same number of entries")
    if tan_d is None:
        tan_d = [0.0] * len(h_mm)
    if len(tan_d) != len(h_mm):
        raise ValueError("--tan-d must match --h")
    layers = []
    for k, (h, e) in enumerate(zip(h_mm, eps_r)):
        layers.append({"h_mm": float(h), "eps_r": float(e),
                       "tan_d": float(tan_d[k])})
    return layers


def _layers_from_json(spec):
    if "layers" not in spec or not spec["layers"]:
        raise ValueError("stackup.layers is empty")
    trace = spec.get("trace", {})
    if trace.get("layer", 0) != 0:
        raise ValueError("only a top-surface microstrip is supported "
                         "(trace.layer must be 0); stripline has no top ground "
                         "in the 2-D FD")
    if trace.get("type", "microstrip") != "microstrip":
        raise ValueError(f"trace.type {trace.get('type')!r} is not supported; "
                         "only a top-surface microstrip")
    layers = []
    for k, layer in enumerate(spec["layers"]):
        h = float(layer["h_mm"])
        e = float(layer["eps_r"])
        t = float(layer.get("tan_d", 0.0))
        if h <= 0.0:
            raise ValueError(f"stackup.layers[{k}].h_mm must be positive")
        if e < 1.0:
            raise ValueError(f"stackup.layers[{k}].eps_r must be >= 1")
        layers.append({"h_mm": h, "eps_r": e, "tan_d": t})
    if "w_mm" not in trace:
        raise ValueError("trace.w_mm is required")
    return layers, float(trace["w_mm"])


def selftest() -> int:
    w = 0.4e-3
    h = 0.8e-3
    eps_r = 4.4
    z0, ee, c_sub, c_air = solve_microstrip([(h, eps_r)], w, n=40)
    _, z0_h, ee_h = hammerstad_microstrip(w, h, eps_r)
    ez = abs(z0 / z0_h - 1.0)
    ee_err = abs(ee / ee_h - 1.0)
    print("microstrip w=0.40 mm h=0.80 mm eps_r=4.4")
    print(f"  Z0   = {z0:8.3f} ohm  (Hammerstad {z0_h:8.3f}, "
          f"{(z0/z0_h-1)*100:+.2f} %)")
    print(f"  eeff = {ee:8.4f}      (Hammerstad {ee_h:8.4f}, "
          f"{(ee/ee_h-1)*100:+.2f} %)")
    print(f"  C_sub={c_sub:.4e} F/m  C_air={c_air:.4e} F/m")
    loss = losses(z0, ee, [{"h_mm": h * 1e3, "eps_r": eps_r, "tan_d": 0.02}],
                  w, [1e9])[0]
    print(f"  @1 GHz: alpha_d={loss['alpha_d_np_per_m']:.4f}, "
          f"alpha_c={loss['alpha_c_np_per_m']:.4f} Np/m (tand=0.02)")
    ok = ez < 0.03 and ee_err < 0.02
    print("gate: Z0 < 3 %, eeff < 2 % ->", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", nargs="?", help="stackup JSON file")
    ap.add_argument("--w", type=float, help="trace width [mm]")
    ap.add_argument("--h", type=float, nargs="+", help="layer thicknesses [mm]")
    ap.add_argument("--eps", type=float, nargs="+", help="layer eps_r")
    ap.add_argument("--tan-d", type=float, nargs="+", help="layer tan_d (recorded)")
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9],
                    help="frequencies for the loss table [Hz]")
    ap.add_argument("--n", type=int, default=40, help="cells across the trace")
    ap.add_argument("--span", type=float, default=20.0,
                    help="box half-width in units of the stack thickness")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()

    if args.job:
        spec = json.loads(pathlib.Path(args.job).read_text(encoding="utf-8"))
        layers, w_mm = _layers_from_json(spec)
        freqs = [float(f) for f in spec.get("freqs_hz", [1e9])]
    else:
        if args.w is None or args.h is None or args.eps is None:
            ap.error("give a JSON job, or --w with --h and --eps")
        layers = _layers_from_flags(args.h, args.eps, args.tan_d)
        w_mm = float(args.w)
        freqs = [float(f) for f in args.freqs]

    z0, ee, c_sub, c_air = solve_microstrip(
        [(layer["h_mm"] * 1e-3, layer["eps_r"]) for layer in layers],
        w_mm * 1e-3, n=args.n, span=args.span)
    out = {
        "version": 1,
        "model": "microstrip",
        "layers": layers,
        "w_mm": w_mm,
        "z0_ohm": z0,
        "eps_eff": ee,
        "c_sub_f_per_m": c_sub,
        "c_air_f_per_m": c_air,
        "losses": losses(z0, ee, layers, w_mm * 1e-3, freqs),
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
