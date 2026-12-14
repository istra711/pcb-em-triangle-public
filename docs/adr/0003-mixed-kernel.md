# ADR 0003 — the mixed kernel `GAzx`

**Status: CLOSED (2026-10-28).** The strip-to-via corner does **not** need a
mixed kernel. The block is assembled as the scalar (charge) term in
`src/mom2d/mixed_assembly.py` and gated by `tests/test_mixed_assembly.py`.

This note previously read "OPEN — `GAzx` is deliberately unimplemented" and
proposed a binary convention choice plus a half-space oracle to settle it. Two
of those claims were wrong and are retracted below, not quietly dropped.

## What the corner actually is

The mixed-potential integral equation is

```
Z_ij = j*omega * INTINT J_i . G^A . J_j  +  (1/j*omega) * INTINT (div J_i) G_q (div J_j)
```

With a **diagonal** vector dyadic the first term needs `J_i . J_j`, and a
horizontal rooftop dotted with a vertical tent is zero. The whole coupling is
then the charge term

```
(1/j*omega) * INT_A INT_z Gq (x,y; z, z_h) q_h q_v
```

which is exactly what `mixed_assembly.assemble_cross` computes. `GAzx` never
enters because there is no off-diagonal dyadic element to multiply.

## Retraction 1 — the block does not need a vector term

The earlier note said a via couples to a strip "through" `GAzx`. That assumed a
non-diagonal dyadic. If `G_xz = 0` the statement is empty, and the sign question
it raised cannot arise. So the first question is not "which sign" but "does the
term exist".

## Retraction 2 — the sign is not a matter for an oracle

The earlier note called the sign a binary choice that "only the oracle can
decide". It is decided by a symmetry that costs one line to evaluate:

> In a homogeneous layer over a PEC there is no interface at which TM and TE can
> differ, so `r_TM == r_TE` and any *difference* kernel must vanish identically.

Measured (`tools/check_mixed_convention.py`, 100 MHz, air layer 2 mm, PEC bottom):

| k/k0 | `&#124;tm - te&#124;` | `&#124;-tm - te&#124;` | `&#124;te&#124;` |
|---|---|---|---|
| 0.5 | 1.11e-17 | 5.51e-01 | 5.00e-04 |
| 1.5 | 8.24e-18 | 4.25e-01 | 4.99e-04 |
| 3.0 | 4.55e-18 | 1.67e-01 | 4.97e-04 |
| 10 | 0.00e+00 | 4.63e-02 | 4.88e-04 |
| 100 | 5.42e-20 | 3.34e-03 | 3.90e-04 |

`tm - te` is round-off; `-tm - te` is O(1). The negated form (the one `GAzz`
uses, because the vertical-current image is in phase at a PEC) is therefore not
the mixed kernel's convention — it is `GAzz`'s image sign, which is a different
object. With a dielectric interface present the same combination is nonzero
(3.4e-06 … 5.5e-05), so the term is not trivially zero when the medium is
stratified.

The tool exits non-zero if the homogeneous difference ever stops being
round-off.

## Why the dyadic is treated as diagonal

A vertical current in a medium stratified along `z` radiates a pure TM field
(`H` is azimuthal, `E` has `rho` and `z` components). A TM field in a
z-stratified medium is represented by a single z-directed Hertz vector, so the
vector potential of a vertical source is parallel to `z`: `A_x = 0`. Reciprocity
of the dyadic then gives `A_z = 0` for a horizontal source. Both off-diagonal
blocks are zero, the dyadic is diagonal, and the corner is charge-coupled.

`GAzx` stays `NaN` in `SpectralGF` on purpose: it is a tripwire, not a result.
Nothing consumes it, and any future code that does should stop and read this
note rather than receive a plausible zero.

## What this does *not* settle

`GAxx` is built from the TE reflections only. At a dielectric interface the
exact horizontal vector potential also carries a TM part, which this formulation
expects the scalar kernel to absorb. The difference scales like `(k0/k)^2`, so
it is invisible to every quasi-static gate so far (plate capacitance, microstrip
current shape, monopole impedance) and matters for **radiation** — where
`k ~ k0` — not for a port's quasi-static impedance.

That is a separate open question, recorded here so it is not mistaken for
`GAzx`:

- **Open:** measure `E_x` from a vertical dipole above a half-space against
  `-grad(phi)` of this formulation, with the Fresnel coefficients written from
  the interface conditions. If they disagree at `k ~ k0`, the TE-only `GAxx`
  needs the TM part before any radiated-power or high-frequency loss claim.

## Consequence

The microstrip-fed via (route A of `docs/figures/port-options.png`) is no longer
blocked. Its block matrix is

```
[ Z_hh  Z_hv ]      Z_hh = assemble_dense(...)
[ Z_vh  Z_vv ]      Z_vv = assemble_vertical(...)
                    Z_hv = assemble_cross(...)
                    Z_vh = Z_hv.T
```

and each of the three pieces has its own gate.
