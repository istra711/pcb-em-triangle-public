"""Port/open-end calibration for the graded three-line filter.

The 5 GHz filter residual is a ~6-7 degree phase gap.  A straight 2.54 mm line
with the same graded mesh and the same line ports isolates the port
discontinuity from the filter's four open ends.  The script compares the line
with a 0.3175 mm raster, fits a shunt capacitance or a series inductance at
each port, and then applies the best model to the graded filter's 5 GHz
S-matrix.  The fit uses the line only; the filter is a check, not a fit target.

Run after the graded filter runner has produced its S-matrix.  The line raster
is generated here; the filter references are the existing
``raster_0p2117_5g.s2p`` and ``raster.s2p`` files.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import shift_reference_planes      # noqa: E402
from mom2d.greens.layered import LayeredGreen         # noqa: E402
from mom2d.multiport import Port, s_matrix            # noqa: E402
from mom2d.rwg import RWGSpace                        # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from mom2d.stackup import Layer, Stackup              # noqa: E402
from mom2d.tri_assembly import assemble_triangle      # noqa: E402
from mom2d.tri_meshgen import graded_rectangle_mesh   # noqa: E402
from mom2d.job import run_job                         # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "filter_coupled3"
FREQS = (1e9, 3e9, 5e9, 7e9)
LENGTH_MM = 15.875
WIDTH_MM = 2.54
COARSE_MM = 0.635
X_FINE_MM = 0.15
X_WIDTH_MM = 0.4
Y_FINE_MM = 0.15
Y_WIDTH_MM = 0.3
DELAY_PS = 0.362
TRACES = ((6.35, 8.89), (9.525, 12.065), (12.7, 15.24))


def _green():
    return LayeredGreen(
        Stackup((Layer("d0", 1.651e-3, eps_r=4.7, tan_delta=0.02),)),
        top="open", bottom="pec")


def _graded_line():
    mesh = graded_rectangle_mesh(
        0.0, 0.0, LENGTH_MM * 1e-3, WIDTH_MM * 1e-3, COARSE_MM * 1e-3,
        x_fine=X_FINE_MM * 1e-3, x_width=X_WIDTH_MM * 1e-3,
        y_fine=Y_FINE_MM * 1e-3, y_width=Y_WIDTH_MM * 1e-3)
    c1 = mesh.boundary_chain_at_x(0.0, 0.5 * WIDTH_MM * 1e-3)
    c2 = mesh.boundary_chain_at_x(LENGTH_MM * 1e-3,
                                  0.5 * WIDTH_MM * 1e-3)
    space = RWGSpace([mesh], [(0, int(e)) for e in c1]
                     + [(0, int(e)) for e in c2])
    ports = [Port("P1", tuple(space.edge_index(0, int(e)) for e in c1),
                  horizontal=True, sign=1.0),
             Port("P2", tuple(space.edge_index(0, int(e)) for e in c2),
                  horizontal=True, sign=1.0)]
    return space, ports


def _graded_filter():
    meshes = [
        graded_rectangle_mesh(0.0, y0 * 1e-3, LENGTH_MM * 1e-3, y1 * 1e-3,
                              COARSE_MM * 1e-3,
                              x_fine=X_FINE_MM * 1e-3,
                              x_width=X_WIDTH_MM * 1e-3,
                              y_fine=Y_FINE_MM * 1e-3,
                              y_width=Y_WIDTH_MM * 1e-3)
        for y0, y1 in TRACES
    ]
    c1 = meshes[0].boundary_chain_at_x(0.0, 7.62e-3)
    c2 = meshes[2].boundary_chain_at_x(LENGTH_MM * 1e-3, 13.97e-3)
    space = RWGSpace(meshes, [(0, int(e)) for e in c1]
                     + [(2, int(e)) for e in c2])
    ports = [Port("P1", tuple(space.edge_index(0, int(e)) for e in c1),
                  horizontal=True, sign=1.0),
             Port("P2", tuple(space.edge_index(2, int(e)) for e in c2),
                  horizontal=True, sign=1.0)]
    return space, ports


def _triangle_s(space, ports, green, freqs):
    out = []
    for f in freqs:
        block = assemble_triangle(space, green, f, layer_z_m={0: 0.0}).block
        out.append(np.asarray(s_matrix(block, ports, z0=50.0,
                                       freq_hz=f).s))
    return np.array(out)


def _raster_line():
    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 1.651, "eps_r": 4.7,
                                "tan_d": 0.02}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.3175, "margin_mm": 0.0,
                 "extent_mm": [0.0, 0.0, LENGTH_MM, WIDTH_MM]},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                          "x1_mm": LENGTH_MM, "y1_mm": WIDTH_MM}]},
        "ports": [
            {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
             "y_mm": 0.5 * WIDTH_MM},
            {"name": "P2", "type": "line", "layer": 0, "x_mm": LENGTH_MM,
             "y_mm": 0.5 * WIDTH_MM},
        ],
        "sweep": {"f_hz": list(FREQS)},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 11, "order": 2,
                   "direct_max": 0, "tol": 1e-7, "maxiter": 500},
    }
    path = OUT / "line_raster.json"
    path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    run_job(path, out=OUT / "line_raster.s2p")
    _, s, _ = read_touchstone(str(OUT / "line_raster.s2p"))
    return s


def _s_to_y(s, z0=50.0):
    eye = np.eye(2)
    return (eye - s) @ np.linalg.inv(eye + s) / z0


def _y_to_s(y, z0=50.0):
    eye = np.eye(2)
    return (eye - z0 * y) @ np.linalg.inv(eye + z0 * y)


def _correct_c(s, f, c):
    y = _s_to_y(s) - 1j * 2.0 * np.pi * f * c * np.eye(2)
    return _y_to_s(y)


def _correct_l(s, f, l):
    y = _s_to_y(s)
    z = np.linalg.inv(y) - 1j * 2.0 * np.pi * f * l * np.eye(2)
    return _y_to_s(np.linalg.inv(z))


def _errors(s, ref):
    return float(np.abs(s - ref).max())


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    green = _green()
    line_space, line_ports = _graded_line()
    print(f"line triangles={sum(m.n_triangles for m in line_space.meshes)} "
          f"unknowns={line_space.n_unknowns}")
    s_line = _triangle_s(line_space, line_ports, green, FREQS)
    s_line_ref = _raster_line()
    s_line_cal = np.array([shift_reference_planes(s_line[k],
                                                  DELAY_PS * 1e-12, FREQS[k])
                           for k in range(len(FREQS))])
    print("line raw / 0.362 ps:")
    for k, f in enumerate(FREQS):
        print(f"  {f/1e9:g} GHz raw={_errors(s_line[k], s_line_ref[k]):.4e} "
              f"cal={_errors(s_line_cal[k], s_line_ref[k]):.4e}")

    def fit(model):
        def cost(x):
            vals = [model(s_line_cal[k], FREQS[k], x) for k in range(len(FREQS))]
            return float(sum(np.sum(np.abs(vals[k] - s_line_ref[k]) ** 2)
                             for k in range(len(FREQS))))
        return cost

    c_fit = minimize_scalar(fit(_correct_c), bounds=(-2e-12, 2e-12),
                            method="bounded")
    l_fit = minimize_scalar(fit(_correct_l), bounds=(-2e-9, 2e-9),
                            method="bounded")
    print(f"fit C={c_fit.x*1e15:.1f} fF cost={c_fit.fun:.3e}")
    print(f"fit L={l_fit.x*1e9:.3f} nH cost={l_fit.fun:.3e}")
    for name, model, x in (("C", _correct_c, c_fit.x),
                           ("L", _correct_l, l_fit.x)):
        errs = [_errors(model(s_line_cal[k], FREQS[k], x), s_line_ref[k])
                for k in range(len(FREQS))]
        print(f"  {name} line errors " + " / ".join(f"{e:.3e}" for e in errs))

    # Filter: the graded S-matrix is stored by the gradient runner?  Rebuild it
    # once at 5 GHz so the calibration is checked on the actual geometry.
    filt_space, filt_ports = _graded_filter()
    s_filter = _triangle_s(filt_space, filt_ports, green, (5e9,))[0]
    s_filter_cal = shift_reference_planes(s_filter, DELAY_PS * 1e-12, 5e9)
    _, fine, _ = read_touchstone(str(OUT / "raster_0p2117_5g.s2p"))
    ref = fine[0]
    print("filter 5 GHz raw="
          f"{_errors(s_filter, ref):.4e} 0.362ps="
          f"{_errors(s_filter_cal, ref):.4e}")
    for name, model, x in (("C", _correct_c, c_fit.x),
                           ("L", _correct_l, l_fit.x)):
        corr = model(s_filter_cal, 5e9, x)
        print(f"  {name} filter error={_errors(corr, ref):.4e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
