"""Raster self-convergence of the 3-line filter at 5 GHz.

The 0.3175 mm raster gives |S21|=0.5665 at 5 GHz.  This run repeats the same
geometry on a 0.635 mm raster to show how sensitive the passband peak is to
the discretisation itself.  That separates a triangle-side error from the
intrinsic sharpness of this resonance.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mom2d.job import run_job                         # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from triangle_coupled_multisection import OUT, _job, _write  # noqa: E402


def main() -> int:
    path = _write(_job(raster=True, freqs=(5e9,), cell_mm=0.635),
                  OUT / "raster_0p635_5g.json")
    t0 = time.perf_counter()
    rep = run_job(path, out=OUT / "raster_0p635_5g.s2p")
    dt = time.perf_counter() - t0
    _, s, _ = read_touchstone(str(OUT / "raster_0p635_5g.s2p"))
    print(f"n={rep.get('unknowns')} wall={dt:.1f}s")
    print(f"5 GHz S11={s[0,0,0]:.6g} S21={s[0,1,0]:.6g} "
          f"|S11|={abs(s[0,0,0]):.4f} |S21|={abs(s[0,1,0]):.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
