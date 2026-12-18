"""ADR 0014 integration: two-epsilon vertical kernel, inductance and job S."""

from __future__ import annotations

import json
import pathlib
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


def _green():
    return LayeredGreen(
        Stackup((Layer("top", 0.4e-3, eps_r=4.4, tan_delta=0.0),
                 Layer("bottom", 0.4e-3, eps_r=2.2, tan_delta=0.0))),
        top="open", bottom="pec")


def test_two_epsilon_via_inductance_is_positive_and_near_analytic():
    green = _green()
    nz = 5
    green.prepare_vertical(F, n_z=nz, radius_m=A, rho_m=[A])

    def kernel(rho, z1, z2):
        return green.vertical_kernel_rho(
            np.asarray(rho, dtype=float).reshape(-1, 1), z1, z2, F)

    chain = _chain(0.0, H, 0.5e-3, 0.5e-3, A, 2)
    z = assemble_vertical(chain, green, F, n_z=nz, kernel=kernel)
    l_nh = (1.0 / np.linalg.inv(z)[0, 0]).imag / (2.0 * np.pi * F) * 1e9
    analytic = (4e-7 * np.pi * H / (2.0 * np.pi)
                * (np.log(2.0 * H / A) - 1.0) * 1e9)
    assert l_nh > 0.0
    assert abs(l_nh / analytic - 1.0) < 0.05


def test_two_epsilon_job_is_reciprocal_and_passive():
    job = {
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
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        path = d / "via2eps.json"
        path.write_text(json.dumps(job), encoding="utf-8")
        out = d / "s.s2p"
        report = run_job(path, out=out)
        _, s, _ = read_touchstone_file(str(out))
    assert report["layers"] == 2
    assert report["residual"][0] < 1e-6
    assert report["reciprocity"] < 1e-9
    assert max(report["column_power"]) <= 1.02
    assert abs(s[0, 0, 1] - s[0, 1, 0]) < 1e-9
    # The via grounds the middle of the line.  With the charge-neutral weld
    # (ADR 0016, default since 2026-12-18) it is a shunt short: L = 0.284 nH
    # (analytic, X = 1.78 ohm at 1 GHz) across a ~50 ohm line gives
    # |S21| ~ 2X/|2jX + Z0| ~ 0.07; measured 0.0535.  The legacy full-rooftop
    # weld read |S21| = 0.999 (no short at all), which the old "> 0.5"
    # assertion had pinned.
    assert 0.03 < abs(s[0, 1, 0]) < 0.12
    assert report["weld_charge_max"] == 0.0
