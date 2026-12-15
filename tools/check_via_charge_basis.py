"""ADR 0014 gate 1 groundwork: does a tree/loop basis reduce the via condition?

The deferred multi-epsilon via is blocked by the vertical mixed-potential
conditioning (`cond(Z) ~ 2.5e4`, electric/magnetic diagonal ratio ~ 3.4e4).  A
tree/loop basis separates the one net-current mode (which carries the endpoint
charge) from the divergence-free difference modes.  The physical port result is
invariant under this invertible basis change; the tree column is additionally
charge-normalised (scaled) to balance the electric and magnetic blocks.

This tool measures the same single-epsilon via as
`docs/notes/single-eps-via-conditioning.md` and prints the condition number,
diagonal ratio and port inductance for several tree scalings.  It does **not**
change production physics and does not claim the multi-epsilon via is solved.

    $env:PYTHONPATH='src'
    python tools/check_via_charge_basis.py
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.transition import _chain  # noqa: E402
from mom2d.vertical import tree_loop_basis  # noqa: E402
from mom2d.via_assembly import assemble_vertical  # noqa: E402

F = 1.0e9
H = 0.8e-3
A = 0.1e-3
EPS = 4.4
NSEG = 8


def matrices(green, chain):
    """Electric-only, magnetic-only and full vertical blocks."""
    def magnetic(rho, z1, z2):
        ga, gq = green.vertical_kernel_rho(rho, z1, z2, F)
        return ga, np.zeros_like(gq)

    def electric(rho, z1, z2):
        ga, gq = green.vertical_kernel_rho(rho, z1, z2, F)
        return np.zeros_like(ga), gq

    z = assemble_vertical(chain, green, F, n_z=41)
    zm = assemble_vertical(chain, green, F, n_z=41, kernel=magnetic)
    ze = assemble_vertical(chain, green, F, n_z=41, kernel=electric)
    return z, zm, ze


def port_inductance(z, index=0, basis=None):
    """Physical port inductance in the (transformed) current basis.

    The port voltage vector is ``e_index`` and the physical port current is
    ``e_index^T I``.  With ``I = B y`` the admittance is
    ``e^T B (B^T Z B)^-1 B^T e``; using the transformed coordinate ``y`` alone
    would read a different (basis-dependent) quantity.
    """
    e = np.zeros(z.shape[0], dtype=complex)
    e[index] = 1.0
    if basis is None:
        denom = e @ np.linalg.solve(z, e)
    else:
        denom = e @ basis @ np.linalg.solve(z, basis.T @ e)
    return (1.0 / denom).imag / (2.0 * np.pi * F) * 1e9


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nseg", type=int, default=NSEG)
    args = ap.parse_args(argv)
    green = LayeredGreen(Stackup((Layer("d", H, eps_r=EPS, tan_delta=0.0),)),
                         top="open", bottom="pec")
    green.prepare_vertical(F, n_z=41, radius_m=A, rho_m=[A])
    chain = _chain(0.0, H, 0.5e-3, 0.5e-3, A, args.nseg)
    z, zm, ze = matrices(green, chain)
    l0 = port_inductance(z)
    ratio0 = np.mean(np.abs(np.diag(ze))) / np.mean(np.abs(np.diag(zm)))
    print(f"single-epsilon via, nseg={args.nseg}, H={H*1e3:.2f} mm, "
          f"a={A*1e3:.2f} mm, f={F/1e9:.1f} GHz")
    print(f"tent: cond(Z)={np.linalg.cond(z):.3e}, "
          f"|Ze|/|Zm|={ratio0:.3e}, L={l0:.6f} nH")
    print(f"{'tree scale':>10} {'cond(Zt)':>12} {'|Ze|/|Zm|':>12} "
          f"{'L/nH':>10} {'|dL|/L':>9}")
    ok = True
    for scale in (1.0, 10.0, 30.0, 100.0):
        b = tree_loop_basis(len(chain), tree_scale=scale)
        zt = b.T @ z @ b
        zmt = b.T @ zm @ b
        zet = b.T @ ze @ b
        ratio = np.mean(np.abs(np.diag(zet))) / np.mean(np.abs(np.diag(zmt)))
        l = port_inductance(zt, basis=b)
        dl = abs(l - l0) / abs(l0)
        print(f"{scale:10.2f} {np.linalg.cond(zt):12.3e} {ratio:12.3e} "
              f"{l:10.6f} {dl:9.2e}")
        ok &= dl < 1e-9
    best = tree_loop_basis(len(chain), tree_scale=30.0)
    zt = best.T @ z @ best
    zmt = best.T @ zm @ best
    zet = best.T @ ze @ best
    ratio = np.mean(np.abs(np.diag(zet))) / np.mean(np.abs(np.diag(zmt)))
    cond = float(np.linalg.cond(zt))
    gate = (ratio <= 0.1 * ratio0 and cond <= 0.1 * np.linalg.cond(z)
            and ok)
    print(f"\ngate (>=10x lower ratio and condition, same L): "
          f"{'PASS' if gate else 'FAIL'}")
    print("Groundwork only: the full-stack kernel and production basis "
          "transform are the next ADR 0014 steps.")
    return 0 if gate else 1


if __name__ == "__main__":
    raise SystemExit(main())
