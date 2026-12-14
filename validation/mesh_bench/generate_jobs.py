"""Generate small planar jobs for meshing experiments.

The jobs deliberately use dimensions that are integer multiples of both the
coarse and fine cells (2.54 / 5.08 / 7.62 mm family).  They are small enough
to run side by side, but still contain the three effects that matter for the
meshing decision:

* a long uniform transmission line;
* a coupled pair (crosstalk and gap sensitivity);
* a width step and an open stub (local field concentration).

Run from the repository root:

    python validation/mesh_bench/generate_jobs.py

The generated JSON files are written next to this script in ``jobs/``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gui.state import PortSpec, Project, RectSpec  # noqa: E402

# 2.54 mm trace, 2.54 mm gap, 5.08 mm centre spacing.  Both cells divide
# 2.54 and 7.62 mm, so the trace and gap widths stay exact.
COARSE = 1.27
FINE = 0.635
LENGTH = 20.32
WIDTH = 2.54
GAP = 2.54
Y0 = 6.35


def _base(cell: float) -> Project:
    p = Project()
    p.cell_mm = cell
    p.margin_mm = 1.0
    p.layers[0].h_mm = 1.651
    p.layers[0].eps_r = 4.7
    p.layers[0].tan_d = 0.02
    p.top = "open"
    p.bottom = "pec"
    p.freqs_hz = [1e9]
    p.solver.update({
        "z0": 50.0,
        "tol": 1e-9,
        "maxiter": 2000,
        "n_z": 11,
        "order": 2,
        "horizontal": "fft",
        "direct_max": 0,
        "nseg": 2,
    })
    return p


def _add_line(p: Project, x0: float, y0: float, x1: float, y1: float) -> None:
    p.rects.append(RectSpec(0, x0, y0, x1, y1))


def _add_ports(p: Project, ys) -> None:
    for k, y in enumerate(ys):
        p.ports.append(PortSpec(f"P{2 * k + 1}", "line", 0, 0.0, y))
        p.ports.append(PortSpec(f"P{2 * k + 2}", "line", 0, LENGTH, y))


def straight(cell: float) -> Project:
    p = _base(cell)
    _add_line(p, 0.0, Y0, LENGTH, Y0 + WIDTH)
    _add_ports(p, [Y0 + 0.5 * WIDTH])
    return p


def coupled(cell: float) -> Project:
    p = _base(cell)
    _add_line(p, 0.0, Y0, LENGTH, Y0 + WIDTH)
    _add_line(p, 0.0, Y0 + WIDTH + GAP, LENGTH, Y0 + 2 * WIDTH + GAP)
    _add_ports(p, [Y0 + 0.5 * WIDTH,
                   Y0 + WIDTH + GAP + 0.5 * WIDTH])
    return p


def step(cell: float) -> Project:
    p = _base(cell)
    mid = 10.16
    wide = WIDTH
    narrow = 1.27
    yc = Y0 + 0.5 * WIDTH
    _add_line(p, 0.0, Y0, mid, Y0 + wide)
    _add_line(p, mid, yc - 0.5 * narrow, LENGTH, yc + 0.5 * narrow)
    _add_ports(p, [yc])
    return p


def stub(cell: float) -> Project:
    p = _base(cell)
    _add_line(p, 0.0, Y0, LENGTH, Y0 + WIDTH)
    # Open-circuited branch, one narrow trace wide.
    _add_line(p, 8.89, Y0 + WIDTH, 10.16, Y0 + WIDTH + 5.08)
    _add_ports(p, [Y0 + 0.5 * WIDTH])
    return p


CASES = {
    "straight": straight,
    "coupled": coupled,
    "step": step,
    "stub": stub,
}


def _with_subgrid(p: Project, patches=None) -> None:
    p.solver["subgrid"] = {"factor": 2}
    if patches:
        p.solver["subgrid"]["patches"] = patches


def write_jobs(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, make in CASES.items():
        for label, cell in (("coarse", COARSE), ("fine", FINE)):
            p = make(cell)
            path = out / f"{name}_{label}.json"
            p.save_job(path)
            written.append(path)

        p = make(FINE)
        _with_subgrid(p)
        path = out / f"{name}_fine_subgrid.json"
        p.save_job(path)
        written.append(path)

        # Keep the discontinuity region fine; the rest can aggregate.
        # Coordinates are physical mm and are intentionally a little wider
        # than the feature so the patch edge is not on the singular edge.
        patches = {
            "straight": None,
            "coupled": [[8.0, 6.0, 12.0, 14.0]],
            "step": [[8.0, 6.0, 12.0, 9.0]],
            "stub": [[8.0, 6.0, 12.0, 14.0]],
        }[name]
        if patches:
            p = make(FINE)
            _with_subgrid(p, patches)
            path = out / f"{name}_fine_patch.json"
            p.save_job(path)
            written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(Path(__file__).parent / "jobs"))
    args = parser.parse_args()
    out = Path(args.out)
    written = write_jobs(out)
    for path in written:
        print(path.relative_to(ROOT))
    print(f"{len(written)} jobs written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
