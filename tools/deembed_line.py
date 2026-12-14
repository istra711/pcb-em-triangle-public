"""Two-line de-embedding of a coupon: two Touchstones -> gamma/Zc + ideal line.

Phase 3 of `docs/notes/stackup-coupon-flow.md`.  The two files are the same
coupon at two lengths (the launch is common to both).  The propagation constant
comes from the eigenvalues of ``A2 A1^-1`` and is launch-free; ``Zc`` is read
from the longer line's ``sqrt(B/C)`` (exact when the launch is negligible).
The output is the **ideal line** at the longer length, optionally renormalised.

    $env:PYTHONPATH='src'
    python tools/deembed_line.py a.s2p b.s2p --l1-mm 10 --l2-mm 20
    python tools/deembed_line.py a.s2p b.s2p --l1-mm 10 --l2-mm 20 \
        --renorm 75 -o deembedded.s2p
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import deembed_line, ideal_line_s, line_line   # noqa: E402
from mom2d.sparams import read_touchstone, write_touchstone       # noqa: E402


def selftest() -> int:
    z0 = 50.0
    zc = 50.0
    gamma = 0.1 + 1j * 200.0
    l1, l2 = 0.010, 0.020
    s1 = ideal_line_s(zc, gamma, l1, z0)
    s2 = ideal_line_s(zc, gamma, l2, z0)
    g, z, a, b = line_line(s1, s2, l1, l2, z0)
    err_g = max(abs(g.real - gamma.real), abs(g.imag - gamma.imag))
    err_z = abs(z - zc)
    print(f"synthetic line: gamma error {err_g:.2e}, Zc error {err_z:.2e}")
    ok = err_g < 1e-9 and err_z < 1e-9
    print("gate: gamma and Zc to 1e-9 ->", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("line1", nargs="?", help="Touchstone at the shorter length")
    ap.add_argument("line2", nargs="?", help="Touchstone at the longer length")
    ap.add_argument("--l1-mm", type=float, help="length of line1 [mm]")
    ap.add_argument("--l2-mm", type=float, help="length of line2 [mm]")
    ap.add_argument("--z0", type=float, default=None,
                    help="reference impedance of the files (default: their R)")
    ap.add_argument("--renorm", type=float, default=None,
                    help="renormalise the output to this impedance [ohm]")
    ap.add_argument("-o", "--out", help="write the ideal line Touchstone here")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not (args.line1 and args.line2 and args.l1_mm and args.l2_mm):
        ap.error("give two Touchstones and --l1-mm/--l2-mm, or --selftest")

    f1, s1, z1 = read_touchstone(args.line1)
    f2, s2, z2 = read_touchstone(args.line2)
    if f1.shape != f2.shape or np.max(np.abs(f1 - f2)) > 0.0:
        raise SystemExit("the two files must have the same frequency list")
    zref = float(args.z0) if args.z0 is not None else float(z1)
    if abs(z1 - z2) > 1e-12:
        raise SystemExit("the two files have different reference impedances")
    l1 = args.l1_mm * 1e-3
    l2 = args.l2_mm * 1e-3

    out = np.empty_like(s1, dtype=complex)
    print(f"{'f/GHz':>6} {'alpha/Np/m':>11} {'beta/rad/m':>11} "
          f"{'eps_eff':>8} {'Zc/ohm':>8} {'delay/ps':>9}")
    for k, f in enumerate(f1):
        sd, info = deembed_line(s1[k], s2[k], l1, l2, zref, float(f),
                                z_new=args.renorm)
        out[k] = sd
        print(f"{f/1e9:6.2f} {info['alpha_np_per_m']:11.4f} "
              f"{info['beta_rad_per_m']:11.3f} {info['eps_eff']:8.4f} "
              f"{info['zc_ohm'].real:8.3f} {info['delay_s']*1e12:9.2f}")
    if args.out:
        write_touchstone(args.out, f1, out,
                         float(args.renorm) if args.renorm else zref)
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
