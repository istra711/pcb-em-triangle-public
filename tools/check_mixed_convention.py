"""Reproducible check for the ADR 0003 convention.

    python tools/check_mixed_convention.py

Two candidate signs for a mixed kernel were on the table:

    A:  transfer(r_TM)  - transfer(r_TE)
    B:  transfer(-r_TM) - transfer(r_TE)

Only one can be right, and the medium decides without an oracle: in a
homogeneous layer over a PEC there is no interface at which TM and TE can
differ, so ``r_TM == r_TE`` and a *difference* kernel must vanish identically.
Any candidate that does not is measuring the image sign, not the interface.

Exit code 1 if the symmetry is violated beyond round-off.
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402

F_HZ = 1.0e8
T = 2.0e-3
S = (0.5, 1.5, 3.0, 10.0, 100.0)


def measure(name: str, green: LayeredGreen):
    t0 = float(green._thickness()[0])
    k0 = float(abs(complex(np.squeeze(green._k0(F_HZ)))))
    rows = []
    for s in S:
        kr = np.array([k0 * s], dtype=complex)
        kz = complex(np.squeeze(green._kz(k0, kr)))
        r1t = complex(np.squeeze(green.plane_reflections("te", kr, F_HZ, 0.0)[0]))
        rwt = complex(np.squeeze(green.plane_reflections("te", kr, F_HZ, t0)[1]))
        r1m = complex(np.squeeze(green.plane_reflections("tm", kr, F_HZ, 0.0)[0]))
        rwm = complex(np.squeeze(green.plane_reflections("tm", kr, F_HZ, t0)[1]))
        z, zp = t0 - 0.5e-3, t0 - 1.2e-3
        te = green._transfer(r1t, rwt, kz, t0, z, zp)
        a = abs(green._transfer(r1m, rwm, kz, t0, z, zp) - te)
        b = abs(green._transfer(-r1m, -rwm, kz, t0, z, zp) - te)
        rows.append((s, a, b, abs(te)))
    print(f"\n{name}")
    print(f"  {'k/k0':>7}  {'|A| = |tm-te|':>14}  {'|B| = |-tm-te|':>15}  {'|te|':>10}")
    for s, a, b, te in rows:
        print(f"  {s:7.1f}  {a:14.3e}  {b:15.4e}  {te:10.3e}")
    return rows


def main() -> int:
    hom = LayeredGreen(Stackup((Layer("air", T, eps_r=1.0, tan_delta=0.0),)),
                       top="open", bottom="pec", top_eps_r=1.0)
    fr4 = LayeredGreen(Stackup((Layer("fr4", T, eps_r=4.4, tan_delta=0.02),)),
                       top="open", bottom="pec", top_eps_r=1.0)

    homo = measure("homogeneous air / PEC  (r_TM == r_TE: A must be 0)", hom)
    strat = measure("air / FR4 / PEC  (interface present: A must be nonzero)", fr4)

    worst_a = max(r[1] for r in homo)
    best_b = min(r[2] for r in homo)
    scale = max(r[3] for r in homo)
    ok_a = worst_a < 1e-12 * scale
    ok_b = best_b > 1e-3
    ok_strat = max(r[1] for r in strat) > 1e-7

    print(f"\nhomogeneous: max |A| = {worst_a:.2e}  (threshold {1e-12 * scale:.1e})")
    print(f"homogeneous: min |B| = {best_b:.2e}  (must be O(1))")
    print(f"stratified:  max |A| = {max(r[1] for r in strat):.2e}  (must be nonzero)")

    if ok_a and ok_b and ok_strat:
        print("\nPASS  convention A:  transfer(r_TM) - transfer(r_TE)")
        return 0
    print("\nFAIL  the symmetry that fixes the convention does not hold")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
