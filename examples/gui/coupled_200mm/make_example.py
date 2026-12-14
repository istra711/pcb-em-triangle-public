"""Rebuild the GUI example for IEEE-EMC benchmark 5.3.4.4.

The example is the 200 mm coupled section of the benchmark coupon: two
2.54 mm traces, 5.08 mm edge gap, 1.651 mm FR-4 (eps_r = 4.7), and four 6 mm
launch pads.  Copper comes from the top Gerber; the bottom reference is the
solver's PEC ground.

    $env:PYTHONPATH='src'
    python examples\gui\coupled_200mm\make_example.py
    python examples\gui\coupled_200mm\make_example.py --cell 0.5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gui.state import LayerSpec, PortSpec, Project  # noqa: E402

HERE = Path(__file__).resolve().parent
TOP = HERE / "coupled_lines_top.gbr"


def build(cell_mm: float, margin_mm: float) -> Project:
    project = Project()
    project.layers = [LayerSpec("FR-4", 1.651, 4.7, 0.0)]
    project.top = "open"
    project.bottom = "pec"
    project.cell_mm = float(cell_mm)
    project.margin_mm = float(margin_mm)
    project.freqs_hz = [1e9]
    project.solver.update({
        "z0": 50.0,
        "horizontal": "fft",
        "n_z": 11,
        "nseg": 2,
        "direct_max": 0,
    })
    project.import_gerber(TOP, 0)
    # Benchmark order: top-left, top-right, bottom-left, bottom-right.
    # The y values select the launch-pad edge runs; build() snaps to the
    # containing row.  They are the trace centres (13.81 / 6.19 mm).
    project.ports = [
        PortSpec("P1", "line", 0, 7.0, 13.81),
        PortSpec("P2", "line", 0, 213.0, 13.81),
        PortSpec("P3", "line", 0, 7.0, 6.19),
        PortSpec("P4", "line", 0, 213.0, 6.19),
    ]
    project.validate()
    return project


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cell", type=float, default=1.0, help="cell size / mm")
    ap.add_argument("--margin", type=float, default=1.0,
                    help="y margin above/below the copper bbox / mm")
    ap.add_argument("--out", default=str(HERE / "coupled_200mm.json"),
                    help="job JSON output")
    args = ap.parse_args(argv)

    project = build(args.cell, args.margin)
    out = Path(args.out)
    project.save_job(out)
    mask = project.mask_for(0)
    print(f"wrote {out}")
    print(f"cell={args.cell:g} mm mask={mask.shape[1]}x{mask.shape[0]} "
          f"copper_cells={int(mask.sum())}")
    print(f"extent={project.target_extent()}")
    for p in project.ports:
        print(f"  {p.name}: x={p.x_mm:g} mm y={p.y_mm:g} mm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
