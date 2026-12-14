"""Is the line slow because the middle ground is a *meshed* patch?

Step 2 of the external review: microstrip over meshed ground against
microstrip over an analytic PEC, otherwise identical.  A true PEC boundary at
0.254 mm cannot be PORTED with the same local pad (there is no node to weld the
pad via to), so the comparison is made by *tightening the mesh* instead: if the
7 % slowness comes from field leaking past a sparsely stitched ground into the
1.024 mm of dielectric below it, then tying the patch down harder must move
`eps_eff` towards the analytic value (~2.94).

Two lengths (4 and 8 mm) cancel the pads; `eps_eff` comes from the phase
difference.

    $env:PYTHONPATH='src'
    python tools/check_meshed_ground_effect.py
"""

from __future__ import annotations

import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

C0 = 299792458.0
CELL = 0.25e-3


def eps_eff(kind: str, f: float, margin: int, stitch: int) -> float:
    ph, ln = {}, {}
    for ncell in (20, 36):
        r = line_with_local_pads(f, kind=kind, ncell=ncell, cell=CELL,
                                 margin=margin, stitch_step=stitch)
        ph[ncell] = float(np.angle(r["s"][1, 0]))
        ln[ncell] = float(r["line_length_m"])
    dphi = ph[36] - ph[20]
    while dphi > 0.0:
        dphi -= 2.0 * math.pi
    beta = abs(dphi) / (ln[36] - ln[20])
    return (beta * C0 / (2.0 * math.pi * f)) ** 2


def main() -> int:
    print(f"{'kind':>4} {'f/GHz':>6} {'margin':>6} {'stitch':>6} {'eps_eff':>8}")
    for kind in ("msl",):
        for f in (1e9, 5e9):
            for margin, stitch in ((12, 4), (20, 4), (20, 2), (20, 1)):
                try:
                    e = eps_eff(kind, f, margin, stitch)
                except Exception as exc:  # merge rule refuses a 1-cell pitch
                    print(f"{kind:>4} {f/1e9:6.1f} {margin:6d} {stitch:6d} "
                          f"{'refused: ' + type(exc).__name__}")
                    continue
                print(f"{kind:>4} {f/1e9:6.1f} {margin:6d} {stitch:6d} "
                      f"{e:8.4f}")
    print()
    print("analytic values: stripline 3.660, microstrip ~2.94")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
