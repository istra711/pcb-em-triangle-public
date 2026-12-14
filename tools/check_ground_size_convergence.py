"""Does `eps_eff` converge with the size of the meshed ground patch?

Step 2 of the external review.  The microstrip in the Gate 7 stack sits over a
*finite* meshed ground patch; the reference line implies `eps_eff = 2.896`
(`validation/reference/ems_msl.csv`, phase slope over 20 mm).  If the model's
4.0 vs 3.6 comes from field leaking past the patch edge, `eps_eff` must fall as
the patch grows.

Each result is appended to ``validation/gate7/ground_size.csv`` as soon as it is
computed, so a killed process still leaves the finished rows.

    $env:PYTHONPATH='src'
    python tools/check_ground_size_convergence.py
    python tools/check_ground_size_convergence.py --margins 20 28 36 --freqs 1e9
"""

from __future__ import annotations

import argparse
import csv
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.eps_bounds import require_physical_eps_eff  # noqa: E402
from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

C0 = 299792458.0
CELL = 0.25e-3
OUT = ROOT / "validation" / "gate7" / "ground_size.csv"
REF_EPS = 2.896


def eps_eff(kind: str, f: float, margin: int, stitch: int,
            cell: float = CELL, ny: int = 2) -> float:
    ph, ln = {}, {}
    for ncell in (20, 36):
        r = line_with_local_pads(f, kind=kind, ncell=ncell, cell=cell,
                                 ny=ny, margin=margin, stitch_step=stitch)
        ph[ncell] = float(np.angle(r["s"][1, 0]))
        ln[ncell] = float(r["line_length_m"])
    dphi = ph[36] - ph[20]
    while dphi > 0.0:
        dphi -= 2.0 * math.pi
    beta = abs(dphi) / (ln[36] - ln[20])
    eps = (beta * C0 / (2.0 * math.pi * f)) ** 2
    eps_r = 3.66 if kind == 'sl' else 3.66
    return require_physical_eps_eff(eps, eps_r)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--margins", type=int, nargs="+", default=[12, 20, 28, 36])
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--stitch", type=int, default=4)
    ap.add_argument("--cell-mm", type=float, default=0.25)
    ap.add_argument("--ny", type=int, default=2,
                    help="strip rows; keep cell*ny = 0.5 mm across refinements")
    ap.add_argument("--kind", default="msl")
    args = ap.parse_args(argv)

    cell = args.cell_mm * 1e-3

    OUT.parent.mkdir(parents=True, exist_ok=True)
    new = not OUT.exists()
    with open(OUT, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["kind", "f_GHz", "cell_mm", "ny", "margin", "stitch",
                        "eps_eff", "ref_eps", "rel_error"])
            fh.flush()
        for f in args.freqs:
            for m in args.margins:
                try:
                    e = eps_eff(args.kind, f, m, args.stitch,
                                cell=cell, ny=args.ny)
                except Exception as exc:
                    row = [args.kind, f / 1e9, args.cell_mm, args.ny, m,
                           args.stitch, "refused:%s" % type(exc).__name__,
                           REF_EPS, ""]
                else:
                    row = [args.kind, f / 1e9, args.cell_mm, args.ny, m,
                           args.stitch, "%.4f" % e, REF_EPS,
                           "%.4f" % (e / REF_EPS - 1.0)]
                w.writerow(row)
                fh.flush()
                print(" ".join(str(x) for x in row), flush=True)
    print(f"\nappended to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
