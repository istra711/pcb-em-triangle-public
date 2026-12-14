"""Circulant/Toeplitz preconditioner probe (negative result, 2026-12-09).

The FFT horizontal block is a convolution, so a circulant inverse built from
its Fourier symbol is the obvious preconditioner.  On the narrow 25 mm strip
(0.1 mm cells, N=2255) it *increases* GMRES iterations instead of reducing
them: the strip occupies a few rows of a much larger grid, so the full-plane
circulant inverse does not approximate the masked operator.

Measured on the reference machine (one worker, one BLAS thread):

    no preconditioner : 1153 iterations, 8.5 s, residual 9.0e-10
    circulant         : 1265 iterations, 16.8 s, residual 3.3e-10

Run:

    $env:PYTHONPATH='src'
    python validation/mesh_bench/circulant_probe.py

The next candidates are a mask-aware circulant (restricted/additive Schwarz)
or a direct Toeplitz fill for N below a few thousand, not this symbol.
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import time

import numpy as np
from scipy.sparse.linalg import LinearOperator, gmres

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace                  # noqa: E402
from mom2d.fft import FFTOperator, build_tables        # noqa: E402
from mom2d.job import build, load_job                  # noqa: E402

FREQ = 1.0e9
CELL_MM = 0.1


def _operator():
    raw = json.loads((ROOT / "examples" / "linkedin" / "msl_25mm.json")
                     .read_text(encoding="utf-8"))
    raw["grid"]["cell_mm"] = CELL_MM
    raw["grid"]["margin_mm"] = 1.0
    raw["sweep"]["f_hz"] = [FREQ]
    path = pathlib.Path(tempfile.mkdtemp(prefix="mom_circ_")) / "job.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    model = build(load_job(path), freq_hz=FREQ)
    space = RooftopSpace(model.space.cells)
    tables = build_tables(model.grid, model.green, FREQ, planes=(0.0,))
    op = FFTOperator(tables, space, FREQ, layer_z_m=model.layer_z_m)
    return model, op


def _circulant(op):
    cell = op.tables.grid.cell_m
    omega = 2.0 * np.pi * op.freq_hz
    kf = op._kf[(0.0, 0.0)]
    px, py = op.px, op.py
    mx = np.arange(px, dtype=float)
    my = np.arange(py, dtype=float)
    dx = (1.0 - np.exp(-2j * np.pi * mx / px))[None, :] / cell
    dy = (1.0 - np.exp(-2j * np.pi * my / py))[:, None] / cell
    sxx = 1j * omega * kf["x"] + (1.0 / (1j * omega)) * np.abs(dx) ** 2 * kf["q"]
    syy = 1j * omega * kf["y"] + (1.0 / (1j * omega)) * np.abs(dy) ** 2 * kf["q"]
    sxy = (1.0 / (1j * omega)) * np.conj(dx) * dy * kf["q"]
    syx = (1.0 / (1j * omega)) * np.conj(dy) * dx * kf["q"]
    reg = 1e-10 * np.maximum.reduce([np.abs(sxx), np.abs(syy),
                                     np.abs(sxy), np.abs(syx)])
    sxx = sxx + reg
    syy = syy + reg
    det = sxx * syy - sxy * syx
    ixx, ixy = syy / det, -sxy / det
    iyx, iyy = -syx / det, sxx / det

    def apply(x):
        x = np.asarray(x, dtype=complex)
        xx = np.zeros((op.ny, op.nx), dtype=complex)
        xy = np.zeros((op.ny, op.nx), dtype=complex)
        xx.flat[op._cell_x] = x[op._idx_x]
        xy.flat[op._cell_y] = x[op._idx_y]
        fx = np.fft.fft2(xx, s=(py, px))
        fy = np.fft.fft2(xy, s=(py, px))
        ox = np.fft.ifft2(ixx * fx + ixy * fy)[: op.ny, : op.nx]
        oy = np.fft.ifft2(iyx * fx + iyy * fy)[: op.ny, : op.nx]
        out = np.zeros(op.n_unknowns, dtype=complex)
        out[op._idx_x] = ox.flat[op._cell_x]
        out[op._idx_y] = oy.flat[op._cell_y]
        return out

    return LinearOperator((op.n_unknowns, op.n_unknowns), matvec=apply,
                          dtype=complex)


def _run(op, precond, label):
    rng = np.random.default_rng(2)
    b = rng.standard_normal(op.n_unknowns) + 1j * rng.standard_normal(op.n_unknowns)
    a = LinearOperator((op.n_unknowns, op.n_unknowns), matvec=op.matvec,
                       dtype=complex)
    count = [0]

    def callback(_):
        count[0] += 1

    t = time.perf_counter()
    x, info = gmres(a, b, rtol=1e-9, atol=0.0, restart=200, maxiter=20,
                    M=precond, callback=callback, callback_type="pr_norm")
    elapsed = time.perf_counter() - t
    residual = float(np.linalg.norm(op.matvec(x) - b) / np.linalg.norm(b))
    print(f"{label}: iterations={count[0]} time={elapsed:.2f}s "
          f"info={info} residual={residual:.2e}")
    return {"iterations": count[0], "time_s": elapsed, "info": int(info),
            "residual": residual}


def main() -> int:
    _, op = _operator()
    print(f"N={op.n_unknowns} grid={op.nx}x{op.ny} fft={op.px}x{op.py}")
    none = _run(op, None, "none")
    circ = _run(op, _circulant(op), "circulant")
    print(json.dumps({"none": none, "circulant": circ}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
