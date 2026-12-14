"""The independent solver must reproduce two exact capacitances before it counts.

`axisym_bem` exists to judge the MoM, so it needs its own oracle first. Both
cases below are exact closed forms for the *same* equation it solves, and they
probe different things:

* a **conducting sphere**, ``C = 4 pi eps0 a`` -- a smooth closed surface, so it
  certifies the ring kernel, the panel integration and the self-term;
* a **zero-thickness disc**, ``C = 8 eps0 a`` -- a flat sheet with an edge, so it
  certifies the thin-sheet treatment that the via/antipad geometry also needs.

Measured with ``per_segment = 1`` and ``n`` panels along the generating curve:

| n | sphere ratio | disc ratio |
|---|---|---|
| 8 | 0.98470 | 0.97834 |
| 16 | 0.99608 | 0.98913 |
| 32 | 0.99901 | 0.99455 |

Both converge from below, as a Galerkin-free collocation BEM should. The
tolerances below are the measured values with headroom, not aspirations.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.axisym_bem import Surface, ring_kernel, solve_capacitance  # noqa: E402
from mom2d.units import EPS0  # noqa: E402

A = 1e-3


def sphere(n: int) -> Surface:
    th = np.linspace(0.0, np.pi, n + 1)
    return Surface(np.c_[A * np.sin(th), A * np.cos(th)], potential=1.0)


def disc(n: int) -> Surface:
    r = np.linspace(0.0, A, n + 1)
    return Surface(np.c_[r, np.zeros_like(r)], potential=1.0)


class Kernel(unittest.TestCase):
    def test_on_axis_limit_is_the_point_charge(self):
        """As rho -> 0 the ring kernel must reduce to q/(4 pi eps0 R)."""
        rp, zp = 2e-3, 0.0
        for z in (0.5e-3, 3e-3):
            g = ring_kernel(0.0, z, rp, zp)
            # per unit density per unit arc length; multiply by the ring's area
            q = 1.0
            sigma = q / (2.0 * np.pi * rp * 1.0)
            v = sigma * g
            self.assertAlmostEqual(float(v / (q / (4 * np.pi * EPS0
                                                    * np.hypot(rp, z)))), 1.0,
                                   places=10)


class Sphere(unittest.TestCase):
    def test_capacitance_converges_to_the_exact_value(self):
        c, _, _ = solve_capacitance([sphere(24)], per_segment=1)
        self.assertLess(abs(c / (4 * np.pi * EPS0 * A) - 1.0), 0.005)

    def test_convergence_is_monotone_from_below(self):
        cs = [solve_capacitance([sphere(n)], per_segment=1)[0]
              for n in (8, 16, 32)]
        self.assertTrue(cs[0] < cs[1] < cs[2])


class Disc(unittest.TestCase):
    def test_capacitance_converges_to_the_exact_value(self):
        """8 eps0 a is the exact capacitance of a zero-thickness disc."""
        c, _, _ = solve_capacitance([disc(32)], per_segment=1)
        self.assertLess(abs(c / (8 * EPS0 * A) - 1.0), 0.01)


class Linear(unittest.TestCase):
    def test_capacitance_is_independent_of_the_applied_potential(self):
        """C = Q/V, so doubling V must double Q and leave C alone.

        The first version of this test asserted ``c2 / c1 == 2`` -- which is
        the opposite of the definition.  The solver normalises by the driven
        potential, so what has to be checked is that the *charge* doubles while
        ``C`` does not move at all.
        """
        base = sphere(16)
        c1, sigma1, panels = solve_capacitance([base], per_segment=1)
        c2, sigma2, _ = solve_capacitance(
            [Surface(base.points, potential=2.0)], per_segment=1)
        self.assertAlmostEqual(c2 / c1, 1.0, places=12)
        mids, lens, owner = panels
        q1 = float(np.sum((sigma1 * 2 * np.pi * mids[:, 0] * lens)[owner == 0]))
        q2 = float(np.sum((sigma2 * 2 * np.pi * mids[:, 0] * lens)[owner == 0]))
        self.assertAlmostEqual(q2 / q1, 2.0, places=10)


if __name__ == "__main__":
    unittest.main()
