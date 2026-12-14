"""Generate a 200 mm-style GUI project for a shorter coupled section.

The geometry is the same cross-section as the 200 mm example:

* 2.54 mm traces, 5.08 mm edge gap, 6 mm launch pads;
* 10 mm of pad/launch length at each end, so board length = length + 20 mm;
* 1.651 mm FR-4, eps_r = 4.7, lossless;
* four ports in benchmark order.

The top Gerber, bottom/outline/drill reference Gerbers and the GUI job/mask
are written into ``--out``.  The 100 mm and 50 mm examples are generated with
this script; the original 200 mm example remains in its own directory.

    $env:PYTHONPATH='src'
    python examples\gui\make_coupled_project.py --length 100 --out examples\gui\coupled_100mm
    python examples\gui\make_coupled_project.py --length 50  --out examples\gui\coupled_50mm
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gui.state import LayerSpec, PortSpec, Project  # noqa: E402

TRACE_W = 2.54
GAP = 5.08
H = 1.651
ER = 4.7
PAD = 6.0
BOARD_W = 20.0
X0 = 10.0
Y_TOP = 13.81
Y_BOT = 6.19


def _g(v: float) -> int:
    return int(round(v * 1_000_000))


def _header(fh, title: str) -> None:
    fh.write("%FSLAX46Y46*%\n")
    fh.write("%MOMM*%\n")
    fh.write(f"G04 {title}*\n")
    fh.write("G01*\n")


def write_gerbers(out: Path, length: float) -> None:
    out.mkdir(parents=True, exist_ok=True)
    x1 = X0 + length
    board = length + 20.0

    top = out / "coupled_lines_top.gbr"
    with top.open("w", encoding="ascii", newline="\n") as fh:
        _header(fh, "Coupled microstrip - top copper")
        fh.write("%ADD10C,2.540000*%\n")
        fh.write("%ADD11R,6.000000X6.000000*%\n")
        fh.write("D10*\n")
        for y in (Y_TOP, Y_BOT):
            fh.write(f"X{_g(X0)}Y{_g(y)}D02*\n")
            fh.write(f"X{_g(x1)}Y{_g(y)}D01*\n")
        fh.write("D11*\n")
        for x in (X0, x1):
            for y in (Y_TOP, Y_BOT):
                fh.write(f"X{_g(x)}Y{_g(y)}D03*\n")
        fh.write("M02*\n")

    bottom = out / "coupled_lines_bottom.gbr"
    with bottom.open("w", encoding="ascii", newline="\n") as fh:
        _header(fh, "Coupled microstrip - ground plane")
        fh.write(f"%ADD10R,{board:.6f}X{BOARD_W:.6f}*%\n")
        fh.write("D10*\n")
        fh.write(f"X{_g(board / 2)}Y{_g(BOARD_W / 2)}D03*\n")
        fh.write("M02*\n")

    outline = out / "coupled_lines_outline.gbr"
    with outline.open("w", encoding="ascii", newline="\n") as fh:
        _header(fh, "Coupled microstrip - board outline")
        fh.write("%ADD10C,0.150000*%\n")
        fh.write("D10*\n")
        points = [(0.0, 0.0), (board, 0.0), (board, BOARD_W),
                  (0.0, BOARD_W), (0.0, 0.0)]
        fh.write(f"X{_g(points[0][0])}Y{_g(points[0][1])}D02*\n")
        for x, y in points[1:]:
            fh.write(f"X{_g(x)}Y{_g(y)}D01*\n")
        fh.write("M02*\n")

    drill = out / "coupled_lines.drl"
    holes = [(5.0, 5.0), (board - 5.0, 5.0),
             (5.0, BOARD_W - 5.0), (board - 5.0, BOARD_W - 5.0)]
    with drill.open("w", encoding="ascii", newline="\n") as fh:
        fh.write("M48\n")
        fh.write("; Excellon drill - 3.2 mm mounting holes\n")
        fh.write("FMAT,2\n")
        fh.write("METRIC,TZ\n")
        fh.write("T1C3.200\n%\nG90\nG05\nT1\n")
        for x, y in holes:
            fh.write(f"X{x:.3f}Y{y:.3f}\n")
        fh.write("M30\n")


def make_project(out: Path, length: float, cell_mm: float,
                 margin_mm: float) -> Project:
    write_gerbers(out, length)
    project = Project()
    project.layers = [LayerSpec("FR-4", H, ER, 0.0)]
    project.top = "open"
    project.bottom = "pec"
    project.cell_mm = float(cell_mm)
    project.margin_mm = float(margin_mm)
    project.freqs_hz = [1e9]
    project.solver.update({
        "z0": 50.0, "horizontal": "fft", "n_z": 11,
        "nseg": 2, "direct_max": 0,
    })
    project.import_gerber(out / "coupled_lines_top.gbr", 0)
    x_right = X0 + length + PAD / 2
    project.ports = [
        PortSpec("P1", "line", 0, X0 - PAD / 2, Y_TOP),
        PortSpec("P2", "line", 0, x_right, Y_TOP),
        PortSpec("P3", "line", 0, X0 - PAD / 2, Y_BOT),
        PortSpec("P4", "line", 0, x_right, Y_BOT),
    ]
    project.validate()
    return project


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--length", type=float, required=True,
                    help="coupled trace length / mm")
    ap.add_argument("--out", required=True, help="example directory")
    ap.add_argument("--cell", type=float, default=1.0, help="cell size / mm")
    ap.add_argument("--margin", type=float, default=1.0,
                    help="y margin above/below copper / mm")
    args = ap.parse_args(argv)

    out = Path(args.out)
    project = make_project(out, args.length, args.cell, args.margin)
    job = out / f"coupled_{args.length:g}mm.json"
    project.save_job(job)
    mask = project.mask_for(0)
    print(f"wrote {job}")
    print(f"cell={args.cell:g} mm mask={mask.shape[1]}x{mask.shape[0]} "
          f"copper_cells={int(mask.sum())}")
    print(f"extent={project.target_extent()}")
    for p in project.ports:
        print(f"  {p.name}: x={p.x_mm:g} mm y={p.y_mm:g} mm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
