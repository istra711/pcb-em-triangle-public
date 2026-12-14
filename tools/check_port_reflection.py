"""Where does the port's excess reflection come from, and does it converge?

`tools/check_via_line_sparams.py` measures ``|S11| = 0.14 .. 0.17`` for a
via-launched line, while the analytic via inductance alone predicts
``omega*(2 L_via)/(2 Z0) = 0.019`` at 1 GHz -- a factor of eight.  This tool asks
*what kind* of excess it is, because two candidates scale identically in
``|S11|`` (both ~ ``omega``) and only differ in the sign of the reactance:

* a **series inductance** ``Z_ex = j omega L``  -> ``Im Z_in > 0``,
  and the effective shunt capacitance ``C_eff = Im(1/Z_in - 1/Z0)/omega``
  falls as ``1/omega^2``;
* a **shunt capacitance** ``Y_ex = j omega C``   -> ``Im Z_in < 0``,
  and ``C_eff`` is *constant* in frequency.

Then it asks the question that separates physics from discretisation: does
``C_eff`` converge as the via is segmented more finely?  A physical capacitance
does; a source-induced singularity does not.

Measured 2026-10-28/29, 10 cells (4 mm) of the 0.4 mm line, via radius 0.1 mm,
``Z0`` reference = Hammerstad 95.4 ohm.

**Delta gap** (``gap = 0``).  Frequency sweep at ``nseg = 8``:

    f/GHz   |S11|   Im Z_in/ohm   C_eff/pF
    0.5     0.080     -14.7         0.54
    1.0     0.156     -25.6         0.53
    2.0     0.281     -32.9         0.51

``C_eff`` is constant in frequency and ``Im Z_in < 0``: a shunt capacitance of
~0.53 pF at each port.  Segmentation sweep (1 GHz): ``nseg`` 6/8/12/16 ->
0.475/0.539/0.603/0.617 pF, i.e. **it grows**.  That is the delta gap's known
log-divergent input susceptance.

**Finite gap** (``gap_m`` > 0, the port voltage spread over the last ``gap_m`` of
the via).  At 1 GHz, ``gap = 0.2 mm``:

    nseg    8      16     24     32
    C/pF  0.255  0.267  0.295  0.355
    |S11| 0.076  0.079  0.088  0.105

and at ``nseg = 32``, varying the gap:

    gap/mm  0.05   0.10   0.20   0.40
    C/pF    0.887  0.477  0.355  0.228

So the finite gap **halves the excess** (0.53 -> 0.26 pF, ``|S11|`` 0.156 -> 0.076)
but does **not** converge: it still grows with refinement and it scales with the
*gap height*, which is an arbitrary modelling parameter.  Both are the signature
of an **electric** gap source: the impressed field steps at the gap edge, that step
is a charge singularity, and a gap of height ``h_g`` is itself a lumped capacitance
``~ K / h_g`` (measured ``K ~ 0.07 pF mm``).

Conclusion: the port needs a source that is *not* an electric gap -- the magnetic
frill of the coax aperture, whose field is divergence-free in the aperture plane
and therefore charges nothing.  That is the next design, and it needs its own ADR.

This tool fails today and will keep failing until the port's capacitance stops
depending on the gap height and on the mesh.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.greens.layered import LayeredGreen
from mom2d.line import hammerstad_microstrip
from mom2d.stackup import Layer, Stackup
from mom2d.via_sparams import via_line_two_port

T = 0.8e-3
EPS_R = 4.4
CELL = 0.4e-3
RADIUS = 1e-4
MU0 = 4.0e-7 * np.pi


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ncell", type=int, default=10)
    parser.add_argument("--cell", type=float, default=CELL)
    parser.add_argument("--radius", type=float, default=RADIUS)
    parser.add_argument("--freqs", type=float, nargs="+",
                        default=[0.5e9, 1.0e9, 2.0e9])
    parser.add_argument("--nsegs", type=int, nargs="+", default=[6, 8, 12, 16],
                        help="segmentation sweep; a physical C converges")
    parser.add_argument("--gap", type=float, default=0.2e-3,
                        help="finite source-gap height at the via foot (0 = delta)")
    parser.add_argument("--gaps", type=float, nargs="+",
                        default=[0.05e-3, 0.1e-3, 0.2e-3, 0.4e-3],
                        help="gap sweep; a source that charges nothing is gap-independent")
    args = parser.parse_args(argv)

    _, z0, _ = hammerstad_microstrip(args.cell, T, EPS_R)
    green = LayeredGreen(Stackup((Layer("fr4", T, eps_r=EPS_R, tan_delta=0.0),)),
                         top="open", bottom="pec", top_eps_r=1.0)
    l_via = MU0 * T / (2 * np.pi) * (np.log(2 * T / args.radius) - 1)

    print(f"ncell {args.ncell} (L = {args.ncell * args.cell * 1e3:.1f} mm), "
          f"r = {args.radius * 1e3:.2f} mm, Z0 = {z0:.2f} ohm, "
          f"L_via(analytic) = {l_via * 1e9:.3f} nH")
    print(f"{'f/GHz':>6} {'|S11|':>7} {'argS11':>8} {'|S21|':>7} "
          f"{'ReZin':>8} {'ImZin':>8} {'C_eff/pF':>9} {'|S11|/via':>10}")
    rows = []
    for freq in args.freqs:
        tp = via_line_two_port(green, args.ncell, args.cell, T, args.radius,
                               freq, z_ref=z0, gap_m=args.gap)
        s11 = tp.s[0, 0]
        zin = z0 * (1.0 + s11) / (1.0 - s11)
        omega = 2 * np.pi * freq
        c_eff = (1.0 / zin - 1.0 / z0).imag / omega
        via_only = omega * 2 * l_via / (2 * z0)
        print(f"{freq / 1e9:6.2f} {abs(s11):7.4f} {np.angle(s11):+8.4f} "
              f"{abs(tp.s[1, 0]):7.4f} {zin.real:8.2f} {zin.imag:8.2f} "
              f"{c_eff * 1e12:9.2f} {abs(s11) / via_only:10.2f}")
        rows.append((freq, abs(s11), zin, c_eff))

    # which scaling fits: C_eff constant -> shunt C; C_eff ~ 1/f^2 -> series L
    caps = np.array([r[3] for r in rows])
    spread = (caps.max() - caps.min()) / abs(caps.mean())
    imag_negative = all(r[2].imag < 0.0 for r in rows)
    print(f"\nC_eff spread over frequency: {spread * 100:.1f} % "
          f"({'constant -> shunt capacitance' if spread < 0.25 else 'not constant'})")
    print(f"Im Z_in negative at every frequency: {imag_negative} "
          f"({'shunt-capacitive' if imag_negative else 'series-inductive'})")
    print(f"|S11| / (the via inductance alone) = "
          f"{np.mean([abs(r[1]) / (2 * np.pi * r[0] * 2 * l_via / (2 * z0)) for r in rows]):.1f}x")

    # does the excess converge when the via is segmented more finely?
    print(f"\nsegmentation sweep at {args.freqs[0] / 1e9:.2f} GHz:")
    print(f"{'nseg':>5} {'|S11|':>7} {'C_eff/pF':>9}")
    sweep = []
    for nseg in args.nsegs:
        tp = via_line_two_port(green, args.ncell, args.cell, T, args.radius,
                               args.freqs[0], z_ref=z0, nseg=nseg,
                               gap_m=args.gap)
        s11 = tp.s[0, 0]
        zin = z0 * (1.0 + s11) / (1.0 - s11)
        c_eff = (1.0 / zin - 1.0 / z0).imag / (2 * np.pi * args.freqs[0])
        print(f"{nseg:5d} {abs(s11):7.4f} {c_eff * 1e12:9.3f}")
        sweep.append(c_eff)
    sweep = np.array(sweep)
    drift = (sweep[-1] - sweep[0]) / abs(sweep[0])
    converged = abs(drift) < 0.10
    print(f"C_eff drift over the sweep: {drift * 100:+.1f} % "
          f"({'converged -> physics' if converged else 'GROWS -> source singularity'})")

    # does the excess depend on the arbitrary gap height?
    print(f"\ngap sweep at nseg={max(args.nsegs)}:")
    print(f"{'gap/mm':>7} {'|S11|':>7} {'C_eff/pF':>9} {'C*gap/pF mm':>12}")
    gaps = []
    for gap in args.gaps:
        tp = via_line_two_port(green, args.ncell, args.cell, T, args.radius,
                               args.freqs[0], z_ref=z0, nseg=max(args.nsegs),
                               gap_m=gap)
        s11 = tp.s[0, 0]
        zin = z0 * (1.0 + s11) / (1.0 - s11)
        c_eff = (1.0 / zin - 1.0 / z0).imag / (2 * np.pi * args.freqs[0])
        print(f"{gap * 1e3:7.3f} {abs(s11):7.4f} {c_eff * 1e12:9.3f} "
              f"{c_eff * gap * 1e15:12.4f}")
        gaps.append(c_eff)
    gaps = np.array(gaps)
    gap_spread = (gaps.max() - gaps.min()) / abs(gaps.mean())
    print(f"C_eff spread over the gap sweep: {gap_spread * 100:.0f} % "
          f"({'gap-independent' if gap_spread < 0.10 else 'DEPENDS on the gap height'})")

    print("\nGate: constant in frequency, converged in nseg, independent of the gap.")
    passed = spread < 0.25 and imag_negative and converged and gap_spread < 0.10
    print(f"{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
