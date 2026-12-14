"""Test 1 of the Gate 7 review: a stripline must return eps_eff == eps_r.

`docs/Gate7_Befundpruefung_2026-12-14.odt`, test 1: a stripline lies entirely in
one dielectric, so its quasi-TEM mode is TEM and

    eps_eff == eps_r == 3.66      exactly, at every frequency.

The propagation constant is read **directly from the current distribution** of a
long line - no pads in the extraction, no two-length difference:

    I(x) = A e^{-gamma x} + B e^{+gamma x}

is a sum of two exponentials, so three consecutive planes satisfy
`I[k+1] + I[k-1] = S I[k]` with `S = q + 1/q`, `q = exp(-gamma dx)`.  `S` is
fitted by least squares over an interior window and the root with `|q| < 1`
gives `gamma`.  The estimator is checked against a synthetic profile first.

Why this test exists: the two-length fixture returned `eps_eff` **above** the
material value (3.93-4.33), which is impossible.  This test has an exact known
answer and no inferred quantity, so it cannot repeat that mistake.

    $env:PYTHONPATH='src'
    python tools/check_stripline_mode.py
    python tools/check_stripline_mode.py --freqs 1e9 3e9 5e9 --ncell 80
"""

from __future__ import annotations

import argparse
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.eps_bounds import effective_permittivity, require_physical_eps_eff  # noqa: E402
from mom2d.mode_port import beta_from_profile, current_profile  # noqa: E402
from mom2d.pad_fixture import line_with_local_pads  # noqa: E402

C0 = 299792458.0
CELL = 0.25e-3
EPS_R = 3.66


def selftest() -> None:
    """The estimator must return a beta it was given."""
    cell = CELL
    n = 80
    beta = 2.0 * math.pi * 3e9 * math.sqrt(EPS_R) / C0
    gamma = 1j * beta
    x = (np.arange(n) + 1) * cell
    rng = np.random.default_rng(0)
    a = 1.0 + 0j
    b = 0.37 * np.exp(1j * rng.uniform(0, 2 * math.pi))
    prof = a * np.exp(-gamma * x) + b * np.exp(gamma * x)
    got = beta_from_profile(prof, cell, 10, 60)
    err = got / beta - 1.0
    print(f"self-test: beta wanted {beta:.6f}, got {got:.6f} ({err:+.2e})")
    if abs(err) > 1e-9:
        raise SystemExit("estimator self-test failed")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--freqs", type=float, nargs="+", default=[1e9, 2e9, 3e9])
    ap.add_argument("--ncell", type=int, default=80)
    ap.add_argument("--margin", type=int, default=12)
    ap.add_argument("--order", type=int, default=5)
    args = ap.parse_args(argv)

    selftest()
    print(f"{'f/GHz':>6} {'beta':>10} {'eps_eff':>9} {'eps_r':>6} "
          f"{'err':>8} {'|q|':>8} {'window':>10}")
    ok = True
    for f in args.freqs:
        r = line_with_local_pads(f, kind="sl", ncell=args.ncell, cell=CELL,
                                 margin=args.margin, stitch_step=4,
                                 order=args.order, return_state=True)
        pm = r["pm"]
        if pm.x is None:
            raise SystemExit("s_matrix did not return solution vectors")
        cur = r["block"].currents(pm.x[0])
        prof = current_profile(r["space"], cur, CELL, layer=2)
        lo = max(6, args.ncell // 6)
        hi = min(args.ncell - 7, args.ncell - args.ncell // 6)
        k = np.arange(lo, hi + 1)
        num = np.sum((prof[k - 1] + prof[k + 1]) * np.conj(prof[k]))
        den = np.sum(np.abs(prof[k]) ** 2)
        s = num / den
        disc = np.sqrt(s * s - 4.0 + 0j)
        q = 0.5 * (s + disc) if abs(s + disc) <= abs(s - disc) else 0.5 * (s - disc)
        beta = beta_from_profile(prof, CELL, lo, hi)
        k0 = 2.0 * math.pi * f / C0
        eps = (beta / k0) ** 2
        err = eps / EPS_R - 1.0
        try:
            require_physical_eps_eff(eps, EPS_R)
            good = abs(err) <= 0.01
        except ValueError:
            good = False
        flag = "" if good else "  <-- FAIL"
        if flag:
            ok = False
        print(f"{f/1e9:6.1f} {beta:10.4f} {eps:9.4f} {EPS_R:6.2f} "
              f"{err:+8.2%} {abs(q):8.5f} {lo:4d}..{hi:<4d}{flag}")
    print()
    if ok:
        print("PASS: the stripline returns eps_eff == eps_r within 1 %")
    else:
        print("FAIL: the stripline does not return 3.66 -> the error is in the "
              "core or in the meshed ground; see tests 2-4 of the review")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
