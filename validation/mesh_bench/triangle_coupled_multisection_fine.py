"""One-point convergence check: 0.3175 mm triangle mesh at 5 GHz.

Same three-line coupled bandpass as ``triangle_coupled_multisection.py``.
The 0.635 mm mesh gives |S21|=0.476, the 0.45 mm mesh 0.521, the 0.3175 mm
raster 0.566.  This run closes the mesh series at the raster resolution.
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
    path = _write(_job(edge_mm=0.3175, freqs=(5e9,)),
                  OUT / "tri_0p3175_5g.json")
    t0 = time.perf_counter()
    rep = run_job(path, out=OUT / "tri_0p3175_5g.s2p")
    dt = time.perf_counter() - t0
    _, s, _ = read_touchstone(str(OUT / "tri_0p3175_5g.s2p"))
    print(f"n={rep.get('unknowns')} triangles={rep.get('triangles')} "
          f"assembly={rep.get('assembly_seconds'):.1f}s wall={dt:.1f}s")
    print(f"5 GHz S11={s[0,0,0]:.6g} S21={s[0,1,0]:.6g} "
          f"|S11|={abs(s[0,0,0]):.4f} |S21|={abs(s[0,1,0]):.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
