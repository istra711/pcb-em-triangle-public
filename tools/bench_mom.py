"""Phase 0 benchmark harness for the 2.5D PCB MoM solver.

    $env:PYTHONPATH='src'
    python tools/bench_mom.py --cases line,notch,straight,straight_triangle
    python tools/bench_mom.py --cases line_61 --mode adaptive --coarse-seed

The harness runs the existing jobs in-process, with one worker and one BLAS
thread by default, and writes a JSON baseline plus a compact terminal table.
It records the split the optimisation plan cares about: build/mesh, assembly,
FFT table, solve, total wall time, peak RSS and the solver residual.  The
adaptive mode can compare its synthesized response against an explicit sweep
on the same requested grid.

No solver code is changed by the harness; it is deliberately a thin driver so a
baseline can be reproduced after every phase.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import tempfile
import threading
import time
from pathlib import Path

# Keep the benchmark honest: one BLAS thread unless the caller overrides it.
# This is set before numpy (and therefore OpenBLAS) is imported.
_THREADS = os.environ.get("MOM2D_BENCH_THREADS", "1")
for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_key, _THREADS)

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import (JobError, load_job, run_adaptive_job,  # noqa: E402
                       run_job)
from mom2d.touchstone import read_touchstone_file  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover - psutil is present on the reference PC
    psutil = None


CASES = {
    "line": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm microstrip line, 0.5 mm cells, 19 points",
    },
    "notch": {
        "job": ROOT / "examples" / "linkedin" / "stub_notch.json",
        "description": "open-stub notch, 0.5 mm cells, 19 points",
    },
    "straight": {
        "job": ROOT / "validation" / "mesh_bench" / "jobs" / "straight_fine.json",
        "description": "20.32 mm line, 0.635 mm raster/FFT, 1 GHz",
    },
    "straight_triangle": {
        "job": ROOT / "validation" / "mesh_bench" / "jobs" / "straight_fine.json",
        "description": "20.32 mm line, triangle/RWG 0.635 mm, 1 GHz",
        "overrides": {"mesh": "triangle", "triangle_max_edge_mm": 0.635,
                      "horizontal": None},
        "freqs": [1e9],
    },
    "line_01": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.1 mm raster/FFT, 1 GHz fine-grid profile",
        "grid": {"cell_mm": 0.1, "margin_mm": 1.0},
        "freqs": [1e9],
    },
    "line_01_tol1e6": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.1 mm raster/FFT, 1 GHz, tol=1e-6",
        "grid": {"cell_mm": 0.1, "margin_mm": 1.0},
        "solver": {"tol": 1e-6},
        "freqs": [1e9],
    },
    "line_01_tol1e7": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.1 mm raster/FFT, 1 GHz, tol=1e-7",
        "grid": {"cell_mm": 0.1, "margin_mm": 1.0},
        "solver": {"tol": 1e-7},
        "freqs": [1e9],
    },
    "line_01_tol1e5": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.1 mm raster/FFT, 1 GHz, tol=1e-5",
        "grid": {"cell_mm": 0.1, "margin_mm": 1.0},
        "solver": {"tol": 1e-5},
        "freqs": [1e9],
    },
    "line_01_toeplitz": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.1 mm raster/FFT, direct Toeplitz fill",
        "grid": {"cell_mm": 0.1, "margin_mm": 1.0},
        "solver": {"toeplitz_direct": "on", "terminal_workers": 8},
        "freqs": [1e9],
    },
    "line_005_toeplitz": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 0.05 mm raster/FFT, direct Toeplitz fill",
        "grid": {"cell_mm": 0.05, "margin_mm": 0.5},
        "solver": {"toeplitz_direct": "on",
                   "toeplitz_max_unknowns": 20000,
                   "terminal_workers": 8,
                   "tol": 1e-6},
        "freqs": [1e9],
    },
    "coupled": {
        "job": ROOT / "validation" / "mesh_bench" / "jobs" / "coupled_fine.json",
        "description": "coupled pair, 0.635 mm raster/FFT, 1 GHz",
    },
    "line_61": {
        "job": ROOT / "examples" / "linkedin" / "msl_25mm.json",
        "description": "25 mm line, 61-point dense requested grid",
        "freqs": [float(f) for f in np.linspace(1e9, 10e9, 61)],
    },
}


class PeakRSS(threading.Thread):
    """Sample the process RSS while a solve runs."""

    def __init__(self, interval: float = 0.05):
        super().__init__(daemon=True)
        self.interval = interval
        self.peak = 0
        self._stop_event = threading.Event()

    def run(self) -> None:
        if psutil is None:
            return
        proc = psutil.Process()
        while not self._stop_event.is_set():
            try:
                self.peak = max(self.peak, int(proc.memory_info().rss))
            except Exception:
                return
            time.sleep(self.interval)

    def stop(self) -> int:
        self._stop_event.set()
        self.join(timeout=1.0)
        return self.peak


def _prepare(case: str, dense: int | None = None) -> Path:
    spec = CASES[case]
    raw = json.loads(Path(spec["job"]).read_text(encoding="utf-8"))
    for key, value in (spec.get("overrides") or {}).items():
        if value is None:
            raw["solver"].pop(key, None)
        else:
            raw["solver"][key] = value
    if spec.get("grid"):
        raw["grid"].update(spec["grid"])
    if spec.get("solver"):
        raw["solver"].update(spec["solver"])
    if spec.get("freqs"):
        raw["sweep"]["f_hz"] = [float(f) for f in spec["freqs"]]
    if dense:
        start = float(raw["sweep"].get("f_hz", [1e9, 10e9])[0])
        stop = float(raw["sweep"].get("f_hz", [1e9, 10e9])[-1])
        raw["sweep"]["f_hz"] = [float(f) for f in np.linspace(start, stop, dense)]
    tmp = Path(tempfile.mkdtemp(prefix=f"mom_bench_{case}_"))
    path = tmp / "job.json"
    path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
    return path


def _read_s(path: Path):
    f, s, _ = read_touchstone_file(str(path))
    return np.asarray(f), np.asarray(s)


def _compare(a: Path, b: Path) -> dict:
    fa, sa = _read_s(a)
    fb, sb = _read_s(b)
    common = np.intersect1d(fa, fb)
    if common.size == 0:
        return {"common_points": 0}
    ia = np.searchsorted(fa, common)
    ib = np.searchsorted(fb, common)
    return {
        "common_points": int(common.size),
        "max_dS": float(np.max(np.abs(sa[ia] - sb[ib]))),
        "max_dS_db": float(20.0 * np.log10(
            max(float(np.max(np.abs(sa[ia] - sb[ib]))), 1e-30))),
    }


def _run_one(case: str, mode: str, dense: int | None, repeat: int,
             coarse_seed: bool, tol: float, method: str,
             reference: Path | None, save_dir: Path | None = None) -> dict:
    spec = CASES[case]
    job = _prepare(case, dense=dense)
    tmp = job.parent
    out = tmp / "out.s2p"
    report_path = tmp / "report.json"
    timings = []
    reports = []
    peaks = []
    status = "ok"
    error = None
    for k in range(max(1, repeat)):
        monitor = PeakRSS()
        monitor.start()
        started = time.perf_counter()
        try:
            if mode == "adaptive":
                report = run_adaptive_job(
                    job, out=str(out), report_path=str(report_path),
                    workers=1, tol=tol, method=method,
                    coarse_seed=coarse_seed, log_level="off")
            else:
                report = run_job(
                    job, out=str(out), report_path=str(report_path),
                    workers=1, log_level="off")
        except Exception as exc:  # keep the matrix running; record the failure
            status = "failed"
            error = f"{type(exc).__name__}: {exc}"
            report = {}
        finally:
            elapsed = time.perf_counter() - started
            peak = monitor.stop()
        timings.append(elapsed)
        reports.append(report)
        peaks.append(peak)
        if status != "ok":
            break
    report = reports[-1] if reports else {}
    result = {
        "case": case,
        "description": spec["description"],
        "mode": mode,
        "dense": bool(dense),
        "coarse_seed": bool(coarse_seed),
        "method": method if mode == "adaptive" else None,
        "repeat": len(timings),
        "status": status,
        "error": error,
        "wall_s": float(np.median(timings)) if timings else None,
        "wall_all_s": [float(t) for t in timings],
        "peak_rss_mb": (max(peaks) / 1e6) if peaks else None,
        "unknowns": report.get("unknowns"),
        "freq_points": len(report.get("freqs_hz", [])),
        "assembly_s": report.get("assembly_seconds"),
        "mesh_s": report.get("mesh_seconds"),
        "mesh_cached": report.get("mesh_cached"),
        "fft_table_s": report.get("fft_table_seconds"),
        "solve_s": report.get("solve_seconds"),
        "build_s": report.get("build_seconds"),
        "residual_max": (max(report.get("residual", [0.0]))
                         if report.get("residual") else None),
        "adaptive": report.get("adaptive"),
    }
    if mode == "adaptive" and reference is not None and out.exists():
        result["vs_explicit"] = _compare(out, reference)
    if save_dir is not None and out.exists():
        save_dir.mkdir(parents=True, exist_ok=True)
        suffix = "adaptive" if mode == "adaptive" else "explicit"
        target = save_dir / f"{case}_{suffix}.s2p"
        target.write_bytes(out.read_bytes())
        result["saved_s"] = str(target)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="line,notch,straight,straight_triangle",
                        help="comma-separated case names")
    parser.add_argument("--mode", choices=("explicit", "adaptive"),
                        default="explicit")
    parser.add_argument("--dense", type=int, default=None,
                        help="requested output points (default: case grid)")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--coarse-seed", action="store_true",
                        help="ABS-style coarse seed in adaptive mode")
    parser.add_argument("--tol", type=float, default=1e-2)
    parser.add_argument("--method", choices=("linear", "rational"),
                        default="linear")
    parser.add_argument("--reference", default=None,
                        help="explicit Touchstone reference for adaptive mode")
    parser.add_argument("--save-dir", default=None,
                        help="copy the Touchstone output here for later comparison")
    parser.add_argument("--out", default=str(ROOT / "validation"
                                            / "perf_baseline.json"))
    args = parser.parse_args()

    selected = [c.strip() for c in args.cases.split(",") if c.strip()]
    unknown = set(selected) - set(CASES)
    if unknown:
        parser.error(f"unknown cases: {', '.join(sorted(unknown))}")

    reference = Path(args.reference) if args.reference else None
    results = []
    for case in selected:
        print(f"[{case}] {CASES[case]['description']}", flush=True)
        result = _run_one(case, args.mode, args.dense, args.repeat,
                          args.coarse_seed, args.tol, args.method, reference,
                          Path(args.save_dir) if args.save_dir else None)
        results.append(result)
        if result["status"] != "ok":
            print(f"  FAILED: {result['error']}", flush=True)
        else:
            print(f"  wall {result['wall_s']:.1f}s  N={result['unknowns']}  "
                  f"solves={result['adaptive']['n_solves'] if result['adaptive'] else result['freq_points']}  "
                  f"fill={result['assembly_s']}  solve={result['solve_s']}  "
                  f"peak={result['peak_rss_mb']:.0f} MB", flush=True)
            if "vs_explicit" in result:
                print(f"  vs explicit: max|dS|={result['vs_explicit'].get('max_dS', float('nan')):.4g}",
                      flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "host": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "blas_threads": _THREADS,
        },
        "argv": sys.argv,
        "cases": results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0 if all(r["status"] == "ok" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
