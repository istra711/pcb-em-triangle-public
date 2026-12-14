"""End-to-end uniform validation of the two GUI coupled-line examples.

This intentionally does not modify the example jobs.  It loads the 50 mm and
100 mm jobs, runs the same job path the GUI uses, writes outputs to a temporary
directory, and checks the report/Touchstone contract.

Run from the repository root:

    $env:PYTHONPATH='src'
    python validation/gui_e2e.py
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gui.state import Project  # noqa: E402
from mom2d.job import run_job  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402

CASES = ("coupled_50mm", "coupled_100mm")


def main() -> int:
    failed = False
    for name in CASES:
        job = ROOT / "examples" / "gui" / name / f"{name}.json"
        print(f"\n{name}")
        project = Project.load_job(job)
        advice = project.mesh_advice()
        patches = project.automatic_patches()
        print(f"  cell={project.cell_mm:g} mm, advice: {advice[:140]}")
        print(f"  automatic patches: {len(patches)}")
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            # The locally edited example may have horizontal="dense"; validate
            # the uniform FFT path the GUI uses without changing the example.
            shutil.copytree(job.parent, tmp / "job", dirs_exist_ok=True)
            temp_job = tmp / "job" / job.name
            spec = json.loads(job.read_text(encoding="utf-8"))
            spec["solver"]["horizontal"] = "fft"
            spec["solver"]["direct_max"] = 0
            spec["solver"].pop("subgrid", None)
            temp_job.write_text(json.dumps(spec, indent=2) + "\n",
                                encoding="utf-8")
            out = tmp / f"{name}.s2p"
            report_path = tmp / f"{name}.report.json"
            started = time.perf_counter()
            try:
                report = run_job(
                    temp_job, out=out, report_path=report_path,
                    mesh="uniform", workers=1, log_level="off")
            except Exception as exc:
                print(f"  FAILED: {exc}")
                failed = True
                continue
            elapsed = time.perf_counter() - started
            f, s, _ = read_touchstone_file(out)
        n = s.shape[-1]
        print(f"  {report['unknowns']} unknowns, {n} ports, "
              f"{elapsed:.1f} s, residual={max(report['residual']):.2e}")
        if n != 4:
            print("  FAILED: expected four ports")
            failed = True
        if not report["residual"] or max(report["residual"]) > 1e-6:
            print("  FAILED: residual did not converge")
            failed = True
        if len(f) < 1:
            print("  FAILED: empty Touchstone")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
