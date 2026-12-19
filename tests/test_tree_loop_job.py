"""Tree/loop vertical basis in the reduced block and job solver.

The basis change is an invertible reparameterisation of the existing welded
subspace: ``T_new = T_old @ R`` with ``R`` acting on the reduced vertical
columns.  These tests pin the algebra (vertical rows equal ``B``, welds and
port readouts stay exact), the job-level S-parameter invariance for the dense
and FFT paths, and node merges (several horizontal columns per vertical),
which are pivoted to one coordinate before the tree/loop change.
"""

from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import JobError, build, load_job, run_job  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402
from mom2d.vertical import tree_loop_basis  # noqa: E402
from mom2d.via_assembly import (_merge_transform,  # noqa: E402
                                _tree_loop_transform)


def test_tree_loop_transform_preserves_physical_currents_and_response():
    n_h, n_v = 2, 2
    # h0 welded to v0 with weight 1; h1 independent; v1 unmerged.
    t_old = _merge_transform(n_h, n_v, {0: [(0, 1.0)]})
    t_new = _tree_loop_transform(t_old, n_h, n_v, tree_scale=30.0)
    b = tree_loop_basis(2, tree_scale=30.0)
    dense_old = t_old.toarray()
    dense_new = t_new.toarray()
    cols = [int(np.flatnonzero(dense_old[n_h + v])[0])
            for v in range(n_v)]
    np.testing.assert_allclose(dense_new[n_h:, :][:, cols], b)
    # The welded horizontal row follows the same physical current as v0.
    np.testing.assert_allclose(dense_new[0], dense_new[n_h])
    # Random Hermitian matrix: physical currents and a port response agree.
    rng = np.random.default_rng(11)
    a = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
    z = a + a.conj().T
    e = np.zeros(4, dtype=complex)
    e[0] = 1.0
    e[n_h] = 0.7
    x_old = np.linalg.solve(dense_old.T @ z @ dense_old,
                            dense_old.T @ e)
    x_new = np.linalg.solve(dense_new.T @ z @ dense_new,
                            dense_new.T @ e)
    np.testing.assert_allclose(dense_old @ x_old, dense_new @ x_new,
                               rtol=1e-12, atol=1e-12)
    assert abs((e @ dense_old @ x_old) - (e @ dense_new @ x_new)) < 1e-11


def test_tree_loop_transform_groups_weights_and_validation():
    # Weighted weld: horizontal row is (1/w) * vertical row, so physical
    # continuity I_v = w I_h holds in the new coordinates.
    t_old = _merge_transform(2, 2, {0: [(0, 2.0)]})
    t_new = _tree_loop_transform(t_old, 2, 2, tree_scale=1.0)
    d = t_new.toarray()
    old_dense = t_old.toarray()
    b = tree_loop_basis(2, tree_scale=1.0)
    cols = [int(np.flatnonzero(old_dense[2 + v])[0]) for v in range(2)]
    np.testing.assert_allclose(d[2:, :][:, cols], b)
    np.testing.assert_allclose(d[0], d[2] / 2.0)

    # A single-element group is refused: tree/loop needs at least two.
    t_one = _merge_transform(0, 1, {})
    with pytest.raises(ValueError):
        _tree_loop_transform(t_one, 0, 1, tree_scale=1.0)

    # Two groups: block diagonal tree/loop basis over 4 vertical elements.
    t4 = _merge_transform(0, 4, {})
    grouped = _tree_loop_transform(
        t4, 0, 4, vertical_groups=[[0, 1], [2, 3]], tree_scale=10.0)
    want = np.zeros((4, 4))
    want[:2, :2] = tree_loop_basis(2, tree_scale=10.0)
    want[2:, 2:] = tree_loop_basis(2, tree_scale=10.0)
    np.testing.assert_allclose(grouped.toarray(), want)

    for bad_groups in ([[0, 1]], [[0, 1], [1, 2], [3]],
                       [[0, 1], [2, 3], [3, 3]]):
        with pytest.raises(ValueError):
            _tree_loop_transform(t4, 0, 4, vertical_groups=bad_groups)
    for bad_scale in (0.0, -1.0, np.inf, np.nan):
        with pytest.raises(ValueError):
            _tree_loop_transform(t4, 0, 4, tree_scale=bad_scale)


def test_tree_loop_transform_pivots_node_merges_exactly():
    # A node merge (two nonzeros in the vertical row, e.g. the neutral
    # split-edge weld w = +1 / -1) is pivoted to one coordinate first
    # (_pivot_node_columns); the result must be the same Galerkin problem.
    n_h, n_v = 3, 2
    for weights in ([(0, 1.0), (1, -1.0)], [(0, 1.0), (1, 1.0)],
                    [(0, 2.0), (1, 0.5)]):
        t_old = _merge_transform(n_h, n_v, {0: weights})
        t_new = _tree_loop_transform(t_old, n_h, n_v, tree_scale=30.0)
        dense_old, dense_new = t_old.toarray(), t_new.toarray()
        # vertical rows are exactly the tree/loop basis on two columns
        vrows = dense_new[n_h:, :]
        assert np.count_nonzero(np.abs(vrows).sum(axis=0) > 1e-14) == 2
        rng = np.random.default_rng(7)
        n_old = n_h + n_v
        a = rng.normal(size=(n_old, n_old)) + 1j * rng.normal(size=(n_old, n_old))
        z = a + a.T + 3.0 * n_old * np.eye(n_old)
        e = rng.normal(size=n_old) + 0j
        x_old = np.linalg.solve(dense_old.T @ z @ dense_old, dense_old.T @ e)
        x_new = np.linalg.solve(dense_new.T @ z @ dense_new, dense_new.T @ e)
        np.testing.assert_allclose(dense_old @ x_old, dense_new @ x_new,
                                   rtol=1e-11, atol=1e-12)
    # two verticals may not share one node column
    with pytest.raises(ValueError):
        _merge_transform(3, 2, {0: [(0, 1.0), (1, 1.0)],
                                1: [(1, 1.0), (2, 1.0)]})


def _base_job(two_layer: bool):
    layers = ([{"h_mm": 0.4, "eps_r": 4.4, "tan_d": 0.0},
               {"h_mm": 0.4, "eps_r": 2.2, "tan_d": 0.0}]
              if two_layer else
              [{"h_mm": 0.8, "eps_r": 4.4, "tan_d": 0.0}])
    return {
        "version": 1,
        "stackup": {"layers": layers, "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.0,
                          "x1_mm": 6.0, "y1_mm": 2.0}]},
        "vias": [{"layer": 0, "x_mm": 3.0, "y_mm": 1.5, "r_mm": 0.1}],
        "ports": [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 6.0,
             "y_mm": 1.5},
        ],
        "sweep": {"f_hz": [1.0e9]},
        # Default via weld (auto = charge-neutral split-edge node); the
        # tree/loop basis pivots node welds to one column (2026-12-19).
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 5, "nseg": 2,
                   "direct_max": 0, "toeplitz_direct": "off"},
    }


def _run_config(job, horizontal, basis):
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        job = copy.deepcopy(job)
        job["solver"]["horizontal"] = horizontal
        job["solver"]["vertical_basis"] = basis
        path = d / "job.json"
        path.write_text(json.dumps(job), encoding="utf-8")
        out = d / "out.s2p"
        report = run_job(path, out=out)
        _, s, _ = read_touchstone_file(str(out))
    return report, s[0]


def test_tree_loop_job_two_epsilon_fft_invariance():
    base = _base_job(two_layer=True)
    rep_tent, s_tent = _run_config(base, "fft", "tent")
    rep_tree, s_tree = _run_config(base, "fft", "tree_loop")
    assert rep_tree["vertical_basis"] == "tree_loop"
    assert rep_tree["tree_loop_scale"] == 30.0
    assert rep_tent["vertical_basis"] == "tent"
    assert rep_tent["tree_loop_scale"] is None
    assert rep_tree["residual"][0] < 1e-6
    assert rep_tree["reciprocity"] < 1e-9
    assert max(rep_tree["column_power"]) <= 1.02
    np.testing.assert_allclose(s_tree, s_tent, rtol=1e-8, atol=1e-9)


def test_tree_loop_job_dense_path_matches_fft():
    base = _base_job(two_layer=False)
    rep_dense, s_dense = _run_config(base, "dense", "tree_loop")
    rep_fft, s_fft = _run_config(base, "fft", "tree_loop")
    assert rep_dense["vertical_basis"] == "tree_loop"
    assert rep_fft["vertical_basis"] == "tree_loop"
    np.testing.assert_allclose(s_dense, s_fft, rtol=1e-8, atol=1e-9)


def test_job_rejects_bad_tree_loop_options_and_node_merge():
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        base = _base_job(two_layer=False)
        for key, value in (("vertical_basis", "loop_only"),
                           ("tree_loop_scale", 0.0),
                           ("tree_loop_scale", -5.0),
                           ("tree_loop_scale", "fast")):
            raw = copy.deepcopy(base)
            raw["solver"][key] = value
            p = d / "bad.json"
            p.write_text(json.dumps(raw), encoding="utf-8")
            with pytest.raises(JobError):
                build(load_job(p), freq_hz=1.0e9)



def test_tree_loop_accepts_node_welds_and_matches_tent():
    # Node welds (the neutral split-edge interior weld, and the legacy
    # two-row cell node that used to be refused) are pivoted to one column;
    # tree/loop and tent must give the same S-matrix.
    for weld, rows in (("auto", (1.0, 2.0)), ("legacy", (0.5, 2.5))):
        base = _base_job(two_layer=True)
        base["solver"]["via_weld"] = weld
        base["copper"]["0"][0]["y0_mm"], base["copper"]["0"][0]["y1_mm"] = rows
        rep_tent, s_tent = _run_config(base, "dense", "tent")
        rep_tree, s_tree = _run_config(base, "dense", "tree_loop")
        assert rep_tree["vertical_basis"] == "tree_loop"
        assert rep_tree["weld_charge_max"] == (0.0 if weld == "auto" else 1.0)
        np.testing.assert_allclose(s_tree, s_tent, rtol=1e-10, atol=1e-12)
