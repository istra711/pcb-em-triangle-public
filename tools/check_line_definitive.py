"""Definitive two-length `eps_eff` of the Gate 7 line.

The earlier extraction had two defects: `ncell` set both the line length and the
ground-patch length, and `order = 2` was too coarse.  Both are fixed here:

* the patch is the *whole* grid, but both patches are chosen beyond the
  saturation range measured earlier (the patch stops mattering at ~7 mm), so the
  residual patch dependence is small in both runs;
* the quadrature is the default `order = 5` for its tables *and* the dense
  blocks.

Line lengths 12 and 16 mm, patches 13 and 17 mm, cell 0.25 mm, margin 40
(+-10 mm in y).

    $env:PYTHONPATH='src'
    python tools/check_line_definitive.py
"""

from __future__ import annotations

import csv
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

C0 = 299792458.0
CELL = 0.25e-3
OUT = ROOT / "validation" / "gate7" / "line_definitive.csv"
REF = {"sl": 3.660, "msl": 2.896}
NC = (52, 68)


def eps_eff(kind: str, f: float, margin: int, order: int) -> float:
    ph, ln = {}, {}
    for ncell in NC:
        r = line_with_local_pads(f, kind=kind, ncell=ncell, cell=CELL,
                                 margin=margin, stitch_step=4, order=order)
        ph[ncell] = float(np.angle(r["s"][1, 0]))
        ln[ncell] = float(r["line_length_m"])
    dphi = ph[NC[1]] - ph[NC[0]]
    while dphi > 0.0:
        dphi -= 2.0 * math.pi
    beta = abs(dphi) / (ln[NC[1]] - ln[NC[0]])
    return (beta * C0 / (2.0 * math.pi * f)) ** 2


def main() -> int:
    new = not OUT.exists()
    with open(OUT, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["kind", "f_GHz", "cell_mm", "ncell", "margin", "order",
                        "eps_eff", "ref_eps", "rel_error"])
            fh.flush()
        for kind in ("msl", "sl"):
            for f in (1e9,):
                e = eps_eff(kind, f, 40, 5)
                row = [kind, f / 1e9, 0.25, "52/68", 40, 5, "%.4f" % e,
                       REF[kind], "%.4f" % (e / REF[kind] - 1.0)]
                w.writerow(row)
                fh.flush()
                print(" ".join(str(x) for x in row), flush=True)
    print("appended to", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
