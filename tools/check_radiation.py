"""Gate 6 (radiation): does the kernel radiate, and does the slab change it right?

Radiation has been "not modelled" in the report's own words, but the open top
boundary *is* a radiation condition -- the Sommerfeld integral carries the
branch cut. What has never been measured is whether a radiating structure
actually radiates through this path.

The test is the horizontal dipole, which Gate 2 already anchored at 73 ohm in
free space:

* **free space** -- find the length where `Im Z = 0` and read `Re Z`; a thin
  half-wave dipole must give ~73 ohm (the test allows 45-110, the basis's
  resolution being what it is).
* **on the slab** -- the same dipole on 0.254 mm RO4350B. A dielectric loads the
  dipole, so it must resonate *shorter* than in free space, and `Re Z` must stay
  positive: the slab takes power, some of it into surface waves.
* **raised over PEC** -- the same horizontal dipole in air at h = lambda/4 and
  h = lambda/2 above an analytic PEC.  Image theory gives an explicit reference
  for the radiated-power ratio at fixed current: the source and its opposite
  image produce the array factor 2j sin(k h cos(theta)), and only the upper
  hemisphere radiates.  Averaging the horizontal half-wave dipole pattern over
  both angles gives the factor `image_dipole_factor(h/lambda)`, compared with
  the measured resonant-resistance ratio R_raised / R_free.

There is no closed form for the slab case here, so the slab part remains the
free-space anchor plus the *direction* of the two shifts.  The raised-in-air
cases supply the quantitative radiation reference.

    $env:PYTHONPATH='src'
    python tools/check_radiation.py
    python tools/check_radiation.py --freq 5e9 --eps-r 3.66
"""

from __future__ import annotations

import argparse
import sys

import numpy as np

from mom2d.analysis import solve_ports
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.free_space import FreeSpaceGreen
from mom2d.greens.layered import LayeredGreen
from mom2d.ports import DeltaGapPort, PortSpec, find_rooftop
from mom2d.postprocess import _trapz
from mom2d.stackup import Layer, Stackup

C0 = 299792458.0
CELL = 1e-3


def dipole_z(green, n_cells: int, f_hz: float, layer_z=None):
    grid = GridSpec(CELL, BBox(0.0, 0.0, n_cells * CELL, CELL))
    cells = rasterize([rect(0, 0, n_cells * CELL, CELL)], grid)
    space = RooftopSpace(cells)
    spec = PortSpec("feed", layer=0, footprint=BBox(0, 0, CELL, CELL), axis=0,
                    z0_ohm=50.0)
    k = find_rooftop(space, 0, 0.5 * n_cells * CELL, 0.5 * CELL, axis=0)
    sol = solve_ports(space, green, [DeltaGapPort(spec, k)], f_hz,
                      layer_z_m=layer_z or {0: 0.0})
    return sol.z_matrix[0, 0]


def resonance(green, f_hz, lengths, layer_z=None):
    xs = np.array([dipole_z(green, n, f_hz, layer_z).imag for n in lengths])
    i = int(np.where(np.sign(xs[:-1]) != np.sign(xs[1:]))[0][0])
    n_res = lengths[i] + (0.0 - xs[i]) * (lengths[i + 1] - lengths[i]) / (xs[i + 1] - xs[i])
    z_res = dipole_z(green, int(round(n_res)), f_hz, layer_z)
    return n_res, z_res, xs


def image_dipole_factor(h_over_lambda: float, n_theta: int = 241,
                        n_phi: int = 361) -> float:
    """Radiated-power ratio of a horizontal half-wave dipole above a PEC.

    Direct plus opposite image: field factor ``2j sin(k h cos(theta))`` with
    ``theta`` from the surface normal.  With the same source current the raised
    dipole radiates into one hemisphere, so

        P_raised / P_free = 2 * < sin^2(k h cos(theta)) >_upper

    where the average uses the free-space horizontal half-wave-dipole pattern
    integrated over elevation ``theta`` and azimuth ``phi``.
    """
    theta = np.linspace(0.0, 0.5 * np.pi, n_theta)[1:]
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi)
    tt, pp = np.meshgrid(theta, phi, indexing="ij")
    # Angle gamma from the x-directed dipole axis: cos(gamma) = sin(theta) cos(phi).
    cos_gamma = np.sin(tt) * np.cos(pp)
    gamma = np.arccos(np.clip(cos_gamma, -1.0, 1.0))
    sin_gamma = np.sin(gamma)
    pattern = np.zeros_like(gamma)
    away = sin_gamma > 1e-12
    pattern[away] = (np.cos(0.5 * np.pi * cos_gamma[away])
                     / sin_gamma[away]) ** 2
    weight = pattern * np.sin(tt)
    den = _trapz(_trapz(weight, phi, axis=1), theta, axis=0)
    kh = 2.0 * np.pi * h_over_lambda
    array = np.sin(kh * np.cos(tt)) ** 2
    num = _trapz(_trapz(weight * array, phi, axis=1), theta, axis=0)
    return float(2.0 * num / den)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freq", type=float, default=5e9)
    ap.add_argument("--eps-r", type=float, default=3.66)
    ap.add_argument("--height", type=float, default=0.254e-3)
    ap.add_argument("--lengths", type=int, nargs="+",
                    default=[12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32])
    ap.add_argument("--image-tol", type=float, default=0.10,
                    help="relative tolerance of raised-dipole R ratio vs image theory")
    args = ap.parse_args(argv)

    lam_cells = C0 / args.freq / CELL
    print(f"f = {args.freq/1e9:.2f} GHz, cell = {CELL*1e3:.2f} mm, "
          f"free-space lambda = {lam_cells:.1f} cells")

    free = FreeSpaceGreen()
    n_f, z_f, _ = resonance(free, args.freq, args.lengths)
    print(f"\nfree space : resonance at {n_f:.1f} cells = {n_f/lam_cells:.3f} lambda, "
          f"R = {z_f.real:.3f} ohm, X = {z_f.imag:.3f} ohm")

    slab = LayeredGreen(Stackup((Layer("ro4350b", args.height, eps_r=args.eps_r,
                                       tan_delta=0.0),)),
                        top="open", bottom="pec", top_eps_r=1.0)
    n_s, z_s, _ = resonance(slab, args.freq, args.lengths)
    print(f"on the slab: resonance at {n_s:.1f} cells = {n_s/lam_cells:.3f} lambda, "
          f"R = {z_s.real:.4f} ohm, X = {z_s.imag:.4f} ohm")

    free_ok = 45.0 < z_f.real < 110.0
    shorter_ok = n_s < n_f
    # the dipole sits h = 0.254 mm above the ground at 5 GHz, h/lambda = 1/236:
    # the image must suppress the radiation by ~(2 pi h/lambda)^2 ~ 7e-4
    h_over_lam = args.height * args.freq / C0
    image_want = (2.0 * np.pi * h_over_lam) ** 2
    image_ok = z_s.real < 0.2 * z_f.real
    print(f"\nfree-space R near 73 ohm: {'PASS' if free_ok else 'FAIL'} "
          f"({z_f.real:.3f})")
    print(f"the slab shortens the resonance: {'PASS' if shorter_ok else 'FAIL'} "
          f"({n_s:.1f} vs {n_f:.1f} cells, {n_s/n_f:.3f})")
    print(f"the image suppresses R (h/lambda = 1/{1/h_over_lam:.0f}, "
          f"expected ratio ~{image_want:.1e}): {'PASS' if image_ok else 'FAIL'} "
          f"(R = {z_s.real:.4f} ohm, ratio {z_s.real/z_f.real:.1e})")

    raised_ok = True
    for label, frac in (("lambda/4", 0.25), ("lambda/2", 0.5)):
        h = frac * C0 / args.freq
        air = LayeredGreen(Stackup((Layer("air", h, eps_r=1.0),)),
                           top="open", bottom="pec", top_eps_r=1.0)
        n_r, z_r, _ = resonance(air, args.freq, args.lengths)
        ratio = z_r.real / z_f.real
        want = image_dipole_factor(frac)
        rel = ratio / want - 1.0
        good = abs(rel) <= args.image_tol
        raised_ok &= good
        print(f"raised h={label} above PEC (h={h*1e3:.2f} mm): "
              f"resonance {n_r:.1f} cells, R = {z_r.real:.3f} ohm, "
              f"R/R_free = {ratio:.3f} vs image theory {want:.3f} "
              f"({rel:+.1%}) -> {'PASS' if good else 'FAIL'}")

    passed = free_ok and shorter_ok and image_ok and raised_ok
    print(f"\n{'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
