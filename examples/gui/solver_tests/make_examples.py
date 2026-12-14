"""Generate GUI example projects for solver testing.

Each project is a plain GUI job JSON: open it with ``run_gui.bat <file>`` or
run it with ``python -m mom2d.cli run <file>``.  The geometries are chosen so
that the different solver paths are exercised:

* a 50 ohm line at 0.5 / 0.1 / 0.05 mm (coarse, direct LU, BTTB);
* a U-bend with both ports on the same edge;
* a four-port coupled pair;
* an open-stub notch filter;
* a rectangular patch antenna with a single S11 port;
* a square ring resonator side-coupled to a line, with no galvanic contact.

Run this script from the repository root:

    $env:PYTHONPATH='src'
    python examples\\gui\\solver_tests\\make_examples.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from mom2d.gui.state import LayerSpec, PortSpec, Project, RectSpec  # noqa: E402
from mom2d.touchstone import read_touchstone_file  # noqa: E402

OUT = Path(__file__).resolve().parent
FR4_LINE = dict(name="FR-4", h_mm=0.254, eps_r=3.66, tan_d=0.0)
FR4_THICK = dict(name="FR-4", h_mm=0.8, eps_r=4.4, tan_d=0.0)


def _project(layer: dict, cell_mm: float, margin_mm: float,
             rects: list[RectSpec], ports: list[PortSpec],
             freqs: list[float]) -> Project:
    p = Project()
    p.layers = [LayerSpec(**layer)]
    p.top = "open"
    p.bottom = "pec"
    p.cell_mm = float(cell_mm)
    p.margin_mm = float(margin_mm)
    p.rects = list(rects)
    p.ports = list(ports)
    p.freqs_hz = [float(f) for f in freqs]
    p.solver.update({"z0": 50.0, "horizontal": "fft", "n_z": 11,
                     "nseg": 2, "tol": 1e-9})
    p.validate()
    return p


def line_50ohm(cell_mm: float, margin_mm: float) -> Project:
    # 25 mm x 0.5 mm microstrip, both ports at the x edges.
    rects = [RectSpec(0, 0.0, 4.75, 25.0, 5.25)]
    ports = [PortSpec("P1", "line", 0, 0.0, 5.0),
             PortSpec("P2", "line", 0, 25.0, 5.0)]
    return _project(FR4_LINE, cell_mm, margin_mm, rects, ports, [1e9])


def u_bend() -> Project:
    # 0.5 mm line: two 15 mm arms joined by a 0.5 mm vertical connector.
    rects = [
        RectSpec(0, 0.0, 2.0, 15.0, 2.5),
        RectSpec(0, 0.0, 6.0, 15.0, 6.5),
        RectSpec(0, 14.5, 2.0, 15.0, 6.5),
    ]
    ports = [PortSpec("P1", "line", 0, 0.0, 2.25),
             PortSpec("P2", "line", 0, 0.0, 6.25)]
    return _project(FR4_THICK, 0.25, 1.0, rects, ports,
                    [1e9, 2e9, 3e9, 4e9, 5e9])


def coupled_pair() -> Project:
    # Two 2 mm lines with a 1 mm gap, four ports.
    rects = [
        RectSpec(0, 0.0, 2.0, 20.0, 4.0),
        RectSpec(0, 0.0, 5.0, 20.0, 7.0),
    ]
    ports = [PortSpec("P1", "line", 0, 0.0, 3.0),
             PortSpec("P2", "line", 0, 20.0, 3.0),
             PortSpec("P3", "line", 0, 0.0, 6.0),
             PortSpec("P4", "line", 0, 20.0, 6.0)]
    return _project(FR4_THICK, 0.5, 1.0, rects, ports,
                    [1e9, 2e9, 3e9])


def stub_notch() -> Project:
    # 25 mm line with a 8.9 mm open stub at the centre.
    rects = [
        RectSpec(0, 0.0, 4.75, 25.0, 5.25),
        RectSpec(0, 10.0, 5.25, 10.5, 14.15),
    ]
    ports = [PortSpec("P1", "line", 0, 0.0, 5.0),
             PortSpec("P2", "line", 0, 25.0, 5.0)]
    return _project(FR4_LINE, 0.25, 1.0, rects, ports,
                    [1e9, 2e9, 3e9, 4e9, 5e9, 6e9, 7e9, 8e9, 9e9, 10e9])


def patch_5ghz() -> Project:
    # 14 x 12 mm patch, 1 mm feed line, single S11 port.
    rects = [
        RectSpec(0, 10.0, 10.0, 24.0, 22.0),
        RectSpec(0, 0.0, 15.5, 10.0, 16.5),
    ]
    ports = [PortSpec("P1", "line", 0, 0.0, 16.0)]
    return _project(FR4_THICK, 0.25, 1.0, rects, ports,
                    [4.0e9, 4.25e9, 4.5e9, 4.75e9, 5.0e9, 5.25e9,
                     5.5e9, 5.75e9, 6.0e9])


def ring_resonator() -> Project:
    # 50 ohm through line with a 16 x 16 mm square ring resonator.  The
    # 0.25 mm gap is the only coupling; there is no galvanic contact.
    rects = [
        RectSpec(0, 0.0, 4.25, 40.0, 5.75),
        RectSpec(0, 7.0, 6.0, 23.0, 7.5),
        RectSpec(0, 7.0, 20.5, 23.0, 22.0),
        RectSpec(0, 7.0, 7.5, 8.5, 20.5),
        RectSpec(0, 21.5, 7.5, 23.0, 20.5),
    ]
    ports = [PortSpec("P1", "line", 0, 0.0, 5.0),
             PortSpec("P2", "line", 0, 40.0, 5.0)]
    p = _project(FR4_THICK, 0.25, 1.0, rects, ports,
                 [2.8e9, 2.9e9, 3.0e9, 3.1e9, 3.2e9])
    p.extent_mm = (0.0, 0.0, 40.0, 24.0)
    p.validate()
    return p


CASES = {
    "line_50ohm_coarse.json": line_50ohm(0.5, 2.0),
    "line_50ohm_0100um.json": line_50ohm(0.1, 1.0),
    "line_50ohm_0050um.json": line_50ohm(0.05, 0.5),
    "u_bend_delay.json": u_bend(),
    "coupled_pair_4port.json": coupled_pair(),
    "stub_notch.json": stub_notch(),
    "patch_5ghz.json": patch_5ghz(),
    "ring_resonator.json": ring_resonator(),
}


def attach_results(project: Project, path: Path) -> bool:
    """Embed the precomputed Touchstone/report so the example opens with data."""
    s2p = path.with_suffix(".s2p")
    if not s2p.exists():
        return False
    freqs, s, z0 = read_touchstone_file(str(s2p))
    s = np.asarray(s, dtype=complex)
    project.results = {
        "source": s2p.name,
        "freq_hz": np.asarray(freqs, dtype=float).tolist(),
        "s_real": np.real(s).tolist(),
        "s_imag": np.imag(s).tolist(),
        "z0": np.asarray(z0, dtype=float).tolist(),
    }
    report = path.with_suffix(".report.json")
    if report.exists():
        project.results["report"] = json.loads(report.read_text())
    return True


def main() -> int:
    for name, project in CASES.items():
        path = OUT / name
        embedded = attach_results(project, path)
        project.save_job(path)
        print(f"wrote {path}"
              + (" (results embedded)" if embedded else " (no results yet)"))
        print(f"  cell={project.cell_mm:g} mm, ports={len(project.ports)}, "
              f"freqs={len(project.freqs_hz)}, "
              f"solver={project.solver.get('toeplitz_direct')}/"
              f"{project.solver.get('toeplitz_max_unknowns')}/"
              f"{project.solver.get('terminal_workers')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
