"""Gate 7: calibrated 30 mm stripline -> microstrip transition at one frequency.

The job line port carries the source at the domain edge; the modal
decomposition reads the stripline wave a few cells in, so the port's own
reactance is removed.  The microstrip end is terminated by the second line
port's rank-one load, set to the line's own Z0.  This is the like-for-like port
model for the openEMS reference (ideal mode ports, reference planes 5 mm from
the transition).

    $env:PYTHONPATH='src'
    python tools/check_gate7_transition.py --freq 1e9 --z0 53.6
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

from mom2d.fft_ports import fft_solver
from mom2d.job import build, load_job
from mom2d.mode_port import mode_amplitudes, reflection
from mom2d.multiport import s_matrix

TEMP = pathlib.Path(r"C:\Users\istra\AppData\Local\Temp\opencode")
JOB = TEMP / "gate7_ref_1g.json"
REF = (pathlib.Path(__file__).resolve().parents[1] / "validation"
       / "reference" / "ems_strip2msl.csv")
C0 = 299792458.0


def stripline_profile(space, cur, cell):
    """Total x-current on the stripline (layer 2) at each cell edge."""
    prof = {}
    for k, u in enumerate(space.unknowns):
        if u.layer == 2 and u.axis == 0:
            prof[u.ix + 1] = prof.get(u.ix + 1, 0.0) + cur[k]
    if not prof:
        raise RuntimeError("no layer-2 x-directed unknowns")
    out = np.zeros(max(prof) + 1, dtype=complex)
    for ix, value in prof.items():
        out[ix] = value
    return out * cell


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=1e9)
    ap.add_argument("--z0", type=float, default=53.6,
                    help="port reference and P2 matched-load impedance")
    ap.add_argument("--ka", type=int, default=3)
    ap.add_argument("--kb", type=int, default=10)
    ap.add_argument("--x-ref-mm", type=float, default=10.0,
                    help="stripline reference plane from the port (openEMS: "
                         "5 mm from the transition, i.e. 10 mm from the port)")
    ap.add_argument("--job", default=str(JOB))
    args = ap.parse_args(argv)

    job = load_job(args.job)
    job.freqs = [float(args.freq)]
    model = build(job)
    block, space = model.block, model.space
    solver = fft_solver(block, space, model.green, float(args.freq),
                        layer_z_m=model.layer_z_m)
    pm = s_matrix(block, model.ports, z0=float(args.z0),
                  freq_hz=float(args.freq), solver=solver)
    if pm.x is None or len(pm.x) < 1:
        raise RuntimeError("s_matrix did not keep the forward solution")
    cur = block.currents(pm.x[0])

    cell = model.grid.cell_m
    prof = stripline_profile(space, cur, cell)
    beta = 2.0 * np.pi * float(args.freq) * np.sqrt(3.66) / C0
    gamma = 1j * beta
    a, bb = mode_amplitudes(prof[args.ka], prof[args.kb],
                            args.ka * cell, args.kb * cell, gamma)
    s11 = reflection(a, bb, args.x_ref_mm * 1e-3, gamma)
    s21 = complex(pm.s[1, 0])
    res = max(abs(r) for r in solver.residuals)

    data = np.loadtxt(REF, delimiter=",")
    i = int(np.argmin(np.abs(data[:, 0] - args.freq)))
    s11_ref = data[i, 1] + 1j * data[i, 2]
    s21_ref = data[i, 3] + 1j * data[i, 4]
    print(f"f = {args.freq / 1e9:.3f} GHz  unknowns {block.size}  "
          f"residual {res:.2e}")
    print(f"model  S11 {s11:.5f}  |S11| {abs(s11):.5f}  "
          f"S21 {s21:.5f}  |S21| {abs(s21):.5f}")
    print(f"ref    S11 {s11_ref:.5f}  |S11| {abs(s11_ref):.5f}  "
          f"S21 {s21_ref:.5f}  |S21| {abs(s21_ref):.5f}")
    print(f"passivity model {abs(s11) ** 2 + abs(s21) ** 2:.5f}  "
          f"return-loss {20 * np.log10(abs(s11)):.1f} dB")
    return 0 if res < 1e-7 else 1


if __name__ == "__main__":
    sys.exit(main())
