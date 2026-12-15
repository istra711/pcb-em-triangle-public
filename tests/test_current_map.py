"""Surface-current maps, NPZ round trip, plotting, job export and GUI helpers."""

from __future__ import annotations

import json
import pathlib
import sys
import types

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import X, RooftopSpace  # noqa: E402
from mom2d.cli import build_parser  # noqa: E402
from mom2d.current_map import (CurrentMaps, SurfaceCurrentMap,  # noqa: E402
                               load_current_maps, old_currents_from_solution,
                               save_current_csv, save_current_maps,
                               save_vertical_currents_csv,
                               surface_current_density, vertical_current_map)
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.gui.currents import (current_info, current_map_at,  # noqa: E402
                                export_current_csv, frequency_choices,
                                layer_choices, load_current_file,
                                port_choices, via_markers)
from mom2d.job import build, load_job, run_job  # noqa: E402
from mom2d.multiport import s_matrix  # noqa: E402
from mom2d.plot import (current_plot_values, mask_outline_segments,  # noqa: E402
                        plot_surface_current)


def _strip_space():
    cell = 1.0e-3
    grid = GridSpec(cell, BBox(0.0, 0.0, 3.0 * cell, cell))
    mask = np.ones((1, 3), dtype=bool)
    return RooftopSpace(CellSet(grid=grid, occupancy={0: mask}),
                        terminals=((0, X, 0, 0), (0, X, 3, 0))), cell


def test_surface_current_density_centres_and_terminal_covers():
    space, cell = _strip_space()
    # Full rooftops at ix=0,1, then left terminal (-1) and right terminal (+1).
    cur = np.array([1.0 + 0j, 2.0 + 0j, 3.0 + 0j, 4.0 + 0j])
    cmap = surface_current_density(space, cur, layer=0)
    assert cmap.layer == 0 and cmap.cell_m == pytest.approx(cell)
    assert cmap.jx.shape == (1, 3)
    np.testing.assert_allclose(cmap.jx[0], [2.0, 1.5, 3.0])
    np.testing.assert_allclose(cmap.jy, 0.0)
    np.testing.assert_allclose(cmap.x_mm, [0.5, 1.5, 2.5])
    np.testing.assert_allclose(cmap.y_mm, [0.5])
    assert cmap.extent_mm == (0.0, 0.0, 3.0, 1.0)
    np.testing.assert_allclose(cmap.magnitude[0], [2.0, 1.5, 3.0])
    assert cmap.peak() == (3.0, 2.5, 0.5)
    with pytest.raises(ValueError):
        surface_current_density(space, np.ones(2))
    with pytest.raises(ValueError):
        surface_current_density(space, cur, layer=1)
    with pytest.raises(TypeError):
        surface_current_density(object(), cur)


def test_old_currents_conversion_scales_horizontal_only():
    block = types.SimpleNamespace(
        n_horizontal=2, n_vertical=1,
        currents=lambda x: np.array([2.0, -4.0, 0.5], dtype=complex))
    coeff, vertical = old_currents_from_solution(block, np.zeros(3), 1e-3)
    np.testing.assert_allclose(coeff, [2000.0, -4000.0])
    np.testing.assert_allclose(vertical, [0.5])


def test_vertical_current_map_geometry_and_current():
    elements = [
        types.SimpleNamespace(x_m=0.001, y_m=0.002, z_bottom_m=0.0,
                              z_top_m=0.001, z_peak_m=0.0, radius_m=1e-4),
        types.SimpleNamespace(x_m=0.001, y_m=0.002, z_bottom_m=0.0,
                              z_top_m=0.002, z_peak_m=0.001, radius_m=1e-4),
    ]
    vmap = vertical_current_map(elements, np.array([1.0j, 2.0 + 0j]))
    np.testing.assert_allclose(vmap.x_m, [0.001, 0.001])
    np.testing.assert_allclose(vmap.z_peak_m, [0.0, 0.001])
    np.testing.assert_allclose(vmap.magnitude, [1.0, 2.0])
    assert vmap.peak == pytest.approx(2.0)
    with pytest.raises(ValueError):
        vertical_current_map(elements, np.array([1.0]))


def _sample_maps():
    ny, nx = 2, 3
    mask = np.array([[False, True, True], [False, True, True]])
    jx = np.zeros((ny, nx), dtype=complex)
    jy = np.zeros((ny, nx), dtype=complex)
    jx[1, 1] = 2.0 + 0j
    jy[1, 1] = 0.0 + 1.0j
    jx[0, 2] = 1.0j
    jy[1, 2] = 0.5 + 0j
    return mask, jx, jy


def test_current_maps_npz_roundtrip_getters_and_unavailable(tmp_path):
    mask, jx, jy = _sample_maps()
    ny, nx = mask.shape
    jx_all = np.zeros((2, 2, 1, ny, nx), dtype=complex)
    jy_all = np.zeros_like(jx_all)
    jx_all[0, 0, 0] = jx
    jy_all[0, 0, 0] = jy
    jx_all[1, 1, 0] = 2.0 * jx
    jy_all[1, 1, 0] = 2.0 * jy
    via_cur = np.zeros((2, 2, 2), dtype=complex)
    via_cur[0, 0] = [1.0 + 0j, 0.5j]
    via_cur[1, 1] = [2.0 + 0j, 1.0j]
    data = CurrentMaps(
        freqs_hz=np.array([1.0e9, 2.0e9]), ports=("P1", "P2"),
        layers=np.array([0], dtype=int), cell_m=1e-3,
        extent_m=(0.0, 0.0, 3e-3, 2e-3), available=True,
        mask=mask[None, ...], jx=jx_all, jy=jy_all,
        via_x_m=np.array([1.5e-3, 1.5e-3]),
        via_y_m=np.array([1.0e-3, 1.0e-3]),
        via_z_bottom_m=np.array([0.0, 0.0]),
        via_z_top_m=np.array([1e-3, 2e-3]),
        via_z_peak_m=np.array([0.0, 1e-3]),
        via_radius_m=np.array([1e-4, 1e-4]),
        via_current=via_cur, source="unit")
    out = save_current_maps(tmp_path / "maps.npz", data)
    got = load_current_maps(out)
    assert got.available and got.n_freq == 2 and got.n_port == 2
    assert got.n_layer == 1 and got.n_via == 2
    assert got.ports == ("P1", "P2") and list(got.layers) == [0]
    assert got.source == "unit"
    assert got.port_index("P2") == 1 and got.port_index(1) == 1
    assert got.layer_index(0) == 0
    assert got.frequency_index(1.9e9) == 1
    cmap = got.get_map(0, 0, 0)
    np.testing.assert_allclose(cmap.jx, jx)
    np.testing.assert_allclose(cmap.jy, jy)
    np.testing.assert_array_equal(cmap.mask, mask)
    np.testing.assert_allclose(got.get_vertical(0, 0).magnitude, [1.0, 0.5])
    with pytest.raises(ValueError):
        got.get_map(0, 0, layer=2)
    with pytest.raises(IndexError):
        got.get_map(2, 0, 0)

    missing = CurrentMaps(
        freqs_hz=np.array([1e9]), ports=("P1",), layers=np.zeros(0, int),
        cell_m=0.0, extent_m=(0.0, 0.0, 0.0, 0.0), available=False,
        reason="triangle backend")
    got2 = load_current_maps(save_current_maps(tmp_path / "none.npz", missing))
    assert not got2.available and got2.reason == "triangle backend"
    with pytest.raises(ValueError):
        got2.get_map(0, 0)
    with pytest.raises((OSError, ValueError)):
        load_current_maps(tmp_path / "missing.npz")


def test_current_plot_values_outline_png_and_csv(tmp_path):
    mask, jx, jy = _sample_maps()
    cmap = SurfaceCurrentMap(0, 1e-3, (0.0, 0.0, 3e-3, 2e-3), mask, jx, jy)
    mag = cmap.magnitude
    top = float(np.max(mag[mask]))
    db, label_db = current_plot_values(cmap, "db", floor_db=-40.0)
    assert "dB" in label_db
    assert np.max(db[mask]) == pytest.approx(0.0)
    lin, label_lin = current_plot_values(cmap, "linear")
    np.testing.assert_allclose(lin[mask], mag[mask])
    assert "A/m" in label_lin
    phase, label_phase = current_plot_values(cmap, "phase")
    assert "deg" in label_phase
    # Dominant x component at (1,1) is real -> 0 deg.
    assert phase[1, 1] == pytest.approx(0.0)
    assert db[0, 0] == 0.0  # outside copper
    with pytest.raises(ValueError):
        current_plot_values(cmap, "unknown")
    segs = mask_outline_segments(mask, cmap.extent_mm)
    assert segs.ndim == 3 and segs.shape[1:] == (2, 2) and len(segs) == 8
    for mode in ("db", "linear", "phase"):
        png = tmp_path / f"map_{mode}.png"
        out = plot_surface_current(cmap, png, mode=mode, vectors=True,
                                   ports=[("P1", 0.0, 1.0)],
                                   vias=[(1.5, 1.0, 0.2)])
        assert pathlib.Path(out).is_file()
        assert png.stat().st_size > 1000
    csv = save_current_csv(tmp_path / "map.csv", cmap)
    lines = csv.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1 + 2 * 3
    assert lines[0].startswith("x_mm,y_mm,copper,jx_re_A_per_m")
    vcsv = save_vertical_currents_csv(
        tmp_path / "via.csv",
        vertical_current_map([types.SimpleNamespace(
            x_m=0.0, y_m=0.0, z_bottom_m=0.0, z_top_m=1e-3,
            z_peak_m=0.5e-3, radius_m=1e-4)], np.array([2.0j])))
    assert len(vcsv.read_text(encoding="utf-8").splitlines()) == 2


def _small_job():
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 0.8, "eps_r": 4.4, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.0,
                          "x1_mm": 6.0, "y1_mm": 2.0}]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": 1.5},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": 6.0,
             "y_mm": 1.5},
        ],
        "sweep": {"f_hz": [1.0e9]},
        "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 5, "nseg": 2,
                   "direct_max": 0, "toeplitz_direct": "off"},
    }


def test_job_run_writes_currents_npz_matching_direct_density(tmp_path):
    job = _small_job()
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    cur_path = tmp_path / "out.currents.npz"
    report = run_job(path, out=tmp_path / "out.s2p",
                     report_path=tmp_path / "report.json",
                     workers=1, currents_path=cur_path)
    assert report["currents"]["available"] is True
    assert report["currents"]["ports"] == ["P1", "P2"]
    assert cur_path.is_file()
    data = load_current_maps(cur_path)
    assert data.available and data.n_freq == 1 and data.n_port == 2
    assert data.ports == ("P1", "P2") and list(data.layers) == [0]
    assert data.jx.shape == (1, 2, 1, 6, 12)
    assert data.via_current.shape == (1, 2, 0)
    # Direct recomputation from the same job block matches the saved slice.
    model = build(load_job(path), freq_hz=1.0e9)
    pm = s_matrix(model.block, model.ports, z0=50.0, freq_hz=1.0e9)
    coeff, _ = old_currents_from_solution(model.block, pm.x[0],
                                          model.grid.cell_m)
    direct = surface_current_density(model.space, coeff, layer=0)
    saved = data.get_map(0, 0, 0)
    np.testing.assert_allclose(saved.jx, direct.jx, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(saved.jy, direct.jy, rtol=1e-12, atol=1e-12)
    assert float(np.max(saved.magnitude)) > 0.0
    assert build_parser().parse_args(
        ["run", "job.json", "--currents", "x.npz"]).currents == "x.npz"


def test_job_current_export_unavailable_is_recorded(tmp_path):
    # A triangle job has no rooftop current map; the exporter writes metadata
    # with available=false and a clear reason rather than failing the run.
    job = _small_job()
    job["solver"] = {"z0": 50.0, "mesh": "triangle", "horizontal": "dense",
                     "triangle_max_edge_mm": 1.0, "direct_max": 0}
    job["ports"] = [post for post in job["ports"] if post["name"] == "P1"]
    path = tmp_path / "tri.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    cur_path = tmp_path / "tri.currents.npz"
    report = run_job(path, out=tmp_path / "tri.s1p", workers=1,
                     currents_path=cur_path)
    assert report["currents"]["available"] is False
    data = load_current_maps(cur_path)
    assert data.available is False and "triangle" in data.reason


def test_gui_currents_helpers_and_csv_bundle(tmp_path):
    mask, jx, jy = _sample_maps()
    ny, nx = mask.shape
    data = CurrentMaps(
        freqs_hz=np.array([1e9, 2e9]), ports=("P1", "P1"),
        layers=np.array([0, 1], dtype=int), cell_m=1e-3,
        extent_m=(0.0, 0.0, 3e-3, 2e-3), available=True,
        mask=np.stack([mask, mask]),
        jx=np.broadcast_to(jx, (2, 2, 2, ny, nx)).copy(),
        jy=np.broadcast_to(jy, (2, 2, 2, ny, nx)).copy(),
        via_x_m=np.array([1.5e-3, 1.5e-3, 2.0e-3]),
        via_y_m=np.array([1.0e-3, 1.0e-3, 0.5e-3]),
        via_z_bottom_m=np.zeros(3), via_z_top_m=np.ones(3),
        via_z_peak_m=np.zeros(3), via_radius_m=np.full(3, 1e-4),
        via_current=np.ones((2, 2, 3), dtype=complex))
    path = save_current_maps(tmp_path / "gui.npz", data)
    loaded = load_current_file(path)
    assert port_choices(loaded) == ["P1 #1", "P1 #2"]
    assert frequency_choices(loaded) == ["1 GHz", "2 GHz"]
    assert layer_choices(loaded) == ["0", "1"]
    cmap = current_map_at(loaded, 1, 0, 1)
    assert cmap.layer == 1
    info = current_info(loaded, 1, 0, 1)
    assert "2 GHz" in info and "max |J|" in info and "max via |I|" in info
    markers = via_markers(loaded, 0, 0)
    assert len(markers) == 2
    assert markers[0][:2] == (1.5, 1.0)
    csv_path, via_path = export_current_csv(
        tmp_path / "slice.csv", loaded, 1, 0, 1)
    assert csv_path.is_file() and via_path is not None and via_path.is_file()


def test_gui_project_roundtrips_currents_path(tmp_path):
    from mom2d.gui.state import PortSpec, Project, RectSpec
    p = Project()
    p.cell_mm = 0.5
    p.rects = [RectSpec(0, 0.0, 0.0, 3.0, 1.5)]
    p.ports = [PortSpec("P1", "line", 0, 0.0, 0.75)]
    p.gui = {"currents": "out.currents.npz", "current_mode": "phase",
             "current_vectors": False}
    path = tmp_path / "job.json"
    p.save_job(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["gui"]["currents"] == "out.currents.npz"
    q = Project.load_job(path)
    assert q.gui["currents"] == "out.currents.npz"
    assert q.gui["current_mode"] == "phase"
    assert q.gui["current_vectors"] is False
