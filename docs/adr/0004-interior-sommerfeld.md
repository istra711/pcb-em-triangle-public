# ADR 0004 — interior Sommerfeld evaluation

**Status: RESOLVED 2026-10-27.** `spatial(rho, z, z')` now works for any two
planes inside layer 0. The free-space oracle is exact and reciprocity holds to
6.6e-13. The original blocking analysis is kept below because it documents the
defect that every earlier gate missed.

## Resolution

Two changes:

1. **Wall coefficient.** `plane_admittances` at `z = t` had no transport to do,
   but `plane_reflections` turned the resulting infinite admittance into `NaN`.
   It now maps an infinite admittance to `r = -1` exactly, so the reflection at
   the bottom wall is available (ADR text below assumed it was not).
2. **Stable transfer.** `_transfer` now takes the *wall* coefficient and forms
   every exponent as `exp(-jkz * distance)` with `distance >= 0`, with
   `rd0 = r2wall * exp(-2 j kz t)`. Nothing large is multiplied by anything
   small.

Gates: free-space oracle **0.0** (exact), reciprocity **6.6e-13**, reduction at
`z = z' = 0` to 1e-14, and `mpmath` at `kz t = 40` to **1.8e-15** — that last
one is the check that was missing and is now in the suite.

## Original analysis (kept)

## What was attempted

Extend `spatial` to interior planes by replacing the interface kernel with
`_transfer` and subtracting the free-space term `exp(-j kz |z-z'|)/(2 j kz)`.
The range is then set by the nearest image distance rather than by `rho`, and no
`1/k` tail correction is needed — both claims are in the draft
`_spatial_interior`.

## Why it failed

The free-space oracle (a homogeneous medium, where the answer is exactly
`exp(-j k0 R)/(4 pi R)`) failed by a factor of 1.8e4.

Cause, measured: `_transfer` forms `R2 = rd0 exp(2 j kz t)` and later multiplies
by `exp(-j kz (2t - z - z'))`. The `2t` cancels analytically but not
numerically. With `kz = -j kappa` (this code's branch), `exp(2 j kz t)` is
`exp(2 kappa t)` — about 1e33 at the top of the quadrature — and it is
multiplied by a number about 1e-17. The product loses every significant digit.

**This is invisible at `z = z' = 0`**, where the exponents are exactly 1, which
is why the interface kernel, the tail correction, the tabulation and the FR-4
solve all pass. Only an interior point exposes it.

A first "fix" — cancelling the `2t` symbolically — was also wrong: it leaves
`exp(+j kz (z+z'))`, which **grows** as `exp(kappa (z+z'))` under this branch
convention. That was caught by the same oracle, not by inspection.

## What the correct fix must look like

The four terms are physically *decaying*; each corresponds to a path of
non-negative length from source to observer. They must be written with the
**wall** reflection coefficient `R2` (a bounded constant, `-1` for PEC) rather
than the plane-referred `rd0`, so that every exponent is `exp(-j kz * distance)`
with `distance >= 0`.

That requires the reflection coefficient at `z = t`, which
`plane_reflections` cannot supply (its transport divides by `tan(0)` exactly
there). Getting it is the blocking sub-problem.

## Gates the fix must pass

1. free-space oracle (homogeneous medium, any `z, z'`) — 1e-12;
2. reciprocity `G(z,z') = G(z',z)` — currently exact, must stay so;
3. reduction to the interface kernel at `z = z' = 0` — 1e-14;
4. **stability at the top of the quadrature**, `kz t ~ 40`: compare against a
   direct evaluation in `mpmath` at a handful of nodes. This is the gate that
   was missing from every earlier test, and it is the one that matters.
