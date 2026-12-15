"""ADR 0014 groundwork: tree/loop vertical basis algebra."""

from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.vertical import tree_loop_basis


def test_tree_loop_basis_is_invertible_and_known_for_three_elements():
    b = tree_loop_basis(3, tree_scale=2.0)
    np.testing.assert_allclose(
        b, [[2.0, 1.0, 0.0],
            [2.0, -1.0, 1.0],
            [2.0, 0.0, -1.0]])
    assert abs(np.linalg.det(b)) > 0.0


def test_basis_change_preserves_the_port_result():
    rng = np.random.default_rng(4)
    a = rng.normal(size=(6, 6)) + 1j * rng.normal(size=(6, 6))
    z = a + a.T
    b = tree_loop_basis(6, tree_scale=30.0)
    zt = b.T @ z @ b
    p = np.zeros(6, dtype=complex)
    p[0] = 1.0
    old = 1.0 / np.linalg.solve(z, p)[0]
    new = 1.0 / (p @ b @ np.linalg.solve(zt, b.T @ p))
    assert abs(new - old) / abs(old) < 1e-11


def test_tree_loop_basis_rejects_bad_sizes_and_scales():
    for n in (0, 1):
        with np.testing.assert_raises(ValueError):
            tree_loop_basis(n)
    with np.testing.assert_raises(ValueError):
        tree_loop_basis(3, tree_scale=0.0)
