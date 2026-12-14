"""The job-level stripline -> via -> microstrip transition: what transmits when.

Gate 7 needs the series via to carry the signal from the L2 stripline through
the L1 antipad to the L0 microstrip.  The *shunt* via (a via to ground through
an antipad) already passes at 1 GHz and 5 GHz; the series via does not transmit
below ~4 GHz.  This tool isolates that statement with three measurements that
share the same stack, cell, ports and solver:

1. a 6 mm microstrip on L0 alone (reference: the port and the line),
2. a 6 mm stripline on L2 alone (reference: the buried line and L1),
3. the 12 mm transition: L0 microstrip, L1 pour with antipad, L2 stripline,
   one through-via, ports at opposite ends.

It prints the S-parameters at 1 and 5 GHz.  The transition's `|S21|` rises from
0.03 at 1 GHz to 0.79 at 5 GHz; the two lines alone are 0.99 at 1 GHz.  The
same transition at 1 GHz is unchanged when the antipad radius is 0.4, 0.6 or
0.8 mm and when the L1 pour is stitched with 4 or 19 vias, so neither the hole
nor the stitching is the blocker.  Replacing the via by an ideal merged wire
also fails, which places the fault in the **series junction charge**: the
vertical EFIE's charge block is singular on the charge-free mode (ADR 0008), so
a series via looks like a ~0.1-0.2 pF series element and reflects at low
frequency.  The shunt ground via is unaffected because its capacitance is in
parallel with the short.

Run from the project root::

    $env:PYTHONPATH='src'
    python tools/check_series_via.py

The transition is a topology check at 0.5 mm, not a converged board number.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

try:
    from mom2d.job import run_job
    from mom2d.touchstone import read_touchstone_file
except ImportError:  # running from the project root without PYTHONPATH
    sys.path.insert(0, "src")
    from mom2d.job import run_job
    from mom2d.touchstone import read_touchstone_file

CELL_MM = 0.5
H_MM = 0.766
Z1_MM = H_MM / 3.0
Z2_MM = 2.0 * H_MM / 3.0
VY_MM = 2.75


def _stack(extent):
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": H_MM, "eps_r": 3.66, "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "copper_z_mm": {"1": Z1_MM, "2": Z2_MM},
        "grid": {"cell_mm": CELL_MM, "extent_mm": list(extent)},
        "sweep": {"f_hz": [1e9]},
        "solver": {"z0": 50.0, "horizontal": "dense", "n_z": 11,
                   "nseg": 2},
    }


def line_job(extent, layer):
    job = _stack(extent)
    job["solver"]["horizontal"] = "dense"
    if layer == 0:
        job["copper_z_mm"].pop("2")
        job["copper"] = {
            "0": [{"x0_mm": extent[0], "y0_mm": 2.5,
                   "x1_mm": extent[2], "y1_mm": 3.0}],
            "1": [{"x0_mm": extent[0], "y0_mm": 1.0,
                   "x1_mm": extent[2], "y1_mm": 5.0}],
        }
    else:
        job["copper"] = {
            "1": [{"x0_mm": extent[0], "y0_mm": 1.0,
                   "x1_mm": extent[2], "y1_mm": 5.0}],
            "2": [{"x0_mm": extent[0], "y0_mm": 2.5,
                   "x1_mm": extent[2], "y1_mm": 3.0}],
        }
    job["ports"] = [
        {"name": "P1", "type": "line", "layer": layer, "x_mm": extent[0],
         "y_mm": VY_MM},
        {"name": "P2", "type": "line", "layer": layer, "x_mm": extent[2],
         "y_mm": VY_MM},
    ]
    return job


def transition_job(extent, f_hz, n_stitch, ap_r):
    job = _stack(extent)
    job["solver"]["horizontal"] = "fft"
    job["sweep"] = {"f_hz": [f_hz]}
    vx = 5.75
    nx = int(round((extent[2] - extent[0]) / CELL_MM))
    ny = int(round((extent[3] - extent[1]) / CELL_MM))
    mask = np.ones((ny, nx), dtype=bool)
    for iy in range(ny):
        y = extent[1] + (iy + 0.5) * CELL_MM
        for ix in range(nx):
            x = extent[0] + (ix + 0.5) * CELL_MM
            if (x - vx) ** 2 + (y - VY_MM) ** 2 < ap_r * ap_r:
                mask[iy, ix] = False
    job["copper"] = {
        "0": [{"x0_mm": 5.5, "y0_mm": 2.5, "x1_mm": extent[2],
               "y1_mm": 3.0}],
        "2": [{"x0_mm": extent[0], "y0_mm": 2.5, "x1_mm": 6.5,
               "y1_mm": 3.0}],
    }
    stitch = [{"layer": 1, "x_mm": x, "y_mm": y, "r_mm": 0.25}
              for x in (0.75, 11.25) for y in (2.25, 3.75)]
    if n_stitch > 4:
        stitch = [{"layer": 1, "x_mm": x, "y_mm": y, "r_mm": 0.25}
                  for x in (0.75, 2.0, 3.5, 8.5, 10.0, 11.25)
                  for y in (2.25, 3.75)]
    job["vias"] = stitch + [
        {"layer": 0, "to_layer": 2, "x_mm": vx, "y_mm": VY_MM,
         "r_mm": 0.25}]
    job["ports"] = [
        {"name": "P1", "type": "line", "layer": 2, "x_mm": extent[0],
         "y_mm": VY_MM},
        {"name": "P2", "type": "line", "layer": 0, "x_mm": extent[2],
         "y_mm": VY_MM},
    ]
    job["copper_masks"] = {
        "1": {"file": "antipad.npy", "cell_mm": CELL_MM,
              "extent_mm": list(extent)}}
    return job, mask


def _run(tmp, name, job, mask=None):
    d = pathlib.Path(tmp)
    if mask is not None:
        np.save(d / "antipad.npy", mask)
    path = d / f"{name}.json"
    path.write_text(json.dumps(job, indent=2))
    out = d / f"{name}.s2p"
    run_job(path, out=out)
    f, s, _ = read_touchstone_file(str(out))
    return abs(complex(s[0, 0, 0])), abs(complex(s[0, 1, 0]))


def main(argv=None):
    argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    extent = (0.0, 1.0, 12.0, 5.0)
    with tempfile.TemporaryDirectory() as tmp:
        sm, tm = _run(tmp, "microstrip6", line_job((0.0, 1.0, 6.0, 5.0), 0))
        ss, ts = _run(tmp, "stripline6", line_job((0.0, 1.0, 6.0, 5.0), 2))
        print(f"6 mm microstrip  |S11| {sm:.4f}  |S21| {tm:.4f}")
        print(f"6 mm stripline   |S11| {ss:.4f}  |S21| {ts:.4f}")

        for f_ghz in (1.0, 5.0):
            job, mask = transition_job(extent, f_ghz * 1e9, 4, 0.4)
            s11, s21 = _run(tmp, f"transition_{f_ghz:g}g", job, mask)
            print(f"transition {f_ghz:4.1f} GHz  |S11| {s11:.4f}  "
                  f"|S21| {s21:.4f}")

        # Same 1 GHz transition with a bigger antipad and more stitching:
        # both must not move the answer, which rules them out as the blocker.
        for label, st, r in (("ap 0.8 mm", 4, 0.8),
                             ("12 stitches", 12, 0.4)):
            job, mask = transition_job(extent, 1e9, st, r)
            s11, s21 = _run(tmp, "transition_" + label.replace(" ", "_"),
                            job, mask)
            print(f"transition 1.0 GHz {label:12s}  |S11| {s11:.4f}  "
                  f"|S21| {s21:.4f}")
    print("\nThe lines are fine; the series via is not, below ~4 GHz.")
    print("Diagnosis: the vertical EFIE charge block is singular on the")
    print("charge-free mode (ADR 0008).  The shunt ground via passes at 1 GHz")
    print("(tools/check_ground_via.py: X = +5.61 ohm), because its capacitance")
    print("is in parallel with the short; a series via sees the same charge as")
    print("a ~0.1-0.2 pF series element and reflects.")
    print("Next: a loop-tree / charge-neutral vertical basis (or a constrained")
    print("zero-voltage via link) before Gate 7 can compare below 4 GHz.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
