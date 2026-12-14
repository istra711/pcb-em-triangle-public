"""Triangle-backend benchmark: h-refinement and comparison with fine raster.

The four circuits are the rectangular planar cases from ``run_bench.py``:
straight, coupled, step and stub.  For each one this script

1. runs the fine uniform raster job as the reference (FFT horizontal path),
2. builds triangle variants at several ``triangle_max_edge_mm`` values,
3. compares every frequency point with the raster reference, and
4. compares the coarser triangle levels with the finest triangle level.

Generated jobs, Touchstone files and the CSV live under
``validation/mesh_bench/results/triangle/``.  That directory is ignored by
``validation/mesh_bench/.gitignore``.

Examples:

    $env:PYTHONPATH='src'
    python validation/mesh_bench/triangle_bench.py --only straight
    python validation/mesh_bench/triangle_bench.py --freqs 1e9 3e9 5e9 7e9
    python validation/mesh_bench/triangle_bench.py --edges-mm 1.27 0.635
    python validation/mesh_bench/triangle_bench.py --freqs 1e9 3e9 5e9 7e9 --edges-mm 0.635 --port-delay-ps 0.362

The default is one frequency (1 GHz) and three edge sizes.  The full frequency
matrix is intentionally opt-in because each triangle frequency point rebuilds
and densely assembles the matrix.  ``--port-delay-ps`` applies the optional
per-port reference-plane de-embedding to the triangle jobs.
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

from mom2d.job import JobError, run_job          # noqa: E402
from mom2d.sparams import read_touchstone       # noqa: E402

HERE = Path(__file__).resolve().parent
JOBS = HERE / "jobs"
DEFAULT_OUT = HERE / "results" / "triangle"
CASES = ("straight", "coupled", "step", "stub")
DEFAULT_EDGES = (1.27, 0.8975, 0.635)


def _level(edge: float, edges: tuple[float, ...]) -> str:
    if len(edges) == 1:
        return "fine"
    if edge == max(edges):
        return "coarse"
    if edge == min(edges):
        return "fine"
    return "mid"


def _triangle_job(case: str, edge: float, freqs: list[float],
                  path: Path, port_delay_ps: list[float] | None = None,
                  duffy_order: int | None = None) -> Path:
    raw = json.loads((JOBS / f"{case}_fine.json").read_text(encoding="utf-8"))
    raw["solver"].pop("horizontal", None)
    raw["solver"].pop("subgrid", None)
    raw["solver"]["mesh"] = "triangle"
    raw["solver"]["triangle_max_edge_mm"] = float(edge)
    if duffy_order is not None:
        raw["solver"]["triangle_duffy_order"] = int(duffy_order)
    if port_delay_ps is not None:
        raw["solver"]["triangle_port_delay_ps"] = (
            float(port_delay_ps[0]) if len(port_delay_ps) == 1
            else [float(v) for v in port_delay_ps])
    raw["sweep"]["f_hz"] = [float(f) for f in freqs]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    return path


def _read_s(path: Path):
    _, s, _ = read_touchstone(str(path))
    return np.asarray(s)


def _deltas(s: np.ndarray, ref: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-frequency max |dS| and max phase error over non-negligible entries.

    A phase error is meaningless where the reference is essentially zero (a
    matched stub's ``S11``, for example).  Ignore entries below 1% of that
    frequency's largest reference magnitude.
    """
    delta = np.abs(s - ref)
    max_ds = delta.max(axis=(1, 2))
    phase = np.empty(s.shape[0], dtype=float)
    for k in range(s.shape[0]):
        floor = max(1e-6, 0.01 * float(np.max(np.abs(ref[k]))))
        mask = np.abs(ref[k]) > floor
        if np.any(mask):
            phase[k] = float(np.max(np.abs(np.degrees(
                np.angle(s[k][mask] * np.conj(ref[k][mask]))))))
        else:
            phase[k] = 0.0
    return max_ds, phase


def _run(job: Path, out: Path, report: Path,
         freqs: list[float] | None = None) -> tuple[float, dict]:
    out.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    rep = run_job(job, out=out, report_path=report, freqs=freqs)
    return time.perf_counter() - started, rep


def _safe_run(job: Path, out: Path, report: Path,
              freqs: list[float] | None = None):
    try:
        return _run(job, out, report, freqs=freqs)
    except (JobError, ValueError, RuntimeError) as exc:
        return float("nan"), {"error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default=None,
                        help="comma-separated cases (straight,coupled,step,stub)")
    parser.add_argument("--edges-mm", nargs="+", type=float,
                        default=list(DEFAULT_EDGES),
                        help="triangle target edge lengths in mm")
    parser.add_argument("--freqs", nargs="+", type=float,
                        default=[1e9],
                        help="sweep frequencies in Hz")
    parser.add_argument("--out", default=str(DEFAULT_OUT),
                        help="output directory (default: results/triangle)")
    parser.add_argument("--port-delay-ps", type=float, nargs="+", default=None,
                        help="per-port one-way reference-plane delay in ps "
                             "for the triangle jobs")
    parser.add_argument("--duffy-order", type=int, default=None,
                        help="near-pair Duffy order (default: job setting, 8)")
    parser.add_argument("--reuse-reference", action="store_true",
                        help="reuse an existing raster.s2p instead of re-solving")
    args = parser.parse_args()

    selected = (tuple(v.strip() for v in args.only.split(","))
                if args.only else CASES)
    unknown = set(selected) - set(CASES)
    if unknown:
        parser.error(f"unknown cases: {', '.join(sorted(unknown))}")
    edges = tuple(sorted({float(v) for v in args.edges_mm}, reverse=True))
    if any(v <= 0.0 for v in edges):
        parser.error("edge lengths must be positive")
    freqs = [float(f) for f in args.freqs]
    if any(f <= 0.0 for f in freqs):
        parser.error("frequencies must be positive")

    outroot = Path(args.out)
    rows: list[dict] = []
    for case in selected:
        case_dir = outroot / case
        case_dir.mkdir(parents=True, exist_ok=True)
        raster_s2p = case_dir / "raster.s2p"
        raster_report = case_dir / "raster.report.json"
        if args.reuse_reference and raster_s2p.exists():
            raster_wall, raster_rep = float("nan"), {}
        else:
            raster_wall, raster_rep = _safe_run(
                JOBS / f"{case}_fine.json", raster_s2p, raster_report,
                freqs=freqs)
        if "error" in raster_rep:
            print(f"{case:10s} raster FAILED: {raster_rep['error']}")
            rows.append({"case": case, "variant": "raster", "ok": False,
                         "error": raster_rep["error"]})
            continue
        s_ref = _read_s(raster_s2p)
        print(f"{case:10s} raster  n={raster_rep.get('unknowns', '?'):>4} "
              f"wall={raster_wall:7.2f}s")

        by_edge = {}
        for edge in edges:
            tag = f"{edge:g}".replace(".", "p")
            job = _triangle_job(
                case, edge, freqs, case_dir / "jobs" / f"{case}_{tag}.json",
                port_delay_ps=args.port_delay_ps,
                duffy_order=args.duffy_order)
            s2p = case_dir / f"tri_{tag}.s2p"
            report_path = case_dir / f"tri_{tag}.report.json"
            wall, rep = _safe_run(job, s2p, report_path, freqs=freqs)
            if "error" in rep:
                print(f"{case:10s} tri {edge:5.3f} FAILED: {rep['error']}")
                rows.append({"case": case, "variant": "triangle", "ok": False,
                             "edge_mm": edge, "error": rep["error"]})
                continue
            s = _read_s(s2p)
            by_edge[edge] = s
            max_ds, max_dphase = _deltas(s, s_ref)
            print(f"{case:10s} tri {edge:5.3f} n={rep['unknowns']:4d} "
                  f"tri={rep['triangles']:4d} asm={rep['assembly_seconds']:6.1f}s "
                  f"wall={wall:7.2f}s max|dS|={max_ds.max():.4e}")

        if not by_edge:
            continue
        finest = min(by_edge)
        s_finest = by_edge[finest]
        for edge in edges:
            if edge not in by_edge:
                continue
            s = by_edge[edge]
            max_ds, max_dphase = _deltas(s, s_ref)
            self_ds, _ = _deltas(s, s_finest)
            tag = f"{edge:g}".replace(".", "p")
            report = json.loads(
                (case_dir / f"tri_{tag}.report.json").read_text(encoding="utf-8"))
            for k, freq in enumerate(freqs):
                rows.append({
                    "case": case,
                    "variant": "triangle",
                    "ok": True,
                    "level": _level(edge, edges),
                    "edge_mm": edge,
                    "freq_hz": freq,
                    "unknowns": report.get("unknowns"),
                    "triangles": report.get("triangles"),
                    "vertices": report.get("vertices"),
                    "meshes": report.get("meshes"),
                    "assembly_s": report.get("assembly_seconds"),
                    "max_dS_raster": float(max_ds[k]),
                    "max_dphase_deg": float(max_dphase[k]),
                    "max_dS_fine_triangle": float(self_ds[k]),
                    "port_delay_ps": report.get("port_delay_ps"),
                    "residual": float(report.get("residual",
                                                  [float("nan")])[k]),
                    "reciprocity": float(report.get("reciprocity", float("nan"))),
                    "column_power": float((report.get("column_power") or
                                           [float("nan")])[k]),
                })

    outroot.mkdir(parents=True, exist_ok=True)
    csv_path = outroot / "summary.csv"
    fields = ["case", "variant", "ok", "level", "edge_mm", "freq_hz",
              "unknowns", "triangles", "vertices", "meshes", "assembly_s",
              "max_dS_raster", "max_dphase_deg", "max_dS_fine_triangle",
              "port_delay_ps", "residual", "reciprocity", "column_power",
              "error"]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print("\ncase       level   edge/mm  freq/GHz  unknowns  max|dS|   maxphase")
    for row in rows:
        if not row.get("ok"):
            print(f"{row['case']:10s} {row.get('variant', ''):8s} FAILED: "
                  f"{row.get('error', '')}")
            continue
        print(f"{row['case']:10s} {row['level']:6s} "
              f"{row['edge_mm']:7.3f} {row['freq_hz'] / 1e9:8.2f} "
              f"{str(row['unknowns']):>8s} {row['max_dS_raster']:8.4e} "
              f"{row['max_dphase_deg']:8.3f}")
    print(f"\nwrote {csv_path}")
    return 0 if all(row.get("ok") for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
