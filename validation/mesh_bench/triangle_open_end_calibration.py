"""Open-end length calibration for the graded three-line filter.

The port calibration showed that the straight line with the same graded mesh
and line ports agrees with the raster to <1e-2; the port is not the residual.
This script isolates the other end: a one-port, open-ended 2.54 mm line.  The
S11 phase slope gives the effective electrical length of the triangle line
relative to the raster; the difference is a length offset delta at the open
end.  The filter can then be shortened/lengthened by delta at its four open
ends and re-solved.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import shift_reference_planes      # noqa: E402
from mom2d.greens.layered import LayeredGreen         # noqa: E402
from mom2d.job import run_job                         # noqa: E402
from mom2d.multiport import Port, s_matrix            # noqa: E402
from mom2d.rwg import RWGSpace                        # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402
from mom2d.stackup import Layer, Stackup              # noqa: E402
from mom2d.tri_assembly import assemble_triangle      # noqa: E402
from mom2d.tri_meshgen import graded_rectangle_mesh   # noqa: E402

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


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mesh = graded_rectangle_mesh(
        0.0, 0.0, LENGTH_MM * 1e-3, WIDTH_MM * 1e-3, COARSE_MM * 1e-3,
        x_fine=X_FINE_MM * 1e-3, x_width=X_WIDTH_MM * 1e-3,
        y_fine=Y_FINE_MM * 1e-3, y_width=Y_WIDTH_MM * 1e-3)
    chain = mesh.boundary_chain_at_x(0.0, 0.5 * WIDTH_MM * 1e-3)
    space = RWGSpace([mesh], [(0, int(e)) for e in chain])
    port = Port("P1", tuple(space.edge_index(0, int(e)) for e in chain),
                horizontal=True, sign=1.0)
    green = LayeredGreen(
        Stackup((Layer("d0", 1.651e-3, eps_r=4.7, tan_delta=0.02),)),
        top="open", bottom="pec")
    s_tri = []
    for f in FREQS:
        block = assemble_triangle(space, green, f, layer_z_m={0: 0.0}).block
        s_tri.append(np.asarray(s_matrix(block, [port], z0=50.0,
                                         freq_hz=f).s))
    s_tri = np.array(s_tri)

    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 1.651, "eps_r": 4.7,
                                "tan_d": 0.02}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": 0.3175, "margin_mm": 0.0,
                 "extent_mm": [0.0, 0.0, LENGTH_MM, WIDTH_MM]},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                          "x1_mm": LENGTH_MM, "y1_mm": WIDTH_MM}]},
        "ports": [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0,
                   "y_mm": 0.5 * WIDTH_MM}],
        "sweep": {"f_hz": list(FREQS)},
        "solver": {"z0": 50.0, "horizontal": "fft", "n_z": 11, "order": 2,
                   "direct_max": 0, "tol": 1e-7, "maxiter": 500},
    }
    path = OUT / "open_line_raster.json"
    path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    run_job(path, out=OUT / "open_line_raster.s2p")
    _, s_ref, _ = read_touchstone(str(OUT / "open_line_raster.s2p"))

    phase_tri = np.unwrap(np.angle(s_tri[:, 0, 0]))
    phase_ref = np.unwrap(np.angle(s_ref[:, 0, 0]))
    cal = np.array([shift_reference_planes(s_tri[k], DELAY_PS * 1e-12,
                                          FREQS[k]) for k in range(len(FREQS))])
    print("open line raw / 0.362 ps:")
    for k, f in enumerate(FREQS):
        print(f"  {f/1e9:g} GHz raw={abs(s_tri[k,0,0]-s_ref[k,0,0]):.4e} "
              f"cal={abs(cal[k,0,0]-s_ref[k,0,0]):.4e} "
              f"phase tri/ref={np.degrees(phase_tri[k]):.2f}/"
              f"{np.degrees(phase_ref[k]):.2f}")

    # Linear phase slopes; delta = (b_tri - b_ref) * L / b_ref.
    b_tri = np.polyfit(FREQS, phase_tri, 1)[0]
    b_ref = np.polyfit(FREQS, phase_ref, 1)[0]
    delta = (b_tri - b_ref) * LENGTH_MM * 1e-3 / b_ref
    phase_cal = np.unwrap(np.angle(cal[:, 0, 0]))
    b_cal = np.polyfit(FREQS, phase_cal, 1)[0]
    delta_cal = (b_cal - b_ref) * LENGTH_MM * 1e-3 / b_ref
    print(f"slope tri/ref={b_tri:.6e}/{b_ref:.6e} rad/Hz")
    print(f"effective open-end length difference raw delta={delta*1e3:.4f} mm")
    print(f"after 0.362 ps: delta={delta_cal*1e3:.4f} mm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
