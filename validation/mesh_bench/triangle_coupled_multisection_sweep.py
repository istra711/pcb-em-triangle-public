"""Frequency shape of the 3-line coupled bandpass around 5 GHz.

Runs the 0.3175 mm raster reference and the 0.635 mm triangle mesh at
4.6/4.8/5.2/5.4 GHz (5.0 GHz is taken from the main run).  The point is to
separate an amplitude/loading error from a shifted passband.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mom2d.job import run_job                         # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from triangle_coupled_multisection import OUT, _job, _write  # noqa: E402

SWEEP = OUT / "sweep"
FREQS = (4.6e9, 4.8e9, 5.2e9, 5.4e9)


def _run(tag, job):
    path = _write(job, SWEEP / f"{tag}.json")
    t0 = time.perf_counter()
    rep = run_job(path, out=SWEEP / f"{tag}.s2p")
    dt = time.perf_counter() - t0
    _, s, _ = read_touchstone(str(SWEEP / f"{tag}.s2p"))
    print(f"{tag} n={rep.get('unknowns')} wall={dt:.1f}s")
    for k, f in enumerate(FREQS):
        print(f"  {f/1e9:g} GHz S21={s[k,1,0]:.5g} |S21|={abs(s[k,1,0]):.4f} "
              f"|S11|={abs(s[k,0,0]):.4f}")
    return s


def main() -> int:
    SWEEP.mkdir(parents=True, exist_ok=True)
    s_ref = _run("raster", _job(raster=True, freqs=FREQS))
    s_tri = _run("tri_0p635", _job(edge_mm=0.635, freqs=FREQS))
    d = np.abs(s_tri - s_ref).max(axis=(1, 2))
    for k, f in enumerate(FREQS):
        print(f"  delta {f/1e9:g} GHz {d[k]:.4e}")
    print(f"max delta {d.max():.4e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
