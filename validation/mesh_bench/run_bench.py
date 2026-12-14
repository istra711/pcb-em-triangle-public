"""Run the meshing benchmark matrix and compare against fine uniform.

Examples:

    python validation/mesh_bench/run_bench.py --only straight
    python validation/mesh_bench/run_bench.py --only coupled,step
    python validation/mesh_bench/run_bench.py

The script runs the CLI as a child process, measures wall time, and writes a
CSV plus a compact terminal table.  The fine uniform job is the reference for
`max |dS|` and the S11 delta; it is not a production-quality reference beyond
the scope of these small circuits.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.touchstone import read_touchstone_file  # noqa: E402

HERE = Path(__file__).resolve().parent
JOBS = HERE / "jobs"


def variants(case: str) -> list[tuple[str, Path]]:
    result = [
        ("coarse", JOBS / f"{case}_coarse.json"),
        ("fine", JOBS / f"{case}_fine.json"),
        ("fine_subgrid", JOBS / f"{case}_fine_subgrid.json"),
    ]
    patch = JOBS / f"{case}_fine_patch.json"
    if patch.exists():
        result.append(("fine_patch", patch))
    return result


def _env() -> dict:
    env = dict(os.environ)
    src = str(ROOT / "src")
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = src + (os.pathsep + old if old else "")
    return env


def _read_s(path: Path):
    f, s, _ = read_touchstone_file(path)
    return f, s


def run_one(case: str, variant: str, job: Path, outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    s2p = outdir / f"{variant}.s2p"
    report = outdir / f"{variant}.report.json"
    cmd = [
        sys.executable, "-m", "mom2d.cli", "run", str(job),
        "-o", str(s2p), "--report", str(report),
        "--quiet", "--workers", "1", "--log-level", "off",
    ]
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, env=_env(),
                          capture_output=True, text=True)
    elapsed = time.perf_counter() - started
    if proc.returncode not in (0, 3):
        return {
            "case": case, "variant": variant, "ok": False,
            "time_s": elapsed,
            "error": (proc.stderr or proc.stdout).strip()[-500:],
        }
    data = json.loads(report.read_text())
    _, s = _read_s(s2p)
    return {
        "case": case, "variant": variant, "ok": True,
        "time_s": elapsed,
        "unknowns": data.get("unknowns"),
        "residual": max(data.get("residual", [float("nan")])),
        "s": s,
        "subgrid": data.get("subgrid"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default=None,
                        help="comma-separated case names (straight,coupled,step,stub)")
    parser.add_argument("--out", default=str(HERE / "results"))
    args = parser.parse_args()

    all_cases = ("straight", "coupled", "step", "stub")
    selected = (tuple(v.strip() for v in args.only.split(","))
                if args.only else all_cases)
    unknown = set(selected) - set(all_cases)
    if unknown:
        parser.error(f"unknown cases: {', '.join(sorted(unknown))}")

    outroot = Path(args.out)
    rows = []
    for case in selected:
        ref = None
        case_results = []
        for variant, job in variants(case):
            if not job.exists():
                print(f"skip missing {job}", file=sys.stderr)
                continue
            row = run_one(case, variant, job, outroot / case)
            case_results.append(row)
            if variant == "fine" and row.get("ok"):
                ref = row["s"]
            print(f"{case:10s} {variant:14s} "
                  f"{row.get('time_s', 0):8.2f}s "
                  f"n={row.get('unknowns', '?')}")
        for row in case_results:
            if not row.get("ok"):
                rows.append(row)
                continue
            s = row.pop("s")
            if ref is not None:
                row["max_dS"] = float(abs(s - ref).max())
                # S11 is the reflection of port 1; keep the matrix shape
                # generic for 2- and 4-port cases.
                row["dS11_db"] = float(
                    20 * np.log10((abs(s[0, 0, 0]) + 1e-30)
                                  / (abs(ref[0, 0, 0]) + 1e-30)))
            rows.append(row)

    outroot.mkdir(parents=True, exist_ok=True)
    csv_path = outroot / "summary.csv"
    fields = ["case", "variant", "ok", "time_s", "unknowns", "residual",
              "max_dS", "dS11_db", "error"]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print("\ncase       variant          time/s  unknowns  max|dS|  dS11/dB")
    for row in rows:
        if not row.get("ok"):
            print(f"{row['case']:10s} {row['variant']:14s} FAILED")
            continue
        print(f"{row['case']:10s} {row['variant']:14s} "
              f"{row['time_s']:8.2f} {str(row.get('unknowns')):>8s} "
              f"{row.get('max_dS', float('nan')):8.4f} "
              f"{row.get('dS11_db', float('nan')):8.3f}")
    print(f"\nwrote {csv_path}")
    return 0 if all(row.get("ok") for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
