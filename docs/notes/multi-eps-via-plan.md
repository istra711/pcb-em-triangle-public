# Multi-epsilon via -- implementation record (2026-12-15)

**Status: implemented; ADR 0014 gates 1-4 pass.**  The production vertical path
now builds per-layer full-stack tables (`LayeredGreen.prepare_vertical`) and
uses them transparently in `assemble_vertical`, `assemble_cross` and the job
solver.  The sections below keep the design rationale and the measured gate
results.  Final gate values: tree/loop `cond(Z)` 2.48e4 -> 75 and ratio
3.41e4 -> 15 with same-layer `L = 0.292610 nH` unchanged; 2-eps via
`L = 0.295007 .. 0.296979 nH` over `n_z = 10/18/26`, `nseg = 2/4/8` (spread
0.70 %, worst error 4.71 % vs 0.2836 nH analytic); 2-eps job reciprocity
2.73e-11, max column power 0.999993; two-material board NEXT/FEXT unchanged.
Robustness matrix (`tools/check_multidielectric_robustness.py`): equal-eps
thickness splits identical, unequal 2-layer L 0.312347 nH, 3-layer L
0.279376 nH, signal via to inner layer reciprocity 1.64e-7, column power
1.000008 — PASS.
Raw data: `validation/adr0014/multidielectric_via.json`.

## Why the old attempt failed

`docs/adr/0014-multi-epsilon-via.md` records the measurements: the cross-layer
kernels are reciprocal and homogeneous-split for the corrected `-r_tm`
continuation (cross pair scaled by `eps_src/eps_top`), but the
vertical mixed-potential matrix is ill-conditioned.  In the single-epsilon via
the electric and magnetic blocks are each nearly singular and their cancellation
gives the physical `L`; across an eps jump the cancellation no longer holds, so
the refined 2-eps values were negative and non-convergent (`-29.6` to
`-1260 nH`).  The blocker is the vertical basis conditioning, not the kernel
alone.

The single-epsilon reference (fr4, `H = 0.8 mm`, `a = 0.1 mm`, `nseg = 8`,
`n_z = 41`, 1 GHz) is:

| quantity | value |
|---|---:|
| tent `L` | 0.2926 nH (panel-converged ~0.296) |
| analytic partial via-to-plane | 0.2836 nH |
| `cond(Z)` | 2.48e4 |
| mean abs electric diagonal / magnetic diagonal | 3.41e4 |

The pulse/charge-at-node basis (`docs/notes/single-eps-via-conditioning.md`)
reduced the condition number but gave `L = -310.7 nH`; it removed the
distributed charge that the standalone vertical block needs.  It is rejected.

## New measurement: tree/loop decomposition plus charge normalization

A basis change does not change the physical result if it is applied consistently
to the matrix, RHS and port readout.  For the vertical chain (9 tents) use

* one **tree** vector `t = (1, 1, ..., 1)`, and
* eight **loop** vectors `e_k - e_{k+1}`,

so `B = [t, loops]`.  `B` is invertible (`cond(B) = 8.64`) and, because the port
response is `1/(p^T B (B^T Z B)^-1 B^T p)`, the physical `L` must be unchanged.

Measured on the same single-epsilon via (no kernel change):

| basis / scaling | `cond(Z)` | electric/magnetic diagonal ratio | port `L` |
|---|---:|---:|---:|
| tent | 2.48e4 | 3.41e4 | 0.29261 nH |
| tree/loop, tree scale 1 | 4.76e3 | 1.23e4 | 0.29261 nH |
| tree/loop, tree scale 10 | 75.3 | 134.3 | 0.29261 nH |
| tree/loop, tree scale 30 | 75.3 | 15.0 | 0.29261 nH |
| tree/loop, tree scale 100 | 158.0 | 1.4 | 0.29261 nH |

The tree/loop split alone gives only 5.2x in `cond(Z)` and 2.8x in the
electric/magnetic ratio.  Normalising the tree current (the current that
carries the net via charge) by 30 reduces the condition number by more than
300x and the diagonal ratio by more than 2000x while leaving the port
inductance bit-for-bit at 0.29261 nH.  This is a meaningful **gate-1
candidate**: it is the net-charge/tree mode that carries the huge electric
self-energy; the loop modes are comparatively well conditioned.  The 30x
normalisation is a charge normalization, not a physical current scaling: the
same-layer port result is invariant, as the last column shows.

This is not yet enough for ADR 0014: the 2-eps result needs a **full-stack
vertical kernel** (same-layer and cross-layer pairs) and the basis transform has
to be threaded through the welds, cross block and ports.  A pure matrix
rescaling without that transform would only hide the conditioning.

The gate-1 measurement is reproducible with
`tools/check_via_charge_basis.py` (PASS: `cond(Z)` 2.48e4 -> 75, diagonal
ratio 3.41e4 -> 15, `L` 0.292610 nH unchanged).  The first version of that tool
read `1/(Z_t^-1)_{00}` and appeared to change `L`; the physical port readout in
the transformed basis is `1/(e^T B (B^T Z B)^-1 B^T e)`, and that is now what it
uses.  `tests/test_via_charge_basis.py` pins both the algebra and the
invariance.

## Implementation order for the next attempt

1. **Full-stack scalar/vector table.**  Extend `prepare_vertical` to a global z
   grid and per-layer pairs.  `Gq` uses the already-validated scalar
   continuation (`face_reflections(..., scalar=True)` / `_spectral_pair`).
   `GAzz` uses the same-layer TM-current image (`-r_tm`) and the reciprocal
   `az` continuation across layers.  Gate: same-layer table reproduces the
   existing 0.2926 nH; cross-layer reciprocity < 1e-9; homogeneous split
   < 1e-9.
2. **Tree/loop vertical basis.**  Add a `tree_loop_basis(nseg, tree_scale)` and
   apply it consistently in `assemble_vertical`/`assemble_block`: `vv -> B^T vv B`,
   `cross -> cross B`, merge columns carry `w * B[v, :]`, port vectors carry
   `B^T p`.  Keep the tent path as the default until all gates pass.
3. **Gate 2 measurement.**  Two-layer 4.4 / 2.2 stack, via from top to bottom
   PEC, `nseg = 4/8`, `n_z = 21/41`: `L` positive and converged; magnetostatic
   reference from `tools/probe_reactance.solve_inductance` as the envelope.
4. **Gate 3/4.**  2-eps S reciprocity < 1e-9, passivity <= 1.02; the
   two-material board NEXT/FEXT gate unchanged.

## Implemented (2026-12-15)

* `LayeredGreen.prepare_vertical` branches to `_prepare_vertical_stack` for
  multi-layer stacks; per-layer staggered grids, same-layer `-r_tm`/scalar `Gq`,
  cross-layer `-r_tm` `GAzz` (scaled by `eps_src/eps_top`) and scalar `u/v`
  `Gq`, with a common top-layer direct reference for the cross pair tables.
* `vertical_kernel` / `vertical_kernel_rho` interpolate the per-layer pair
  tables for any `(z, z')`; `_check_vertical_range` accepts the whole stack and
  refuses only nodes outside `[0, total]`.
* `tools/check_multidielectric_via.py` + `validation/adr0014/` measure gates 2
  and 3; `tests/test_multidielectric_via.py` and `tests/test_plane_range.py`
  cover the production path.

## Scope notes

* The default production job path uses the tent basis with the full-stack
  tables.  The charge-normalised tree/loop basis (`vertical.tree_loop_basis`)
  is now opt-in in the job solver via `solver.vertical_basis="tree_loop"`
  (`solver.tree_loop_scale`, default 30): `assemble_block` applies
  `T_new = T_old @ R` on the reduced one-to-one vertical columns, so dense `z`,
  FFT `transform`, cross blocks, welds and port readouts stay consistent.
  Node merges with one vertical welded to several horizontal unknowns are
  refused explicitly.  Measured on the two-epsilon via job
  (`tools/check_tree_loop_job.py`): dense/FFT S-parameter max |diff| 6.1e-15 /
  1.5e-11 vs tent, vertical `vv` block condition 7.78e3 -> 8.48.  The reduced
  mixed block condition rises 2.99e4 -> 1.30e7 at scale 30 because the tree
  mode also scales the horizontal rooftop current attached at the welded node;
  this is reported, not hidden, and the tent full-stack path remains the
  default and already converges to the measured gates.
* The same-layer single-epsilon path remains on the old `prepare_vertical`
  code, unchanged.
* No change to the horizontal two-material kernel; gate 4 stays exact.
