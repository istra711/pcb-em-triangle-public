"""Axisymmetric junction capacitance: via + pad + ground annulus.

The thin-wire series via has a ~42 fF *series* capacitance at 1 GHz; a solid
via's antipad capacitance is a ~209 fF *shunt*.  This tool measures how the
shunt capacitance grows when the via is given a contact pad, using the
independent axisymmetric BEM (`axisym_bem`), which shares no kernel or basis
with the planar MoM.

Geometry (the Gate 7 stack): via radius 0.25 mm from z = 0 to 0.510 mm, ground
plane at z = 0.254 mm with a 0.625 mm hole, homogeneous eps_r = 3.66.  The
pad is a flat annulus at z = 0; `pad = via radius` is the no-pad reference.

The BEM is electrostatic, so the number is the static shunt capacitance, not
the S-parameter.  It is the reference the surface-junction model has to
reproduce; the series inductance comes from the vector potential.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

try:
    from mom2d.axisym_bem import Surface, solve_capacitance
except ImportError:  # running from the project root without PYTHONPATH
    sys.path.insert(0, "src")
    from mom2d.axisym_bem import Surface, solve_capacitance

VIA_R = 0.25e-3
Z_TOP = 0.0
Z_BOT = 0.510e-3
Z_GND = 0.254e-3
HOLE = 0.625e-3
R_GND = 2.0e-3
EPS_R = 3.66


def capacitance(pad_r, per_segment=12):
    points = [[VIA_R, Z_BOT], [VIA_R, Z_TOP]]
    if pad_r > VIA_R * (1.0 + 1e-9):
        points.append([pad_r, Z_TOP])
    via = Surface(np.array(points), potential=1.0)
    ground = Surface(np.array([[HOLE, Z_GND], [R_GND, Z_GND]]),
                     potential=0.0)
    c_vac, _, _ = solve_capacitance([via, ground], per_segment=per_segment)
    return EPS_R * c_vac


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-segment", type=int, default=12)
    args = ap.parse_args(argv)
    print(f"via r {VIA_R*1e3:.3f} mm, ground {Z_GND*1e3:.3f} mm, "
          f"hole {HOLE*1e3:.3f} mm, eps_r {EPS_R}")
    print(f"{'pad r / mm':>12}{'C / fF':>12}")
    for pad_mm in (0.25, 0.375, 0.5, 0.625, 0.75, 1.0, 1.5):
        c = capacitance(pad_mm * 1e-3, args.per_segment)
        print(f"{pad_mm:12.3f}{c * 1e15:12.1f}")
    print("\nThe no-pad row is the 209 fF antipad reference (within its")
    print("homogeneous-medium and finite-outer-radius approximations).  A pad")
    print("adds shunt capacitance, which is the right topology for a solid via;")
    print("it is not the thin-wire series capacitance the job model produces.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
