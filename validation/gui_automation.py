"""Drive the real Tk GUI and benchmark the actions used in normal work.

This is intentionally a validation script rather than a pytest module: the
standard suite stays headless, while this script needs a Tk display.  It loads
a temporary copy of the 50 mm GUI example, checks automatic patches, help,
zoom preservation and job/settings round-tripping, then launches the same
child-process Check and Run paths a user uses on a small synthetic board.

Run from the repository root:

    $env:PYTHONPATH='src'
    python validation/gui_automation.py --json validation/gui_automation.json

The output JSON is generated and ignored by Git.  A non-zero exit status means
at least one GUI assertion failed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import statistics
import sys
import tempfile
import time
import traceback
from datetime import datetime
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.build_info import get_build_info  # noqa: E402
from mom2d.gui.app import App  # noqa: E402
from mom2d.gui.state import (LayerSpec, PortSpec, Project,  # noqa: E402
                             RectSpec, ViaSpec)
from mom2d.touchstone import read_touchstone_file  # noqa: E402

EXAMPLE = ROOT / "examples" / "gui" / "coupled_50mm"


class CheckFailed(AssertionError):
    pass


CHECKS: list[dict] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    CHECKS.append({"name": label, "ok": bool(condition),
                   "detail": detail})
    if not condition:
        raise CheckFailed(label + (f": {detail}" if detail else ""))
    print(f"  PASS  {label}")


def wait_run(app: App, timeout_s: float) -> float:
    """Pump Tk until the child process has ended and its queue is drained."""
    started = time.perf_counter()
    while app._proc is not None:
        app.update()
        if time.perf_counter() - started > timeout_s:
            app._terminate_process()
            raise CheckFailed(f"child run exceeded {timeout_s:.0f} s")
        time.sleep(0.02)
    app.update()
    return time.perf_counter() - started


def log_text(app: App) -> str:
    return app.run_log.get("1.0", "end")


def clear_log(app: App) -> None:
    app.run_log.configure(state="normal")
    app.run_log.delete("1.0", "end")
    app.run_log.configure(state="disabled")


def small_project() -> Project:
    """A two-port line small enough for a short, deterministic GUI run."""
    p = Project()
    p.cell_mm = 0.5
    p.rects = [RectSpec(0, 0.0, 0.0, 6.0, 1.0)]
    p.ports = [PortSpec("P1", "line", 0, 0.0, 0.5),
               PortSpec("P2", "line", 0, 6.0, 0.5)]
    p.freqs_hz = [1e9]
    p.solver["horizontal"] = "fft"
    p.solver["direct_max"] = 0
    return p


def via_stub_project() -> Project:
    """Air via stub over PEC: a lossless far-field case with an exact check."""
    p = Project()
    p.layers = [LayerSpec("air", 1.0, 1.0, 0.0)]
    p.top, p.bottom = "open", "pec"
    p.cell_mm = 1.0
    p.margin_mm = 1.0
    p.rects = [RectSpec(0, 0.0, 0.0, 8.0, 3.0)]
    p.vias = [ViaSpec(0, 0.0, 1.5, 0.2)]
    p.ports = [PortSpec("P1", "via", 0, 0.0, 1.5, 0)]
    p.freqs_hz = [3e9]
    p.solver["horizontal"] = "dense"
    p.solver["n_z"] = 7
    return p


def load_into_app(app: App, project: Project, job: Path) -> None:
    app.project = project
    app.job_path_var.set(str(job))
    app._load_project_ui()
    app.update()


def find_help_window(app: App):
    import tkinter as tk
    for child in app.winfo_children():
        if isinstance(child, tk.Toplevel):
            return child
    return None


def run_script(args: argparse.Namespace) -> dict:
    CHECKS.clear()
    report: dict = {
        "started": datetime.now().astimezone().isoformat(),
        "checks": CHECKS,
        "timings_s": {},
        "solver": {},
        "build": {},
    }
    build = get_build_info()
    report["build"] = {
        "label": build.label(),
        "short": build.short(),
        "number": build.number,
        "commit": build.commit,
        "committed": build.committed,
        "source_modified": build.source_modified,
    }

    app = None
    try:
        t0 = time.perf_counter()
        app = App()
        app.update()
        report["timings_s"]["app_start"] = time.perf_counter() - t0
        check(app.build_var.get().startswith("Build "),
              "build stamp is visible at the top")
        check(build.short() in app.title(),
              "window title contains the build stamp")

        # Checkboxes use the check state `variable`, not `textvariable`; the
        # tooltip walk must cover both.  This pins the earlier gap where every
        # checkbutton silently had no help text.
        tip_widgets = {id(tip.widget) for tip in app._tooltips}
        checkboxes = []

        def collect_checkbuttons(widget):
            if isinstance(widget, ttk.Checkbutton):
                checkboxes.append(widget)
            for child in widget.winfo_children():
                collect_checkbuttons(child)

        collect_checkbuttons(app)
        missing_tips = [str(w.cget("text")) for w in checkboxes
                        if id(w) not in tip_widgets]
        check(checkboxes, "the GUI has checkboxes")
        check(not missing_tips, "every checkbox has a tooltip",
              ", ".join(missing_tips))

        with tempfile.TemporaryDirectory(prefix="mom2d_gui_auto_") as tmp:
            tmp = Path(tmp)
            # Work on a copy so neither the example job nor its mask/output
            # files can be modified by the automation.
            example_copy = tmp / "coupled_50mm"
            shutil.copytree(EXAMPLE, example_copy)
            job = example_copy / "coupled_50mm.json"

            t0 = time.perf_counter()
            project = Project.load_job(job)
            load_into_app(app, project, job)
            report["timings_s"]["load_50mm_job"] = time.perf_counter() - t0
            check(project.summary().count("4 port") == 1,
                  "50 mm example loads four ports")
            check(project.solver.get("subgrid") is not None,
                  "50 mm example loads its subgrid setting")

            # Automatic patches are generated when the patch field is blank.
            app.mesh_mode_var.set("subgrid")
            app.subgrid_factor_var.set("2")
            app.subgrid_patches_var.set("")
            app.show_grid.set(True)
            app.show_real.set(True)
            app.show_subgrid.set(True)
            t0 = time.perf_counter()
            app._apply_ui()
            app.update()
            report["timings_s"]["apply_auto_patches"] = time.perf_counter() - t0
            sub = app.project.solver.get("subgrid") or {}
            patches = sub.get("patches") or []
            check(bool(patches), "blank patch field generates automatic patches",
                  str(sub))
            check(sub.get("auto_patches") is True,
                  "automatic patch provenance is recorded")
            check("experimental" in app.mesh_advice_var.get(),
                  "mesh advice marks subgrid as experimental")
            estimate = app.project.estimate_mesh()
            report["solver"]["auto_patch_count"] = len(patches)
            report["solver"]["subgrid_unknowns"] = int(estimate["unknowns"])
            report["solver"]["subgrid_fine_unknowns"] = int(
                estimate["subgrid"].unknowns_before)
            check(estimate["subgrid"] is not None,
                  "subgrid estimate exposes basis counts")

            # Explicit patch coordinates must override the automatic set.
            app.subgrid_patches_var.set("8,8,10,10")
            app._apply_ui()
            app.update()
            sub = app.project.solver.get("subgrid") or {}
            check(sub.get("auto_patches") is not True,
                  "manual patch entry disables automatic provenance")
            check(len(sub.get("patches") or []) == 1,
                  "manual patch override is stored as one rectangle")
            # Return to the automatic mode for the saved job.
            app.subgrid_patches_var.set("")
            app._apply_ui()
            app.update()

            # Help must open a real top-level window and be dismissible.
            t0 = time.perf_counter()
            app._show_help()
            app.update()
            help_win = find_help_window(app)
            check(help_win is not None, "Help opens a top-level window")
            help_text = ""
            if help_win is not None:
                import tkinter as tk
                widgets = [help_win]
                while widgets:
                    w = widgets.pop()
                    widgets.extend(w.winfo_children())
                    if isinstance(w, tk.Text):
                        help_text += w.get("1.0", "end")
                help_win.destroy()
                app.update()
            report["timings_s"]["help_open_close"] = time.perf_counter() - t0
            check("Current limits" in help_text and "subgrid" in help_text,
                  "Help explains the current subgrid limit")

            # Toggle display options and verify the Layout view is unchanged.
            ax = app._preview_ax
            check(ax is not None, "layout preview exists")
            ax.set_xlim(1.0, 20.0)
            ax.set_ylim(3.0, 12.0)
            app._preview_canvas.draw()
            before = (ax.get_xlim(), ax.get_ylim())
            toggle_times = []
            for _ in range(5):
                start = time.perf_counter()
                for var in (app.show_grid, app.show_real, app.show_subgrid):
                    var.set(not var.get())
                    app._draw_layout()
                    app.update_idletasks()
                for var in (app.show_grid, app.show_real, app.show_subgrid):
                    var.set(not var.get())
                    app._draw_layout()
                    app.update_idletasks()
                toggle_times.append((time.perf_counter() - start) / 3.0)
            after = (ax.get_xlim(), ax.get_ylim())
            check(all(abs(a - b) < 1e-9 for a, b in zip(before[0], after[0]))
                  and all(abs(a - b) < 1e-9
                          for a, b in zip(before[1], after[1])),
                  "zoom survives display-option toggles",
                  f"{before} -> {after}")
            report["timings_s"]["draw_toggle_mean"] = statistics.mean(
                toggle_times)

            # Save GUI preferences and relative paths, then load in a fresh
            # App exactly as a subsequent session would.
            app.show_grid.set(False)
            app.show_real.set(False)
            app.show_subgrid.set(True)
            app.show_db.set(False)
            app.log_level_var.set("verbose")
            app.heartbeat_var.set("10")
            app.touchstone_var.set(str(tmp / "saved" / "gui.s2p"))
            app.report_var.set(str(tmp / "saved" / "gui.report.json"))
            app.currents_var.set(str(tmp / "saved" / "gui.currents.npz"))
            saved_job = tmp / "saved" / "job.json"
            app.job_path_var.set(str(saved_job))
            t0 = time.perf_counter()
            saved = app._save_job()
            app.update()
            report["timings_s"]["save_job"] = time.perf_counter() - t0
            check(saved is not None and saved.exists(),
                  "GUI saves the job and imported mask")
            raw = json.loads(saved_job.read_text(encoding="utf-8"))
            check(raw["gui"]["touchstone"] == "gui.s2p",
                  "Touchstone path is saved relative to the job")
            check(raw["gui"]["report"] == "gui.report.json",
                  "report path is saved relative to the job")
            check(raw["gui"]["currents"] == "gui.currents.npz",
                  "currents path is saved relative to the job")
            check(raw["copper_masks"]["0"]["file"] == "job_L0.npz",
                  "mask path is saved relative to the job")

            app2 = App()
            try:
                t0 = time.perf_counter()
                reloaded = Project.load_job(saved_job)
                load_into_app(app2, reloaded, saved_job)
                report["timings_s"]["reload_job"] = time.perf_counter() - t0
                check(app2.show_grid.get() is False
                      and app2.show_real.get() is False,
                      "display settings survive job reload")
                check(app2.log_level_var.get() == "verbose"
                      and app2.heartbeat_var.get() == "10",
                      "log level and heartbeat survive job reload")
                check(Path(app2.touchstone_var.get()) == tmp / "saved" / "gui.s2p",
                      "relative Touchstone path resolves from the job directory")
                check(Path(app2.report_var.get()) ==
                      tmp / "saved" / "gui.report.json",
                      "relative report path resolves from the job directory")
                check(Path(app2.currents_var.get()) ==
                      tmp / "saved" / "gui.currents.npz",
                      "relative currents path resolves from the job directory")
            finally:
                app2.destroy()

            # Use a small board for the real child-process Check and Run.
            small_job = tmp / "small" / "job.json"
            small = small_project()
            load_into_app(app, small, small_job)
            app.mesh_mode_var.set("subgrid")
            app.subgrid_patches_var.set("")
            app._apply_ui()
            app.log_level_var.set("verbose")
            app.heartbeat_var.set("10")
            app.touchstone_var.set(str(tmp / "small" / "out.s2p"))
            app.report_var.set(str(tmp / "small" / "report.json"))
            app.currents_var.set(str(tmp / "small" / "out.currents.npz"))
            clear_log(app)
            t0 = time.perf_counter()
            app._run(check=True)
            check(app._proc is not None, "Check starts a child process")
            wait_run(app, timeout_s=args.check_timeout)
            report["timings_s"]["check"] = time.perf_counter() - t0
            check_text = log_text(app)
            check("solver setup:" in check_text,
                  "Check log includes the GUI solver setup line")
            check("space done" in check_text,
                  "verbose Check log includes solver stage details")
            check("END (total runtime:" in check_text,
                  "Check log ends with the END marker")
            check(app.status_var.get() == "Check passed",
                  "Check reports success", app.status_var.get())

            # Run the same small board through the full uniform path.  This
            # exercises the result loading and tab switch as well as the solver.
            app.mesh_mode_var.set("uniform")
            app._apply_ui()
            clear_log(app)
            t0 = time.perf_counter()
            app._run()
            check(app._proc is not None, "Run starts a child process")
            wait_run(app, timeout_s=args.run_timeout)
            report["timings_s"]["run"] = time.perf_counter() - t0
            run_text = log_text(app)
            check("solver setup:" in run_text,
                  "Run log includes the GUI solver setup line")
            check("space done" in run_text,
                  "verbose Run log includes solver stage details")
            check("END (total runtime:" in run_text,
                  "Run log ends with the END marker")
            # _finish_run first sets "Solution complete"; loading the result
            # then replaces it with "Loaded ...".  Both are successful states.
            run_status = app.status_var.get()
            check(run_status in
                  ("Solution complete",
                   "Solution written, but a residual exceeded 1e-6")
                  or run_status.startswith("Loaded "),
                  "Run reports a completed solve", run_status)
            out = tmp / "small" / "out.s2p"
            report_path = tmp / "small" / "report.json"
            currents_path = tmp / "small" / "out.currents.npz"
            check(out.exists() and report_path.exists(),
                  "Run writes Touchstone and report files")
            check(currents_path.exists(),
                  "Run writes the surface-currents NPZ file")
            check("currents: file was not written" not in run_text,
                  "Run log has no missing-currents warning")
            data = json.loads(report_path.read_text(encoding="utf-8"))
            check(bool(data.get("currents", {}).get("available")),
                  "Report records the current-map export",
                  data.get("currents"))
            check(app._current_data is not None
                  and app._current_data.available,
                  "GUI loads the surface-currents maps")
            check("max |J|" in app.current_info.get(),
                  "Currents tab reports the peak surface current",
                  app.current_info.get())
            f, s, _ = read_touchstone_file(out)
            report["solver"].update({
                "cells": data.get("cells"),
                "uniform_unknowns": data.get("unknowns"),
                "ports": int(s.shape[-1]),
                "frequencies": int(len(f)),
                "residual_max": max(data.get("residual") or [0.0]),
            })
            check(report["solver"]["ports"] == 2,
                  "results contain both ports")
            check(app._result_s is not None,
                  "GUI loads the Touchstone into the Results tab")
            check(app.nb.index(app.nb.select()) == 5,
                  "GUI switches to the Results tab after a run")

            app.result_mode.set("smith")
            app._on_result_mode_changed()
            app.update_idletasks()
            check("Smith chart" in app._result_ax.get_title(),
                  "Smith view draws the reflection chart")
            check(len(app._result_ax.lines) > 2,
                  "Smith view contains the reflection traces")
            check(app._result_ax.get_window_extent().width > 350,
                  "Smith view uses a large square")
            app._add_marker_index(0)
            check(len(app.marker_tree.get_children()) == 1,
                  "marker list accepts the first point")
            check("VSWR" in app.marker_info.get(),
                  "marker readout shows VSWR for a reflection")
            app._clear_markers()
            app.result_mode.set("db")
            app._on_result_mode_changed()
            check(app._result_ax.get_aspect() == "auto"
                  and app._result_ax.get_window_extent().width > 300,
                  "dB axis resets the Smith equal aspect")
            check(not app._result_markers,
                  "markers can be cleared")

            app.fit_smoothing_var.set("0")
            app.fit_points_var.set("51")
            app.fit_extend_var.set("0")
            app._apply_curve_fit()
            check(app._curve_fit is not None and app.fit_enabled.get(),
                  "curve fit builds a fitted grid")
            check(app._curve_fit.s.shape[0] == 51,
                  "curve fit uses the requested point count")
            check("Fit:" in app.fit_info.get(),
                  "curve fit reports its method and residual")
            check("curve fit:" in app.result_info.get(),
                  "fit created in dB is shown in dB")
            app.result_mode.set("smith")
            app._on_result_mode_changed()
            check("magnitude fit hidden here" in app.result_info.get(),
                  "dB fit does not leak into Smith")
            app._apply_curve_fit()
            check("curve fit:" in app.result_info.get(),
                  "a new fit applies to the current Smith view")
            app.result_mode.set("db")
            app._on_result_mode_changed()
            check("enable SC-fit" in app.result_info.get(),
                  "Smith fit stays out of dB until SC-fit")
            app.sc_fit.set(True)
            app._update_results()
            check("curve fit:" in app.result_info.get(),
                  "SC-fit exports the Smith fit to dB")
            app.sc_fit.set(False)
            app._clear_curve_fit()
            check(app._curve_fit is None and not app.fit_enabled.get(),
                  "curve fit can be cleared")

            # v0.1.6: via weld selector and far-field export through the GUI.
            # An air via stub over PEC (lossless, no surface wave) must close
            # the energy balance; the log must say VALIDATED.
            stub_dir = tmp / "ffstub"
            stub_dir.mkdir(exist_ok=True)
            stub = via_stub_project()
            stub_job = stub_dir / "stub.json"
            load_into_app(app, stub, stub_job)
            check(app.via_weld_var.get() == "auto",
                  "via weld selector defaults to auto")
            app.far_field_var.set(True)
            app.ff_theta_var.set("15")
            app.ff_phi_var.set("30")
            app._apply_ui()
            app.touchstone_var.set(str(stub_dir / "stub.s1p"))
            app.report_var.set(str(stub_dir / "stub.report.json"))
            app.currents_var.set(str(stub_dir / "stub.currents.npz"))
            clear_log(app)
            t0 = time.perf_counter()
            app._run()
            wait_run(app, timeout_s=args.run_timeout)
            report["timings_s"]["far_field_run"] = time.perf_counter() - t0
            ff_text = log_text(app)
            ff_npz = stub_dir / "stub.farfield.npz"
            check("--far-field" in ff_text,
                  "Run passes --far-field to the solver")
            check(ff_npz.exists(), "Run writes the far-field NPZ")
            check("far field VALIDATED" in ff_text,
                  "Run log reports the validated far field", ff_text[-800:])
            check("via weld=auto" in ff_text,
                  "solver setup line names the via weld")
            sdata = json.loads((stub_dir / "stub.report.json").read_text(
                encoding="utf-8"))
            ffs = sdata.get("far_field", {})
            check(ffs.get("balance_validated") is True
                  and ffs.get("weld_neutral") is True,
                  "report far-field summary is validated and weld-neutral",
                  ffs.get("results"))
            report["solver"]["far_field"] = {
                "balance": [r.get("balance") for r in ffs.get("results", [])],
                "weld_charge_max": sdata.get("weld_charge_max"),
            }
            saved = json.loads(stub_job.read_text(encoding="utf-8"))
            check(saved["solver"].get("via_weld") == "auto"
                  and saved.get("gui", {}).get("far_field", {}).get("enabled")
                  is True,
                  "job JSON stores via weld and the far-field GUI settings")
            reloaded = Project.load_job(stub_job)
            load_into_app(app, reloaded, stub_job)
            check(app.far_field_var.get() is True
                  and app.ff_theta_var.get() == "15",
                  "far-field settings round-trip through the job file")
            app.via_weld_var.set("legacy")
            app._apply_ui()
            check(app.project.solver.get("via_weld") == "legacy",
                  "via weld legacy is applied to the project")
            check(any("legacy" in n for n in app.project.via_notes()),
                  "legacy via weld produces a warning note")
            app.ff_theta_var.set("7")
            try:
                app._far_field_settings()
                bad_step = False
            except Exception:
                bad_step = True
            check(bad_step, "a theta step that does not divide 90 is refused")
            app.far_field_var.set(False)

            if args.example_run:
                # Optional longer gate: run the real 50 mm example through the
                # GUI.  It is not enabled by default because the full reference
                # solve takes about a minute on the development machine.
                example_job = example_copy / "coupled_50mm.json"
                example = Project.load_job(example_job)
                load_into_app(app, example, example_job)
                app.mesh_mode_var.set("uniform"
                                      if args.example_uniform else "subgrid")
                app.subgrid_patches_var.set("")
                app._apply_ui()
                app.log_level_var.set("verbose")
                app.heartbeat_var.set("10")
                app.touchstone_var.set(str(tmp / "example.s2p"))
                app.report_var.set(str(tmp / "example.report.json"))
                clear_log(app)
                t0 = time.perf_counter()
                app._run()
                wait_run(app, timeout_s=args.example_timeout)
                report["timings_s"]["example_run"] = time.perf_counter() - t0
                check((tmp / "example.s2p").exists(),
                      "50 mm GUI Run writes Touchstone")
                check("solver setup:" in log_text(app)
                      and "END (total runtime:" in log_text(app),
                      "50 mm GUI Run has setup and END log lines")
                edata = json.loads(
                    (tmp / "example.report.json").read_text(encoding="utf-8"))
                report["solver"]["example"] = {
                    "cells": edata.get("cells"),
                    "unknowns": edata.get("unknowns"),
                    "residual_max": max(edata.get("residual") or [0.0]),
                    "mesh": "uniform" if args.example_uniform else "subgrid",
                }

        report["ok"] = True
        report["verdict"] = (
            "GUI actions passed on the current build.  Action latency is small "
            "compared with solver runtime; the remaining decision is meshing, "
            "not GUI responsiveness."
        )
    except Exception as exc:
        report["ok"] = False
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        print(f"\nFAILED: {report['error']}\n{report['traceback']}")
    finally:
        if app is not None:
            try:
                app.destroy()
            except Exception:
                pass
        report["finished"] = datetime.now().astimezone().isoformat()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, default=None,
                        help="write the benchmark report to this JSON path")
    parser.add_argument("--check-timeout", type=float, default=120.0)
    parser.add_argument("--run-timeout", type=float, default=300.0)
    parser.add_argument("--example-run", action="store_true",
                        help="also run the full 50 mm example through the GUI")
    parser.add_argument("--example-uniform", action="store_true",
                        help="use a uniform mesh for --example-run")
    parser.add_argument("--example-timeout", type=float, default=900.0)
    args = parser.parse_args(argv)
    try:
        report = run_script(args)
    except Exception as exc:  # pragma: no cover - display/init failure
        print(f"GUI automation could not start: {exc}")
        return 2
    print("\nGUI automation summary")
    print(f"  build: {report['build'].get('label')}")
    passed = sum(1 for c in report["checks"] if c["ok"])
    print(f"  checks: {passed}/{len(report['checks'])} passed")
    for key, value in report["timings_s"].items():
        print(f"  {key}: {value:.3f} s")
    if "solver" in report and report["solver"]:
        print(f"  solver: {json.dumps(report['solver'], sort_keys=True)}")
    if report.get("ok"):
        print("  result: PASS")
    else:
        print(f"  result: FAIL - {report.get('error')}")
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n",
                             encoding="utf-8")
        print(f"  report: {args.json}")
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
