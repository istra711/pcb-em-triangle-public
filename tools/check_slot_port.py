"""Which slot port has the Babinet form — and why Babinet cannot validate it.

Babinet: `Z_slot * Z_dipole = eta0^2 / 4`, so `Z_slot` must fall as `1/Z_dipole`.
Three candidate readouts are compared across lengths:

* (a) fix `E` at the feed, equation `2 Z_M M = b`, read the current `c^T M`;
* (b) fix the magnetic current `c`, equation `Z_M M = c`, read the voltage `b^T M`;
* (c) as (b) with the two-sided factor 2.

Measured 2026-10-31, free space, 5 GHz, the dipole geometry, `Z_M = Z_E/eta0^2`:

    n    Z_dip   Babinet      (a)  (a)/Bab      (b)  (b)/Bab      (c)  (c)/Bab
    20   24.62    30.45     0.0003   0.000   121.79    4.000    60.90    2.000
    24   42.34   162.36     0.0006   0.000   649.45    4.000   324.72    2.000
    28   71.59   495.11     0.0010   0.000  1980.42    4.000   990.21    2.000
    30   93.19   315.28     0.0013   0.000  1261.10    4.000   630.55    2.000
    32  121.82   188.81     0.0017   0.000   755.24    4.000   377.62    2.000

(b) has the right *form* and a **constant** ratio of exactly 4. But the constant
is 4 at every length *because* `Z_M = Z_E/eta0^2` is the same operator and
`b = c`, so the match is an algebraic identity, not a measurement. **This is the
point of the tool**: it shows that a free-space slot built on the dual matrix
cannot be validated by Babinet, and that the real test must be in a layered
medium where duality is not an identity.

Exit status is 0 when (b) is proportional to `1/Z_dipole` with a constant ratio
(which it is); the constant itself is not asserted, because asserting 4 would
be asserting the bookkeeping.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop

CELL = 1e-3
F = 5e9
ETA0 = 376.730313668


def matrices(n_cells: int, cell: float = CELL, f_hz: float = F):
    grid = GridSpec(cell, BBox(0.0, 0.0, n_cells * cell, cell))
    cells = rasterize([rect(0, 0, n_cells * cell, cell)], grid)
    space = RooftopSpace(cells)
    spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, cell, cell), axis=0, z0_ohm=50.0)
    k = find_rooftop(space, 0, 0.5 * n_cells * cell, 0.5 * cell, axis=0)
    port = DeltaGapPort(spec, k)
    sol = solve_ports(space, FreeSpaceGreen(), [port], f_hz, layer_z_m={0: 0.0})
    z_e = sol.assembly.z
    b = port.excitation(space)
    c = np.zeros_like(b)
    c[k] = cell
    z_dip = 1.0 / (c @ np.linalg.solve(z_e, b))
    return z_e, b, c, z_dip


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lengths", type=int, nargs="+", default=[20, 24, 28, 30, 32])
    ap.add_argument("--cell", type=float, default=CELL)
    ap.add_argument("--freq", type=float, default=F)
    args = ap.parse_args(argv)

    print(f"free space, f = {args.freq/1e9:.2f} GHz, cell = {args.cell*1e3:.2f} mm")
    print(f"{'n':>4} {'Z_dip':>9} {'Babinet':>10} {'(a)':>12} {'(a)/Bab':>8} "
          f"{'(b)':>12} {'(b)/Bab':>8} {'(c)':>12} {'(c)/Bab':>8}")

    ratios_b = []
    for n in args.lengths:
        z_e, b, c, z_dip = matrices(n, args.cell, args.freq)
        z_m = z_e / ETA0 ** 2
        bab = ETA0 ** 2 / (4 * z_dip)
        m_a = np.linalg.solve(2 * z_m, b)
        z_a = 1.0 / (c @ m_a)
        m_b = np.linalg.solve(z_m, c)
        z_b = b @ m_b
        m_c = np.linalg.solve(2 * z_m, c)
        z_c = b @ m_c
        ratios_b.append(z_b.real / bab.real)
        print(f"{n:4d} {z_dip.real:9.2f} {bab.real:10.2f} {z_a.real:12.4f} "
              f"{z_a.real/bab.real:8.3f} {z_b.real:12.2f} {z_b.real/bab.real:8.3f} "
              f"{z_c.real:12.2f} {z_c.real/bab.real:8.3f}")

    spread = (max(ratios_b) - min(ratios_b)) / abs(np.mean(ratios_b))
    print(f"\n(b)/Babinet spread over the lengths: {spread * 100:.2e} %")
    print("(b) has the right form; the constant is the bookkeeping, and the")
    print("identity is algebraic because Z_M = Z_E/eta0^2. Babinet cannot")
    print("validate a free-space slot built on the dual matrix -- the layered")
    print("case is where the test becomes real.")
    ok = spread < 1e-6 and all(r > 0.0 for r in ratios_b)
    print(f"\n{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
