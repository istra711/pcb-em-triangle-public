# Single-eps via conditioning -- design note (2026-11-06)

**Status: proposed.  No code changed.**

## Measured state

fr4, H = 0.8 mm, via radius a = 0.1 mm, NSEG = 8, n_z = 41, 1 GHz:

| block | Zin | L |
|---|---|---|
| full | +j1.8385 | **0.2926 nH** |
| magnetic only | +j0.0015 | 0.0002 nH |
| electric only | -j0.0235 | -0.0037 nH |
| analytic, `mu0 H/2pi [ln(2H/a)-1]` | | 0.2836 nH |
| axisymmetric FD (`tools/probe_reactance.py`) | | 0.235 nH |

    cond(Z)  = 2.5e4
    cond(Ze) = 1.9e6
    cond(Zm) = 254
    mean |diag Ze| / mean |diag Zm| = 3.4e4

The full `L` is **not** the magnetic block.  Each block is nearly singular on
its own; the via impedance is a cancellation of the two.  In a single eps the
quadrature errors are symmetric and cancel, so the result is stable and 3.2 %
above the analytic.  Across an eps jump they do not cancel (ADR 0014).

## Why the electric block is nearly singular

The tent basis has `q = -dJ/dz` piecewise constant, so every element carries a
large dipole but zero net charge.  The charge reaction is a difference of huge
terms; the `1/a` self-energy is physical, but its cancellation against the
off-diagonal charge terms is the conditioning problem.  A constant potential is
a null mode of the charge matrix (net charge zero).

## Options

### A. Exact static self-energy subtraction (numerical, low risk)

Compute the free-space static charge reaction

    INT INT q q' / (4 pi eps R)

analytically/adaptively for every pair and subtract it before quadrature, then
add it back exactly.  This removes the quadrature error, not the conditioning:
the physical capacitance matrix remains ill-conditioned.

### B. Pulse (charge-at-node) vertical basis (physical, recommended)

Current constant on each segment; charge is a delta at each node, equal to the
difference of adjacent currents (Kirchhoff).  The electric term becomes

    I^T D^T Gq D I

with `D` the node difference operator.  The constant-potential mode is removed
by construction, and the charge sits where the physics puts it (the junctions),
not spread over the segment.  Cost: a new basis and re-validation of the
junction and the via-line tests.

### C. Potential-based vertical formulation (larger)

Use the scalar potential as the vertical unknown (dual formulation).  Best
conditioning, largest rewrite; not recommended before A/B are measured.

## Recommendation

B, with A as the first numerical check: implement A to confirm the quadrature is
not the residual, then B and gate on:

1. single-eps via `L` within the analytic gate (0.2836); the axisym FD (0.235)
   is the loop/launch bound, not this block's reference;
2. `cond(Z)` and `|Ze|/|Zm|` fall by at least 10x;
3. reactance-sum test, via-line S reciprocity/passivity;
4. two-material board gate unchanged (NEXT 0.07 dB, FEXT 0.78 dB).

## Reference for the vertical block (resolved)

The analytic 0.2836 and the axisym FD 0.235 are **different quantities**, so they
do not have to agree:

* `assemble_vertical` computes the vertical block alone.  It has no return
  current; the return is carried by the horizontal unknowns.  Its reference is
  the **partial via-to-plane** value, 0.2836 nH.
* `tools/probe_reactance.py` drives the via **plus a radial surface current
  spreading from the antipad outward** (its docstring, lines 16-18).  That is a
  loop with a launch return, so its 0.235 nH is a *bound on the launch*, not the
  isolated vertical self-term.

The conditioning target is therefore 0.2836 nH (the current 0.2926 is 3.2 %
above it).  The 0.235 nH stays the loop/launch bound for the port work and is
not used to judge the vertical basis.

## B implementation sketch

Segments `k = 0..N-1`, current `I_k` constant on `[z_k, z_{k+1}]`.

Node charges (Kirchhoff, with `I_-1 = I_N = 0`):

    q_m = I_m - I_{m-1},  m = 0..N
    q_0 = I_0,  q_N = -I_{N-1}

So `q` is a **difference** of adjacent segment currents, not a per-segment
dipole.  That is the physical junction charge and it is small for a smooth
current, which is why the huge `1/a` self-energy is multiplied by a small
`q^2` instead of cancelling two large half-tent charges.

Matrices:

    M_kl = INT_{seg k} INT_{seg l} GAzz
    E    = D^T Gq D,   D_{m,k} = +1 (m=k), -1 (m=k+1)
    Z    = j omega M + (1/j omega) E

Port: a series voltage at the top node drives `I_0`, so the RHS is `e_0` and
`Zin = 1/(Z^-1)_{00}`; this must reproduce the tent result in the homogeneous
limit.  The strip-via junction then moves the Kirchhoff sum onto the top node
charge (the existing `merges` idea, but on the node charge instead of the tent
peak).

First check (probe, no production change): `n_z` and panel convergence of the
tent result.  If the tent `L` is converged, A (static self-energy) cannot be
the residual and B is the fix.  If not, A lands first.

## Production integration points for B (after the prototype passes)

* `src/mom2d/vertical.py` -- a `ZPulse` rail: `shape(z) = 1` on the segment,
  and a node-charge operator `D` (`q_m = I_m - I_{m-1}`).  Do not reuse
  `divergence()`: the pulse has no distributed charge.
* `src/mom2d/via_assembly.py` -- a pulse path in `assemble_vertical`: magnetic
  block from segment-segment `GAzz` integrals, electric block `D^T Gq D`.
  `_merge_transform` welds `I_0` to the strip rows; the junction charge is the
  Kirchhoff difference, which the weld already enforces.
* `src/mom2d/mixed_assembly.py` -- the cross block collapses the z integral to
  the top node (`q_v` is a delta), i.e. one `Gq(z_top, z_h)` evaluation per
  horizontal unknown instead of a panel sum.
* `src/mom2d/via_sparams.py`, `src/mom2d/job.py` -- the chain builder switches
  from `N+1` tents to `N` pulses; the port RHS is `e_0` on the first segment.
* Tests to re-run: `test_via_port`, `test_via_sparams`, `test_merge_split`,
  `test_rho_axis`, `test_monopole`, plus the two-material board gate.  The
  tent path stays until the pulse passes all of them side by side.

## B prototype result (2026-11-06) -- rejected

Pulse/charge-at-node, same 8-segment chain and table:

| basis | L | cond(Z) |
|---|---|---|
| tent | **0.2926 nH** | 2.5e4 |
| pulse | **-310.7 nH** | 6.5 |

The condition number improves by four orders, but the physics is wrong.  The
pulse basis removes the distributed charge: the end charges become point
charges, unmatched in the standalone via, so the magnetic term no longer
cancels the electric self-energy.  In a full strip-via structure the strip's
junction charge would cancel the top node charge, but the standalone via (and
`test_via_port`) has no such cancellation.  The pulse basis is therefore not a
drop-in replacement and would invalidate the existing via reference.

**Decision:** keep the tent.  The shipped value (`n_z = 41`, default panels = 4)
is 0.2926 nH, 3.2 % above the analytic; the panel-converged value is ~0.296
(4.4 %).  Both are inside the 25 % gate.  If the 4.4 % matters, set
`n_panels >= 8` for the via self-term; that is a resolution choice, not a
kernel change.  A further improvement needs a partial-inductance /
explicit-return-path extraction or a full-wave reference, not a basis swap.

## A check: convergence of the tent (before the static image)

| n_z | L (nH) | cond(Z) |
|---|---|---|
| 21 | 0.2967 | 2.43e4 |
| 41 | 0.2926 | 2.48e4 |
| 61 | 0.2898 | 2.50e4 |

Panels at n_z = 41: 4 -> 0.2926, 8 -> 0.2960, 16 -> 0.2962, 32 -> 0.2962.
Analytic 0.2836 nH.

**A result: no-op.**  With the static PEC image subtracted before quadrature
and added analytically, the panel-converged value is 0.2960 nH at `n_z = 41`,
identical to the pre-A 0.2960 at panels = 8.  The image quadrature was already
accurate; the code change is reverted.

The apparent `n_z` trend in the table above is a **panel-resolution artifact**:
at panels = 4 the value creeps with `n_z`, but at panels = 8 it is flat
(0.2963 at `n_z = 21`, 0.2960 at `n_z = 41`).  The converged tent value is
~0.296 nH, 4.4 % above the analytic -- not 3.2 %.  The shipped 0.2926 is the
panels = 4 value.

Consequence: the remaining lever is the panel default for the via self-term,
not the kernel.  Use `n_panels >= 8` when the 4.4 % matters; the 25 % gate
passes either way.





