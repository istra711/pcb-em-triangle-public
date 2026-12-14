"""The optional adaptive frequency sweep: gates and edge cases."""

from __future__ import annotations

import unittest

import numpy as np

from mom2d.sweep import (FrequencyPlan, SweepResult, adaptive_sweep,
                         barycentric_weights, expand_sweep,
                         rational_interpolate)


def _smooth(f):
    x = f / 1e9
    a = 0.15 * np.exp(-2j * np.pi * 0.11 * x)
    b = 0.96 * np.exp(-2j * np.pi * 0.13 * x)
    return np.array([[a, b], [b, a]], dtype=complex), 1e-12


def _lorentz(f):
    x = f / 1e9
    r = 0.9 - 0.85 / (1.0 + 2j * 20.0 * (x - 3.0) / 3.0)
    return np.array([[r, 0.05], [0.05, r]], dtype=complex), 1e-12


def _interp(freqs, s, fd):
    out = np.empty((fd.size,) + s.shape[1:], dtype=complex)
    for k in range(s.shape[1]):
        for l in range(s.shape[2]):
            out[:, k, l] = (np.interp(fd, freqs, s[:, k, l].real)
                            + 1j * np.interp(fd, freqs, s[:, k, l].imag))
    return out


class AdaptiveSweep(unittest.TestCase):
    def test_smooth_adaptive_matches_dense(self):
        plan = FrequencyPlan(1e9, 5e9, n_coarse=5, tol=2e-3, q_max=100.0,
                             seed_hz=(1e9, 2e9, 3e9, 4e9, 5e9), max_points=81)
        res = adaptive_sweep(plan, _smooth)
        self.assertTrue(res.converged)
        self.assertLess(res.n_solves, 81)
        fd = np.linspace(1e9, 5e9, 801)
        want = np.array([_smooth(f)[0] for f in fd])
        err = float(np.max(np.abs(_interp(res.freqs_hz, res.s, fd) - want)))
        self.assertLess(err, 2.0 * plan.tol + 1e-6, f"dense error {err:.2e}")

    def test_lorentzian_is_resolved_without_the_guard(self):
        plan = FrequencyPlan(1e9, 5e9, n_coarse=4, tol=2e-3, q_max=1e9,
                             seed_hz=(1e9, 2e9, 4e9, 5e9), max_points=201)
        res = adaptive_sweep(plan, _lorentz)
        self.assertTrue(res.converged)
        fd = np.linspace(1e9, 5e9, 1601)
        want = np.array([_lorentz(f)[0] for f in fd])
        err = float(np.max(np.abs(_interp(res.freqs_hz, res.s, fd) - want)))
        self.assertLess(err, 4.0 * plan.tol, f"dense error {err:.2e}")

    def test_q_guard_adds_linear_points(self):
        base = FrequencyPlan(1e9, 5e9, n_coarse=4, tol=1e-2, q_max=1e9,
                             seed_hz=(1e9, 2e9, 4e9, 5e9), max_points=401)
        guarded = FrequencyPlan(1e9, 5e9, n_coarse=4, tol=1e-2, q_max=2.0,
                                seed_hz=(1e9, 2e9, 4e9, 5e9), max_points=401)
        a = adaptive_sweep(base, _lorentz)
        b = adaptive_sweep(guarded, _lorentz)
        self.assertGreater(b.n_solves, a.n_solves)

    def test_max_points_stops_and_reports_not_converged(self):
        plan = FrequencyPlan(1e9, 5e9, n_coarse=3, tol=1e-9, q_max=100.0,
                             seed_hz=(1e9, 3e9, 5e9), max_points=5)
        res = adaptive_sweep(plan, _lorentz)
        self.assertLessEqual(res.n_solves, 5)
        self.assertFalse(res.converged)

    def test_rational_interpolation_is_exact_at_nodes(self):
        freqs = np.array([1e9, 1.7e9, 2.9e9, 4.1e9, 5e9])
        values = np.array([_smooth(f)[0] for f in freqs])
        got = rational_interpolate(freqs, values, freqs)
        np.testing.assert_allclose(got, values, rtol=0, atol=1e-12)
        w = barycentric_weights(freqs)
        self.assertEqual(w.shape, freqs.shape)
        self.assertTrue(np.all(np.isfinite(w)))

    def test_rational_sweep_matches_dense_smooth(self):
        plan = FrequencyPlan(1e9, 5e9, n_coarse=5, tol=2e-3, q_max=100.0,
                             seed_hz=(1e9, 2e9, 3e9, 4e9, 5e9), max_points=81)
        res = adaptive_sweep(plan, _smooth, method="rational")
        self.assertTrue(res.converged)
        self.assertEqual(res.method, "rational")
        fd = np.linspace(1e9, 5e9, 801)
        want = np.array([_smooth(f)[0] for f in fd])
        err = float(np.max(np.abs(res.evaluate(fd) - want)))
        self.assertLess(err, 2.0 * plan.tol + 1e-6, f"dense error {err:.2e}")

    def test_rational_sweep_resolves_lorentzian(self):
        plan = FrequencyPlan(1e9, 5e9, n_coarse=4, tol=2e-3, q_max=1e9,
                             seed_hz=(1e9, 2e9, 4e9, 5e9), max_points=201)
        res = adaptive_sweep(plan, _lorentz, method="rational")
        self.assertTrue(res.converged)
        fd = np.linspace(1e9, 5e9, 1601)
        want = np.array([_lorentz(f)[0] for f in fd])
        err = float(np.max(np.abs(res.evaluate(fd) - want)))
        self.assertLess(err, 4.0 * plan.tol, f"dense error {err:.2e}")

    def test_rational_is_available_from_a_result(self):
        res = SweepResult(freqs_hz=np.array([1e9, 2e9, 3e9]),
                          s=np.array([_smooth(f)[0] for f in (1e9, 2e9, 3e9)]),
                          method="rational")
        got = res.evaluate(np.array([1.5e9]))
        want = rational_interpolate(res.freqs_hz, res.s, [1.5e9])
        np.testing.assert_allclose(got, want, rtol=0, atol=1e-12)

    def test_stagnation_stops_on_a_noise_floor(self):
        # A solver whose error never falls below a floor must stop rather than
        # burn every allowed solve.  The pattern is deterministic, not random.
        def noisy(f):
            # A deterministic, discontinuous "solver" response: no amount of
            # midpoint refinement can interpolate it below the tolerance.
            k = (hash(round(float(f), 3)) & 0xFFFF) / 65535.0
            s = np.array([[k - 0.5, 0.99], [0.99, k - 0.5]], dtype=complex)
            return s, 1e-12

        plan = FrequencyPlan(1e9, 5e9, n_coarse=3, tol=1e-6, q_max=1e9,
                             seed_hz=(1e9, 3e9, 5e9), max_points=201)
        res = adaptive_sweep(plan, noisy)
        self.assertFalse(res.converged)
        self.assertEqual(res.stop_reason, "stagnation")
        self.assertLess(res.n_solves, 201)

    def test_seed_and_plan_validation(self):
        with self.assertRaises(ValueError):
            FrequencyPlan(1e9, 1e9)
        with self.assertRaises(ValueError):
            FrequencyPlan(1e9, 5e9, seed_hz=(1e9,))
        with self.assertRaises(ValueError):
            FrequencyPlan(1e9, 5e9, seed_hz=(0.5e9, 2e9))
        with self.assertRaises(ValueError):
            FrequencyPlan(1e9, 5e9, tol=0.0)
        with self.assertRaises(ValueError):
            FrequencyPlan(1e9, 5e9, max_points=1)

    def test_solve_many_batches_are_used(self):
        seen = []

        def solve_many(fs):
            seen.append(list(fs))
            return [_smooth(f) for f in fs]

        plan = FrequencyPlan(1e9, 5e9, n_coarse=3, tol=1e-2, q_max=100.0,
                             seed_hz=(1e9, 3e9, 5e9), max_points=41)
        res = adaptive_sweep(plan, solve_many=solve_many)
        self.assertTrue(res.converged)
        self.assertGreaterEqual(len(seen), 2)
        self.assertEqual(res.n_solves, sum(len(x) for x in seen))


class ExpandSweep(unittest.TestCase):
    def test_linear_range_includes_both_ends(self):
        got = expand_sweep({"start_hz": 1e9, "stop_hz": 2e9, "points": 3})
        self.assertEqual(got, [1e9, 1.5e9, 2e9])

    def test_log_range_matches_geomspace(self):
        got = expand_sweep({"start_hz": 1e9, "stop_hz": 4e9,
                            "points": 3, "spacing": "log"})
        np.testing.assert_allclose(got, [1e9, 2e9, 4e9], rtol=1e-12)

    def test_explicit_list_wins(self):
        got = expand_sweep({"f_hz": [1e9, 3e9],
                            "start_hz": 1e9, "stop_hz": 2e9, "points": 3})
        self.assertEqual(got, [1e9, 3e9])

    def test_bad_ranges_are_refused(self):
        for spec in (
            {},
            {"start_hz": 1e9, "stop_hz": 2e9},
            {"start_hz": 0.0, "stop_hz": 2e9, "points": 3},
            {"start_hz": 2e9, "stop_hz": 2e9, "points": 3},
            {"start_hz": 1e9, "stop_hz": 2e9, "points": 1},
            {"start_hz": 1e9, "stop_hz": 2e9, "points": 3,
             "spacing": "cubic"},
        ):
            with self.assertRaises(ValueError):
                expand_sweep(spec)


if __name__ == "__main__":
    unittest.main()
