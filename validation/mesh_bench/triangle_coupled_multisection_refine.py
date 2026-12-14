"""Finer 0.2117 mm reference for the three-line coupled filter.

The exact cell is 5.715/27 = 0.211666... mm so every extent stays a whole
number of cells: 27 across the board, 75 along the filter, 12 across a trace.
This is 1.5x finer than the 0.3175 mm reference and closes the gap between the
0.3175 mm triangle result (|S21|=0.537) and the raster (0.5665).

Runs the raster and the triangle at 5 GHz.  Raw and 0.362 ps/port-calibrated
errors are reported against both the 0.3175 mm and the new 0.2117 mm raster.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mom2d.deembed import shift_reference_planes      # noqa: E402
from mom2d.job import run_job                         # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from triangle_coupled_multisection import (           # noqa: E402
    DELAY_PS, OUT, _job, _write,
)

CELL_MM = 5.715 / 27.0
FREQ = 5e9


def _solve(tag, job):
    path = _write(job, OUT / f"{tag}.json")
    t0 = time.perf_counter()
    rep = run_job(path, out=OUT / f"{tag}.s2p")
    dt = time.perf_counter() - t0
    _, s, _ = read_touchstone(str(OUT / f"{tag}.s2p"))
    assembly = rep.get("assembly_seconds")
    assembly_text = f"{assembly:.1f}s" if assembly is not None else "n/a"
    triangles = rep.get("triangles", "n/a")
    print(f"{tag} n={rep.get('unknowns')} triangles={triangles} "
          f"assembly={assembly_text} wall={dt:.1f}s")
    print(f"  |S11|={abs(s[0,0,0]):.4f} |S21|={abs(s[0,1,0]):.4f} "
          f"S21={s[0,1,0]:.6g}")
    return s[0]


def _errors(s_tri, s_ref, label):
    cal = shift_reference_planes(s_tri, DELAY_PS * 1e-12, FREQ)
    raw = np.abs(s_tri - s_ref).max()
    calibrated = np.abs(cal - s_ref).max()
    print(f"  vs {label}: raw={raw:.4e} calibrated={calibrated:.4e}")
    return raw, calibrated


def _load_or_solve(tag, job):
    path = OUT / f"{tag}.json"
    data = OUT / f"{tag}.s2p"
    text = json.dumps(job, indent=2) + "\n"
    if path.exists() and data.exists() and path.read_text(encoding="utf-8") == text:
        _, s, _ = read_touchstone(str(data))
        print(f"{tag} reused")
        print(f"  |S11|={abs(s[0,0,0]):.4f} |S21|={abs(s[0,1,0]):.4f} "
              f"S21={s[0,1,0]:.6g}")
        return s[0]
    return _solve(tag, job)


def main() -> int:
    s_ref_fine = _load_or_solve("raster_0p2117_5g",
                                _job(raster=True, freqs=(FREQ,), cell_mm=CELL_MM))
    s_tri = _load_or_solve("tri_0p2117_5g",
                           _job(edge_mm=CELL_MM, freqs=(FREQ,), cell_mm=CELL_MM))
    _, s_old, _ = read_touchstone(str(OUT / "raster.s2p"))
    s_ref_3175 = s_old[2]
    _errors(s_tri, s_ref_fine, "0.2117 raster")
    _errors(s_tri, s_ref_3175, "0.3175 raster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
