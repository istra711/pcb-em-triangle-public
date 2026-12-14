"""Open-stub notch-filter validation: triangle against a 0.3175 mm raster.

This is the existing `stub` mesh-bench circuit (20.32 mm line, 1.27 x 5.08 mm
open stub) treated as a one-section notch filter.  The 0.635 mm triangle mesh is
run at 1/3/5/7 GHz; a 0.45 mm mesh is added at 7 GHz because the stub is close
to resonance there.  The reference is a 0.3175 mm FFT raster, twice as fine as
the nominal 0.635 mm matrix.

Both raw and port-delay-calibrated errors are reported.  The calibration uses
0.362 ps per port, the value fitted on the 0.635 mm straight-line benchmark.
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
BASE = HERE / "jobs" / "stub_fine.json"
OUT = HERE / "results" / "filter_stub"
FREQS = (1e9, 3e9, 5e9, 7e9)
REF_CELL_MM = 0.3175
DELAY_PS = 0.362


def _job(edge_mm=None, freqs=FREQS, raster=False):
    raw = json.loads(BASE.read_text(encoding="utf-8"))
    raw["grid"]["cell_mm"] = REF_CELL_MM
    raw["grid"]["extent_mm"] = [0.0, 5.715, 20.32, 15.875]
    raw["sweep"]["f_hz"] = list(freqs)
    if raster:
        raw["solver"] = {"z0": 50.0, "horizontal": "fft", "n_z": 11,
                         "order": 2, "direct_max": 0, "tol": 1e-7,
                         "maxiter": 500}
    else:
        raw["solver"].pop("horizontal", None)
        raw["solver"]["mesh"] = "triangle"
        raw["solver"]["triangle_max_edge_mm"] = edge_mm
        raw["solver"].pop("triangle_port_delay_ps", None)
    return raw


def _write(raw, path):
    path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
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
    print(f"filter raster n={raster_rep.get('unknowns')} "
          f"wall={raster_wall:.1f}s")

    runs = [(0.635, tuple(FREQS)), (0.45, (7e9,))]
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
        print(f"filter h={edge:g} n={rep.get('unknowns')} "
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
