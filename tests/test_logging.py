"""Staged logging: levels, file output, CLI option and job stage lines."""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import build_parser
from mom2d.job import run_job
from mom2d.log import LEVELS, Progress


class TestProgress(unittest.TestCase):
    def test_levels_filter(self):
        for level, expect_event, expect_stage, expect_detail in (
                ("off", False, False, False),
                ("normal", True, False, False),
                ("verbose", True, True, False),
                ("full", True, True, True)):
            stream = io.StringIO()
            log = Progress(level, stream=stream)
            log.event("event")
            log.stage("stage")
            log.detail("detail")
            text = stream.getvalue()
            self.assertEqual("event" in text, expect_event, level)
            self.assertEqual("stage" in text, expect_stage, level)
            self.assertEqual("detail" in text, expect_detail, level)

    def test_file_and_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "run.log"
            stream = io.StringIO()
            log = Progress("verbose", stream=stream, path=str(path))
            log.stage("build done", unknowns=123, elapsed="1.00s")
            log.close()
            text = path.read_text(encoding="utf-8")
        self.assertIn("build done", text)
        self.assertIn("unknowns=123", text)
        self.assertIn("elapsed=1.00s", text)

    def test_unknown_level_rejected(self):
        with self.assertRaises(ValueError):
            Progress("loud")
        self.assertEqual(set(LEVELS), {"off", "normal", "verbose", "full"})

    def test_cli_option(self):
        args = build_parser().parse_args(
            ["run", "x.json", "--log-level", "full", "--log-file", "r.log"])
        self.assertEqual(args.log_level, "full")
        self.assertEqual(args.log_file, "r.log")


class TestJobStageLogging(unittest.TestCase):
    def test_log_file_has_frequency_progress_and_summary(self):
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.25,
                              "x1_mm": 6.0, "y1_mm": 1.75}]},
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 0,
                       "x_mm": 6.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9, 1.5e9]},
            "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                       "nseg": 2},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "j.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "j.s2p"
            log_path = pathlib.Path(tmp) / "run.log"
            run_job(p, out=out, workers=1, log_level="off",
                    log_file=str(log_path))
            text = log_path.read_text(encoding="utf-8")
        for needle in ("sweep start", "frequency start", "frequency done",
                       "eta", "sweep summary", "finish=",
                       "f_ghz=1.000000", "f_ghz=1.500000"):
            self.assertIn(needle, text)

    def test_job_prints_stage_lines(self):
        job = {
            "version": 1,
            "stackup": {"layers": [{"h_mm": 0.5, "eps_r": 3.66,
                                    "tan_d": 0.0}],
                        "top": "open", "bottom": "pec"},
            "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
            "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 1.25,
                              "x1_mm": 6.0, "y1_mm": 1.75}]},
            "ports": [{"name": "P1", "type": "line", "layer": 0,
                       "x_mm": 0.0, "y_mm": 1.5},
                      {"name": "P2", "type": "line", "layer": 0,
                       "x_mm": 6.0, "y_mm": 1.5}],
            "sweep": {"f_hz": [1e9]},
            "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                       "nseg": 2},
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "j.json"
            p.write_text(json.dumps(job), encoding="utf-8")
            out = pathlib.Path(tmp) / "j.s2p"
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                run_job(p, out=out, log_level="full")
            text = buf.getvalue()
        for needle in ("sweep start", "build start", "build done",
                       "solve start", "frequency done", "sweep done"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
