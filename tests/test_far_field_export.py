"""Far-field export (``run --far-field``): operators, NPZ format, job wiring.

The slow structure checks live in ``tools/check_far_field_export.py``
(``validation/gate6/far_field_export.json``); these are the fast gates.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from mom2d.cli import build_parser, main as cli_main  # noqa: E402
from mom2d.far_field_export import (FarFieldData, angle_grid,  # noqa: E402
                                    balance_check, balance_check_kind,
                                    collect_far_field, far_field_summary,
                                    far_field_unavailable, load_far_field,
                                    save_far_field)
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.job import run_job  # noqa: E402
from mom2d.postprocess import vertical_far_field  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.vertical import ZSegment  # noqa: E402

import check_far_field_export as tool  # noqa: E402


def test_angle_grid_and_validation():
    th, ph = angle_grid(5.0, 5.0)
    assert th[0] == 0.0 and th[-1] == 90.0 and len(th) == 19
    assert ph[0] == 0.0 and len(ph) == 72 and ph[-1] == 355.0
    for bad in ((7.0, 5.0), (5.0, 7.0), (0.0, 5.0), (5.0, -1.0)):
        with pytest.raises(ValueError):
            angle_grid(*bad)


def test_vertical_far_field_matches_image_theory():
    rows = tool.vertical_image(3e9)
    assert all(r["rel_err"] < 1e-9 for r in rows)


def test_slab_field_satisfies_normal_d_continuity():
    rows = tool.slab_continuity(3e9)
    assert all(r["rel_err"] < 1e-9 for r in rows)


def test_vertical_far_field_scope():
    two = LayeredGreen(Stackup((Layer("a", 1e-3, eps_r=2.0),
                                Layer("b", 1e-3, eps_r=3.0))),
                       top="open", bottom="pec")
    el = [ZSegment(0.0, 1e-3, 0.5e-3)]
    with pytest.raises(NotImplementedError):
        vertical_far_field(el, [1.0], 1e9, 0.3, 0.0, two)
    one = LayeredGreen(Stackup((Layer("a", 1e-3, eps_r=2.0),)),
                       top="open", bottom="pec")
    with pytest.raises(ValueError):
        vertical_far_field(el, [1.0], 1e9, 2.0, 0.0, one)
    with pytest.raises(ValueError):
        vertical_far_field(el, [1.0, 2.0], 1e9, 0.3, 0.0, one)
    E = vertical_far_field([], [], 1e9, 0.3, 0.0, one)
    assert np.all(E == 0.0)


def test_balance_check_kinds():
    assert balance_check_kind({"lossless": True, "no_surface_wave": True}) == "exact"
    assert balance_check_kind({"lossless": True}) == "upper_bound"
    assert balance_check_kind({"lossless": False}) == "none"
    assert balance_check("exact", 1.03) == "pass"
    assert balance_check("exact", 0.66) == "fail"
    assert balance_check("exact", float("nan")) == "fail"
    assert balance_check("upper_bound", 0.4) == "pass"
    assert balance_check("upper_bound", 1.2) == "fail"
    assert balance_check("none", 3.0) == "not_checked"


def _payload(f, scale=1.0):
    th, ph = angle_grid(30.0, 90.0)
    shape = (2, len(th), len(ph))
    return {"available": True, "freq_hz": f, "ports": ("P1", "P2"),
            "z0": 50.0, "eta_ohm": 376.73, "theta_deg": th, "phi_deg": ph,
            "e_theta": np.full(shape, scale * (1 + 1j)),
            "e_phi": np.full(shape, scale * 0.5j),
            "p_rad_w": np.array([1e-4, 2e-4]) * scale,
            "p_avail_w": np.array([2.5e-3, 2.5e-3]),
            "p_accepted_w": np.array([1e-4, 2.5e-4]),
            "e_max_v_per_m": np.array([0.1, 0.2]), "d_max": np.array([3.0, 4.0]),
            "d_max_theta_deg": np.array([0.0, 30.0]),
            "d_max_phi_deg": np.array([0.0, 90.0]),
            "bottom": "pec", "lossless": True, "no_surface_wave": True,
            "n_vertical": 3}


def test_npz_round_trip_and_summary(tmp_path):
    data = collect_far_field([1e9, 2e9], [_payload(1e9), _payload(2e9, 2.0)],
                             spec={"theta_step_deg": 30.0, "phi_step_deg": 90.0})
    assert data.available and data.e_theta.shape == (2, 2, 4, 4)
    out = save_far_field(tmp_path / "ff.npz", data)
    back = load_far_field(out)
    np.testing.assert_allclose(back.e_theta, data.e_theta)
    np.testing.assert_allclose(back.p_rad_w, data.p_rad_w)
    s = far_field_summary(back)
    assert s["format"] == "mom2d.farfield.v1" and s["distance_m"] == 1.0
    assert s["balance_check_kind"] == "exact"
    first = s["results"][0]
    assert first["balance"] == pytest.approx(1.0)
    assert first["balance_check"] == "pass"
    assert s["results"][1]["balance_check"] == "fail"      # 0.8
    assert s["balance_validated"] is False
    assert first["d_max_dbi"] == pytest.approx(10 * np.log10(3.0))
    json.dumps(s)


def test_unavailable_round_trip(tmp_path):
    data = collect_far_field([1e9], [far_field_unavailable(1e9, ("P1",), "nope")])
    assert not data.available and data.reason == "nope"
    back = load_far_field(save_far_field(tmp_path / "u.npz", data))
    assert not back.available and back.reason == "nope"
    assert back.ports == ("P1",)


def test_cli_flags_parse():
    args = build_parser().parse_args(
        ["run", "job.json", "--far-field", "ff.npz",
         "--far-field-theta-step", "10", "--far-field-phi-step", "15"])
    assert args.far_field == "ff.npz"
    assert args.far_field_theta_step == 10.0 and args.far_field_phi_step == 15.0


def _write_job(tmp, ports, copper, vias, extra=None):
    job = {"version": 1,
           "stackup": {"layers": [{"h_mm": 1.0, "eps_r": 1.0, "tan_d": 0.0}],
                       "top": "open", "bottom": "pec"},
           "grid": {"cell_mm": 1.0, "margin_mm": 1.0},
           "copper": {"0": copper}, "vias": vias, "ports": ports,
           "sweep": {"f_hz": [3e9]},
           "solver": {"z0": 50.0, "n_z": 7, "order": 2, "nseg": 2,
                      "horizontal": "dense"}}
    job.update(extra or {})
    p = pathlib.Path(tmp) / "job.json"
    p.write_text(json.dumps(job), encoding="utf-8")
    return p


def test_job_line_ports_are_refused(tmp_path):
    p = _write_job(tmp_path,
                   [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0, "y_mm": 1.5},
                    {"name": "P2", "type": "line", "layer": 0, "x_mm": 6, "y_mm": 1.5}],
                   [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3}], [])
    rep = run_job(p, out=tmp_path / "o.s2p", workers=1,
                  far_field_path=tmp_path / "ff.npz")
    ff = rep["far_field"]
    assert ff["available"] is False and "line" in ff["reason"]
    assert load_far_field(tmp_path / "ff.npz").available is False


def test_job_via_port_export_and_balance_fields(tmp_path):
    p = _write_job(tmp_path, [{"name": "P1", "type": "via", "via": 0}],
                   [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 8, "y1_mm": 3}],
                   [{"layer": 0, "x_mm": 1.5, "y_mm": 1.5, "r_mm": 0.2}])
    rep = run_job(p, out=tmp_path / "o.s1p", workers=1,
                  far_field_path=tmp_path / "ff.npz",
                  far_field_theta_step_deg=15.0, far_field_phi_step_deg=30.0)
    ff = rep["far_field"]
    assert ff["available"] is True, ff["reason"]
    assert ff["n_vertical"] > 0 and ff["balance_check_kind"] == "exact"
    row = ff["results"][0]
    assert row["p_rad_w"] > 0.0 and np.isfinite(row["balance"])
    assert row["balance_check"] in ("pass", "fail")
    data = load_far_field(tmp_path / "ff.npz")
    assert data.e_theta.shape == (1, 1, 7, 12)
    # a vertical-dominated stub radiates mostly E_theta
    assert np.max(np.abs(data.e_theta)) > np.max(np.abs(data.e_phi))


def _edge_via_s11(tmp_path, name, x_mm):
    from mom2d.sparams import read_touchstone
    d = tmp_path / name
    d.mkdir()
    p = _write_job(d, [{"name": "P1", "type": "via", "via": 0}],
                   [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 8, "y1_mm": 3}],
                   [{"layer": 0, "x_mm": x_mm, "y_mm": 1.5, "r_mm": 0.2}])
    rep = run_job(p, out=d / "o.s1p", workers=1,
                  far_field_path=d / "ff.npz", far_field_theta_step_deg=15.0,
                  far_field_phi_step_deg=30.0)
    _, s, _ = read_touchstone(str(d / "o.s1p"))
    return rep, np.asarray(s)[:, 0, 0]


def test_edge_via_welds_are_charge_neutral_and_mirror_symmetric(tmp_path):
    """ADR 0016 in the job path: a strip-end via weld must be neutral.

    The old fixed weight +1 gave q = -2 at the left end and q = 0 at the
    right end, so two mirror-image stubs read different ``Zin`` and the
    left one failed the far-field energy balance.
    """
    left, s_left = _edge_via_s11(tmp_path, "left", 0.0)
    right, s_right = _edge_via_s11(tmp_path, "right", 8.0)
    assert left["weld_charge_max"] == pytest.approx(0.0, abs=1e-9)
    assert right["weld_charge_max"] == pytest.approx(0.0, abs=1e-9)
    np.testing.assert_allclose(s_left, s_right, rtol=1e-9, atol=1e-12)
    for rep in (left, right):
        ff = rep["far_field"]
        assert ff["weld_neutral"] is True
        assert ff["balance_check_kind"] == "exact"
        assert ff["balance_validated"] is True, ff["results"]


def _interior(tmp_path, name, x_mm, weld=None, extra_solver=None):
    from mom2d.sparams import read_touchstone
    d = tmp_path / name
    d.mkdir()
    p = _write_job(d, [{"name": "P1", "type": "via", "via": 0}],
                   [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 8, "y1_mm": 3}],
                   [{"layer": 0, "x_mm": x_mm, "y_mm": 1.5, "r_mm": 0.2}])
    if weld is not None or extra_solver:
        job = json.loads(p.read_text(encoding="utf-8"))
        if weld is not None:
            job["solver"]["via_weld"] = weld
        job["solver"].update(extra_solver or {})
        p.write_text(json.dumps(job), encoding="utf-8")
    rep = run_job(p, out=d / "o.s1p", workers=1,
                  far_field_path=d / "ff.npz",
                  far_field_theta_step_deg=15.0, far_field_phi_step_deg=30.0)
    _, s, _ = read_touchstone(str(d / "o.s1p"))
    return rep, np.asarray(s)[:, 0, 0]


def test_interior_via_default_weld_is_neutral_and_closes_balance(tmp_path):
    """ADR 0016 for interior vias: split-edge half-ramps, neutral weights."""
    rep, s_left = _interior(tmp_path, "l", 1.5)
    assert rep["via_weld"] == "auto" and rep["via_weld_legacy"] == []
    assert rep["weld_charge_max"] == pytest.approx(0.0, abs=1e-9)
    # cell-centred via (1.5 mm, cell 1 mm) moves to the edge towards the centre
    assert rep["via_positions_mm"][0] == [2.0, 1.5]
    ff = rep["far_field"]
    assert ff["weld_neutral"] is True and ff["balance_validated"] is True, \
        ff["results"]
    rep_r, s_right = _interior(tmp_path, "r", 6.5)
    assert rep_r["via_positions_mm"][0] == [6.0, 1.5]
    np.testing.assert_allclose(s_left, s_right, rtol=1e-9, atol=1e-12)


def test_interior_via_legacy_weld_is_reported(tmp_path):
    rep, _ = _interior(tmp_path, "legacy", 1.5, weld="legacy")
    assert rep["via_weld"] == "legacy"
    assert rep["weld_charge_max"] == pytest.approx(1.0)
    assert rep["far_field"]["weld_neutral"] is False


def test_via_weld_option_validation(tmp_path):
    from mom2d.job import JobError
    with pytest.raises(JobError):
        _interior(tmp_path, "bad", 1.5, weld="sideways")
    with pytest.raises(JobError):
        _interior(tmp_path, "tl", 1.5, weld="neutral",
                  extra_solver={"vertical_basis": "tree_loop"})
    # tree/loop needs one-to-one welds; an interior via is a node merge in
    # both weld modes and stays refused (as it was before via_weld existed)
    with pytest.raises(JobError):
        _interior(tmp_path, "tl_auto", 1.5,
                  extra_solver={"vertical_basis": "tree_loop"})


def test_far_field_refuses_cache_and_adaptive(tmp_path):
    p = _write_job(tmp_path, [{"name": "P1", "type": "via", "via": 0}],
                   [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 8, "y1_mm": 3}],
                   [{"layer": 0, "x_mm": 1.5, "y_mm": 1.5, "r_mm": 0.2}])
    with pytest.raises(ValueError):
        run_job(p, far_field_path=tmp_path / "ff.npz", cache=tmp_path / "c")
    rc = cli_main(["run", str(p), "--adaptive", "--far-field",
                   str(tmp_path / "ff.npz"), "--quiet"])
    assert rc == 2
