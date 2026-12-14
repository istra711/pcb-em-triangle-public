"""G4: the 4-port against the 2-D coupled-line reference.

The port model matters more than expected.  A port is a via welded to the
strip.  Welding it to a **terminal** (the half-rooftop that peaks on the
conductor's end edge) works; welding it to a full cell rooftop does not,
because the via then sits at the tent's centre and the current it injects
splits into two equal, opposite halves -- measured on a 5 mm strip at 1 GHz:
``Zin = 16 ohm`` (shorted end) against ``-2723j`` (open end).

The FFT operator is a cell convolution, so it cannot represent a terminal;
``assemble_block(horizontal="fft")`` therefore keeps the terminal rows and
columns densely beside the operator (ADR 0012).  ``--horizontal fft`` first
checks that path against the dense one on a small 4-port geometry and then
runs the same gate through it.

The gate is the **ratio** FEXT/NEXT: the absolute levels carry the reference's
ideal-source normalisation and the port's via, and are reported, not gated.

    $env:PYTHONPATH='src'
    python tools/check_g4.py
    python tools/check_g4.py --rows 4      # the recorded 3.74 dB near miss
    python tools/check_g4.py --horizontal fft
"""

from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_multiport import build_model                     # noqa: E402
from coupled_line import capacitance_matrix, s_parameters   # noqa: E402

from mom2d.fft_ports import fft_solver                   # noqa: E402
from mom2d.multiport import transfer_matrix             # noqa: E402

DB3 = 10.0 ** (3.0 / 20.0)


def _solve(model, freq, z0, horizontal, tol=1e-12):
    """Transfer matrix for ``model``; returns ``(pm, solver, t_build, t_solve)``."""
    if horizontal == "dense":
        t0 = time.perf_counter()
        pm = transfer_matrix(model.block, model.ports, z0=z0, freq_hz=freq)
        return pm, None, 0.0, time.perf_counter() - t0
    t0 = time.perf_counter()
    solver = fft_solver(model.block, model.space, model.green, freq,
                        layer_z_m=model.layer_z_m, tol=tol)
    t_build = time.perf_counter() - t0
    t0 = time.perf_counter()
    pm = transfer_matrix(model.block, model.ports, z0=z0, freq_hz=freq,
                         solver=solver)
    return pm, solver, t_build, time.perf_counter() - t0


def fft_cross_check(cell, b, h2, eps_r, radius, nseg, freq, z0,
                    tol=1e-5) -> tuple[bool, float]:
    """Dense against FFT S-matrix on a small geometry that has terminals."""
    kw = dict(ncell=6, rows=2, cell=cell, b=b, h2=h2, sep=2, eps_r=eps_r,
              radius=radius, nseg=nseg, freq=freq)
    t0 = time.perf_counter()
    dense = build_model(**kw, horizontal="dense")
    fast = build_model(**kw, horizontal="fft")
    t_build = time.perf_counter() - t0

    pm_d, _, _, _ = _solve(dense, freq, z0, "dense")
    pm_f, solver, t_tab, t_solve = _solve(fast, freq, z0, "fft")
    err = float(np.abs(pm_d.s - pm_f.s).max())
    worst = max(solver.residuals) if solver.residuals else 0.0
    print(f"FFT path cross-check: {fast.block.size} unknowns "
          f"({solver.n_terminal} terminals), assemble {t_build:.1f} s, "
          f"tables+operator {t_tab:.1f} s, 4 solves {t_solve:.1f} s")
    print(f"  max |S_dense - S_fft| = {err:.2e}   "
          f"worst GMRES residual {worst:.1e}")
    ok = err < tol and worst < 1e-9
    print(f"  GATE {'PASS' if ok else 'FAIL'}  (< {tol:g})")
    return ok, err


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ncell", type=int, default=12)
    ap.add_argument("--rows", type=int, default=6,
                    help="6 is the gated resolution; 4 is the recorded near miss")
    ap.add_argument("--sep", type=int, default=4, help="gap in cells")
    ap.add_argument("--cell", type=float, default=0.5e-3)
    ap.add_argument("--b", type=float, default=0.508e-3)
    ap.add_argument("--h2", type=float, default=0.254e-3)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--radius", type=float, default=0.05e-3)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--z0", type=float, default=50.0)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9])
    ap.add_argument("--horizontal", choices=("dense", "fft"), default="dense",
                    help="dense = the reference path; fft = operator + dense "
                         "terminal strip (checked against dense first)")
    args = ap.parse_args(argv)

    width = args.rows * args.cell
    gap = args.sep * args.cell
    length = args.ncell * args.cell
    c, vac = capacitance_matrix(width, args.b, args.h2, gap + width,
                                args.eps_r, n=24)
    print(f"G4: {length * 1e3:.1f} mm long, {args.rows} rows/trace "
          f"({width * 1e3:.2f} mm wide), gap {gap * 1e3:.2f} mm, "
          f"b {args.b * 1e3:.3f} mm, h2 {args.h2 * 1e3:.3f} mm")
    print("  C' / pF/m =", np.array2string(c * 1e12, precision=3))

    ok = True
    if args.horizontal == "fft":
        cross_ok, _ = fft_cross_check(args.cell, args.b, args.h2, args.eps_r,
                                      args.radius, args.nseg, args.freqs[0],
                                      args.z0)
        ok &= cross_ok
        print()

    db = lambda v: 20 * np.log10(max(abs(v), 1e-30))
    for f in args.freqs:
        t0 = time.perf_counter()
        model = build_model(args.ncell, args.rows, args.cell, args.b,
                            args.h2, args.sep, args.eps_r, args.radius,
                            args.nseg, f, horizontal=args.horizontal)
        t_block = time.perf_counter() - t0
        pm, solver, t_tab, t_solve = _solve(model, f, args.z0, args.horizontal)
        block = model.block

        r11, r21, r31, r41 = s_parameters(c, vac, length, [f],
                                          z0=args.z0)[0][1:]
        nex, fex = abs(pm.s[1, 0]), abs(pm.s[3, 0])
        thru = abs(pm.s[2, 0])
        ratio = (abs(r41) / abs(r21)) / (fex / nex)

        line = (f"\nf = {f / 1e9:.2f} GHz   {block.size} unknowns   "
                f"assemble {t_block:.1f} s")
        if solver is not None:
            line += (f" (+ tables {t_tab:.1f} s), "
                     f"4 solves {t_solve:.1f} s   "
                     f"[{solver.n_full}+{solver.n_terminal} h]")
        else:
            line += f", 4 solves {t_solve:.1f} s"
        print(line)
        if solver is not None:
            worst = max(solver.residuals) if solver.residuals else 0.0
            print(f"  GMRES worst residual {worst:.1e}")
            ok &= worst < 1e-9
        print(f"  NEXT   MoM {db(nex):7.2f} dB    2-D {db(r21):7.2f} dB")
        print(f"  FEXT   MoM {db(fex):7.2f} dB    2-D {db(r41):7.2f} dB")
        print(f"  thru   MoM {thru:7.4f}       2-D {abs(r31):7.4f}")
        print(f"  FEXT/NEXT  MoM {db(fex / nex):7.2f} dB   "
              f"2-D {db(abs(r41) / abs(r21)):7.2f} dB")
        print(f"  ratio-of-ratios {ratio:.3f}  ({abs(db(ratio)):.2f} dB)")

        g = (1.0 / DB3) <= ratio <= DB3
        ok &= g
        print(f"  GATE {'PASS' if g else 'FAIL'}  (FEXT/NEXT within 3 dB)")

    print(f"\n{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
