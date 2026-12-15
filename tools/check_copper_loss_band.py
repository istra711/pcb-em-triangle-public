"""Gate 6: conductor + dielectric attenuation across frequency, port-free.

The old two-length checks (`tools/check_copper_loss.py`,
`tools/check_loss_gate.py`) normalise |S21| by sqrt(1-|S11|^2) of a via/frill
launch.  At 2-10 GHz the launch does not cancel (the ratio reads 1.97 / 3.81 /
negative at 2 / 5 / 10 GHz), and the old closed form for conductor loss was
also a factor 2 too large: P_loss = 0.5 R_s I^2 / w and P = 0.5 Z0 I^2 give
alpha_c = R_s / (2 Z0 w), not R_s / (Z0 w).

This tool measures the complex propagation constant directly from the current
profile of a series-gap microstrip with the strip surface impedance
(``Z_s = (1+j) R_s``) on a dense assembly and a PEC ground:

    gamma = gamma_from_profile(I(x)) = alpha + j beta

and compares ``alpha`` with

    alpha_d = Hammerstad dielectric attenuation
    alpha_c = R_s / (2 Z0 w)        (uniform-current wide-strip closed form)
    alpha_ref = alpha_d + alpha_c

The line is long enough (160 cells, 64 mm) that the fit window 24..56 sits
well away from the open end and the gap; the earlier 80-cell line had a
window contaminated by evanescent fields at 10 GHz.  tan_d = 0.02.

Caveats stated rather than hidden: the PEC ground's own copper loss is not
included (as in the old strip-only model), and the wide-strip alpha_c uses
the nominal Hammerstad Z0 with the discretised one-row strip current uniform
across w.  This is a check of the implemented surface-impedance term and the
dielectric kernel over the band, not a claim about edge-crowded copper.

    $env:PYTHONPATH='src'
    python tools/check_copper_loss_band.py
    python tools/check_copper_loss_band.py --freqs 1e9 2e9 5e9 10e9
"""

from __future__ import annotations

import argparse
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.basis import RooftopSpace, X  # noqa: E402
from mom2d.conductor import surface_impedance  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.line import hammerstad_microstrip  # noqa: E402
from mom2d.mode_port import current_profile, gamma_from_profile  # noqa: E402
from mom2d.multiport import Port, s_matrix  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.via_assembly import assemble_block  # noqa: E402

C0 = 299792458.0
CELL = 0.4e-3
HEIGHT = 0.8e-3
EPS_R = 4.4
TAN_D = 0.02


def alpha_dielectric(f_hz: float, eps_r: float, eps_eff: float,
                     tand: float) -> float:
    """Hammerstad's microstrip dielectric attenuation [nepers/m]."""
    lam0 = C0 / f_hz
    return (math.pi / lam0) * (eps_r / math.sqrt(eps_eff)) \
        * ((eps_eff - 1.0) / (eps_r - 1.0)) * tand


def alpha_copper(f_hz: float, z0: float, width: float) -> float:
    """Wide-strip conductor attenuation [nepers/m], uniform current.

    P_loss/P = (0.5 R_s I^2 / w) / (0.5 Z0 I^2), and alpha = P_loss/(2P).
    """
    rs = surface_impedance(f_hz).real
    return rs / (2.0 * z0 * width)


def build_microstrip(f_hz: float, ncell: int, order: int, tan_delta: float):
    """Series-gap microstrip on a PEC ground with strip surface impedance."""
    _, z0, eps_eff = hammerstad_microstrip(CELL, HEIGHT, EPS_R)
    grid = GridSpec(CELL, BBox(0.0, 0.0, ncell * CELL, CELL))
    strip = np.zeros((1, ncell), dtype=bool)
    g = ncell // 2
    strip[0, 1:g] = True
    strip[0, g + 1:ncell - 1] = True
    terms = tuple((0, X, edge, 0) for edge in (1, g, g + 1, ncell - 1))
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: strip}),
                         terminals=terms)
    green = LayeredGreen(
        Stackup((Layer("fr4", HEIGHT, eps_r=EPS_R, tan_delta=float(tan_delta)),)),
        top="open", bottom="pec", top_eps_r=1.0)
    block = assemble_block(
        space, [], green, f_hz, layer_z_m={0: 0.0}, merges={}, n_z=11,
        order=order, horizontal="dense", sheet_z=surface_impedance(f_hz))
    pos = [k for k, u in enumerate(space.unknowns)
           if u.terminal and u.terminal > 0 and u.ix == g - 1]
    neg = [k for k, u in enumerate(space.unknowns)
           if u.terminal and u.terminal < 0 and u.ix == g]
    port = Port("gap", tuple(pos), horizontal=True, sign=1.0,
                negative_olds=tuple(neg))
    pm = s_matrix(block, [port], z0=50.0, freq_hz=f_hz, solver=None)
    return space, block, pm, z0, eps_eff


def measure(f_hz: float, ncell: int, order: int, tan_delta: float):
    space, block, pm, z0, eps_eff = build_microstrip(
        f_hz, ncell, order, tan_delta)
    cur = block.currents(pm.x[0])
    prof = current_profile(space, cur, CELL, layer=0)
    lo = ncell * 3 // 20
    hi = ncell // 2 - lo
    gamma = gamma_from_profile(prof, CELL, lo, hi)
    return gamma, z0, eps_eff, lo, hi


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[1e9, 2e9, 5e9, 10e9])
    ap.add_argument("--tand", type=float, default=TAN_D)
    ap.add_argument("--ncell", type=int, default=160)
    ap.add_argument("--order", type=int, default=5)
    ap.add_argument("--tol", type=float, default=0.10)
    args = ap.parse_args(argv)

    _, z0_nom, ee_nom = hammerstad_microstrip(CELL, HEIGHT, EPS_R)
    print(f"microstrip w={CELL*1e3:.2f} mm on h={HEIGHT*1e3:.2f} mm, "
          f"eps_r={EPS_R}, tan_d={args.tand}, Z0(Ham)={z0_nom:.2f} ohm, "
          f"eps_eff(Ham)={ee_nom:.3f}")
    print(f"cell={CELL*1e3:.2f} mm, ncell={args.ncell}, order={args.order}, "
          f"window {args.ncell*3//20}..{args.ncell//2 - args.ncell*3//20}")
    print(f"{'f/GHz':>6} {'alpha num':>10} {'alpha_d':>9} {'alpha_c':>9} "
          f"{'alpha ref':>10} {'ratio':>7} {'beta':>9} {'result':>7}")
    ok = True
    for f in args.freqs:
        gamma, z0, ee, _, _ = measure(f, args.ncell, args.order, args.tand)
        ad = alpha_dielectric(f, EPS_R, ee, args.tand)
        ac = alpha_copper(f, z0, CELL)
        want = ad + ac
        ratio = gamma.real / want
        good = abs(ratio - 1.0) <= args.tol
        ok &= good
        print(f"{f/1e9:6.2f} {gamma.real:10.4f} {ad:9.4f} {ac:9.4f} "
              f"{want:10.4f} {ratio:7.3f} {abs(gamma.imag):9.2f} "
              f"{'PASS' if good else 'FAIL':>7}")
    print(f"\ngate: total alpha within {args.tol*100:.0f} % of "
          f"alpha_d + alpha_c at every frequency -> "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
