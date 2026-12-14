"""Two-pole parallel-coupled-line bandpass: triangle against a fine raster.

Three 2.54 mm wide, 15.875 mm long traces with two 0.635 mm gaps.  Port 1 is
the left end of the lower trace, port 2 the right end of the upper trace; the
other ends are open.  This is a length-tuned 2-pole coupled-line bandpass
section (not a full Chebyshev synthesis), with a passband around 5 GHz.

The raster reference is 0.3175 mm.  The 0.635 mm triangle mesh is compared at
1/3/5/7 GHz, with an 0.45 mm mesh added at 5 GHz.  Raw and 0.362 ps/port
reference-plane-calibrated errors are both reported.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.deembed import shift_reference_planes      # noqa: E402
from mom2d.job import run_job                         # noqa: E402
from mom2d.sparams import read_touchstone             # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "filter_coupled3"
FREQS = (1e9, 3e9, 5e9, 7e9)
REF_CELL_MM = 0.3175
DELAY_PS = 0.362
LENGTH_MM = 15.875
EXTENT = (0.0, 5.715, LENGTH_MM, 15.875)
COPPER = [
    {"x0_mm": 0.0, "y0_mm": 6.35, "x1_mm": LENGTH_MM, "y1_mm": 8.89},
    {"x0_mm": 0.0, "y0_mm": 9.525, "x1_mm": LENGTH_MM, "y1_mm": 12.065},
    {"x0_mm": 0.0, "y0_mm": 12.7, "x1_mm": LENGTH_MM, "y1_mm": 15.24},
]
PORTS = [
    {"name": "P1", "type": "line", "layer": 0, "x_mm": 0.0, "y_mm": 7.62},
    {"name": "P2", "type": "line", "layer": 0, "x_mm": LENGTH_MM,
     "y_mm": 13.97},
]


def _job(edge_mm=None, freqs=FREQS, raster=False, cell_mm=REF_CELL_MM):
    job = {
        "version": 1,
        "stackup": {"layers": [{"h_mm": 1.651, "eps_r": 4.7,
                                "tan_d": 0.02}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 0.0,
                 "extent_mm": list(EXTENT)},
        "copper": {"0": [dict(r) for r in COPPER]},
        "ports": [dict(p) for p in PORTS],
        "sweep": {"f_hz": list(freqs)},
    }
    if raster:
        job["solver"] = {"z0": 50.0, "horizontal": "fft", "n_z": 11,
                         "order": 2, "direct_max": 0, "tol": 1e-7,
                         "maxiter": 500}
    else:
        job["solver"] = {"z0": 50.0, "mesh": "triangle",
                         "triangle_max_edge_mm": edge_mm}
    return job


def _write(job, path):
    path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    return path


def _calibrate(s, freqs):
    return np.array([
        shift_reference_planes(s[k], DELAY_PS * 1e-12, freqs[k])
        for k in range(len(freqs))
    ])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    raster_job = _write(_job(raster=True), out / "raster.json")
    t0 = time.perf_counter()
    raster_rep = run_job(raster_job, out=out / "raster.s2p")
    raster_wall = time.perf_counter() - t0
    _, s_ref, _ = read_touchstone(str(out / "raster.s2p"))
    print(f"coupled3 raster n={raster_rep.get('unknowns')} "
          f"wall={raster_wall:.1f}s")
    for k, f in enumerate(FREQS):
        print(f"  raster {f/1e9:g} GHz S21={s_ref[k,1,0]:.5g} "
              f"|S21|={abs(s_ref[k,1,0]):.4f} "
              f"|S11|={abs(s_ref[k,0,0]):.4f}")

    runs = [(0.635, tuple(FREQS)), (0.45, (5e9,))]
    rows = []
    for edge, freqs in runs:
        tag = f"{edge:g}".replace(".", "p")
        job = _write(_job(edge_mm=edge, freqs=freqs),
                     out / f"tri_{tag}.json")
        t0 = time.perf_counter()
        rep = run_job(job, out=out / f"tri_{tag}.s2p")
        wall = time.perf_counter() - t0
        _, s, _ = read_touchstone(str(out / f"tri_{tag}.s2p"))
        idx = [FREQS.index(f) for f in freqs]
        ref = s_ref[idx]
        cal = _calibrate(s, freqs)
        raw = np.abs(s - ref).max(axis=(1, 2))
        calibrated = np.abs(cal - ref).max(axis=(1, 2))
        for k, freq in enumerate(freqs):
            rows.append({
                "edge_mm": edge,
                "freq_hz": freq,
                "unknowns": rep.get("unknowns"),
                "triangles": rep.get("triangles"),
                "area_mm2": rep.get("area_mm2"),
                "assembly_s": rep.get("assembly_seconds"),
                "wall_s": wall,
                "max_dS_raw": float(raw[k]),
                "max_dS_calibrated": float(calibrated[k]),
                "delay_ps": DELAY_PS,
            })
        print(f"coupled3 h={edge:g} n={rep.get('unknowns')} "
              f"raw={raw.max():.4e} calibrated={calibrated.max():.4e}")

    with (out / "summary.csv").open("w", newline="",
                                    encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out / 'summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
