"""The annulus aperture with both orientations, and the coupled passivity check.

The antipad is a circular hole, and the symmetry result from `coupling_block`
says an x-only basis cannot see its axisymmetric coupling. So the aperture is
rasterised as an annulus and carries **both** x- and y-directed rooftops, and a
via is coupled through it.

Environment: a homogeneous medium. This checks the *geometry, the two-orientation
coupling and the coupled system's passivity*; the two-substrate environment and
the transition are separate steps.

Gate: the coupled system is passive -- the input resistance is non-negative and
`|S11| <= 1` -- and the aperture radiated power is non-negative.

    $env:PYTHONPATH='src'
    python tools/check_annulus.py
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.aperture import assemble_aperture
from mom2d.aperture_coupling import coupled_matrix, coupled_solve, coupling_block
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup
from mom2d.via_assembly import assemble_vertical
from mom2d.vertical import ZSegment


def annulus_space(cell, r_in, r_out, pad=1):
    """Aperture cells whose centre lies in ``r_in < r < r_out``."""
    n = int(np.ceil(2 * (r_out + pad * cell) / cell))
    cx = cy = 0.5 * n * cell
    grid = GridSpec(cell, BBox(0.0, 0.0, n * cell, n * cell))
    mask = np.zeros((n, n), dtype=bool)
    for iy in range(n):
        for ix in range(n):
            x = (ix + 0.5) * cell
            y = (iy + 0.5) * cell
            r = np.hypot(x - cx, y - cy)
            mask[iy, ix] = r_in < r < r_out
    cells = CellSet(grid=grid, occupancy={0: mask})
    return RooftopSpace(cells), (cx, cy), n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cell", type=float, default=0.25e-3)
    ap.add_argument("--r-in", type=float, default=0.25e-3)
    ap.add_argument("--r-out", type=float, default=0.625e-3)
    ap.add_argument("--freq", type=float, default=5e9)
    ap.add_argument("--nseg", type=int, default=2)
    ap.add_argument("--radius", type=float, default=0.1e-3)
    ap.add_argument("--order", type=int, default=3)
    args = ap.parse_args(argv)

    # The real antipad environment: 0.512 mm stripline substrate over the bottom
    # ground, with the microstrip substrate (0.254 mm) approximated as the top
    # half-space. NOT 5 mm of air: that thick free-space case has a different
    # vertical-matrix behaviour (ADR 0008).
    green = LayeredGreen(Stackup((Layer("stripline", 0.512e-3, eps_r=3.66),)),
                         top="open", bottom="pec", top_eps_r=3.66)
    green.prepare_vertical(args.freq, n_z=21, radius_m=args.radius)
    space, (cx, cy), n = annulus_space(args.cell, args.r_in, args.r_out)

    z_m = assemble_aperture(space, [green], args.freq)

    h = 0.5e-3
    nodes = np.linspace(0.0, h, args.nseg + 1)
    elements = [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, args.nseg)], z,
                         x_m=cx, y_m=cy, radius_m=args.radius)
                for k, z in enumerate(nodes)]
    z_v = assemble_vertical(elements, green, args.freq, n_panels=4)
    c = coupling_block(space, (cx, cy), elements, green, args.freq, order=args.order)

    b_v = np.zeros(len(elements), dtype=complex)
    b_v[-1] = 1.0                       # delta gap at the via's far end
    m, j = coupled_solve(z_m, c, z_v, b_v)
    i_in = j[-1]
    z_in = 1.0 / i_in
    p_ap = 0.5 * np.real(np.conj(m) @ z_m @ m)

    z = coupled_matrix(z_m, c, z_v)
    from mom2d.aperture_coupling import equilibrate
    z_eq, _, _ = equilibrate(z, np.zeros(z.shape[0], dtype=complex))
    cond = float(np.linalg.cond(z))
    cond_eq = float(np.linalg.cond(z_eq))
    w_v = np.linalg.eigvalsh(0.5 * (z_v + z_v.conj().T))
    w_m = np.linalg.eigvalsh(0.5 * (z_m + z_m.conj().T))

    print(f"annulus r {args.r_in*1e3:.2f}-{args.r_out*1e3:.2f} mm, "
          f"{space.n_unknowns} aperture unknowns ({n}x{n} grid), "
          f"via {len(elements)} segments")
    print(f"Z_in = {z_in.real:+.3f} {z_in.imag:+.3f}j ohm")
    print(f"aperture radiated power = {p_ap:+.4e}")
    print(f"cond(Z) = {cond:.3e}   equilibrated: {cond_eq:.3e}")
    print(f"Hermitian eigenvalues: Z_M [{w_m.min():+.2e}, {w_m.max():+.2e}], "
          f"Z_V [{w_v.min():+.2e}, {w_v.max():+.2e}]")
    print("A lossless block must have a non-negative Hermitian part; a large "
          "negative Z_V eigenvalue is the passivity failure, not the coupling.")
    # The Hermitian part is the radiation term and must be >= 0 analytically; a
    # residual is quadrature error, so it is judged *relative* to the matrix
    # scale. 0.1 % of |Z| separates the thin-substrate case (residual ~0.1 ohm of
    # 2.2 kohm) from the thick free-space one (residual -60 ohm).
    tol_v = 1e-3 * float(np.abs(z_v).max())
    tol_m = 1e-3 * float(np.abs(z_m).max())
    ok = (z_in.real >= -1e-9 and p_ap >= -1e-12
          and w_v.min() >= -tol_v and w_m.min() >= -tol_m)
    print(f"\npassivity tolerance: {tol_v:.3e} (Z_V), {tol_m:.3e} (Z_M)")
    print(f"passive (Re Z_in >= 0, P >= 0, Hermitian parts >= -tol): "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
