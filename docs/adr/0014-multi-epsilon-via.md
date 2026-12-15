# ADR 0014 -- multi-dielectric vias are deferred; the single-eps via is the record

**Status: deferred.  The single-eps via and the multi-layer stackup stay at
`7ef28be` (`baseline-single-eps`).  Do not ship the `az` vertical table or the
full-stack table until the conditioning gate below passes.**

## The requirement

A via that crosses a dielectric interface in a multi-layer stack.  The
horizontal solver already supports any number of materials (ADR 0008; the
two-material gate is NEXT 0.07 dB, FEXT 0.78 dB).  The vertical path does not:
`prepare_vertical` tabulates layer 0 only, and a job with a via outside layer 0
is refused.

## What was measured (2026-11-06)

Three experiment trees were built and reverted.  The measured record is here so
the next attempt does not re-derive it.

### 1. The same-layer convention

For a via through one dielectric, `GAzz` must use the TM **current** image
(`-r_tm` at a dielectric face, `+1` at a PEC) to reproduce the classic post
inductance: **0.2926 nH vs 0.2836 nH analytic (3.2 %)**.  The field TM (0.4239)
and TE (0.4024) conventions are 49 % and 42 % high.  That is the same-layer
record and it is unchanged.

### 2. The cross-layer kernel

For a cross-layer pair no implemented continuation satisfies both hard gates:

| continuation | reciprocity | homogeneous split |
|---|---|---|
| `-r_tm` (negated TM) | fails by `eps_s/eps_obs` (2.0 for 4.4/2.2; 2.68 for 9.8/3.66) | passes |
| field TM | fails (0.185 at kr=50; 0.499 at kr=900) | passes |
| TE with PEC open (`az`) | **1.00000000** | **6.6e-16** |

So the only reciprocal, PEC-correct continuation is `az`: TE at every dielectric
face, PEC open.  Its same-layer value is `_transfer(r_te, +1)`.  The scalar
kernel `Gq` is the scalar TM continuation, and its **absolute** value matches the
half-space closed form to 1.0 at kr = 0.7..200; the spatial table matches a
brute-force Sommerfeld integral to 0.2..0.7 %.  The kernels are not the problem.

### 3. Why the 2-material via still fails

The vertical mixed-potential matrix is ill-conditioned:

    electric diagonal  ~ -3500
    magnetic diagonal  ~ +0.03 .. +0.12
    net Zin            ~ +1.3      (single-eps, correct)

The via inductance is a cancellation of order 1e4.  In a homogeneous stack the
quadrature errors are symmetric and cancel; across an eps jump they do not, and
refining the mesh makes it worse:

| 2-eps 4.4/2.2, T = 0.5 mm | L |
|---|---|
| nseg=4, nz=6 | -29.6 nH |
| nseg=4, nz=12 | -9.4 nH |
| nseg=8, nz=6 | -445 nH |
| nseg=16, nz=6 | -1260 nH |

A static-image split of the charge (subtract `exp(-krho d)/(2 krho)`, add
`1/(4 pi R)`) leaves the single-eps via unchanged (0.1993 nH) and the
homogeneous split exact, but does not move the 2-eps result.  The blocker is the
**conditioning of the vertical charge basis**, not the kernel, the table, or the
quadrature.

### 4. Retractions

* The old "0.2926 nH is 3.2 % from the classic formula" is **not** evidence that
  `-r_tm` is the physical cross-layer convention.  The classic formula is a
  magnetostatic free-space value and omits the top air interface, which the
  table's `Gq` includes; the close agreement is therefore not a clean test of
  the convention.  The cross-layer gate is reciprocity and the half-space
  closed form, not the classic post formula.
* The static-slab "excess must vanish" discriminator used earlier is invalid:
  `GAzz` is the vertical vector potential, not a standalone `A_z`, and the
  eps-image is cancelled by the charge kernel.  It measured the wrong object.
* The "6.8x" TM half-space gap recorded in ADR 0008 does not reproduce for the
  scalar kernel: with the correct `k0 = omega/c` the scalar and TE cross-layer
  kernels match the closed form to 1e-9.  The old figure used the field-TM
  convention or a different reference; it is not a property of `Gq`.

## The decision

Keep the single-eps via and the multi-layer stackup at `7ef28be`.  A via outside
layer 0 is refused with a clear `NotImplementedError`; it is not approximated.

The multi-eps via is deferred until a **charge-neutral vertical basis** (or an
equivalent reformulation) reduces the condition ratio.  The static-image
experiment was the last cheap fix; it is recorded above so it is not repeated.

## Gates for the next attempt

1. Charge-neutral basis: the ratio `|electric diagonal| / |magnetic diagonal|`
   at the via must fall by at least an order of magnitude, and the same-layer
   via (0.2926 nH vs 0.2836 analytic) must not move.
2. 2-eps via: `L` must converge under `nseg` and `nz`, be positive, and agree
   with a magnetostatic reference within the stated envelope.
3. The 2-eps S-matrix must pass reciprocity (< 1e-9) and passivity (<= 1.02).
4. The two-material board gate (NEXT 0.07 dB, FEXT 0.78 dB) must not move.

## Gate-1 groundwork (2026-12-15)

A tree/loop decomposition of the vertical tent chain plus charge normalisation
is now measured and reproducible, without changing the production via path:
`src/mom2d/vertical.py::tree_loop_basis`, `tools/check_via_charge_basis.py`,
`tests/test_via_charge_basis.py`.  On the single-epsilon via (`H=0.8 mm`,
`a=0.1 mm`, `nseg=8`, `n_z=41`, 1 GHz):

| basis / tree scale | `cond(Z)` | electric/magnetic diagonal | port `L` |
|---|---:|---:|---:|
| tent | 2.48e4 | 3.41e4 | 0.292610 nH |
| tree/loop, scale 10 | 75.3 | 134.3 | 0.292610 nH |
| tree/loop, scale 30 | 75.3 | 15.0 | 0.292610 nH |

The tree/loop split separates the net-current/tree mode (which carries the
endpoint charge) from the divergence-free loop modes; the tree column is
charge-normalised.  The physical port readout in the transformed basis is
`1/(e^T B (B^T Z B)^-1 B^T e)`; using the transformed coordinate alone gives a
basis-dependent `L` and is wrong.  This is gate-1 groundwork, not a via
implementation: the full-stack kernel and the consistent weld/cross/port
transform remain open.  Details and the next four steps are in
`docs/notes/multi-eps-via-plan.md`.

## Artifacts

* `baseline-single-eps` at `7ef28be` -- the restore point.
* Experiment patches (outside the repo, in `%TEMP%\opencode`):
  `full_stack_table_attempt.patch`, `az_split_attempt.patch`,
  `static_image_attempt.patch`.
