# ADR 0005 — a vertical current element needs a radius

**Status: OPEN.** The vertical basis cannot be built on `rho = 0`.

## The finding

The horizontal rooftop has a finite self-term because its singularity is `1/rho`
integrated over *area*: `dA` supplies `rho d rho`, so the result is finite.

A vertical filament has `dA` replaced by `dz dz'`, so the same `1/|z - z'|`
kernel gives a **logarithmically divergent** integral. Measured on a tent over
`h = 2 mm`, integrating `1/sqrt(rho^2 + (z-z')^2)`:

| rho | integral |
|---|---|
| 1e-9 m | 3.34 |
| 1e-8 m | 0.341 |
| 1e-7 m | 0.0406 |
| 1e-6 m | 0.0105 |
| 1e-4 m | 0.00342 |

The continuum divergence is `ln(h/rho)`; the *quadrature* is worse still, scaling
as `1/rho`, because the diagonal cell contributes `dz^2 / rho`. Both are visible
in the table, whose diagonal is exactly the singular set.

## Why this is physics, not a bug

A zero-radius wire has infinite inductance per unit length. Real vias have a
radius — 0.15 mm on the board in `examples/fr4_4layer.py`. So the vertical
element must be a **cylinder of radius `a`**, and the kernel evaluated at
`rho = a`, not at zero. That is the same reason thin-wire MoM codes take a wire
radius as an input.

## Consequence for the code

`prepare_vertical(f_hz)` is under-specified: it needs `radius_m` as well, and
the table becomes `(z, z')` at fixed `rho = a`. With `a > 0`:

- the diagonal is finite and the table is smooth;
- the quadrature over `(z, z')` converges normally;
- the self-term depends on `a` logarithmically, which is correct and should be
  gated (doubling `a` must shift the self-inductance by `mu0/2pi * ln 2`).

## Gate before use

Integrate the tent self-term against the analytic static kernel at
`rho = a` for three radii and confirm the `ln(1/a)` dependence. A basis whose
self-term does not move with radius is wrong.

## Status of the current table

`prepare_vertical` / `vertical_kernel` at `rho = 0` are correct as a *kernel*
gate (nodes 2.4e-5, interpolated 1.3e-4) but **cannot** be used for a basis
self-term until the radius enters. They stay unused.
