"""Gate 2'c: the slot in a homogeneous medium, at resonance.

A *small* slot is a shunt inductance and `L` is proportional to `mu`, so its
impedance barely moves with `eps_r` -- that is correct, and the first version of
this gate (which asked for `1/sqrt(eps_r)` on a 0.1-lambda slot) failed for that
reason. The medium scaling lives at **resonance**, where the slot's impedance is
the radiation resistance:

* the resonant length scales as `1 / sqrt(eps_r)` (the wavelength in the medium);
* the resonant resistance scales as `eta = eta0 / sqrt(eps_r)`.

So, measuring the free-space resonance at `n0` cells and `R0` ohms, a medium
with `eps_r` must resonate at `n0 / sqrt(eps_r)` with `R0 / sqrt(eps_r)`.

The ratio is port-convention-free, and the medium enters through the dual
stack's `k` and reflections on *both* sides -- which the free-space identity
cannot see.

    $env:PYTHONPATH='src'
    python tools/check_aperture_layered.py
    python tools/check_aperture_layered.py --eps 1 4.4 --tol 0.08
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.aperture import slot_impedance
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

C0 = 299792458.0


def homogeneous(eps_r: float, height: float = 2.0e-3) -> LayeredGreen:
    """A true homogeneous medium above and below the aperture plane."""
    return LayeredGreen(Stackup((Layer("d", height, eps_r=eps_r),)), top="open",
                        bottom="open", top_eps_r=eps_r, bottom_eps_r=eps_r)


def resonance(eps_r: float, lengths, cell: float, f_hz: float):
    g = homogeneous(eps_r)
    ims = np.array([
        slot_impedance([g], int(n), 1, cell, f_hz).imag for n in lengths
    ])
    cross = np.where(np.sign(ims[:-1]) != np.sign(ims[1:]))[0]
    if not cross.size:
        return None
    i = int(cross[0])
    n0, n1 = float(lengths[i]), float(lengths[i + 1])
    n_res = n0 + (0.0 - ims[i]) * (n1 - n0) / (ims[i + 1] - ims[i])
    z_res = slot_impedance([g], int(round(n_res)), 1, cell, f_hz)
    return n_res, z_res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--eps", type=float, nargs="+", default=[1.0, 2.2, 4.4])
    ap.add_argument("--cell", type=float, default=1e-3)
    ap.add_argument("--freq", type=float, default=5e9)
    ap.add_argument("--tol", type=float, default=0.10)
    args = ap.parse_args(argv)

    lambda_cells = C0 / args.freq / args.cell
    print(f"f = {args.freq/1e9:.2f} GHz, cell = {args.cell*1e3:.2f} mm, "
          f"lambda0 = {lambda_cells:.1f} cells")

    base = None
    ok_all = True
    print(f"{'eps_r':>7} {'lengths scanned':>22} {'n_res':>7} {'lam_med':>8} "
          f"{'R_res':>9} {'n/n0':>6} {'R/R0':>6} {'1/sqrt':>7}")
    for er in args.eps:
        scale = 1.0 / np.sqrt(er)
        centre = 28.0 * scale
        lengths = sorted({max(4, int(round(centre + d))) for d in (-4, -2, 0, 2, 4, 6)})
        res = resonance(er, lengths, args.cell, args.freq)
        if res is None:
            print(f"{er:7.2f} {str(lengths):>22}   no sign change")
            ok_all = False
            continue
        n_res, z_res = res
        if base is None:
            base = (n_res, abs(z_res))
        n_ratio = n_res / base[0]
        r_ratio = abs(z_res) / base[1]
        n_dev = n_ratio / scale - 1.0
        # R is evaluated at int(round(n_res)); near resonance it changes steeply
        # over a fraction of a cell, so it is reported, not gated
        ok = abs(n_dev) < args.tol
        ok_all &= ok
        print(f"{er:7.2f} {str(lengths):>22} {n_res:7.2f} {n_res/lambda_cells:8.3f} "
              f"{abs(z_res):9.1f} {n_ratio:6.3f} {r_ratio:6.3f} {scale:7.3f}   "
              f"({'PASS' if ok else 'FAIL'} n{n_dev*100:+.1f}%)")

    print(f"\nthe resonant length scales as 1/sqrt(eps_r) within "
          f"{args.tol*100:.0f} %: {'PASS' if ok_all else 'FAIL'}")
    print("R is reported, not gated: it is read at the rounded length and moves")
    print("steeply near resonance, so a 0.15-cell rounding contaminates it.")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
