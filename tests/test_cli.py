"""CLI switches: check, quiet/summary, overrides, cache, plot, batch, adaptive block."""

from __future__ import annotations

import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.cli import main                       # noqa: E402
from mom2d.sparams import read_touchstone        # noqa: E402

BASE = {
    "version": 1,
    "stackup": {"layers": [{"h_mm": 0.508, "eps_r": 3.66, "tan_d": 0.0}],
                "top": "open", "bottom": "pec"},
    "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
    "copper": {"0": [{"x0_mm": 0, "y0_mm": 0, "x1_mm": 6, "y1_mm": 3}]},
    "ports": [{"name": "P1", "type": "line", "layer": 0, "x_mm": 0, "y_mm": 1.5},
              {"name": "P2", "type": "line", "layer": 0, "x_mm": 6, "y_mm": 1.5}],
    "sweep": {"f_hz": [1e9]},
    "solver": {"z0": 50.0},
}


def _write(tmp, spec, name="job.json"):
    p = pathlib.Path(tmp) / name
    p.write_text(json.dumps(spec), encoding="utf-8")
    return p


class CliSwitches(unittest.TestCase):
    def test_version(self):
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)

    def test_check_refuses_without_solving(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "check.s2p"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["run", str(p), "-o", str(out), "--check", "--summary"])
            self.assertEqual(rc, 0)
            self.assertFalse(out.exists())
            self.assertIn("ports", buf.getvalue())
            bad = dict(BASE)
            bad["stackup"] = {"layers": [{"h_mm": 0.508, "eps_r": 0.0}],
                              "top": "open", "bottom": "pec"}
            p2 = _write(tmp, bad, "bad.json")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["run", str(p2), "--check"]), 2)

    def test_summary_and_quiet(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "a.s2p"
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["run", str(p), "-o", str(out), "--summary"]), 0)
            self.assertTrue(out.exists())
            self.assertIn("max residual", buf.getvalue())
            out2 = pathlib.Path(tmp) / "b.s2p"
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                self.assertEqual(main(["run", str(p), "-o", str(out2), "--quiet"]), 0)
            self.assertEqual(buf2.getvalue(), "")
            self.assertTrue(out2.exists())

    def test_frequency_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "f.s2p"
            self.assertEqual(main(["run", str(p), "-o", str(out), "--freqs",
                                   "1e9", "2e9", "--summary"]), 0)
            f, _, _ = read_touchstone(str(out))
            self.assertEqual([float(x) for x in f], [1e9, 2e9])
            out2 = pathlib.Path(tmp) / "g.s2p"
            self.assertEqual(main(["run", str(p), "-o", str(out2), "--f-min",
                                   "1e9", "--f-max", "2e9", "--n-points", "3",
                                   "--summary"]), 0)
            f2, _, _ = read_touchstone(str(out2))
            self.assertEqual(len(f2), 3)

    def test_z0_and_direct_max(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "z.s2p"
            rep = pathlib.Path(tmp) / "z.json"
            self.assertEqual(main(["run", str(p), "-o", str(out), "--z0", "75",
                                   "--direct-max", "0", "--restart", "50",
                                   "--report", str(rep),
                                   "--quiet"]), 0)
            data = json.loads(rep.read_text(encoding="utf-8"))
            self.assertEqual(data["z0"], 75.0)
            _, _, z = read_touchstone(str(out))
            self.assertEqual(float(z), 75.0)

    def test_cache_reuses_solutions(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            cdir = pathlib.Path(tmp) / "cache"
            o1 = pathlib.Path(tmp) / "c1.s2p"
            o2 = pathlib.Path(tmp) / "c2.s2p"
            self.assertEqual(main(["run", str(p), "-o", str(o1), "--cache",
                                   str(cdir), "--quiet"]), 0)
            files = list(cdir.glob("*.npz"))
            self.assertTrue(files)
            self.assertEqual(main(["run", str(p), "-o", str(o2), "--resume",
                                   str(cdir), "--quiet"]), 0)
            _, a, _ = read_touchstone(str(o1))
            _, b, _ = read_touchstone(str(o2))
            self.assertLess(abs(a - b).max(), 1e-14)
            # z0 changes the loaded system, so 75 ohm must not read the
            # 50 ohm cache entry (the written z0 would then lie about S).
            o3 = pathlib.Path(tmp) / "c3.s2p"
            self.assertEqual(main(["run", str(p), "-o", str(o3), "--cache",
                                   str(cdir), "--z0", "75", "--quiet"]), 0)
            _, c, z = read_touchstone(str(o3))
            self.assertEqual(float(z), 75.0)
            self.assertGreater(abs(c - a).max(), 1e-3)

    def test_plot(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, BASE)
            out = pathlib.Path(tmp) / "p.s2p"
            png = pathlib.Path(tmp) / "p.png"
            self.assertEqual(main(["run", str(p), "-o", str(out), "--plot",
                                   str(png), "--quiet"]), 0)
            self.assertTrue(png.exists())
            self.assertGreater(png.stat().st_size, 1000)

    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = _write(tmp, BASE, "a.json")
            p2 = _write(tmp, BASE, "b.json")
            od = pathlib.Path(tmp) / "out"
            self.assertEqual(main(["batch", str(p1), str(p2), "--out-dir",
                                   str(od), "--quiet"]), 0)
            self.assertTrue((od / "a.sNp").exists())
            self.assertTrue((od / "b.sNp").exists())

    def test_batch_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = _write(tmp, BASE, "a.json")
            p2 = _write(tmp, BASE, "b.json")
            od = pathlib.Path(tmp) / "out"
            self.assertEqual(main(["batch", str(p1), str(p2), "--out-dir",
                                   str(od), "--check", "--quiet"]), 0)
            self.assertFalse((od / "a.sNp").exists())
            self.assertFalse((od / "b.sNp").exists())
            bad = dict(BASE)
            bad["stackup"] = {"layers": [{"h_mm": 0.508, "eps_r": 0.0}],
                              "top": "open", "bottom": "pec"}
            p3 = _write(tmp, bad, "bad.json")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["batch", str(p3), "--out-dir", str(od),
                                       "--check", "--quiet"]), 2)

    def test_job_level_adaptive_block(self):
        spec = dict(BASE)
        spec["sweep"] = {"f_hz": [1e9, 2e9],
                         "adaptive": {"tol": 0.01, "max_points": 41}}
        with tempfile.TemporaryDirectory() as tmp:
            p = _write(tmp, spec)
            out = pathlib.Path(tmp) / "adapt.s2p"
            rep = pathlib.Path(tmp) / "adapt.json"
            self.assertEqual(main(["run", str(p), "-o", str(out), "--report",
                                   str(rep), "--quiet"]), 0)
            data = json.loads(rep.read_text(encoding="utf-8"))
            self.assertIn("adaptive", data)
            self.assertGreaterEqual(len(data["freqs_hz"]), 2)


if __name__ == "__main__":
    unittest.main()
