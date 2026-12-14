"""Validate Schur elimination on the physical stub model.

The dense stub model is the oracle here.  We keep the unknowns inside the
local patch explicit, eliminate the rest through ``s_matrix(..., schur_keep=)``
and compare the two S-matrices.  This is an accuracy/algebra gate; the
background is still a full dense matrix, so the timing is not a speed result.
"""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import build, load_job  # noqa: E402
from mom2d.multiport import s_matrix  # noqa: E402

HERE = Path(__file__).resolve().parent
JOB = HERE / "jobs" / "stub_fine.json"
FREQ = 1e9
# Fine-grid patch around the stub (physical mm).
PATCH = (5.08e-3, 5.08e-3, 16.51e-3, 15.24e-3)


def main() -> int:
    job = load_job(JOB)
    job.solver["horizontal"] = "dense"
    model = build(job, freq_hz=FREQ)
    cell = model.grid.cell_m
    x0, y0, x1, y1 = PATCH
    keep = []
    for k, u in enumerate(model.space.unknowns):
        # Rooftop position in the common grid origin.
        ux = model.grid.bbox.x0 + u.ix * cell
        uy = model.grid.bbox.y0 + u.iy * cell
        if (x0 <= ux <= x1 and y0 <= uy <= y1):
            keep.append(k)

    t0 = time.perf_counter()
    full = s_matrix(model.block, model.ports, z0=50.0, freq_hz=FREQ)
    t_full = time.perf_counter() - t0
    t0 = time.perf_counter()
    reduced = s_matrix(model.block, model.ports, z0=50.0, freq_hz=FREQ,
                       schur_keep=keep)
    t_schur = time.perf_counter() - t0

    ds = float(np.abs(reduced.s - full.s).max())
    out = HERE / "results" / "local_patch_schur"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["n_total", "n_keep", "full_time_s",
                         "schur_time_s", "max_dS"])
        writer.writerow([model.block.size, len(keep), f"{t_full:.3f}",
                         f"{t_schur:.3f}", f"{ds:.6e}"])

    print(f"unknowns total={model.block.size}, patch={len(keep)}")
    print(f"full solve  {t_full:.3f} s")
    print(f"schur solve {t_schur:.3f} s")
    print(f"max |dS|    {ds:.3e}")
    print(f"wrote {out / 'summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
