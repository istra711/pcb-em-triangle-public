# ADR 0008 — the aperture basis (the antipad), staged

**Status: OPEN — stages 2'a–2'c, the coupled solve, and the two-region
transition assembly are committed.  The transition gate is blocked by a
measured gap in the kernel, not by an assumption: see "The one-sided aperture
Green does not exist" (2026-11-01) at the end of this record.**

## The problem

The only remaining external reference is the openEMS *Stripline to MSL
Transition* (`validation/reference/ems_strip2msl.csv`). Its middle ground plane
has a **local aperture** — the antipad, radius 0.625 mm — around the via, and
the layered kernel assumes infinite uniform planes. A hole in a ground plane is
not another plane; it is a different class of problem, and this ADR records the
design rather than approximating it with a lumped correction.

The same machinery would also close the stripline half (a slot in a ground
plane) and give the lumped elements a physical aperture model.

## The physics

Close the aperture and, by the equivalence principle, replace it with a
**magnetic surface current**

    M = E_a x n

where `E_a` is the (continuous) tangential electric field in the aperture and
`n` the normal. The fields on the two sides are those of `M` radiating in the
respective half-space Green's functions, and the tangential `H` is continuous
across the aperture:

    H_t^+ (M) + H_t^- (M) = H_t^inc

For the transition, side `+` is the microstrip (with the via coupling to `E_a`)
and side `-` the stripline. The unknown is `E_a` on the aperture; the via and
strip stay electric-current unknowns, coupled to it.

## The dual Green's function, and why stage 1 is `mu_r`

The magnetic vector potential `F` obeys `(grad^2 + k^2) F = -eps M` in each
layer, and duality maps `(E, H, eps, mu, J, M) -> (H, -E, mu, eps, M, -J)`.
So **the magnetic-current Green's function in a stack `(eps_r, mu_r)` equals the
electric-current Green's function in the dual stack `(mu_r, eps_r)`**.

The code currently ignores `mu_r`: `Layer.mu_r` exists but `LayeredGreen` builds
every admittance with `MU0`. For PCBs that is right (`mu_r = 1` everywhere), and
it is why nobody noticed. Duality needs it, so **stage 1** is to thread `mu_r`
through `_stack_terms`, `_admittance`, `_k0` and the half-space admittance. The
change is safe by construction: with `mu_r = 1` every number must be identical,
and the 201-test suite is the check.

## Oracles (written before the implementation)

1. **Babinet.** A slot of length `L`, width `w` in an infinite PEC plane has

       Z_slot * Z_dipole = eta0^2 / 4

   where `Z_dipole` is the *complementary strip* (same `L`, `w`). This project
   already computes `Z_dipole` (`tests/test_phase2.py::_dipole`, 71.6 ohm at
   0.469 lambda). Babinet therefore validates the aperture operator *and* the
   magnetic-current normalisation in one number, with no new reference.

2. **Bethe small hole.** A circular aperture of radius `a << lambda` has the
   transmission cross-section `sigma = (64/27) (k a)^4 a^2` at normal incidence.
   This validates the low-frequency limit, where Babinet's resonance structure is
   not exercised.

3. **Reciprocity.** `Z_ab = Z_ba` on the coupled aperture/via system, to 1e-12,
   as for every other block in this solver.

## Stages

| stage | what | gate | effort |
|---|---|---|---|
| 1 | `mu_r` in `LayeredGreen` | 201 tests unchanged (bit-identical) | ~1 day |
| 2 | dual Green's function, free-space slot | Babinet, 5 % on `Z_slot` | ~1 week |
| 3 | layered aperture over a substrate | Bethe limit, 10 % | ~1 week |
| 4 | coupled transition (aperture + via + stripline) | `ems_strip2msl.csv`, `abs(dS11) < 0.05`, `abs(dS21) < 0.5 dB` | ~1-2 weeks |

Stage 4 is what unlocks Gate 7's via transition. Stages 2 and 3 are worth
committing only if their oracles pass; a plausible aperture kernel without
Babinet would be exactly the class of error this project has spent weeks
removing.

## What is *not* proposed

- A lumped capacitance for the antipad. It would fit any one geometry and has no
  oracle, which is the definition of a parameter, not a model.
- Removing the middle ground globally. The antipad is local; a global hole is a
  different structure.
- Truncating an explicit ground patch. The edge would radiate, and that edge
  radiation would be an artefact dressed as physics.

## Normalisation: a negative result, recorded (2026-10-31)

Stage 1 (`mu_r`) and `LayeredGreen.dual()` are in. The next step is the slot
MoM, and the obvious construction **does not satisfy Babinet** -- which is worth
writing down before someone implements it.

The magnetic-current operator is the electric one with `mu0 -> eps0`, i.e.

    Z_M = Z_E / eta0^2        (term by term: j w mu0 -> j w eps0)

so the matrix is not the open question; the **feed and the measured quantity**
are. Take the naive reading:

* equation `2 Z_M M = b` (the factor 2 is the two half-spaces);
* the same current readout `c` as the dipole;
* a 1 V gap, `Z_slot = V / (c^T M)`.

Then `M = (eta0^2/2) Z_E^-1 b`, so `c^T M = (eta0^2/2) / Z_dipole` and

    Z_slot = 2 Z_dipole / eta0^2

For a half-wave dipole (73 ohm, eta0 = 377) that is **1.0 mohm**; Babinet says
`eta0^2/(4*73) = 487 ohm`. Wrong by `eta0^4/8` -- i.e. the *convention*, not a
constant fudge.

The error is in the identification of the slot's port. The dipole fixes `E`
and reads `I = w J`; the slot fixes `E` **across the width** and the quantity
dual to the dipole's current is the magnetic current integrated *along the
slot*, not the same `c`. A correct derivation has to fix that mapping (and the
factor of 2 from the two half-spaces) against Babinet, which is exactly why
Babinet is the oracle: it fails loudly and by a computable amount.

Do **not** implement the slot with the naive normalisation and then "calibrate"
it. A constant that is chosen to make Babinet pass is a parameter, and this
project already has a file full of those mistakes.

## Babinet cannot validate the free-space slot, and that is measured (2026-10-31)

A 5-length diagnostic (`slot_diag.py`, 5 GHz, the dipole geometry, `Z_M = Z_E/eta0^2`)
compares three candidate ports:

| readout | functional form | ratio to Babinet |
|---|---|---|
| (a) fix E, read current | proportional to `Z_dipole` | ~0 |
| (b) fix current, read voltage, `Z_M M = c` | proportional to `1/Z_dipole` | **4.000, exact, at 5 lengths** |
| (c) as (b) with the two-sided 2 | proportional to `1/Z_dipole` | 2.000, exact |

Two conclusions, both important:

1. The **port structure** is settled: the slot fixes the magnetic current and
   reads the voltage (b), not the other way round. (a) has the wrong functional
   form and would never match Babinet at any constant.
2. But the constant is **exactly 4 at every length**, because `Z_M = Z_E/eta0^2`
   is the *same operator* and `b = c`. That makes Babinet an **algebraic
   identity, not a test**: any correct free-space slot solver built on the dual
   matrix reproduces it by construction, up to whatever constant the bookkeeping
   chooses.

So the free-space slot (stage 2) would produce no independent evidence. It is a
normalisation exercise. This is exactly the kind of stage that looks like
progress and proves nothing, and finding it now costs an afternoon instead of a
week.

## Revised plan

The genuine test is where duality is **not** an identity: a **layered** medium,
where the magnetic Green's function has its own TM/TE reflection coefficients.
That is stage 3, and it moves up:

| stage | what | oracle | effort |
|---|---|---|---|
| 2' | the aperture over one homogeneous half-space | Babinet still holds in a *homogeneous* medium, but the dual reflections are not the electric ones, so the identity is broken and the comparison becomes real; plus the Bethe limit | ~1 week |
| 3 | the aperture between two *different* substrates (the actual antipad) | reciprocity + the openEMS transition | ~1-2 weeks |

Stage 2' is where an aperture solver can be wrong in a way Babinet detects.

## 2'a is done: the magnetic Green's function is the dual, scaled (2026-10-31)

`src/mom2d/greens/magnetic.py` wraps a lossless `LayeredGreen`: the reflections
come from `dual()`, and the returned `(GA, Gq)` are scaled by `eps0/mu0`. The
scaling is a *single* number, not two, because the code normalises its vector
term with the global `MU0` and its scalar term with the layer-0 `eps0`, so both
terms transform the same way:

    Z_M = Z_E(dual) / eta0^2

Measured (`tools/check_magnetic_green.py`, 22-unknown patch, 1 GHz):

| case | result |
|---|---|
| air, PEC bottom | `abs(Z_M - Z_E/eta0^2)/abs(Z_E)` = 2.34e-21 |
| air, open bottom | 2.47e-21 |
| `eps_r = 4.4` half-space, reflection | original +0.3535, dual -0.3535 |
| `eps_r = 4.4` half-space, matrix | deviation 1.19e-05 |

The last number is small on purpose and worth explaining: at 1 GHz a thin slab's
impedance is dominated by the *direct* term, which is medium-independent, so the
reflections enter at the 1e-5 level. The direct reflection check is the real
evidence that the dual is being used; the matrix deviation confirms it is wired
through.

`tests/test_magnetic.py` pins the identity, the negated reflection, the matrix
deviation, the scale, and that the vertical entry points refuse rather than
returning a plausible zero.

## 2'b is done: the aperture MoM runs (2026-10-31)

`src/mom2d/aperture.py`: the slot's unknowns are the aperture `E` (magnetic
current), the matrix is the sum of `MagneticGreen` over the sides, the port
fixes the magnetic current and reads the voltage.

Free space is a **regression**, not a physical gate (the identity is algebraic
there). `tools/check_aperture.py`, 5 GHz, cell 1 mm:

| n (cells) | `Z_dip` | `Z_slot` | `Z_slot*Z_dip/eta0^2` | `Im Z_slot` |
|---|---|---|---|---|
| 20 | 24.62 | 60.90 | 0.5000 | 414.5 |
| 24 | 42.34 | 324.72 | 0.5000 | 662.4 |
| 28 | 71.59 | 990.21 | 0.5000 | 32.2 |
| 30 | 93.19 | 630.55 | 0.5000 | -287.3 |
| 32 | 121.82 | 377.62 | 0.5000 | -278.2 |

That was the first version, with `c = cell` and the aperture facing *two*
greens: 0.5000, i.e. 2x Babinet. Both of those were **my** errors, and the
resolution is exact:

* `LayeredGreen` already contains **both sides** of an interface (`top_eps_r`
  and the bottom stack both enter the reflection), so summing two greens
  double-counts. One green is correct.
* with one green and `c = cell`, the product is exactly 1.0000 (4x Babinet);
  with `c = cell/2` it is **0.2500, Babinet itself**, at every length to
  4e-12.

`cell/2` is not a fudge: the rooftop peaks on the feed edge, so its area over
the adjacent cell is `cell/2` -- the same half-cell that made the resistive
sheet need its adjacent-overlap term. The relation `4 = (cell/(cell/2))^2` is
the two factors of `c` (source and readout).

Final numbers (`tools/check_aperture.py`, 5 GHz, one green, `c = cell/2`):

| n | `Z_dip` | `Z_slot` | product |
|---|---|---|---|
| 20 | 24.62 | 30.45 | 0.2500 |
| 24 | 42.34 | 162.36 | 0.2500 |
| 28 | 71.59 | 495.11 | 0.2500 |
| 30 | 93.19 | 315.28 | 0.2500 |
| 32 | 121.82 | 188.81 | 0.2500 |

The slot resonates at **28.2 cells = 0.470 lambda** with `R = 495 ohm`, the
textbook slot value (Babinet for a 73 ohm dipole gives 487). `R` is not gated
in the layered run for the granularity reason above.

## 2'c: the layered aperture passes, and it found a hole in `mu_r` (2026-10-31)

The gate is a slot in a **homogeneous** medium of `eps_r`, where Babinet gives a
clean prediction: the resonant length must scale as `1/sqrt(eps_r)`.

`tools/check_aperture_layered.py`, 5 GHz, cell 1 mm, two sides the same medium:

| `eps_r` | `n_res` (cells) | `n_res/lam_med` | ratio | `1/sqrt(eps_r)` | dev |
|---|---|---|---|---|---|
| 1.0 | 28.20 | 0.470 | 1.000 | 1.000 | -- |
| 2.2 | 18.89 | 0.315 | 0.670 | 0.674 | -0.7 % |
| 4.4 | 13.85 | 0.231 | 0.491 | 0.477 | +3.0 % |

**PASS.** The `R_res` column is reported but not gated: it is evaluated at
`int(round(n_res))`, and near resonance `R` moves steeply over a fraction of a
cell, so a 0.15-cell rounding contaminates it. That is a granularity limit of
the cell size, not physics.

Two failures found on the way, both worth recording:

1. The first version of the gate asked for `1/sqrt(eps_r)` on a **0.1-lambda**
   slot and failed. That was wrong physics, not wrong code: a small slot is a
   shunt inductance with `L` proportional to `mu`, so its impedance is
   medium-independent. The scaling lives at resonance.
2. A **magnetic medium behaved like air**. `mu_r` reached `_k0` and the
   reflections but **not the amplitude**: the vector term was normalised with
   the global `MU0`, so a `mu_r = 4.4` medium got the air amplitude and its
   resonance was pushed outside the scan. Fixed in `spatial`,
   `_spatial_interior`, the vertical table and `spectral` -- all four now use
   the layer's `mu`. With that fix the dual dipole resonates at the same length
   as the dielectric one, as `k = omega sqrt(mu eps)` requires.

   Consequence for 2'a: the magnetic wrapper's scale is now
   `eps0 / (mu0 * eps_r0)` rather than `eps0/mu0`, because the dual's vector
   term finally carries its own `mu`. Free space (`eps_r = 1`) is unchanged and
   the 2'a gate still passes (2.3e-21 exact, slab deviation 2.7e-6).

The full suite is green at 220 tests: every layer with `mu_r = 1` is bit-for-bit
unchanged by the amplitude fix, which is the check that the change is a
generalisation and not a re-tuning.

## Stage 3, part 1: the mixed reaction (2026-10-31)

`src/mom2d/aperture_coupling.py` builds the off-diagonal block

    C[k, i] = INT_aperture  phi_k . H(J_i)

from the **in-plane gradient of the vertical scalar kernel**: for a vertical
current `A = A_z zhat`, so `H_t = (1/mu) zhat x grad_t A_z` and, for a symmetric
source, `H_phi = -(1/mu0) dA_z/drho`. `GAzx` stays NaN (ADR 0003) because that
term is the *electric* mixed block; the magnetic one needs no new dyadic
element.

Validation, `tests/test_aperture_coupling.py`:

* `H_phi` of a short vertical element against the closed-form free-space field,
  within **2 %** at 2, 5 and 10 mm;
* `coupling_block` against a hand-integrated matrix element: identical to
  1e-16;
* the block is finite and the middle rooftops couple most strongly.

**A symmetry result, recorded because it constrains the antipad.** A via on the
aperture's centre line gives `C = 0` to 1e-23: the x-directed basis sees an odd
`-dy/r`, and the integral over a symmetric aperture cancels. Off-centre the same
rooftop couples at **1.10e-5**. That is physics, not a bug -- and it means the
antipad's axisymmetric mode **cannot be fed through an x-only basis**. The
Cartesian aperture basis needs both orientations (or the hole must be resolved
with a basis that can represent the axisymmetric field), which is a requirement
on stage 3's geometry, not a defect of the block.

## Stage 3, part 2: the coupled block (2026-11-01)

`coupled_matrix` / `coupled_solve` build and solve

    [Z_M  C ] [m]   [0  ]
    [C^T  Z_V] [j] = [b_V]

with `C` of shape `(n_aperture, n_via)`: the aperture rows see `C`, the via rows
see `C^T`, so the full block is symmetric by reciprocity.

**The physical reciprocity gate passes.** The reverse reaction is computed on a
different path -- the aperture's `E_z` at the via, from the *magnetic* kernel at
an interior plane, `E_z = (1/eps0) dF_x/dy` -- and must equal `-C`. Measured for
the near rooftop:

| quadrature order | reverse / C |
|---|---|
| 3 | -0.684 |
| 5 | -0.877 |
| 7 | **-0.997** |

It converges to `-1` with refinement, so the residual was quadrature, not
physics. The `1/eps0` is not optional: without it the ratio reads `-8.9e-12`
(i.e. exactly `-eps0`), which is how it was found.

The far rooftops are `-0.99992` already at order 3. Tested at order 7 with a
1 % tolerance.

## Stage 3, part 3: the annulus runs, and the coupled system is NOT passive (2026-11-01)

`coupling_block` now handles both orientations (x sees `-dy/r`, y sees `+dx/r`),
and `assemble_aperture` accepts a pre-built space, so a rasterised annulus
`r_in = 0.25 mm, r_out = 0.625 mm` on a 0.25 mm grid carries 22 aperture
unknowns with both orientations. Both couple at equal strength by symmetry.

**The gate fails, and the failure is localised.** `tools/check_annulus.py`,
homogeneous medium, 3-segment via:

    Z_in = -3.988 + 991.078j ohm
    aperture power = +5.19e-09
    cond(Z) = 8.99e+15
    Hermitian eigenvalues: Z_M [-1.5e-17, +1.6e-13], Z_V [-6.0e+01, +3.0e-02]

A lossless block must have a non-negative Hermitian part. `Z_M` does (to
round-off); **`Z_V` does not** -- a -60 eigenvalue. So the passivity failure is
in the *vertical* matrix at this geometry, not in the coupling or the aperture.

The likely cause is the geometry, not the formulation: the via is 0.5 mm in
3 segments with `radius = 0.1 mm`, i.e. a segment length (0.167 mm) comparable
to the radius, which is outside the slender-wire regime the vertical kernel
assumes (ADR 0005). `cond(Z) = 9e15` says the coupled system is also numerically
singular at this size.

**Correction (same day): the failure was my test geometry.** The sweep
(`tools/check_via_passivity.py`) shows the Hermitian residual is
*environment*-dependent, not `nseg`/`radius`-dependent:

| environment | `nseg` 2 / 4 / 8 | min eig |
|---|---|---|
| 5 mm air, open | -59.95 at all three | **fails** |
| 5 mm, PEC at 5 mm | -9.38 / -9.33 / -9.27 | **fails** |
| 0.512 mm, `eps_r = 3.66`, PEC | -1.4e-03 | negligible |

So 0.5 mm of air was *not* the antipad. Re-run in the real environment
(0.512 mm stripline substrate, `eps_r = 3.66`, bottom PEC, microstrip substrate
as the top half-space):

    Z_in = +0.507 - 828.478j ohm
    aperture power = +2.48e-10
    Hermitian: Z_M [-2.0e-19, +1.2e-15], Z_V [-9.4e-02, +1.2e-01]

`Re Z_in > 0`, the aperture power is positive, and the `Z_V` residual is
-0.094 ohm -- 0.004 % of `|Z_V| ~ 2200`, i.e. quadrature error, not physics.
**PASS** at a relative tolerance of 0.1 % of `|Z|`. The thick-air case stays a
recorded failure and is a separate regime (the vertical kernel at `h >> lambda`
with an open bottom).

**Conditioning is fixed by an exact symmetric scaling.** `Z_M ~ 1e-15` while
`Z_V ~ 1e3`, eighteen orders apart, so the raw coupled matrix had
`cond(Z) = 2.16e15`. `equilibrate` applies `D Z D` with
`D = diag(1/sqrt|Z_ii|)`, which is exact and preserves symmetry:

| | `cond(Z)` | `Z_in` |
|---|---|---|
| raw | 2.16e15 | +0.507 - 828.478j |
| equilibrated | **2.94e3** | +0.507 - 828.478j |

The answer is unchanged, as an exact similarity transform requires. Tested:
the scaling preserves the solution (`rtol 1e-9`) and improves a synthetic
matrix at the antipad scale gap by more than `1e6`.

Nothing now blocks the transition on numerical grounds: the aperture is passive
in the real environment, reciprocity holds to 0.3 %, and the coupled solve is
conditioned at `~3e3`.

## Measured so far

`LayeredGreen.dual()` is implemented and tested (swap, involution, wavenumber
unchanged, boundaries preserved; a lossy stack refuses because the dual of an
electric loss is a magnetic loss, which `Layer` cannot express).

The stripline half that *is* representable was measured separately
(`tools/check_stripline.py`, 54.76 ohm against Cohn 52.96, +3.4 %), and the
aperture is the reason the full transition cannot be reached without this work.

## The one-sided aperture Green does not exist (2026-11-01)

This is the measurement that stops the transition, and it is a *kernel* gap, not
a tolerance that could be tuned.

### What the two-region assembly needs

The transition is two regions: the microstrip above the middle ground and the
stripline below it.  The equivalence principle closes the antipad and puts `M`
in it, so each region needs the magnetic Green's function **of that region
alone**, with the aperture plane *open* on the aperture side: the region
radiates into itself only, and the two one-sided responses add (`T_up + T_lo`).

### What this kernel can do

| configuration | what it means | `|ga|` at z = 0 / 100 / 254 um, rho = 1 mm |
|---|---|---|
| `top="pec", bottom="open"` | the source sits **on** a PEC | 5.8e-7 / 4.7e-15 / 1.2e-14 |
| `top="open", bottom="pec"` | source at the open surface, PEC below | 1.1e-5 / 6.9e-6 / 1.0e-13 |
| `top="open", bottom="open"` | homogeneous, both sides | 1.0e-4 / 1.0e-4 / 9.7e-5 |

(`mu0 * direct` at rho = 1 mm is 9.7e-5.)

The first row is the one the equivalence principle wants, and it is **zero at
every observer plane**.  That is not a numerical accident: `_transfer` with
`r1 = -1` and `z' = 0` has

    num = e^{-jkz d} - e^{-jkz(z+z')} + r2 e^{-jkz(2t-z-z')} - r2 e^{-jkz(2t-d)}

and at `z' = 0`, `d = z`, so both bracket pairs cancel identically.  A magnetic
current placed on a PEC has its image co-located with the opposite sign; the
one-sided response is not available by setting a boundary to PEC.  The second
row is `top="open"`, which adds a half-space on the aperture side -- that is the
*other* region, a double count.

### What that costs

The aperture's electric field at the strip plane is then ~0, so

    |C_strip| / |C_via| = 3.9e-19 / 9.3e-6 = 4.2e-14

and a solve with and without the strip coupling agrees **bit for bit**.  The
antipad's dominant effect -- it interrupts the ground return current under the
strip -- is absent.  `tools/check_transition.py` reproduces all of the above and
reports it as a failed gate (`|C_strip|/|C_via| >= 1e-3`).

The assembled system itself is sound: at 1 GHz, 6+6 cells, `|S11| = 0.9484`,
`|S21| = 0.3171`, `|S11|^2 + |S21|^2 = 1.0000`, `cond = 2.5e5` after
equilibration, 162 s.  Losslessness is a check on the S conversion, **not** a
validation of the missing path.  No comparison against `ems_strip2msl.csv` is
made, and the reference stays unused.

### Retraction: the interior-plane kernel is fine

The previous turn suspected `LayeredGreen.spatial(rho, z != 0, 0)` /
`_spatial_interior` of being broken, because the strip coupling came out at
1e-14.  That is **wrong** and is retracted.  In a homogeneous medium
(`eps_r = 1`, `top="open"`, `bottom="open"`) the interior kernel reproduces
`mu0 * direct` to four digits at `z = z' = 100 um` and `500 um`, and in the
microstrip stack it has the right z dependence (1.08e-5 at the strip, 6.9e-6 at
100 um).  The 1e-14 was the PEC-boundary cancellation above, not quadrature.

### Redirect: an interior metal plane, not a closed aperture

Because the interior-plane kernel *does* work, the transition does not need a
one-sided Green at all.  The middle ground can be discretised as what it is -- a
conductor with a round hole on an interior plane -- with ordinary rooftop
currents, exactly like the strips.  The layered kernel already evaluates
`(z_obs, z_src)` pairs for any planes passed to `prepare(planes=...)`, and
`assemble_dense` already places unknowns by `layer_z_m`.  What is missing is
only (i) the hole's rasterisation and the conductor's window, and (ii) a
statement of what the ideal-PEC boundary far from the hole is.  That is the
next step, and it does not require a new Green's function.

### Node merge at the strip end

A via in the middle of a 2-row strip was welded with weights `1/ny` in the first
attempt.  That *imposes* the split.  Kirchhoff at the junction says only
`I_via = sum_k I_row_k`, so `_merge_transform` now emits one column per row and
lets the via row accumulate the weights; the split comes out of the solve.  The
two agree bit for bit on a symmetric strip (the manifolds coincide), and
`tests/test_merge_split.py` gates the asymmetric case against an independent
Lagrange-multiplier solve.

## The middle ground is a conductor, not a closed aperture (2026-11-01)

The redirect at the end of the previous section is implemented and it works.
`src/mom2d/ground_transition.py` puts **three horizontal planes on one layered
kernel** and one continuous via through the hole, with no equivalence principle
and no one-sided Green:

    z = 0.000 mm   microstrip strip
    z = 0.254 mm   middle ground, minus the antipad  (ordinary rooftop currents)
    z = 0.766 mm   stripline strip
    z = 1.278 mm   bottom PEC, air above

### The stack is one layer, and that is required, not convenient

The interior-plane kernel (`_spatial_interior`, `spectral`) is a **single-layer**
formulation: source and observer must lie in the topmost layer `[0, t0]`, with
the whole stack below only entering as the bottom-wall reflection.  A first
attempt split the geometry into `Layer(0.254)`, `Layer(0.512)`, `Layer(0.512)`
and placed the stripline at `z = 0.766`, which is outside `[0, t0]`.  It
assembled and returned **NaN** (`symmetry |Z - Z^T| / |Z| = nan`, eigenvalues
did not converge).  That is a silent-out-of-support failure, not a slow one.

The tutorial's dielectric is a single box from `-512 um` to `+766 um`, so the
whole 1.278 mm is one homogeneous layer and the faithful stack is also the
supported one:

    LayeredGreen(Stackup((Layer("d", 1.278e-3, eps_r=3.66),)),
                 top="open", bottom="pec")

### Measured

1 GHz, 5+5 cells, 0.25 mm cell, `margin = 2`, 6 via segments, `n_z = 11`,
`order = 2`, `Z0 = 50 ohm`:

| case | `S11` | `S21` | `abs(S11)^2+abs(S21)^2` | `cond` | unknowns |
|---|---|---|---|---|---|
| antipad 0.625 mm | -0.0199 - 0.0935j | 0.9676 - 0.2337j | 0.9999 | 2.0e5 | 103 |
| hole 0.300 mm | -0.0235 - 0.1040j | 0.9644 - 0.2420j | 0.9999 | 2.2e5 | 131 |

* Reciprocity `|Y01 - Y10| / |Y| = 1.0e-9` (the two columns are separate solves).
* Symmetry of the assembled matrix `5.5e-16`; Hermitian part
  `[-1.0e-2, +6.1e-4]` against `|Z| = 9.1e3`, i.e. `1e-6` relative -- quadrature.
* `|S21| = 0.9954` here against **0.3171** for the same geometry in the
  two-region model.  That difference *is* the ground return current.

### A wrong expectation, corrected

The first version of `tools/check_transition_ground.py` asserted that shrinking
the hole to 0.30 mm would **short** the via and kill `|S21|` (`<= 0.7`).  It
measured 0.9943 and failed.  The expectation was wrong: the gap between the via
cylinder (`r = 0.25 mm`) and the ground at `0.30 mm` is 50 um, which is a small
*capacitance*, so its impedance is high and the via is not shorted.  The correct
observable is that shrinking the hole **raises** the reflection by increasing
that shunt capacitance: `|S11|` 0.0956 -> 0.1067 (+12 %), `|S21|` 0.9954 ->
0.9943.  That is the gate the tool now asserts.

### What is still not claimed

`ems_strip2msl.csv` is still not used.  Three things stand between the above and
that reference, and none of them is a tuning knob:

1. **The ground truncation is a convergence parameter.**  The plane is kept only
   `margin` rows either side of the strips; the return current spreads over a
   few substrate heights.  `--margin 3` must be shown to move nothing before a
   comparison is quoted.
2. **The grid is coarse at the antipad.**  At 0.25 mm the hole is rasterised to
   16 cells at `r = 0.625 mm` and 4 at `0.30 mm`; openEMS edge-meshes the same
   feature at 25 um.  The hole's shape is the object under test, so this matters.
3. **The via is a fat post.**  `r = 0.25 mm` in a 0.254 mm substrate is the edge
   of the thin-wire model (ADR 0005), and the radius sets the shunt capacitance
   the gate above is measuring.

The next gate is therefore `--margin` convergence plus a finer cell at the hole,
before any `|DeltaS11| < 0.05` / `|DeltaS21| < 0.5 dB` claim.

## Single-layer is enforced now, and the stripline claim it invalidates (2026-11-01)

Both two-point kernels -- horizontal (`_spatial_interior`) and vertical
(`prepare_vertical`) -- are **single-layer**: they are built over `[0, t0]` with
everything below entering only as a bottom-wall reflection.  That was true
before; what was not true is that it was *enforced*.

* `_spatial_interior` accepted any `z` and returned **NaN**.  A three-layer
  transition probe `(Layer(0.254), Layer(0.512), Layer(0.512))` with the
  stripline at `z = 0.766` assembled without an error and produced a matrix that
  was not finite.
* `vertical_kernel` / `vertical_kernel_rho` **clipped** `z` into the staggered
  grid.  Measured consequence: in a 0.512/0.512 mm stack the layered excess was
  `-1.122e-3` at `z = 0.7`, `0.9` and `1.0 mm` -- constant -- while the totals
  differed only through the free-space direct term, which is added outside the
  table.  A via deeper than `t0` therefore looked plausible and had no layered
  physics at all.

Both now raise `NotImplementedError` with the layer thickness and a pointer to
this ADR.  `z = t0` exactly stays **legal**, because a via touching the ground
is the common case and the stagger stops half a cell short.
`tests/test_plane_range.py` pins both the refusals and `z = t0`.

### The retraction this forces

`tools/check_stripline.py` put its via chain at `z = h1 ... 2 h1` while its
stack was `Layer(h1), Layer(h1)`, so `t0 = h1` and **all three via nodes were in
the clipped regime**.  The buried-stripline gate's `+3.4 %` against Cohn
(54.76 vs 52.96 ohm) was therefore a line whose end vias were a clamped lumped
load, not vias.  The line `Z0` part of that gate is a horizontal-plane result at
`z = t0` and is unaffected; the *via loading* is withdrawn.

The two halves of a stripline share one dielectric, so the honest stack is a
**single** layer of `2 h1`, which puts the via chain inside `[0, t0]`.  The tool
now uses that and the gate is re-measured (`validation/acceptance.md`).

## The multilayer two-point kernel: design and gate (not yet implemented)

This is the change that removes the restriction rather than routing around it.
It is deliberately **not** half-landed: the algebra below is subtle enough that
an unvalidated version would produce plausible numbers, which is exactly the
failure mode this ADR exists to prevent.

### What is needed

A spectral kernel `g(z, z')` valid for `z` and `z'` in **any** layers, for both
polarisations, plus its spatial transform and tabulation over the planes the
assembly uses.  The existing reflection recursion (`plane_admittances`,
`plane_reflections`, `_bottom_face_admittance`) already cascades the whole stack
to a plane inside layer 0; it has to be generalised to a plane in any layer, and
the two-point form has to be extended across interfaces.

### Formulation

Per layer `i`: `kz_i`, characteristic admittance `kz/(w mu)` (TE) or
`w eps/kz` (TM), wave amplitudes `(A_i, B_i)` with
`V = A + B`, `I = y_i (A - B)`.  Propagate across a layer by
`A *= e^{-j kz d}`, `B *= e^{+j kz d}`; across an interface by continuity of
`V` and `I`.  Two fundamental solutions -- one satisfying the bottom boundary,
one the top -- then give

    g(z, z') = (j kz_s / y_s) u(z_<) v(z_>) / W ,   W = u v' - u' v

evaluated in the source layer `s`.  The evanescent range is set by the distance
to the *nearest interface* rather than by `rho`, and the free-space direct term
is subtracted exactly as `_spatial_interior` already does.

### Acceptance gate, in order

1. **Exact regression**: for every case the current kernel supports (one layer;
   two layers with source and observer in layer 0) the new kernel must agree
   with `_spatial_interior` to `1e-12` relative.  Anything less is a rewrite bug.
2. **Reciprocity**: `g(z,z') = g(z',z)` for a random 3-layer stack.
3. **Homogeneous reduction**: a 3-layer stack with `eps_1 = eps_2 = eps_3` and
   source/observer in layers 0 and 2 must equal the one-layer result with the
   summed thickness.
4. **The structure that motivated it**: a shorted quarter-wave stub on L2 tied
   to a ground on L3 (the case the current kernel refuses), checked against the
   analytic `Z_in = j Z0 tan(beta l)` for the shorted stub.

Only after 1-4 does `ems_strip2msl.csv` come back into scope.

### Stages 1-3 of the gate are met (2026-11-05)

`LayeredGreen.two_point_spectral(z, z', k_rho, f)` evaluates the four-image
transfer in **any** layer, using the reflections at that layer's two faces
computed from the full stack (`face_reflections`, built on `_up_admittance` and
`_down_admittance`); `spectral` is the `layer = 0` case and now delegates, so
every existing caller exercises the general routine.

Measured (`tests/test_multilayer_kernel.py`):

| gate | result |
|---|---|
| 1. exact regression against the layer-0 kernel | **0.0** relative, bit for bit, over propagating and evanescent `k_rho` |
| 2. reciprocity `g(z,z') = g(z',z)`, two-material stack, both points buried | **0.0** |
| 3. homogeneous reduction, three same-material layers against one slab | **1.06e-14** |

The `_down_admittance` cascade was wrong in its first version -- at the last
layer it returned that layer's shorted-section input instead of the boundary
itself -- and the gate-1 regression caught it at once (**7.8e305** relative).
Worth recording: the bit-for-bit comparison with the old kernel is the only
reason that bug was visible, and it is why stage 1 comes before any physics.

**Not done: the cross-layer form** (source in one layer, observer in another),
which is exactly the L1-to-L2 coupling a board needs.  `two_point_spectral`
raises `NotImplementedError` there rather than guessing.  Gate 4 -- the shorted
quarter-wave stub against `j Z0 tan(beta l)` -- also needs it, since the stub
runs from L2 down to the ground on L3.

**The cross-layer form was attempted, measured, and withdrawn (2026-11-05).**
The value was taken as the exact continuation of the source-layer field through
the interfaces with `(V, I)` chain matrices, which needs no new normalisation.
Result: the TE kernel is reciprocal to **1.3e-13** and reproduces a homogeneous
stack to **3e-13**, but the TM kernel is not reciprocal at all -- 0.3 to 5.3
relative asymmetry on a 4.4 / 2.2 / 3.0 stack.  A homogeneous stack cannot
expose this: when the media are equal any interface condition is satisfied
trivially, so the only gate that mattered was the inhomogeneous one, and it
failed.

So the TM matching condition for the scalar kernel is wrong.  Reading the
failure: the TE continuity variable is `y/kz` (with mu uniform, i.e.
`dG/dz` up to a constant) and it works; the TM admittance `w eps/kz` makes the
second variable `eps dG/dz / kz^2`, and the extra `kz^-2` jumps across the
interface, so the quantity carried across is not the continuous one.  The
candidate fix is to propagate `eps dG/dz` for TM directly.  The code was
removed rather than shipped -- this is exactly the failure mode the gate exists
to prevent.

**Second hypothesis, also refuted (2026-11-05).**  The candidate fix was to
carry `eps dG/dz` (the normal D) for TM instead of the admittance pair,
prototyped with its own chain matrix
`[[cos, sin/(kz eps)], [-kz eps sin, cos]]`.  TE stays at **1.3e-13**; TM
reciprocity gets *worse*, **10.7**.  So neither `(V, (y/kz) V')` nor
`(V, eps V')` is the matching for this scalar kernel.

That puts the convention itself in question, and there is a measurable reason:
the TM reflection this code builds,
`(eps1 kz2 - eps2 kz1)/(eps1 kz2 + eps2 kz1)`, is the **negative** of the
scalar-potential Fresnel coefficient `(eps2 kz1 - eps1 kz2)/(...)`.  That is
exactly why the vertical kernel needs `-r` while `Gq` uses `+r`, and it means a
cross-layer continuation has to state which of the two it is continuing.

The next step is therefore not another guessed pair but the **analytic
single-interface case**: a half-space source and a half-space observer have a
closed form, and one line of comparison decides which variable is continuous.
Only then is there anything to integrate.

**The analytic interface settles TE and exposes the TM gap (2026-11-05).**
Model: layer 0 under a *matched* top half-space and over layer 1; layer 1 over a
matched bottom half-space -- two half-spaces meeting at one plane, so the
transmitted field is closed-form:

    G(z) = (1 + r) exp(-j kz1 z') exp(+j kz2 z) / (2 j kz1)

and only V continuity is used; the derivative never enters.

TE: the continuation reproduces it to **2.6e-4 / 4.8e-4 / 1.6e-5** at
kr = 0.7 / 30 / 600.  So the method is right, and for TE the interface
convention is right.

TM: **3.1e-3 / 6.8 / 0.48** at the same k.  The reason is visible now, not
guessed: the analytic uses the admittance reflection
`(y1 - y2)/(y1 + y2)`, while for the scalar potential the physical reflection is
`(eps2 kz1 - eps1 kz2)/(...)` -- its negative.  `GAzz` uses `-r` and `Gq` uses
`+r`, so one of the two is not the potential's convention, and **no existing
test pins either**: every TM test in the suite is PEC, vacuum or homogeneous,
and all three are blind to the sign at a dielectric interface.

That is the next step, and it is a test rather than a derivation: pin the TM
reflection at a dielectric interface, then re-run the cross-layer reciprocity
gate.  ADR 0008's own duality statement -- the magnetic kernel in (eps, mu)
equals the electric kernel in (mu, eps) -- gives a second route to the same
number and is the natural cross-check.

**The TM reflection is pinned by duality (2026-11-05).**  ADR 0008's duality --
the magnetic kernel in (eps, mu) equals the electric kernel in (mu, eps) -- is
*exact* in this code.  For a stack (eps_r, mu_r) = (4.4, 1) / (2.2, 1) against
its dual (1, 4.4) / (1, 2.2):

    r_TM(primary) = -r_TE(dual)

with ratio **1.0000** at kr = 0.7, 5, 30, 200 and 600.  (The bottom face is not
comparable: the PEC terminator is not self-dual -- PEC maps to PMC under
duality -- so only the top face is a valid test, and that is the one used.)

So the quantity that was unpinned is now an identity, and it names the route to
the cross-layer form: **do not continue the TM field with TM admittances**.  Map
to the dual stack and run the TE continuation, which is already validated to
1.3e-13, then map back.  What remains is the amplitude mapping between the two
-- the `-r` of GAzz is the `+r` of the dual's TE, and the eps/mu factors have to
be carried through -- and that is a few lines against the half-space closed
form, not another guessed chain.

**The dual-stack route does not carry the scalar kernel (2026-11-05).**  The
reflection identity is exact, so mapping TM onto the dual's TE looked like the
way through.  Measured, it is not: the kernel ratio is not a constant factor
against any dual component --

| kr | Gq(primary) / GAxx(dual) | / GAzz(dual) | / Gq(dual) |
|---|---|---|---|
| 0.7 | 6.85e15 | 3.02e13 | 0.336 |
| 30 | 3.08e15 | 1.34e13 | 0.250 |
| 600 | 1.62e16 | 1.55e15 | 0.412 |

which is expected on reflection: ADR 0008's duality is a statement about the
*dyadic* (electric-current) Green's function, and `Gq` is a derived scalar
potential with its own normalisation.  No constant maps one onto the other.

So the cross-layer form cannot be assembled from the validated TE path by
duality.  It needs the derivation this ADR actually specifies: the two
fundamental solutions `u` (top boundary condition) and `v` (bottom), with
`g = (j kz_s / y_s) u(z_<) v(z_>) / W` and `W = u v' - u' v`, built across the
layers by continuity of `V` and `I`.  That is the piece to write next, and the
half-space closed form is its first gate -- TE already matches that to 1e-4 by a
different route, so there is a known-good target to hit.

**And the naive `u` is not the four-image fundamental solution (2026-11-05).**
Taking the four-image form for `z > z'` and asking which `u(z)` it implies
(`G(z2,z')/G(z1,z')` at kr = 30, 3.66 slab, PEC bottom) gives **0.4667**; the
candidate `u = exp(-j kz z) + r1 exp(+j kz z)` gives **0.9983**, a 53 %
difference.  The reason is visible in the numerator: for `z > z'` its four terms
split into two proportional to `exp(-j kz z)` and two to `exp(+j kz z)`, and the
coefficients depend on `z'` -- so `G` above the source is a *particular solution
plus a homogeneous part*, not `u(z)` times a constant.  `u` has to be extracted
with the `z'` dependence removed, which is the derivation, not a measurement.

Recorded so the next attempt does not start from that pair again.  Everything
else in this section stands: stages 1-3 are validated and committed, and the
half-space closed form is the gate.

**The u/v form is validated, and it names the convention (2026-11-06).**

The cross-layer kernel was rebuilt in the variables this ADR specifies:
`u` = the global solution satisfying the bottom boundary, `v` = the global
solution satisfying the top, both continued through the stack by amplitude
propagation, and

    g(z, z') = u(z<) v(z>) / (p_s W_s),    W = u v' - u' v

with `W` evaluated **in the source layer** (not at the two points) and `p = eps`
for the scalar kernel, `p = mu` for TE.  Measured against that construction:

| gate | result |
|---|---|
| homogeneous reduction, 2 equal layers vs `_transfer` with the summed thickness, both directions, kr = 0.05...8 k0 | **7e-15** TM, **1.4e-14** TE |
| cross-layer reciprocity, 3.66 / 9.8 stack, both sides of the interface | **1.9e-15** TM, **1.5e-15** TE |
| cross-layer reciprocity, 4.4 / 2.2 stack | **8.6e-16** TM, **2.1e-15** TE |

The first version -- V-only continuation with the four-image W -- reproduced the
homogeneous slab exactly but was reciprocal only for TE (**2.3e-15**); TM was
off by 1.16.  The discriminator that isolated it is **constancy of `p W`**, not
reciprocity: with the code's TM admittance `w eps / kz`, `eps * W` varies across
the interface by **0.059 / 0.357 / 1.11** at kr = 0.5 / 2 / 8 k0 (3.66 / 9.8);
with the potential's admittance `eps * kz` it is constant to **1e-6**.  So the
scalar kernel's continuation variable is `(V, eps V')`.

This also corrects the earlier record: `(V, eps V')` was rejected when it was
applied on top of the *field* admittance recursion, where it is inconsistent.
With the potential admittance the pair is the right one, and it is what makes
the kernel symmetric.

**Shipped (2026-11-06), and what it moved.**  `Gq` now continues
`(phi, eps dphi/dz)` everywhere: the same-layer four-image path uses the scalar
reflections (`face_reflections(..., scalar=True)`), the cross-layer path is the
u/v construction above, and the **spatial** transform
(`_spatial_interior`, `_spatial_interface_loop`, `_fast_tables`) uses the scalar
reflections too.  `GAxx` is unchanged (TE); `GAzz` and the vertical table keep the
field convention -- they are not the scalar charge kernel -- and `GAzz` across
layers is NaN, the same tripwire as `GAzx`.  An impedance bottom also keeps the
field convention (a field boundary; the scalar Robin condition is not derived).

Measurement, including one false negative worth recording.  Switching only the
*spectral* path changed the board 4x4 not at all (identical to the printed
0.1 dB at 1 and 3 GHz): the solver goes through the spatial transform, so the
first measurement could not see the change.  With the spatial half switched:

| quantity | before | after |
|---|---|---|
| board 50 mm / 10 mm, NEXT / FEXT, 1 GHz, transfer convention | -65.29 / -66.70 dB | -66.52 / -64.20 dB |
| the same, true S-matrix | -62.9 / -64.5 dB | -63.3 / -63.9 dB |
| 2-D reference | -67.06 / -65.66 dB | unchanged (independent of the kernel) |
| via launches, NEXT / FEXT | -51.0 / -48.7 dB | -50.8 / -45.8 dB |
| kernel `Gq`, 0.508 mm slab, max relative change, kr = 0.1...1e4 | -- | 3.2e-2 at kr = 20 (1 GHz), 7.3e-1 at kr = 410 (20 GHz) |

So the line NEXT moves 1.2 dB **toward** the 2-D reference (1.8 -> 0.5 dB) and
the FEXT 0.4 dB away (1.0 -> 1.5 dB); both stay inside the short-line residual,
and the via-launch row has no 2-D reference at all.  The reason to keep the
change is not the fit: it is that the spectral and spatial kernels disagreed
with each other before, and a kernel that is not reciprocal cannot be right.

**Gate 4 passes (2026-11-06).**  The structure this kernel was for: a stripline
stub on L2 between PEC planes at z = 0 and z = b, shorted to the bottom at the
far end by a via welded to every row of the strip end, fed at the near end by a
lumped port.  Against the zero-thickness stripline closed form
(`Z0 = 30 pi / sqrt(er) / (w/b + 0.441)`, beta = 2 pi f sqrt(er) / c):

| l | Z_in | j Z0 tan(beta l) | error |
|---|---|---|---|
| 10 mm | +j15.16 | +j14.65 | 3.5 % |
| 20 mm | +j37.42 | +j35.73 | 4.8 % |
| 30 mm | +j93.74 | +j89.67 | 4.5 % |

Purely reactive to 1.7e-6 ohm, same sign, and no fit anywhere: `tools/check_stub.py`,
gated by `tests/test_stub.py`.  The residue is the one-cell strip's edge profile
and the short via's inductance, neither of which the closed form contains.

**The cross-layer *spatial* transform is written; the assembly is not shipped
(2026-11-06).**  `_spectral_pair` evaluates `u v / W` for any two layers and
arrays of `k_rho`, and both fundamental solutions are normalised in the **source
layer** and continued away from it.  That is the stability fix: normalising in
layer 0 multiplies in `exp(+|kz| t)` per layer above the source, and the spatial
quadrature's evanescent tail reaches `|kz| t` in the hundreds -- it overflowed a
float.  With the source-layer normalisation every exponential is
`exp(-j kz * distance)` with a non-negative distance, and the source/observer
phases are folded into the same factor.  Measured:

| gate | result |
|---|---|
| one layer: `_spatial_any` vs the validated interior/interface paths | 3e-11 GAxx, 1e-10 Gq |
| material split into two bookkeeping layers vs one slab | 4e-11 / 1e-10 |
| cross-layer reciprocity, 3.66 / 9.8, separation >= 0.2 mm | 4.5e-7 GAxx, 3.3e-6 Gq |
| cross-layer reciprocity at a 0.02 mm straddle of the interface | 5.5e-2 -- the two source media use different quadrature grids |

Two numerical failures surfaced on the way and are fixed at the source, not
worked around:

* `np.tan(kz t)` overflows through `sin`/`cos` at the quadrature's tail
  (`|Im kz t|` in the hundreds) even though its limit is `+-j`; `_tan_safe`
  returns the limit.  Without it the admittance cascade fed NaN into the kernel
  and the result was `nan`, not a wrong number.
* `_up_admittance` started the cascade from an infinite (PEC) admittance and
  computed `inf/inf` for every layer above the wall; it now uses the
  shorted-section input `-j y / tan(kz t)` for the first section.

**The job path is now open for more than one dielectric (2026-11-06).**  The two
engineering limits recorded above were both removed in the quadrature:

* **cost**: `_spatial_any` no longer loops over radii.  It builds one k grid per
  call -- sized by the nearest *positive* reflection length, so a plane sitting
  on an interface is not sent to an unbounded range -- and applies `J0(k r)` as
  a chunked outer product, exactly the structure of `_spatial_interior`.  A
  4-pair, 2-material table now takes **35 s** (about 9 s per pair) against the
  14 minutes for nine pairs;
* **reciprocity**: the table is built for every ordered pair anyway, so the two
  evaluations of the same physical kernel are averaged -- `G = (G_ab + G_ba)/2`
  -- and re-expressed as an excess over each side's own direct term.  The
  tabulated kernel is then symmetric at its nodes to **1e-13** (it was 4.5e-7).

The assembled operator keeps a residue from *interpolation*, not from the kernel:
the two directions store the excess against their own direct term, so linear
interpolation of two different arrays leaves **4e-8** in Z and **8.6e-7** in
S for the 2-layer 4-port job.  That is pinned in `tests/test_job.py` at 1e-6
rather than smoothed away; the one-layer path stays at 1e-12 because its kernel
is bitwise identical in both directions.

The job test that used to take 14 minutes now takes about 50 seconds and passes
(residual 7.5e-10, column power 0.99999995).

**Independent gate.**  `tools/check_multilayer.py` solves the same two-layer,
two-trace geometry twice: through the job path, and through the 2-D FD
cross-section with a piecewise permittivity (``coupled_line.capacitance_matrix``
now takes ``eps_layers``; the vacuum pass stays vacuum).  At 20 mm, 1 GHz,
0.5 mm traces, 10.5 mm centres, 3.66 over 9.80: NEXT **0.07 dB** and FEXT
**0.78 dB** from the reference, S11 0.75 dB, through 1.36 dB.  The coupling --
the reason the kernel exists -- is within a tenth of a dB on NEXT and 0.8 dB on
FEXT; the through carries the same quasi-TEM/MoM impedance gap the
single-material board has.

The four-image `_transfer` stays as the same-layer fast path (exact and stable);
the u/v construction is the reference it matches, and it is what runs across an
interface.







### The exact shortcut, now supported: `collapse_homogeneous`

A board described as three layers that are the *same* dielectric is physically
one slab, so `stackup.collapse_homogeneous` returns the single-layer equivalent
and everything -- planes, vias, cross-layer coupling -- lands inside `[0, t0]`.
That is not an approximation: the fields inside a homogeneous medium do not
depend on where the bookkeeping interfaces are drawn.  It returns `None` the
moment `eps_r`, `tan_delta` or `mu_r` differ, because merging different
materials would be a lie about the physics rather than a simplification.

Measured (`tests/test_collapse_homogeneous.py`): the collapsed stack and the
layered stack agree to **1.45e-7 relative** on the planes both forms support.
That residue is not an identity error -- the two paths reach the same structure
through different reflection cascades -- and it is four orders below the
project's thinnest modelling error (the +1.2 % `Z0` gate).  The collapse used to
be the only way to reach a plane at `z = 0.4 mm` in a 0.2 + 0.3 mm stack; since
the general spatial transform it no longer is, and the two now agree there to
1e-4 in the test (measured ~1e-10).  It remains the cheap path and keeps the
single-plane fast route.

For the practical question this answers: a 3-layer board with RF on the first
two copper layers and a solid ground on the third is representable **today** if
the dielectric between them is one material -- including a via that runs from the
second layer down to that ground.  If the two dielectrics differ, it needs the
multilayer kernel above.

## A ground via from L1 to L3 through an L2 antipad (2026-11-01)

`src/mom2d/ground_via.py` + `tools/check_ground_via.py`: L1 strip, L2 pour with
an antipad, L3 as the bottom PEC, one homogeneous dielectric, one via from the
strip down to L3.  The via spans exactly `[0, t0]`, which is the whole supported
range, so this is the case the single-layer restriction used to refuse.

It assembles, is passive, and is finite at 5 GHz (122 / 144 / 51 unknowns,
~4 min each; `cond ~1e4`):

| run | `Z_in` (stitched) | `Z_in` (floating) |
|---|---|---|
| antipad `r = 0.45 mm` | 0.116 + 30.99j | 0.125 + 30.42j |
| solid pour | 0.077 + 29.97j | 0.126 + 30.31j |
| no pour | 0.124 + 30.82j | 0.124 + 30.82j |

### Finding 1: a discretised inner plane is a ground only if it is stitched

Removing the **entire** L2 pour changed the reactance by 1.3 % when the pour was
floating, and the antipad moved it by 0.11 ohm.  That is the signature of a
floating plate: with no path to ground it cannot carry the strip's return
current, so the strip's reference stayed at L3 in all three runs.  Adding two
stitching vias (a via merge from the pour down to L3, which `_merge_transform`
already supports) raises the antipad's effect ~9x, to **1.01 ohm**, and the sign
is right: filling the hole lowers the reactance, i.e. more capacitance to L2.

This is a *gate-design* lesson before it is a solver lesson, and it retroactively
qualifies `ground_transition.py`: that middle plane is also an **unstitched**
patch.  It is much larger relative to the feature (6 mm x 2 mm around a 0.6 mm
aperture) than this stub's pour is (1.25 mm x 1.75 mm around a 2 mm strip), so
the edge effect is smaller -- but "smaller" is the `margin` convergence question,
not a settled fact.

### Finding 2: the absolute reactance here is not a board result

At `cell = 0.25 mm` and `d1 = 0.254 mm` the L1-L2 gap is **one cell**, so the
microstrip over the pour is unresolved: `X` is 30.99 / 29.97 / 30.82 for
antipad / solid / no pour, where a resolved microstrip over L2 (`h = 0.254 mm`,
`Z0 ~ 41 ohm`) and one over L3 (`h = 0.766 mm`, `Z0 ~ 77 ohm`) should separate
by ~10 ohm.  The cross-layer block is *not* the problem -- measured
`|Z01|/|Z00| = 0.097`, so the coupling is present -- the discretisation is.
Resolving it needs `cell ~ 60 um` and ~16x the unknowns, which this dense
assembly cannot afford.

So the gate asserts the **response**, not the value: it may not be quoted as
"a ground via on a 3-layer board has `Z_in = 0.12 + 31j`".

## The transition plane is certified: margin and stitching (2026-11-01)

Two assumptions behind the `|S21| = 0.9954` result had not been measured.  They
are now, at 1 GHz, 5+5 cells, `tools/check_transition_convergence.py`:

| middle plane | margin | unknowns | `S11` | `abs(S11)` | `abs(S21)` | time |
|---|---|---|---|---|---|---|
| stitched | 2 | 109 | -0.0201 - 0.0946j | 0.0967 | -0.0410 dB | 379 s |
| stitched | 3 | 147 | -0.0203 - 0.0948j | 0.0970 | -0.0412 dB | 425 s |
| floating | 2 | 103 | -0.0199 - 0.0935j | 0.0956 | -0.0403 dB | 378 s |
| floating | 3 | 141 | -0.0201 - 0.0943j | 0.0964 | -0.0409 dB | 402 s |

**Margin has converged.** 2 -> 3 moves `S11` by **0.0003** (stitched) and
0.0008 (floating), and `S21` by **0.0003 dB** and 0.0007 dB.  The gate is
`|dS11| < 0.05` and `|dS21| < 0.5 dB`, so both are two orders inside it.  The
ground truncation is no longer an open question for this geometry.

**Stitching does not matter here.**  At margin 3 the stitched and floating planes
differ by 0.0005 in `S11` and 0.0003 dB in `S21`.  That is the opposite of the
stub result, and the reason is size: the transition's plane is 6 mm x 2 mm around
a 0.6 mm aperture (~10x the feature), where the stub's pour was 1.25 mm x 1.75 mm
around a 2 mm strip (~1.5x).  A floating patch approximates a ground only when
its edges are far from the current, and here they are.

So the concern raised by `ground_via.py` was real and is now **checked and
retired for the transition**: the earlier number stands, on a measured plane.

### What is left before `ems_strip2msl.csv`

1. **The antipad rasterisation** -- 4-16 cells against openEMS's 25 um edge
   mesh, and the hole's shape is the object under test.  This needs either a
   finer cell or a like-for-like reference on the same coarse mesh.
2. **The fat via** -- `r = 0.25 mm` in a 0.254 mm substrate, the edge of the
   thin-wire model.

Both are now the only things in the way, and the second is a caveat on the
geometry rather than a numerical question.

## A like-for-like openEMS run at the affordable size is not possible (2026-11-01)

The idea was to remove the mesh difference by running openEMS on *our* geometry
with the *same* 250 um uniform mesh and no edge refinement, so the only variable
is FDTD vs MoM.  `tools/openems/lfl_strip2msl.m` does exactly that: the tutorial
geometry with `line_length = 1250 um`, `resolution = 250`, edge meshing removed,
lossless substrate, domain extended to `x_ext = +-3250 um` so PML_8 fits.

It runs, converges (energy to -51 dB), and produces

| case | `S11` | `S21` | passivity `abs(S11)^2 + abs(S21)^2` |
|---|---|---|---|
| openEMS, 250 um uniform | 0.9943 - 0.0254j | 0.2397 + 0.1064j | **1.058** |
| MoM, margin 3, stitched | -0.0203 - 0.0948j | 0.968 - 0.234j | 1.0000 |

**The FDTD result violates passivity**, so it is not a reference:
`abs(S11)^2 + abs(S21)^2 = 1.058 > 1` means its own two ports are not
consistently normalised.  At this size the strip is **two cells** wide and the
via **two cells** across -- 250 um cells on a 500 um strip and a 500 um via --
which is far below what an FDTD port needs.  The MoM, by contrast, is passive to
1.0e-4 because passivity is structural in a Galerkin solve.

So the comparison cannot be faked at this size, and that is the finding:

* FDTD needs the structure resolved (tens of cells per feature) **and** a PML
  domain behind it;
* MoM is affordable at ~100 unknowns for the same structure, which is ~10 cells
  total;
* there is **no common discretisation** where both are trustworthy on a 2.5 mm
  transition.

The tutorial's 15 mm geometry is the smallest one where FDTD is meaningful, and
that is the geometry the MoM cannot assemble densely -- which is the cost
problem Gate 7 already identified (the FFT mixed block / fast solver).  The
coarse CSV is kept as `validation/reference/ems_strip2msl_lfl_coarse_UNUSABLE.csv`
so the number is on record without being mistakable for a reference.

## An independent solver, certified, and the antipad capacitance (2026-11-01)

The project had no external check of any kind.  FDTD cannot referee at the sizes the
MoM can afford (previous section), so the reference has to be a *different
formulation*, not a finer one.

### Why axisymmetry makes this cheap

A via through a **circular** antipad has no phi dependence, so it is a 2-D
problem in `(rho, z)` and can be solved by a surface integral equation: unknown
surface charge on the *conductors' surfaces only*, rings of constant density,
free-space axisymmetric Green's function built on a complete elliptic integral.
Nothing is shared with the planar MoM -- not the kernel, not the basis, not the
quadrature, not the boundary treatment.  `src/mom2d/axisym_bem.py`.

### It is certified before it judges anything

| case | exact | n=8 | n=16 | n=32 |
|---|---|---|---|---|
| conducting sphere | `C = 4 pi eps0 a` | 0.98470 | 0.99608 | **0.99901** |
| zero-thickness disc | `C = 8 eps0 a` | 0.97834 | 0.98913 | **0.99455** |

Both converge monotonically from below, as mid-point collocation should.  The
sphere certifies the kernel, the panel integration and the self-term; the disc
certifies the thin-sheet treatment.  `tests/test_axisym_bem.py` gates all of it,
plus the on-axis limit of the ring kernel.

One bug is worth recording because it produced a *plausible* wrong answer: the
first version summed the charge over **all** conductors, which is zero by
induction, and the result then looked like a dependence on the outer boundary
(56.5 -> 53.5 fF as R grew).  The capacitance is the charge on the **driven**
conductor only.

### The number

Via `r = 0.25 mm` spanning `-0.254 .. +0.512 mm` (the microstrip plane to the
stripline plane) through a hole of radius `0.625 mm` in a grounded annulus,
homogeneous `eps_r = 3.66`, outer radius 2 mm:

| n | `C_vac` | `C` at `eps_r = 3.66` |
|---|---|---|
| 16 | 56.70 fF | 207.5 fF |
| 24 | 56.93 fF | 208.4 fF |
| 32 | **57.04 fF** | **208.8 fF** |

Convergence is ~1/n; extrapolating gives `57.1 +- 0.2 fF` vacuum, i.e.
**~209 fF** in the substrate.  The outer radius is checked separately: 2 mm and
4 mm agree to 0.5 % at `n = 32`, and extrapolate to the same value.
`tools/check_antipad_capacitance.py` reproduces it.

### What this does and does not settle

It is a reference for the **antipad's shunt capacitance**, which is the piece
with no reference.  It does not yet *validate* the MoM, because the comparison
has not been made: the MoM's via is a thin wire (no cylinder surface), its plane
is a rectangle in a layered medium, and extracting the shunt capacitance from it
needs the low-frequency fit of `Z_in(omega)` that the ground-via tool already
computes.  That comparison -- `C_MoM` from the fit against `~209 fF` -- is the
next step, and it is the first gate in this project whose reference comes from a
method that shares nothing with the solver under test.

### Why the capacitance comparison still is not made (2026-11-01) -- partly superseded

**Kept for the geometry table and the BEM reference, which stand.  Its
conclusion that only a new port primitive can close the gate is withdrawn: see
"Correction (2026-11-02)".**

The plan was to give the port a finite static limit by putting an explicit gap
between the via's tip and the bottom plane, so that both models describe the
same conductors.  It does not work, and the reason is in the port definition
rather than in either solver:

`BlockSystem.rhs(vertical={k: v})` applies a voltage **at a vertical element's
end, against the conductor it lands on**.  That is why `via_sparams` works: the
via's last element ends *on* the ground plane and the gap is the idealisation at
that contact.  It also means a via ending 0.25 mm *above* the plane cannot be
driven at all -- there is nothing at its end to drive against -- so the finite
gap cannot be introduced through this port.  The only geometry this port can
drive is the zero-length gap, which is exactly the case whose static
capacitance is undefined.

The reference for the finite-gap geometry is nevertheless computed, so it is
ready the moment a proper port exists (`axisym_bem`, via `r = 0.25 mm`, tip
0.25 mm above the bottom plane, annulus at 0.254 mm, bottom plane at 0.512 mm,
`eps_r = 3.66`):

| hole r | `C_vac` | `C` in the substrate |
|---|---|---|
| 0.45 mm | 44.33 fF | 162.3 fF |
| 0.625 mm | 41.15 fF | 150.6 fF |

(difference 11.7 fF, n = 24; the outer radius is converged as before).

Two ways to close the gap, and both are features rather than patches:

1. **A lumped port** -- an impedance stamped across a defined gap.  It is
   already on the limitations list ("no lumped elements or terminations") and it
   also unblocks the matched load and the open-stub termination.
2. **A gap modelled as geometry** -- give the via a flat cap and let the gap be
   a real dielectric region one or two cells wide, driven by a horizontal port
   on the cap.  Cheaper, but it puts the gap's own capacitance in series with
   the quantity under test, so it has to be resolved far more finely than the
   rest.

Until one of them exists, `C_MoM` has no meaning and this gate stays open.

### Measured: the vertical port reads a short (2026-11-02) -- SUPERSEDED

**This section's reading was wrong: see "Correction (2026-11-02)" below.  The
solve was exact; the model was wrong by a factor of 3000.**

I tried the drive directly rather than reasoning about it.  Geometry: annulus at
`z = 0.254 mm` with a hole, stitched to the bottom PEC at `z = 0.512 mm`, via
`r = 0.25 mm` from `z = 0`, cell 0.125 mm, 41 unknowns, `rhs(vertical=...)` on
the via's last element.

| f | `Z_in` |
|---|---|
| 0.1 GHz | `0.0000 - 0.0409j` |
| 0.2 GHz | `0.0000 + 0.0443j` |

`abs(Z) ~ 0.04 ohm` is a **short**, and the sign flip between the two
frequencies is a series resonance of a near-short, not a capacitance.  The
reading is `C ~ 40 uF` if you force the `1/(wC)` interpretation, which is
obviously not the antipad.

The reason is the one already recorded: `rhs(vertical=...)` applies the voltage
at an element's end *against the conductor it lands on*, and here that
conductor is the plane the via's foot touches.  Driving it is driving the
contact.  `via_sparams` gets away with it because the via there is the
*termination of a line*: the port sees the line's impedance, not the contact.

So this is not a parameter to tune.  The MoM cannot measure a capacitance to a
plane until the port primitive changes, and the two candidate changes are the
ones in the previous section.  The BEM reference (162.3 / 150.6 fF for the
finite-gap geometry) stays on the shelf until then.

### Where that leaves the comparison

Three attempts, three recorded reasons, one conclusion: **the missing piece is a
port that can drive a defined gap, not a better experiment.**  It is on the
limitations list as "no lumped elements or terminations", and it now has a
concrete, measured requirement attached to it -- it must express
`V` across a gap between two conductors that are *not* already touching, which
is exactly what a lumped element stamp on a port basis does.

### Correction (2026-11-02): the 0.04 ohm was exact, and that is worse -- partly superseded

**The residual diagnosis stands and is the important part.  Its closing guess --
"an assembly error in the free-ended via" -- is withdrawn: see "Resolved
(2026-11-02)" at the end, which finds the low-frequency breakdown instead.**

The previous two entries read `Z_in = -0.0409j` as "a short" and attributed it
to the port applying its voltage at a contact.  A residual check does not
support the second half:

    41 unknowns, cond 7.5e7, true residual 6.3e-11, max|Z| 1.2e5 ohm,
    matrix finite

so the number is an exact answer to the question the *model* asks.  The trouble
is the model, not the arithmetic: `1/(w|Z|)` is 39 nF, against a via of radius
0.25 mm whose capacitance to the planes should be 10-200 fF.  Three orders of
magnitude is not a port convention, and this entry does not yet know which part
of a free-ended via is assembled wrongly.

Two earlier claims are withdrawn with it:

* "residual 3.3e3, therefore the solve is garbage".  It was the diagnostic that
  was wrong: it compared `z_eq x` with `b_eq` after `x` had already been
  multiplied by `D`.  Solving for `x_eq` and comparing `z_eq x_eq` gives 6.3e-11.
  A residual is only a residual if it is formed in the unknowns it was solved in.
* "a lumped port is the missing primitive".  It may still turn out to be needed,
  but the measurement above does not show it: the port returns a finite,
  exact answer, and that answer is wrong by a factor, not undefined.

### The zero-gap quantity itself has no converged value

Refining the BEM panels on the same split (via `r = 0.25 mm`, source at
`z = 0.131 mm`, tip 0.25 mm above the plane, hole 0.625 mm, `eps_r = 1`):

| panels per edge | `C` |
|---|---|
| 8  | 0.266 nF |
| 14 | 0.466 nF |
| 20 | 0.665 nF |

It grows with refinement and does not converge.  "The capacitance across a
zero-width gap" is therefore not a physical reference at any mesh -- in either
solver, for the same reason.  This is the one solid result of the attempt: a
comparison that needs a zero-width gap is undefined before it starts, so the
MoM has to be asked about a finite gap, and the finite-gap reference stands:
162.3 fF at a 0.45 mm hole, 150.6 fF at 0.625 mm, `n = 24`.

### What was built instead of a number

`mom2d.solve_check.checked_solve` certifies a solve before anyone quotes it:
symmetric diagonal scaling (the same one as `equilibrate`), then `cond(Z_eq)`
and `||Z_eq x_eq - b_eq|| / ||b_eq||`, refusing to return when either exceeds
its limit, and refusing a matrix with a non-finite entry with a message that
names the cause.  It is now used by `ground_via.shorted_stub_z` in place of the
inline solve, which also removes a second `cond` evaluation; the stub reports
the same conditioning as before (2.6e5) and the same impedance, so nothing was
re-tuned.  Eleven tests in `tests/test_solve_check.py` pin it, including the
eighteen-decade scaling the coupled matrices actually have and the ordering bug
this module was written with (it checked the condition after solving).

The immediate next step is not the port: it is to find the factor of 3000 in the
free-ended via assembly, with `checked_solve` reporting the diagnostics that
made the earlier mistake visible in the first place.

### Resolved (2026-11-02): it is the low-frequency breakdown, not an assembly error

The previous entry guessed "an assembly error in the free-ended via".  That is
withdrawn too.  The fault is the measurement, and the mechanism is measurable.

**Bisection.**  Same 0.125 mm grid, same port, one component removed at a time
(`Z_in` at 0.1 GHz, `C_eff = 1/(w|Im Z|)`):

| variant | `Z_in` | `C_eff` | unknowns |
|---|---|---|---|
| A via alone, tip 0.25 mm above the plane, no annulus | `+0.0000 +0.0103j` | 155 nF | 9 |
| B via + annulus, floating | `+0.0000 +0.0103j` | 155 nF | 35 |
| C via + annulus, stitched | `+0.0000 +0.0086j` | 186 nF | 41 |
| D via alone, tip on the plane | `+0.0000 -0.0345j` | 46 nF | 9 |

A bare via already gives 155 nF, so neither the annulus nor the stitching is
implicated.  A floating annulus changes the answer by nothing at all (B == A to
four digits), which is the same "a floating patch is transparent" result the
transition gate found.

**The vertical matrix is right.**  For the 9-element via the diagonal is
`-1e3 .. -2e4j` ohm, i.e. `1/(w * 4 pi eps0 eps_r a)` to an order of magnitude,
the matrix is symmetric to 0.0e0, and `checked_solve` reports a residual of
`1e-13`.  Raising eps_r from 1 to 4 takes `|Im Z|` down by 3.4x -- the charge
term is `1/eps_r`, as it must be.  So the kernel, the charge term and the solve
are all behaving.

**The conditioning is the breakdown.**  For the via with the PEC 10 mm away
(no nearby conductor to stiffen the charge term):

| f | `k0 l` | cond | `1/(k0 l)^2` |
|---|---|---|---|
| 0.01 GHz | 1.07e-4 | 4.1e8 | 8.7e7 |
| 0.1 GHz | 1.07e-3 | 4.1e6 | 8.7e5 |
| 1 GHz | 1.07e-2 | 4.1e4 | 8.7e3 |
| 10 GHz | 1.07e-1 | 7.4e2 | 8.7e1 |

The measured conditioning follows `1/(k0 l)^2` over six decades, which is the
signature of the electric-field integral equation's low-frequency breakdown: the
charge block is singular on the charge-free (constant current) mode, and as
`w -> 0` the system tends to that singular matrix.  A residual of `1e-13` on a
matrix with `cond ~ 1e8` is still a wrong answer, because the port current is
amplified by the near-null mode by the factor that separates the two.

**And the port does not measure a capacitance at all.**  Driving the last
element (the contact) and sweeping, `tools/check_via_lf_breakdown.py` gives, for
the thin layer, `-101j`, `-250j`, `+0.89j`, `-7.7j` ohm at 0.01, 0.1, 1 and
10 GHz.  The reactance is capacitive at three of the four points and inductive at
the fourth, so it is neither a capacitor nor an inductor: the `C` read off the
capacitive points is 158 pF, 6.4 pF, 2.1 pF -- three values with no trend.  That
non-monotonic sequence is the near-null mode talking, and it is the whole story.
(With the bottom PEC 10 mm away the same port instead returns a clean inductance
-- `+3.69e-3j`, `+3.69e-2j`, `+0.370j`, `+3.90j` ohm, i.e. `L = 0.059 nH`
constant over three decades.  The well-behaved limit is the one with nothing
nearby to couple to, the opposite of the antipad question.  An earlier draft of
this paragraph quoted a different driven element at `n_z = 21`; the numbers here
are the tool's own output, which is what the report quotes.)

This is the honest statement: a via that touches the plane through the port, with
a free top, is a shorted stub, and its driving-point impedance is inductive below
resonance.  The antipad capacitance is not what `1/(w|Im Z|)` recovers from that
port, at any frequency, and the ~209 fF reference therefore cannot be compared
this way.  The gate stays open, but now for a reason that is a property of the
port rather than a suspicion about the assembly.

**Built with it.**  `assemble_block` now accepts a via-only problem (no
horizontal unknowns), which it did not: it asked a zero-cell space for a plane
table.  `tests/test_via_only_block.py` (6 tests) pins the vertical block on its
own: assembly with `n_h = 0`, symmetry, the capacitive sign, the thin-wire scale
to an order of magnitude, and the direction of the `eps_r` scaling.  That last
test failed first with my own assertion backwards -- `|Im Z|` must fall as `1/eps_r`,
not rise -- and is kept because it is exactly the mistake worth catching.

## Offset stripline: the asymmetric interior plane (2026-11-02)

The interior-plane kernel is exercised by a strip at an interior `z`.  Until
now the strip was centred, where the upper and lower image series are equal in
length -- a mistake in one can cancel against the other.  An **offset**
stripline (strip at `h1` above one plane, `h2 = b - h1` below the other)
removes that symmetry.

Reference: `tools/stripline_cross_section.py`, a 2-D finite-difference Laplace
solve of the cross-section.  It shares no Green's function, no basis function
and no matrix element with the MoM.  Its convergence is first order (singular
field at the strip edge), so it is quoted as `2 Z0(2n) - Z0(n)`; the observed
order is 1.97 and the centred value is +0.34 % above Cohn with the gate's grid
pair (n = 20 -> 40; +0.39 % at n = 40 -> 80).  Its selftest pins
`h1 -> b - h1` symmetry (0.05 %), far-wall independence (0.001 %) and
monotonicity towards the nearer plane.

Measurement (`tools/check_offset_stripline.py`): 32 x 4 cells of 0.125 mm,
`b = 1.024 mm`, `w = 0.500 mm` (`w/b = 0.488`), `eps_r` 3.66, 1 GHz,
`n_z = 11`, `order = 2`.

| h1/b | MoM Z0 | FD Z0 | absolute | dMoM | dFD | d error |
|---|---|---|---|---|---|---|
| 0.50 | 55.125 | 53.137 | +3.74 % | - | - | - |
| 0.30 | 49.254 | 47.349 | +4.02 % | -5.871 | -5.787 | -0.083 |
| 0.20 | 41.074 | 39.353 | +4.37 % | -14.050 | -13.784 | -0.267 |

**The asymmetry passes**: the change with offset is reproduced to 0.08 and
0.27 ohm against a gate of 2 % of the centred value (1.10 ohm).  **The absolute
level does not pass that band** (+3.7 to +4.4 %) and is not claimed to; it is the
same bias the centred gate carries against Cohn (+3.4 %), reported rather than
corrected.

**Open, recorded as open.**  The bias grows with offset.  It is not the vertical
discretisation: `n_z` 11 -> 21 with `order` 2 -> 3 moves the worst case by
0.06 % (41.074 -> 41.051).  The termination via lengthens from 0.512 to
0.819 mm as the strip nears the top plane, and the reflection fit sees the load
in series with that via, so the via reactance is a plausible cause -- but it was
not measured in isolation and stays a hypothesis.  The gate is unaffected,
because it compares differences taken with one harness.

## Broadside pair: the odd mode exercises the inter-plane coupling (2026-11-02)

The offset stripline puts one strip between two planes; it does not put metal on
two planes at once.  A broadside pair does: sheets at `z_a` and `z_b` between
the same grounds, driven even (in phase) or odd (antiphase).  The even mode is a
weak test -- the sheets shield each other and each sits near its own ground --
while the odd mode puts the field between them.

Reference: `tools/stripline_cross_section.py`, extended to two sheets with
independent potentials (even `C = Q1 + Q2`; odd `C = Q1`, per strip).  Tool:
`tools/check_broadside.py`, `b = 1.024 mm`, `s = 0.256 mm`, 1 GHz,
`ncell = 24`, `n_z = 11`, `order = 2`.

| rows | mode | FD Z0 | MoM Z0 | |Gamma| | odd/even FD | MoM | error |
|---|---|---|---|---|---|---|---|
| 2 | even | 49.425 | 51.689 | 0.0212 | | | |
| 2 | odd | 43.938 | 46.764 | 0.0089 | 0.8890 | 0.9047 | 1.57 % |
| 3 | even | 42.220 | 43.935 | 0.0270 | | | |
| 3 | odd | 33.857 | 35.625 | 0.0098 | 0.8019 | 0.8109 | 0.89 % |

**PASS** on the odd/even ratio (3 % gate), improving with the wider strip.  The
absolute levels are +4.1 to +6.4 %, the harness bias already carried by the
centred and offset gates, reported not corrected.  The control -- one layer at
`z = 0.384 mm` -- returns 74.845 against 71.436 (+4.77 %), so the harness is
calibrated before the two-plane numbers are quoted.

**Recorded failure.**  The first version terminated only the first row of each
strip.  The reflection never dipped (`|Gamma| = 1.0000` at every guess) and the
odd/even *ratio* still matched the reference exactly (0.8890 against 0.8890), so
the gate printed PASS.  A total reflection is scale-invariant and cancels in the
ratio; that is why the control and `|Gamma|` are printed, and why every row is
now terminated.

**Termination geometry.**  A via from the lower strip to the bottom plane
crosses the upper strip's plane, and two vias to opposite grounds at one
`(x, y)` overlap in `z` and would short the pair.  Layer 0 terminates at
`length + 0.5 cell` and layer 1 at `length + 1.5 cell`, beyond both strips,
each welded to its row's terminal rooftop.
