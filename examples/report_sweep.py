"""Frequency sweep for the implementation report (figure 9).

Writes ``docs/figures/report/data/sweep.csv``.  Not a gate: the gates live in
``tests/``.  This exists so the report's curves are measured rather than drawn.

Run from the project root::

    $env:PYTHONPATH='src'
    python examples/report_sweep.py
"""

from __future__ import annotations

import csv
import os

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
EPS_R = 4.4
CELL = 0.4e-3
RADIUS = 1e-4
ANTIPAD = 0.3e-3
HERE = os.path.join(os.path.dirname(__file__), "..", "docs", "figures", "report",
                    "data")

CASES = [
    # model tag, ncell, frequencies
    ("frill", 10, (0.5e9, 1.0e9, 1.5e9, 2.0e9, 3.0e9)),
    ("frill", 25, (0.5e9, 1.0e9, 1.5e9, 2.0e9, 3.0e9)),
    ("gap", 10, (0.5e9, 1.0e9, 2.0e9)),
]


def main() -> None:
    os.makedirs(HERE, exist_ok=True)
    _, z0, _ = hammerstad_microstrip(CELL, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    rows = []
    for model, ncell, freqs in CASES:
        for f in freqs:
            if model == "frill":
                tp = via_line_two_port(green, ncell, CELL, T, RADIUS, f, z_ref=z0,
                                       nseg=8, frill_b=ANTIPAD, eps_r=EPS_R)
            else:
                tp = via_line_two_port(green, ncell, CELL, T, RADIUS, f, z_ref=z0,
                                       nseg=8, gap_m=0.2e-3)
            s = tp.s
            rows.append(dict(model=model, ncell=ncell, f_ghz=f / 1e9,
                             re_s11=s[0, 0].real, im_s11=s[0, 0].imag,
                             re_s21=s[1, 0].real, im_s21=s[1, 0].imag,
                             passivity=tp.passivity, z0=z0))
            print(tp.summary(), flush=True)
    path = os.path.abspath(os.path.join(HERE, "sweep.csv"))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", path)


if __name__ == "__main__":
    main()
