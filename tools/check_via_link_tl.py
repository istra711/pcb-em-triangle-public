"""Signal-via link against an independent transmission-line model.

The 6 mm link of ``tests/test_via_surface_job.py``: a top microstrip (layer 0)
over a ground plane with an antipad (layer 1, z = H/3), a signal via through
the antipad to an inner stripline (layer 2, z = 2H/3, between the layer-1
ground and the bottom PEC), ports P1 (layer 0, x = 0) and P2 (layer 2,
x = 6 mm).  Both strips span 0..6 mm, so the via at x = 4.75 mm leaves a
1.25 mm microstrip stub and a **4.75 mm stripline open stub**.

Reference (no MoM): ABCD cascade of the 4.75 mm microstrip (Hammerstad-Jensen
``Z0``/``eps_eff`` and open-end extension), a shunt 1.25 mm open microstrip
stub, a series via inductance, a shunt 4.75 mm open stripline stub (Cohn
``Z0``) and the 1.25 mm stripline, between 50 ohm ports.  The via inductance
is not known exactly; the model is evaluated at 0.3 nH and the gate band is
the spread 0 .. 0.3 nH plus a margin.

Gate: the job (default ``via_weld = "auto"`` = charge-neutral weld, thin-wire
via) must match the model to ``|d|S21|| <= 0.02`` and ``|d arg S21| <= 6 deg``
at 1 / 3 / 5 GHz.  The legacy weld and the deprecated ``via_surface`` are
recorded as diagnostics.

    $env:PYTHONPATH='src'
    python tools/check_via_link_tl.py --out validation/gate5/via_link_tl.json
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
from scipy.special import ellipk

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

C0 = 299792458.0
H = 0.766e-3
ER = 3.66
W = 0.5e-3
CELL = 0.5
FREQS = (1e9, 3e9, 5e9)


def microstrip(w, h, er):
    """Hammerstad-Jensen ``(Z0, eps_eff, open-end extension)``, t = 0."""
    u = w / h
    a = (1 + np.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49
         + np.log(1 + (u / 18.1) ** 3) / 18.7)
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * np.pi - 6) * np.exp(-(30.666 / u) ** 0.7528)
    z = 60 / np.sqrt(ee) * np.log(f / u + np.sqrt(1 + (2 / u) ** 2))
    dl = 0.412 * h * (ee + 0.3) * (u + 0.264) / ((ee - 0.258) * (u + 0.8))
    return float(z), float(ee), float(dl)


def stripline(w, b, er):
    """Cohn's exact zero-thickness stripline ``Z0``; rough open-end length."""
    k = 1 / np.cosh(np.pi * w / (2 * b))
    kp = np.tanh(np.pi * w / (2 * b))
    z = 30 * np.pi / np.sqrt(er) * ellipk(k ** 2) / ellipk(kp ** 2)
    return float(z), float(er), float(0.2205 * b)


def tl_model(f, l_via_nh):
    zm, em, dlm = microstrip(W, H / 3, ER)
    zs, es, dls = stripline(W, 2 * H / 3, ER)
    w0 = 2 * np.pi * f
    bm, bs = w0 * np.sqrt(em) / C0, w0 * np.sqrt(es) / C0

    def line(z0, beta, length):
        c, s = np.cos(beta * length), np.sin(beta * length)
        return np.array([[c, 1j * z0 * s], [1j * s / z0, c]])

    def shunt(y):
        return np.array([[1, 0], [y, 1]], dtype=complex)

    def series(z):
        return np.array([[1, z], [0, 1]], dtype=complex)

    m = (line(zm, bm, 4.75e-3)
         @ shunt(1j * np.tan(bm * (1.25e-3 + dlm)) / zm)
         @ series(1j * w0 * l_via_nh * 1e-9)
         @ shunt(1j * np.tan(bs * (4.75e-3 + dls)) / zs)
         @ line(zs, bs, 1.25e-3))
    a, b, c, d = m.ravel()
    z0 = 50.0
    den = a + b / z0 + c * z0 + d
    return complex(2 / den), complex((a + b / z0 - c * z0 - d) / den)


def _mask():
    nx, ny = 12, 8
    m = np.ones((ny, nx), dtype=bool)
    for iy in range(ny):
        y = 1.0 + (iy + 0.5) * CELL
        for ix in range(nx):
            x = (ix + 0.5) * CELL
            if (x - 4.75) ** 2 + (y - 2.75) ** 2 < 0.4 ** 2:
                m[iy, ix] = False
    return m


def link_job(f_hz, solver_extra=None, surface=False):
    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": H * 1e3, "eps_r": ER, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "copper_z_mm": {"1": H * 1e3 / 3.0, "2": 2.0 * H * 1e3 / 3.0},
        "grid": {"cell_mm": CELL, "extent_mm": [0.0, 1.0, 6.0, 5.0]},
        "copper": {
            "0": [{"x0_mm": 0.0, "y0_mm": 2.5, "x1_mm": 6.0, "y1_mm": 3.0}],
            "2": [{"x0_mm": 0.0, "y0_mm": 2.5, "x1_mm": 6.0, "y1_mm": 3.0}],
        },
        "copper_masks": {"1": {"file": "g.npy", "cell_mm": CELL,
                               "extent_mm": [0.0, 1.0, 6.0, 5.0]}},
        "vias": [{"layer": 1, "x_mm": x, "y_mm": y, "r_mm": 0.25}
                 for x in (0.75, 5.25) for y in (2.25, 3.75)]
        + [{"layer": 0, "to_layer": 2, "x_mm": 4.75, "y_mm": 2.75,
            "r_mm": 0.25}],
        "ports": [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
                   "y_mm": 2.75},
                  {"name": "P2", "type": "line", "layer": 2, "x_mm": 6.0,
                   "y_mm": 2.75}],
        "sweep": {"f_hz": [float(f_hz)]},
        "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11, "nseg": 2},
    }
    if surface:
        job["solver"]["via_surface"] = {"excess": "axis", "dynamic": False,
                                        "excess_f_hz": 1e6}
    job["solver"].update(solver_extra or {})
    return job


def run_link(f_hz, solver_extra=None, surface=False):
    from mom2d.job import run_job
    from mom2d.touchstone import read_touchstone_file
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        np.save(d / "g.npy", _mask())
        p = d / "link.json"
        p.write_text(json.dumps(link_job(f_hz, solver_extra, surface)),
                     encoding="utf-8")
        rep = run_job(p, out=d / "link.s2p", workers=1)
        _, s, _ = read_touchstone_file(str(d / "link.s2p"))
    return rep, s[0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    ap.add_argument("--tol-mag", type=float, default=0.02)
    ap.add_argument("--tol-deg", type=float, default=6.0)
    args = ap.parse_args(argv)
    zm, em, dlm = microstrip(W, H / 3, ER)
    zs, _, _ = stripline(W, 2 * H / 3, ER)
    print(f"reference: microstrip Z0 {zm:.1f} ohm eps_eff {em:.3f}, "
          f"stripline Z0 {zs:.1f} ohm")
    rows, ok = [], True
    for f in FREQS:
        ref, _ = tl_model(f, 0.3)
        ref0, _ = tl_model(f, 0.0)
        row = {"f_hz": f, "tl_s21_0p3nH": [ref.real, ref.imag],
               "tl_s21_0nH": [ref0.real, ref0.imag]}
        for label, extra, surface in (("neutral", {}, False),
                                      ("legacy", {"via_weld": "legacy"}, False),
                                      ("legacy_via_surface",
                                       {"via_weld": "legacy"}, True)):
            rep, s = run_link(f, extra, surface)
            s21 = complex(s[1, 0])
            dmag = abs(s21) - abs(ref)
            dphase = float(np.degrees(np.angle(s21 / ref)))
            row[label] = {"s21": [s21.real, s21.imag],
                          "s11_mag": float(abs(s[0, 0])),
                          "weld_charge_max": rep.get("weld_charge_max"),
                          "d_mag": float(dmag), "d_phase_deg": dphase}
            print(f"f={f / 1e9:.0f} GHz {label:<20} |S21|={abs(s21):.4f} "
                  f"arg={np.degrees(np.angle(s21)):+8.2f}  TL |S21|={abs(ref):.4f} "
                  f"arg={np.degrees(np.angle(ref)):+8.2f}  d|S21|={dmag:+.4f} "
                  f"darg={dphase:+.2f}", flush=True)
        n = row["neutral"]
        row["pass"] = (abs(n["d_mag"]) <= args.tol_mag
                       and abs(n["d_phase_deg"]) <= args.tol_deg)
        ok &= row["pass"]
        rows.append(row)
    result = {"tool": "tools/check_via_link_tl.py",
              "date": _dt.date.today().isoformat(),
              "python": platform.python_version(),
              "tolerance": {"mag": args.tol_mag, "deg": args.tol_deg},
              "reference": {"microstrip_z0": zm, "microstrip_eps_eff": em,
                            "stripline_z0": zs, "via_l_nh": 0.3},
              "rows": rows, "result": "PASS" if ok else "FAIL"}
    print("RESULT:", result["result"])
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n",
                            encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
