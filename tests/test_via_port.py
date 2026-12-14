"""Gates for the microstrip-fed via: the strip/via junction and its weld.

The physics being gated is a *shorted* microstrip line.  One via hangs off the
strip's far end and touches the ground, so the current that the feed via pushes
into the strip has to come back through that post.  At low frequency a shorted
line is **inductive**; the same strip with an open end is **capacitive**.  That
sign is a binary statement about whether the junction conducts, and it does not
depend on any closed-form approximation.

Two things had to be built before that statement could even be made:

``ZSegment``
    A tent with the peak anywhere, so a via can carry current at *both*
    terminals.  A plain tent vanishes at both ends, which would make a via that
    is fed at one end and soldered to a strip at the other carry no current at
    either.

*terminal ramps*
    A rooftop always tapers to zero one cell past its peak, so the current at a
    strip's **end edge** is not in the basis at all.  Welding a via to the last
    peak therefore puts a *prescribed* falling half-cell at the junction, and
    the charge it deposits is in series with the loop.  Measured: that reactance
    was -425 ohm at a 0.4 mm cell and *grew* to -577 ohm at 0.05 mm, i.e. a
    discretisation error that diverges instead of converging.  With a ramp whose
    peak sits on the end edge the same loop reads +17 ohm.
"""

from __future__ import annotations

import unittest

import numpy as np

from mom2d.assembly import shape_cells, shape_value
from mom2d.basis import X, RooftopSpace
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.greens.static import StaticImageGreen
from mom2d.stackup import Layer, Stackup
from mom2d.vertical import ZSegment, ZRooftop
from mom2d.via_assembly import assemble_block, assemble_vertical

from mom2d.line import (hammerstad_microstrip, interior_inductance,
                        uniform_mode_inductance)

CELL = 0.4e-3
H = 0.8e-3
RADIUS = 1e-4
NSEG = 8
FREQ = 1.0e9
MU0 = 4.0e-7 * np.pi


def via_chain(cell: float, x_m: float, nseg: int = NSEG):
    """Ramps at both terminals plus interior tents, peak on every node."""
    nodes = np.linspace(0.0, H, nseg + 1)
    return [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, nseg)], z,
                     x_m=x_m, y_m=0.5 * cell, radius_m=RADIUS)
            for k, z in enumerate(nodes)]


def fr4() -> LayeredGreen:
    return LayeredGreen(Stackup((Layer("fr4", H, eps_r=4.4, tan_delta=0.0),)),
                        top="open", bottom="pec", top_eps_r=1.0)


def strip_space(ncell: int, cell: float = CELL, terminals: bool = True):
    """A 1-cell-wide strip from ``x = 0`` to ``ncell * cell``.

    ``terminals`` puts ramps on both end edges so a via can be welded there.
    """
    grid = GridSpec(cell, BBox(0.0, 0.0, ncell * cell, cell))
    cells = CellSet(grid=grid, occupancy={0: np.ones((1, ncell), dtype=bool)})
    edges = ((0, X, 0, 0), (0, X, ncell, 0)) if terminals else ()
    return RooftopSpace(cells, terminals=edges)


def shorted_line(ncell: int, freq: float = FREQ, cell: float = CELL):
    """Feed via at ``x = 0``, shorting via at ``x = ncell * cell``.

    Returns ``(zin, system, solution, space)``; the drive is a one-volt delta
    gap at the feed post's foot, so ``zin`` is the impedance between the
    microstrip and the ground layer.
    """
    space = strip_space(ncell, cell)
    verticals = via_chain(cell, 0.0) + via_chain(cell, ncell * cell)
    terminal = [i for i, u in enumerate(space.unknowns) if u.terminal]
    assert len(terminal) == 2
    block = assemble_block(
        space, verticals, fr4(), freq, layer_z_m={0: 0.0},
        merges={0: terminal[0], NSEG + 1: terminal[1]}, n_z=9)
    feed_old = block.n_horizontal + 2 * NSEG + 1
    x = np.linalg.solve(block.z, block.rhs(vertical={2 * NSEG + 1: 1.0}))
    return 1.0 / x[block.index(feed_old)], block, x, space


class TestZSegment(unittest.TestCase):
    def test_ramp_shapes_and_divergence(self):
        mid = 0.5 * H
        down = ZSegment(0.0, H, 0.0)           # 1 at z = 0
        up = ZSegment(0.0, H, H)               # 1 at z = H
        tent = ZSegment(0.0, H, mid)

        np.testing.assert_allclose(down.shape(np.array([0.0, mid, H])), [1.0, 0.5, 0.0])
        np.testing.assert_allclose(up.shape(np.array([0.0, mid, H])), [0.0, 0.5, 1.0])
        np.testing.assert_allclose(tent.shape(np.array([0.0, mid, H])), [0.0, 1.0, 0.0])

        # same sign convention as ZRooftop: +dJ/dz
        np.testing.assert_allclose(down.divergence(np.array([mid])), [-1.0 / H])
        np.testing.assert_allclose(up.divergence(np.array([mid])), [1.0 / H])
        np.testing.assert_allclose(tent.divergence(np.array([0.0, H])), [2.0 / H, -2.0 / H])

    def test_divergence_integrates_to_the_terminal_current(self):
        # INT q dz = J(hi) - J(lo): -1 for a ramp peaking at the bottom, +1 for
        # one peaking at the top, 0 for a tent.
        from mom2d.vertical import _panel_quad

        for element, want in ((ZSegment(0.0, H, 0.0), -1.0),
                              (ZSegment(0.0, H, H), 1.0),
                              (ZSegment(0.0, H, 0.5 * H), 0.0)):
            z, w = _panel_quad(element.z_bottom_m, element.z_top_m, 8)
            got = float(np.sum(w * element.divergence(z)))
            self.assertAlmostEqual(got, want, delta=1e-12)

    def test_peak_must_lie_between_the_ends(self):
        with self.assertRaises(ValueError):
            ZSegment(0.0, H, 1.1 * H)
        with self.assertRaises(ValueError):
            ZSegment(0.0, H, -0.1 * H)
        with self.assertRaises(ValueError):
            ZSegment(0.0, H, 0.5 * H, radius_m=0.0)

    def test_matches_rooftop_on_the_midpoint(self):
        # ZSegment at the midpoint must be numerically identical to ZRooftop,
        # which is the same basis; that is what lets assemble_vertical take both.
        kernel = lambda z1, z2: (1.0 / np.hypot(RADIUS, z1 - z2),
                                 1.0 / np.hypot(RADIUS, z1 - z2))
        a = ZRooftop(0.0, H, radius_m=RADIUS).self_terms(kernel=kernel, n_panels=16)
        b = ZSegment(0.0, H, 0.5 * H, radius_m=RADIUS).self_terms(kernel=kernel, n_panels=16)
        for x, y in zip(a, b):
            self.assertAlmostEqual(abs(x - y), 0.0, delta=1e-9 * abs(x))


class TestTerminalRamps(unittest.TestCase):
    def test_terminal_adds_one_unknown_per_end(self):
        plain = strip_space(4, terminals=False)
        ramp = strip_space(4, terminals=True)
        self.assertEqual(ramp.n_unknowns, plain.n_unknowns + 2)
        self.assertEqual(sum(1 for u in ramp.unknowns if u.terminal), 2)

    def test_terminal_edge_needs_exactly_one_occupied_side(self):
        grid = GridSpec(CELL, BBox(0.0, 0.0, 4 * CELL, CELL))
        cells = CellSet(grid=grid, occupancy={0: np.ones((1, 4), dtype=bool)})
        # edge 2 is interior: occupied on both sides -> a full rooftop exists
        with self.assertRaises(ValueError):
            RooftopSpace(cells, terminals=((0, X, 2, 0),))
        # edge 0 sits on the outer boundary -> one side only, legal
        RooftopSpace(cells, terminals=((0, X, 0, 0),))

    def test_terminal_support_is_one_cell_and_divergence_has_one_sample(self):
        space = strip_space(4)
        mask = space.cells.occupancy[0]
        for k, u in enumerate(space.unknowns):
            if not u.terminal:
                continue
            self.assertEqual(len(shape_cells(u.axis, u.ix, u.iy, mask)), 1)
            samples = space.divergence(k)
            self.assertEqual(len(samples), 1)
            (cx, cy), q = samples[0]
            self.assertAlmostEqual(abs(q), 1.0 / CELL)
            xs = np.array([(cx + 0.5) * CELL])
            f, d = shape_value(u.axis, u.ix, u.iy, xs, np.array([0.5 * CELL]),
                               space.cells.grid)
            self.assertAlmostEqual(abs(float(f[0]) - 0.5), 0.0, delta=1e-12)
            self.assertAlmostEqual(float(d[0]), q, delta=1e-9 * abs(q))

    def test_strip_end_current_is_zero_without_a_terminal(self):
        # an open end must not carry current: no ramp, so the last rooftop
        # vanishes on the end edge.
        space = strip_space(4, terminals=False)
        u = space.unknowns[-1]
        x_end = 4 * CELL
        f, _ = shape_value(u.axis, u.ix, u.iy, np.array([x_end]),
                           np.array([0.5 * CELL]), space.cells.grid)
        self.assertAlmostEqual(abs(float(f[0])), 0.0, delta=1e-12)


class TestViaAlone(unittest.TestCase):
    """The post by itself must be a short, with its analytic inductance."""

    def test_inductance_with_the_static_kernel(self):
        # Closed-form image kernel: no Sommerfeld table, no shared code.
        eps = 8.8541878128e-12 * 4.4

        def kernel(z1, z2):
            r = np.hypot(RADIUS, z1 - z2)
            ri = np.hypot(RADIUS, 2.0 * H - z1 - z2)
            return (MU0 * (1.0 / (4 * np.pi)) * (1.0 / r + 1.0 / ri),
                    (1.0 / (4 * np.pi * eps)) * (1.0 / r - 1.0 / ri))

        nodes = np.linspace(0.0, H, NSEG + 1)
        chain = [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, NSEG)], z,
                          radius_m=RADIUS) for k, z in enumerate(nodes)]
        z = assemble_vertical(chain, None, FREQ, kernel=lambda rho, z1, z2: kernel(z1, z2))
        rhs = np.zeros(NSEG + 1, dtype=complex)
        rhs[0] = 1.0                       # delta gap at the top terminal
        zin = 1.0 / np.linalg.solve(z, rhs)[0]

        want = 2 * np.pi * FREQ * MU0 * H / (2 * np.pi) * (np.log(2 * H / RADIUS) - 1)
        self.assertGreater(zin.imag, 0.0, "a grounded post is a short, not a capacitor")
        self.assertLess(abs(zin.real), 1e-3 * abs(zin.imag))
        self.assertLess(abs(zin.imag / want - 1.0), 0.5,
                        f"jX={zin.imag:.3f} vs analytic jwL={want:.3f}")

    def test_grounded_post_is_inductive_with_the_layered_kernel(self):
        nodes = np.linspace(0.0, H, NSEG + 1)
        chain = [ZSegment(nodes[max(k - 1, 0)], nodes[min(k + 1, NSEG)], z,
                          radius_m=RADIUS) for k, z in enumerate(nodes)]
        z = assemble_vertical(chain, fr4(), FREQ)
        rhs = np.zeros(NSEG + 1, dtype=complex)
        rhs[0] = 1.0
        zin = 1.0 / np.linalg.solve(z, rhs)[0]
        want = 2 * np.pi * FREQ * MU0 * H / (2 * np.pi) * (np.log(2 * H / RADIUS) - 1)
        self.assertGreater(zin.imag, 0.0)
        self.assertLess(abs(zin.imag / want - 1.0), 0.25)


class TestShortedLine(unittest.TestCase):
    """The gate: a via-terminated line must read inductive."""

    @classmethod
    def setUpClass(cls):
        cls.zin, cls.block, cls.sol, cls.space = shorted_line(5)

    def test_block_is_reciprocal(self):
        # The horizontal block fills (i, j) and (j, i) through *different*
        # quadrature passes, so this is a real reciprocity test, not a
        # tautology.  1e-9 is the assembly's reciprocity residual.
        z = self.block.z
        self.assertLess(np.max(np.abs(z - z.T)) / np.max(np.abs(z)), 1e-7)

    def test_weld_carries_the_same_current(self):
        # Kirchhoff at the junction: the strip's end current and the via's top
        # terminal are the same unknown, so they must come out equal.
        currents = lambda old: self.sol[self.block.index(old)]
        space_index = {u: k for k, u in enumerate(self.space.unknowns)}
        terminals = [space_index[u] for u in self.space.unknowns if u.terminal]
        n_h = self.block.n_horizontal
        for terminal, via_top in zip(terminals, (0, NSEG + 1)):
            self.assertAlmostEqual(abs(currents(terminal) - currents(n_h + via_top)),
                                   0.0, delta=1e-12 * abs(currents(terminal)))
        # and the junction current is not zero, i.e. the weld actually conducts
        self.assertGreater(abs(currents(terminals[0])), 1e-6)

    def test_shorted_line_is_inductive(self):
        self.assertGreater(self.zin.imag, 0.0,
                           f"shorted line must be inductive, got {self.zin}")
        self.assertLess(abs(self.zin.real), 0.2 * abs(self.zin.imag),
                        "PEC + lossless dielectric should be nearly reactive")

    def test_open_line_is_capacitive(self):
        # Same strip, same feed, but the far terminal is not there: the current
        # has nowhere to go, so the input is capacitive.  This is the contrast
        # that makes the sign above meaningful.
        space = strip_space(5, terminals=False)
        block = assemble_block(space, via_chain(CELL, CELL), fr4(), FREQ,
                               layer_z_m={0: 0.0}, merges={0: 0}, n_z=9)
        feed_old = block.n_horizontal + NSEG
        x = np.linalg.solve(block.z, block.rhs(vertical={NSEG: 1.0}))
        zin = 1.0 / x[block.index(feed_old)]
        self.assertLess(zin.imag, 0.0, f"open line must be capacitive, got {zin}")

    def test_reactance_grows_with_length(self):
        # Shorted line: X ~ omega L ~ length.  The fixed via inductance dilutes
        # the ratio, hence the loose lower bound; an open or broken junction
        # would *shrink* with length.
        long_zin, _, _, _ = shorted_line(10)
        self.assertGreater(long_zin.imag, 0.0)
        ratio = long_zin.imag / self.zin.imag
        self.assertGreater(ratio, 1.3, f"X did not grow with length (ratio {ratio:.2f})")
        self.assertLess(ratio, 2.2, f"X grew faster than length (ratio {ratio:.2f})")

    def test_reactance_is_the_sum_of_its_parts(self):
        """The port's reactance is explained by independently measured parts.

        X_port ~ omega * (2 * L_via + L_strip), with L_via from the analytic post
        formula and L_strip from the uniform-mode measurement of the *same*
        2 mm strip (closed-form kernel, no shared assembly with the via block).
        The residual is the junction and the fringing at the posts.

        History: this reactance was first called "a fifth of the quasi-static
        value" against `mu0*h/w` (the wide-strip limit, 5x off at w/h = 0.5), and
        then "a 15-25 % bias" against Hammerstad's L' (an infinite-line quantity
        that a 2.5 h long strip cannot reach).  Both are retracted in ADR 0006;
        the pieces add up.
        """
        omega = 2 * np.pi * FREQ
        l_via = MU0 * H / (2 * np.pi) * (np.log(2 * H / RADIUS) - 1)
        l_strip = uniform_mode_inductance(StaticImageGreen(H, 4.4), CELL, 1,
                                          5 * CELL, FREQ)[0] * 5 * CELL
        predicted = omega * (2 * l_via + l_strip)
        self.assertLess(abs(self.zin.imag / predicted - 1.0), 0.15,
                        f"X={self.zin.imag:.2f} vs parts {predicted:.2f}")


class TestLineInductance(unittest.TestCase):
    """The uniform-mode measurement: no charge to cancel, so no conditioning."""

    def test_uniform_mode_carries_no_charge(self):
        # With a ramp on each end edge the mode's divergence is zero everywhere,
        # so the scalar term must vanish and `u^T Z u` must be purely magnetic.
        # This is what makes the vector term readable at *any* frequency; if the
        # residual ever climbs, the ramps have stopped doing their job and L is
        # being read through a cancellation again.
        _, energy, _ = uniform_mode_inductance(
            fr4(), CELL, 1, 2.0e-3, FREQ)
        self.assertLess(abs(energy.real / energy.imag), 1e-3,
                        f"charge residue {abs(energy.real / energy.imag):.1e}")

    def test_inductance_is_independent_of_the_cell(self):
        # The uniform mode is exactly representable on any x-grid (the hats
        # partition unity), so this checks the assembly, not convergence.  The
        # strip width is held at 0.4 mm by scaling the y-cell count with the cell.
        static = StaticImageGreen(H, 4.4)
        coarse, _, _ = uniform_mode_inductance(static, 0.4e-3, 1, 2.0e-3, FREQ)
        fine, _, _ = uniform_mode_inductance(static, 0.2e-3, 2, 2.0e-3, FREQ)
        self.assertLess(abs(fine / coarse - 1.0), 1e-3)

    def test_interior_inductance_matches_hammerstad(self):
        # Inductance is magnetic, so the dielectric (which enters Gq only) cannot
        # change it: the closed-form image kernel is enough and keeps this fast.
        # The interior slope (L(4 mm) - L(2 mm)) / 2 mm cancels the end effect.
        # Measured 1.014 / 1.015 for w/h = 0.5 / 1.  Above one is the right
        # side: a current held uniform across the width is a constraint, and a
        # constrained current can only read *high*.  Hammerstad itself is good
        # to a few percent, hence the band.
        static = StaticImageGreen(H, 4.4)
        for w_over_h, cell, n_y in ((0.5, 0.4e-3, 1), (1.0, 0.4e-3, 2)):
            got = interior_inductance(static, cell, n_y, FREQ)
            want, _, _ = hammerstad_microstrip(n_y * cell, H, 4.4)
            ratio = got / want
            self.assertGreater(ratio, 0.95,
                               f"w/h={w_over_h}: L' is {ratio:.3f} of Hammerstad")
            self.assertLess(ratio, 1.10,
                            f"w/h={w_over_h}: L' is {ratio:.3f} of Hammerstad "
                            "-- a uniform mode cannot read this far above the "
                            "true line, so the assembly is over-counting")

    def test_short_strip_reads_low_by_the_end_effect(self):
        # The trap, pinned: total inductance over length for a strip 2.5 h long
        # is ~0.82 of the interior slope, because segments further apart than
        # ~h contribute mutual inductance the short strip does not have.  This
        # was once mistaken for a bias in the vector block.
        static = StaticImageGreen(H, 4.4)
        short, _, _ = uniform_mode_inductance(static, CELL, 1, 2.0e-3, FREQ)
        slope = interior_inductance(static, CELL, 1, FREQ)
        self.assertLess(short / slope, 0.90)
        self.assertGreater(short / slope, 0.70)

    def test_wide_strip_stays_below_the_parallel_plate_bound(self):
        # w/h = 4: mu0*h/w is the no-fringing upper bound on L'.
        static = StaticImageGreen(H, 4.4)
        got, _, _ = uniform_mode_inductance(static, 0.4e-3, 8, 2.0e-3, FREQ)
        self.assertLess(got, MU0 * H / (8 * 0.4e-3),
                        "a wide strip cannot exceed the parallel-plate inductance")


if __name__ == "__main__":
    unittest.main()
