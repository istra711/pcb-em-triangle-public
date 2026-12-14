"""Two-port local-patch hybrid experiment.

This is the first local-patch feasibility prototype.  It does not introduce a
new nonuniform mesh yet.  Instead it decomposes the open-stub line into:

    coarse line segment | fine patch around stub | coarse line segment

solves each uniform piece with the existing solver, and cascades the 2-port
S-matrices.  The experiment answers the practical question: if the fine mesh
is confined to a small patch, can we get the fine result faster than the
uniform fine run?

The two outer pieces are 1.27 mm; the patch is 0.635 mm.  The stub is entirely
inside the patch, with at least one patch cell of margin on each side.

Run from the repository root:

    $env:PYTHONPATH='src'
    python validation/mesh_bench/local_patch_hybrid.py
"""

from __future__ import annotations

import csv
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gui.state import PortSpec, Project, RectSpec  # noqa: E402
from mom2d.job import run_job  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402

HERE = Path(__file__).resolve().parent
Z0 = 50.0
FREQ = 1e9
LENGTH = 20.32
WIDTH = 2.54
Y0 = 6.35
YC = Y0 + 0.5 * WIDTH
COARSE = 1.27
FINE = 0.635
PATCH_X0 = 7.62
PATCH_X1 = 13.97
STUB_X0 = 8.89
STUB_X1 = 10.16
STUB_TOP = Y0 + WIDTH + 5.08


def _project(cell, rects, ports):
    p = Project()
    p.cell_mm = cell
    p.margin_mm = 1.0
    p.layers[0].h_mm = 1.651
    p.layers[0].eps_r = 4.7
    p.layers[0].tan_d = 0.02
    p.top = "open"
    p.bottom = "pec"
    p.freqs_hz = [FREQ]
    p.solver.update({
        "z0": Z0, "tol": 1e-9, "maxiter": 2000, "n_z": 11,
        "order": 2, "horizontal": "fft", "direct_max": 0, "nseg": 2,
    })
    p.rects = [RectSpec(0, *r) for r in rects]
    p.ports = [PortSpec(name, "line", 0, x, y)
               for name, x, y in ports]
    return p


def _line_segment(name: str, x0: float, x1: float, cell: float,
                  tmp: Path) -> Path:
    p = _project(cell, [(x0, Y0, x1, Y0 + WIDTH)], [
        (f"{name}1", x0, YC), (f"{name}2", x1, YC)])
    path = tmp / f"{name}.json"
    p.save_job(path)
    return path


def _stub_patch(tmp: Path) -> Path:
    # Main line through the patch and the open stub.
    p = _project(FINE, [
        (PATCH_X0, Y0, PATCH_X1, Y0 + WIDTH),
        (STUB_X0, Y0 + WIDTH, STUB_X1, STUB_TOP),
    ], [("L", PATCH_X0, YC), ("R", PATCH_X1, YC)])
    path = tmp / "stub_patch.json"
    p.save_job(path)
    return path


def _run(path: Path, out: Path) -> tuple[dict, np.ndarray, float]:
    started = time.perf_counter()
    report = run_job(path, out=out, report_path=out.with_suffix(".report.json"))
    elapsed = time.perf_counter() - started
    _, s, _ = read_touchstone_file(out)
    # One frequency in these experiments; keep a plain 2x2 S matrix.
    return report, s[0], elapsed


def _s_to_abcd(s: np.ndarray, z0: float = Z0) -> np.ndarray:
    s11, s12 = s[0, 0], s[0, 1]
    s21, s22 = s[1, 0], s[1, 1]
    den = 2.0 * s21
    a = ((1 + s11) * (1 - s22) + s12 * s21) / den
    b = z0 * ((1 + s11) * (1 + s22) - s12 * s21) / den
    c = ((1 - s11) * (1 - s22) - s12 * s21) / (z0 * den)
    d = ((1 - s11) * (1 + s22) + s12 * s21) / den
    return np.array([[a, b], [c, d]], dtype=complex)


def _abcd_to_s(a: np.ndarray, z0: float = Z0) -> np.ndarray:
    A, B, C, D = a[0, 0], a[0, 1], a[1, 0], a[1, 1]
    den = A + B / z0 + C * z0 + D
    s = np.empty((2, 2), dtype=complex)
    s[0, 0] = (A + B / z0 - C * z0 - D) / den
    s[0, 1] = 2 * (A * D - B * C) / den
    s[1, 0] = 2 / den
    s[1, 1] = (-A + B / z0 - C * z0 + D) / den
    return s


def cascade(parts: list[np.ndarray]) -> np.ndarray:
    total = np.eye(2, dtype=complex)
    for s in parts:
        total = total @ _s_to_abcd(s)
    return _abcd_to_s(total)


def _db(x) -> float:
    return float(20 * np.log10(abs(x) + 1e-30))


def main() -> int:
    outdir = HERE / "results" / "local_patch_hybrid"
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        left = _line_segment("left", 0.0, PATCH_X0, COARSE, tmp)
        right = _line_segment("right", PATCH_X1, LENGTH, COARSE, tmp)
        patch = _stub_patch(tmp)
        _, sl, tl = _run(left, outdir / "left.s2p")
        _, sp, tp = _run(patch, outdir / "patch.s2p")
        _, sr, tr = _run(right, outdir / "right.s2p")

        fine_job = HERE / "jobs" / "stub_fine.json"
        coarse_job = HERE / "jobs" / "stub_coarse.json"
        _, sf, tf = _run(fine_job, outdir / "fine.s2p")
        _, sc, tc = _run(coarse_job, outdir / "coarse.s2p")

    hybrid = cascade([sl, sp, sr])
    rows = [
        ("coarse_uniform", sc, tc),
        ("fine_uniform", sf, tf),
        ("hybrid_coarse_fine_patch", hybrid, tl + tp + tr),
    ]
    summary = outdir / "summary.csv"
    with summary.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["variant", "time_s", "S11_db", "S21_db",
                         "max_dS_vs_fine", "dS11_db"])
        for name, s, elapsed in rows:
            writer.writerow([
                name, f"{elapsed:.3f}", f"{_db(s[0, 0]):.3f}",
                f"{_db(s[1, 0]):.3f}",
                f"{float(np.abs(s - sf).max()):.6f}",
                f"{_db(s[0, 0]) - _db(sf[0, 0]):.3f}",
            ])

    print("variant                    time/s   S11/dB   S21/dB   max|dS|  dS11/dB")
    for name, s, elapsed in rows:
        print(f"{name:26s} {elapsed:7.2f} {_db(s[0, 0]):8.2f} "
              f"{_db(s[1, 0]):8.2f} {np.abs(s - sf).max():8.4f} "
              f"{_db(s[0, 0]) - _db(sf[0, 0]):8.2f}")
    print(f"\nwrote {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
