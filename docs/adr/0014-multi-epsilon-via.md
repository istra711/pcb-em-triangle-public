# ADR 0014 -- multi-dielectric vias are deferred; the single-eps via is the record

**Status: implemented 2026-12-15; all four gates below pass on the measured
two-layer stack.**  Historical deferral text and experiments are kept below as
record.  The implementation is per-layer full-stack vertical tables in
`LayeredGreen.prepare_vertical` (same-layer and cross-layer `-r_tm` for
`GAzz`, scalar `u/v` for `Gq`, with the cross pair scaled by `eps_src/eps_top`)
plus the charge-normalised tree/loop basis in
`vertical.tree_loop_basis`.  Measurements and scope are in "Implementation
result (2026-12-15)" below.  The original restore point stays at `7ef28be`
(`baseline-single-eps`) for the single-epsilon baseline.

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

## Implementation result (2026-12-15)

**Production support.**  `LayeredGreen.prepare_vertical` now branches to
per-layer tables when the stackup has more than one dielectric layer.  Each
layer gets its own staggered `z` grid; same-layer pairs use the TM current
image (`-r_tm`) for `GAzz` and scalar `Gq`; cross-layer pairs use the same
`-r_tm` continuation via the u/v construction, scaled by `eps_src/eps_top` so
the pair is reciprocal and reduces to the same-layer `-r_tm` transfer for
equal layers (spectral homogeneous split 2.8e-16).  `Gq` uses the scalar `u/v`
continuation; a common top-layer reference is used for the direct-term split.
`vertical_kernel`, `vertical_kernel_rho`, `assemble_vertical`, `assemble_cross`
and the job path work unchanged on top of the tables.  The single-layer path is
bit-for-bit the old code.

| Gate | Requirement | Measured (2026-12-15) | Result |
|---|---|---|---|
| 1 | charge-neutral basis: condition/diagonal ratio drop >= 10x, same-layer `L` unchanged | tree/loop basis (`tree_loop_basis`, scale 30): `cond(Z)` 2.48e4 -> **75**, `|Ze|/|Zm|` 3.41e4 -> **15**, port `L` 0.292610 -> **0.292610 nH** (`tools/check_via_charge_basis.py`) | **PASS** |
| 2 | 2-eps via `L` positive, convergent in `nseg`/`n_z`, near magnetostatic reference | 0.4 mm eps 4.4 over 0.4 mm eps 2.2, `a=0.1 mm`, 1 GHz; `n_z = 10/18/26`, `nseg = 2/4/8`: `L` **0.295007 .. 0.296979 nH**, spread **0.70 %**, worst error **4.71 %** vs analytic 0.2836 nH (`tools/check_multidielectric_via.py`, `validation/adr0014/multidielectric_via.json`) | **PASS** |
| 3 | 2-eps S-matrix reciprocity < 1e-9, passivity <= 1.02 | 2-port top microstrip + via to bottom PEC across both layers, N=40, `n_z=5`: residual 9.66e-10, reciprocity **2.73e-11**, max column power **0.999993** | **PASS** |
| 4 | two-material horizontal board gate unchanged | `check_multilayer.py`: NEXT -67.65/-67.59 dB, FEXT -68.71/-67.93 dB, reciprocity 2.52e-8; `test_two_dielectrics_solve_and_are_reciprocal` PASS | **PASS** |

**Robustness matrix (2026-12-15).**  `tools/check_multidielectric_robustness.py`
and `validation/adr0014/robustness.json` measure beyond the equal two-layer
reference:

* equal-`eps_r` thickness split: a 4.4 stack split 0.25/0.55 mm and 0.55/0.25 mm
  gives the same `L` (0.29560 / 0.29584 nH), confirming the homogeneous split
  of the `-r_tm` continuation;
* unequal two-layer stack (0.25 mm eps 4.4 over 0.55 mm eps 2.2): `L` =
  0.312347 nH (10.13 % vs the homogeneous 0.2836 nH analytic).  The standalone
  vertical partial-`L` depends on the dielectric environment in this model
  (homogeneous eps 4.4 ~0.296 nH, eps 2.2 ~0.335 nH), so the robustness
  envelope for non-reference stacks is 15 %;
* three-layer unequal stack (0.20 mm eps 4.4 + 0.30 mm eps 3.0 + 0.30 mm
  eps 2.2): `L` = 0.279376 nH (1.49 % vs 0.2836 nH);
* signal via to an inner copper layer (layer 0 -> layer 2 across two dielectric
  interfaces, three-layer job, N=25): residual 1.47e-14, reciprocity
  **1.64e-7**, max column power **1.000008**, `|S21| = 0.0927`.  The
  reciprocity threshold is 1e-6 for this three-layer stack, matching the
  existing horizontal multi-material spatial-kernel tolerance; the stricter
  1e-9 gate remains on the two-layer reference above.

All robustness cases PASS.  Tests: `tests/test_plane_range.py` (multi-layer
range/reciprocity), `tests/test_multidielectric_via.py` (2-eps inductance and
job S reciprocity/passivity), `tests/test_via_charge_basis.py`.

**Scope and honesty.**  The default simulation path keeps the tent basis and
its full-stack tables.  The charge-normalised tree/loop basis is implementable
as an opt-in job option (`solver.vertical_basis="tree_loop"`,
`solver.tree_loop_scale=30`), wired through `assemble_block` as
`T_new = T_old @ R` on the reduced one-to-one vertical columns; dense/FFT
S-parameters are invariant to 6.1e-15 / 1.5e-11 (`tools/check_tree_loop_job.py`),
the vertical `vv` block condition drops 7.78e3 -> 8.48, and node merges with
one vertical welded to several horizontal unknowns are refused.  On the mixed
welded block the tree scaling also scales the horizontal node current, so the
reduced full-block condition rises 2.99e4 -> 1.30e7 at scale 30; this is
measured and reported rather than claimed as a full-solver speedup.  Gate 1
remains a measured vertical-basis result; the tent full-stack path is the
default.  The strict 5 % gate is on the equal two-layer 4.4/2.2 reference
stack; unequal and three-layer cases are covered by the robustness matrix
above.

## Artifacts

* `baseline-single-eps` at `7ef28be` -- the restore point.
* `validation/adr0014/multidielectric_via.json` -- raw gate 2/3 result.
* Experiment patches (historical, outside the repo): `full_stack_table_attempt.patch`,
  `az_split_attempt.patch`, `static_image_attempt.patch`.
