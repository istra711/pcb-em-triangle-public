"""Reproducible check: vertical tent self-term quadrature and tabulation.

    python tools/check_vertical_selftest.py

Two questions, kept separate here because the old version of this script
conflated them (it compared the table against the analytic kernel **at the same
nodes**, which cannot detect a quadrature error):

1. Does the quadrature converge?  Global Gauss does not: it creeps as nodes are
   added.  Panels of size ~a do.
2. Does the table reproduce the converged integral?

The vertical element is a cylinder of radius a (ADR 0005); at a = 0 the
self-term diverges.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import MU0, LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.units import EPS0
from mom2d.vertical import ZRooftop

F_HZ = 1e6
H = 2e-3
A = 1e-4


def static_kernel(z1, z2):
    u = np.abs(z1 - z2)
    im = 2.0 * H - z1 - z2
    return (MU0 / (4 * np.pi) * (1 / np.hypot(A, u) + 1 / np.hypot(A, im)),
            1 / (4 * np.pi * EPS0) * (1 / np.hypot(A, u) - 1 / np.hypot(A, im)))


def main() -> None:
    roof = ZRooftop(0.0, H, radius_m=A)
    ref_c, ref_s = roof.self_terms(kernel=static_kernel, n_panels=32)
    print(f"converged (32 panels): ivec={ref_c.real:.10e} isca={ref_s.real:.10e}")

    print("\n--- panel subdivision (static kernel) ---")
    for m in (1, 2, 4, 8, 16, 32):
        c, s = roof.self_terms(kernel=static_kernel, n_panels=m)
        print(f"m={m:3d}  divec={abs(c / ref_c - 1):.2e}  disca={abs(s / ref_s - 1):.2e}")

    print("\n--- global Gauss creep (for the record) ---")
    xg, wg = np.polynomial.legendre.leggauss(200)
    for n in (40, 60, 200):
        x, w = np.polynomial.legendre.leggauss(n)
        z = 0.5 * H * (x + 1.0)
        ww = 0.5 * H * w
        j = roof.shape(z)
        q = roof.divergence(z)
        ga, gq = static_kernel(z[:, None], z[None, :])
        w2 = ww[:, None] * ww[None, :]
        c = np.sum(w2 * ga * (j[:, None] * j[None, :]))
        s = np.sum(w2 * gq * (q[:, None] * q[None, :]))
        print(f"n={n:3d}  divec={abs(c / ref_c - 1):.2e}  disca={abs(s / ref_s - 1):.2e}")

    print("\n--- table vs converged integral ---")
    green = LayeredGreen(
        Stackup((Layer("air", H, eps_r=1.0, tan_delta=0.0),)),
        top="open", bottom="pec", top_eps_r=1.0)
    green.prepare_vertical(F_HZ, n_z=41, radius_m=A)
    c, s = roof.self_terms(green, F_HZ)
    err_c = abs(c / ref_c - 1)
    err_s = abs(s / ref_s - 1)
    print(f"table ivec rel {err_c:.2e}   isca rel {err_s:.2e}")
    print("RESULT:", "PASS" if max(err_c, err_s) < 1e-3 else "FAIL")


if __name__ == "__main__":
    main()
