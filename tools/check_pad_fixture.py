"""Characterise the local pad/via with a straight line fixture.

The fixture is a line with a local pad at each end (see
``mom2d.pad_fixture``).  The pads are shunt elements at the reference planes;
with the line ABCD known, the measured ABCD gives the shunt admittance

    Y = (A - a) / b = (D - d) / b.

Since ADR 0016 the pads are welded charge-neutrally by default (the pad via
lands on a boundary ramp of the middle ground; the old full-rooftop pad weld
carried a net charge and carried only ~1 % of the port current).
``--legacy-welds`` reproduces the old fixture.

Run at the Gate-7 frequencies for both the stripline and the microstrip:

    $env:PYTHONPATH='src'
    python tools/check_pad_fixture.py --freqs 5e9
    python tools/check_pad_fixture.py --freqs 1e9 2e9 3e9 5e9
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import _line_abcd, s_to_abcd  # noqa: E402
from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

C0 = 299792458.0
LINE = {
    "sl": (52.96, 3.66),
    "msl": (56.44, 2.94),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[1e9, 2e9, 3e9, 5e9])
    ap.add_argument("--kinds", nargs="+", choices=("sl", "msl"),
                    default=["sl", "msl"])
    ap.add_argument("--ncell", type=int, default=20)
    ap.add_argument("--cell-mm", type=float, default=0.25)
    ap.add_argument("--legacy-welds", action="store_true",
                    help="old non-neutral pad welds (pre-ADR-0016)")
    args = ap.parse_args(argv)

    print(f"{'kind':>4} {'f/GHz':>6} {'|S11|':>8} {'|S21|':>8} "
          f"{'ReY/mS':>9} {'ImY/mS':>9} {'C/pF':>8} {'L/nH':>8} "
          f"{'Ycheck':>9}")
    for kind in args.kinds:
        zc, ee = LINE[kind]
        for f in args.freqs:
            r = line_with_local_pads(
                f, kind=kind, ncell=args.ncell,
                cell=args.cell_mm * 1e-3,
                neutral_welds=not args.legacy_welds)
            s = np.asarray(r["s"], dtype=complex)
            t = s_to_abcd(s, 50.0)
            beta = 2.0 * np.pi * f * np.sqrt(ee) / C0
            line = _line_abcd(zc, 1j * beta, r["line_length_m"])
            a, b = line[0, 0], line[0, 1]
            d = line[1, 1]
            y1 = (t[0, 0] - a) / b
            y2 = (t[1, 1] - d) / b
            y = 0.5 * (y1 + y2)
            w = 2.0 * np.pi * f
            cap = y.imag / w * 1e12 if y.imag > 0 else float("nan")
            ind = -1.0 / (w * y.imag) * 1e9 if y.imag < 0 else float("nan")
            check = abs(y1 - y2) / max(abs(y), 1e-30)
            print(f"{kind:>4} {f/1e9:6.2f} {abs(s[0, 0]):8.4f} "
                  f"{abs(s[1, 0]):8.4f} {y.real*1e3:9.3f} "
                  f"{y.imag*1e3:9.3f} {cap:8.3f} {ind:8.3f} "
                  f"{check:9.2e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
