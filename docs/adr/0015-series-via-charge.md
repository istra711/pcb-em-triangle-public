# ADR 0015 -- the series via: charge-neutral basis and the Gate 7 blocker

> **Withdrawal 2026-12-14.**  Two conclusions below are withdrawn: (a) "the MoM
> 52.95 ohm / 3.66 line matches the reference, so the remaining error is the
> via", and (b) "the next step is the via-to-strip contact model / the
> charge-neutral corner basis".  Reason: the two-length line extraction returns
> `eps_eff` **above the material value** (stripline 3.93-4.33, microstrip
> 3.55-3.83 against `eps_r = 3.66`), which a quasi-TEM mode cannot do; the
> stripline is fully embedded and must return exactly 3.66.  The method is
> miscalibrated by about +3.6 % in phase (a third of a degree over 4 mm at
> 1 GHz, squared into +7.4 % by `eps ~ beta^2`), so **every `eps_eff` from that
> fixture is void** and the line is **not** established.  No junction number is
> identifiable until it is.  The physics reading is too much L per length
> (+18.9 %) and slightly too much C (+4.3 %), i.e. the magnetic
> (vector-potential) coupling between trace and meshed ground.  See
> `docs/Gate7_Befundpruefung_2026-12-14.odt` and `validation/gate7/SUMMARY.md`.
>
> **Update, same day - Test 1 and Test 2.**  Direct measurement of the
> propagation constant from the current profile of a long stripline:
> with two analytic PEC planes (`top="pec"`) `eps_eff` = **3.6687 /
> 3.6686 / 3.6685** at 1/2/3 GHz (+0.24 %, flat); with the **meshed**
> top ground and stitches 4.613 / 4.831 / 6.634 (+26 / +32 / +81 %,
> rising).  The core is sound; the error sits in the meshed ground.
> `tools/check_stripline_mode.py`, `tools/check_stripline_pec.py`.

**Status: OPEN.  The series via is solved, but Gate 7 passes only at 1 GHz
on the 5 mm reference planes (2026-12-13).**  The surface-averaged
via-to-strip **cross block** plus a **quasi-static layered excess**
(`excess_f_hz = 1e6`) solved the series via.  The unified local-pad baseline
(`tools/check_gate7_5mm.py`; 2133 unknowns, FFT matvec + direct LU) gives
1 GHz **0.0283 / 0.9996** (PASS), 2 GHz 0.0755 / 0.9969, 3 GHz
0.1410 / 0.9893, 5 GHz **0.3414 / 0.9327**, 10 GHz 0.9110 / 0.3164.  The
earlier 1-2 GHz PASS used the full-width ports; the unified local-pad table
has only 1 GHz passing.  AP 2 (0.125 mm) gives no gain at 3 GHz
(0.2048 vs 0.1410).  AP 3a (axis surface) is 0.5717 at 5 GHz; AP 3b variable
surface is **0.2676 / 0.9576**, the `rho_cut = 0.5 mm` blend 0.5496, and the
attached-row hybrid **0.2318 / 0.9645** -- but the hybrid is inconsistent
across 1-10 GHz.  **AP 3b one-row junction rule:** a single attached row is
the 1-D contact limit and keeps the full axis surface cross; two or more rows
use the variable cross on the attached rows.  The 6 mm link is then
**0.731 / 0.984 / 0.993** at 1/3/5 GHz (3/5 pass, 1 GHz fails on the
series-via charge), and the 5 mm transition stays at 0.2318 / 0.9645 at
5 GHz.  AP 5 (`via_link`, fixed series `R + jwL`, current
continuity) is a **negative prototype**: at the via-line `L = 0.059 nH` the
5 GHz point is 0.4443 / 0.8595 (worse than the thin wire), and the best fit
`L = 2.0 nH` reaches only 0.1606 / 0.9518 with 6.8 % loss.  A calibrated
junction return reactance of 1.13 nH gives 5 GHz 0.1633 / 0.9819.  The
remaining error is the junction / local-ground-return path and the 1 GHz
series-via charge; the next route is the full AP 3b system matrix with
separate junction and series-via charge, or the solid-conductor via.  The
30 mm full-line model's
`|S11| = 0.1023` is the **line-end port plane**, not the reference plane; its
Y renormalises to 0.087 at 52 ohm.  Gate 4 is still open (GMRES stalls at 1e-4
on the 30 mm model; the results use the direct FFT-LU oracle).

**Reference-plane correction (2026-12-13).**  `MeasPlaneShift` is measured
from the port `start`, so the original `ems_strip2msl.csv` has its planes at
**±10 mm**, not ±5 mm.  A new 5 mm reference (`ems_strip2msl_5mm.csv`, run
with `meas_shift = 10000` um) is the correct counterpart; the 5 mm model's
1 GHz `dS11` is 0.0112 (PASS) and its phase is −28.8° against −22.7°.  The
phase error grows to −44.2° at 5 GHz, so the stripline/port/transition is
still too slow; the plain 20 mm microstrip matches the reference to 0.2° at
1 GHz.  The **published reference** (`StripLine2MSL.m`) has no air gap: its
zmin PEC is at -0.512 mm and the stripline is the symmetric 0.512/0.512 stack.
The **like-for-like model** (`lfl_strip2msl.m`) adds a 0.750 mm air gap (bottom
PEC at -1.262 mm); the vertical kernel only accepts layer-0 nodes, so the MoM
stays `air_gap_m = 0`, which is correct for the published reference.  CST 2021
gives **64.66 ohm / 3.346** for the air-gap/lfl stack and **52.28 ohm / 3.660**
for the symmetric published reference.

**Corrected AP 1 (5 mm reference).**  The pi-fit now gives
`dL = +0.51 ... +0.92 nH` and `dC = -0.33 ... +0.16 pF`: the model has **too
much series inductance**, not too little shunt capacitance.  The old
10 mm-reference fit (`dC ~ -0.9 pF`) was an artifact of the wrong plane, and
the AP 3 surface-charge variants were aimed at the wrong element.  The next
fix is the via/return series inductance, followed by the Phase 2 port
de-embedding.

**Sonnet Lite / HFSS / CST line check (2026-12-13).**  Sonnet Lite 17.56 gives
**51.95 ohm / eps_eff 3.659** for the symmetric 0.512/0.512 stripline and
**63.56 ohm / 3.368** for the 0.512/0.512 + 0.750 mm air stack.  The symmetric
result matches the MoM line data (52.96 ohm / 3.66) to 2 %.  CST 2021.5
resolves the two cross-sections directly: a 20 mm line with waveguide ports
gives **52.28 ohm / 3.660** for the symmetric cross-section (no air gap, the
published reference) and **64.66 ohm / 3.346** for the air-gap cross-section
(the lfl model, bottom PEC at -1.262 mm).  The first matches the openEMS port
(`port.ZL = 52.03`, eps_eff 3.66) and the MoM line; the second matches
Sonnet's 63.56/3.368.  The published tutorial's port and line are both the
symmetric mode; the lfl model's `height=512` port launches the symmetric mode
while its line is the air-gap mode, so the lfl reference is unusable (the
lfl CSV is nearly totally reflecting: `|S11| = 0.995`, `|S21| = 0.262` at
1 GHz).  The
earlier HFSS phase reading "+100 deg = +460 deg, symmetric 3.66" is withdrawn:
`hfss_line2.py` includes the AirGap box, so its line is the air-gap 3.346
mode; +100 deg is the -439 deg (wrap -79 deg) air-gap phase after a 180 deg
port-polarity flip, while the symmetric 3.66 line would be -459 deg (wrap
-99 deg), not a 180 deg flip.  The 0.5-0.9 nH AP 1 series L is therefore still
the **via/port/return**, not the line.  The lfl air-gap model should not be
mixed into the Gate 7 table.  An openEMS lfl rerun with `height=1262 um` is
nearly totally reflecting (`|S11| = 0.991`, `|S21| = 0.318` at 1 GHz):
`height` alone does not make the port layered.

**CST full transition (2026-12-13).**  Extending the CST model to the full
5 mm stripline + via + 5 mm microstrip gives, against the 5 mm reference:
1 GHz 0.0226/0.9998, 2 0.0411/0.9992, 3 0.0525/0.9987, 5 0.0546/0.9990,
10 0.1600/0.9889.  Ports are 50 ohm; the reference is 52.03 ohm
line-referenced, so the ~0.02 S11 offset is inside the gate.  The magnitude
gate passes at 1-6 GHz; only 8/10 GHz S11
fails.  The reference is physically achievable; the MoM 5 GHz 0.3414 is a
via/junction model error.

**Junction de-embedding (2026-12-13).**  Removing the same 5+5 mm lines from
both solvers isolates the junction: CST `Zs = 0.66 + 31.4j ohm`
(**L = 0.32 nH**, shunt **C = −0.25 pF**); MoM `L = 1.00 nH`, shunt
**C = +0.56 pF**.  The physical junction is inductive with *less* shunt
capacitance than a straight line, so the MoM has **+0.68 nH and +0.81 pF at
once** — a slow-wave junction.  Two-length pad-fixture audit: the MoM lines
are **7 % slow** (`eps_eff` 4.01…4.33 stripline, 3.83…4.33 microstrip against
3.660/~2.94, rising with f), which is the finite edge-stitched middle-ground
patch, worth **~16 deg** at 5 GHz (5.1 deg stripline + 11.3 deg microstrip,
i.e. ~0.35 nH and 0.13 pF), which is half of the -0.68 nH the junction
de-embedding asks for.  MoM side-wall/stitching/volume-via/overlap
experiments (margin 8/12/16/20 -> 0.4287/0.3414/0.3239/0.3220; stitch step
2/3 -> 0.3819/0.3599, denser is worse; 0.125 mm grid -> 0.3213; antipad
0.375/1.0 -> 0.4040/0.3373; four-filament via -> 0.3248; node weld -> 0.7485;
one-cell strip overlap -> 0.7519 two-rooftop / 0.7433 shared-edge interior and
split-edge half-ramp; `nseg` 2/3/4/6 -> **0.3414/0.3952/0.4105/0.4504**;
area contact -> 0.3787) do not
close the gap.  The `nseg` series is decisive: `nseg = 2` has no node in the
middle-ground plane yet is the best value, and refining *increases* the
inductance, so the model **systematically over-inducts** — the return path is
too weak, not the via too coarse.  With every geometric freedom measured, the
remaining error is the **corner basis** (the merged strip/via column does not
enforce charge neutrality where a horizontal divergence meets a vertical one,
the open item of this ADR).  The local port pad is **excluded**
by direct measurement: the same pad on a straight stripline gives
`|S11| = 0.0246` at 5 GHz, at most ~7 % of 0.3414.  The remaining
+0.68 nH / +0.81 pF is in the junction model itself.  The CST full-transition
S-parameters, project and scripts are under `validation/gate7/cst/`.

The local-pad
fixture (`src/mom2d/pad_fixture.py`) gives only a **~0.11 pF shunt** at the
pad, so the 0.5-0.9 nH is the **via/return path**, not the pad; the via barrel
itself is only 0.13 nH (`1^T Z_vv 1`), so the next task is the **via-to-strip
overlap / solid-conductor junction**, not TRL or another side-wall variant.
Projects/logs:
`validation/gate7/sonnet/`, `validation/gate7/cst/`.

openEMS's own port reports `port.ZL = 52.03` ohm and `ZL_ref = 52.03`, so the
CSV `uf` S11 is line-referenced at 52.03, not 50.  The magnitude table needs
one common reference impedance before it is used, but the 50-ohm choice is
not the main error (renormalising to 52.03 gives 0.349 vs 0.341 at 5 GHz).

## Context

Gate 7's structure is L0 microstrip -- L1 ground with an antipad -- L2
stripline, joined by one through-via.  The *shunt* via (a via to ground through
an antipad) has been gated at 1 GHz and 5 GHz (`tools/check_ground_via.py`).
The *series* via -- the one that carries the signal from L2 to L0 -- reflects
below about 4 GHz.  This ADR records what the reflection is not, and what a
fix has to change.

## Measured (2026-12-11)

Same stack, cell 0.5 mm, dense/FFT job path, ports at opposite ends:

| structure | `|S11|` | `|S21|` |
|---|---:|---:|
| 6 mm microstrip on L0 alone | 0.0766 | 0.9971 |
| 6 mm stripline on L2 alone | 0.0470 | 0.9989 |
| series via link, 1 GHz | 0.9945 | 0.1046 |
| series via link, 1 GHz, no L1 | 0.9910 | 0.1340 |
| series via link, via port into L2 | 0.9999 | 0.0168 |
| 3-level transition, 1 GHz | 0.9996 | 0.0294 |
| 3-level transition, 5 GHz | 0.6568 | 0.7486 |

The antipad radius (0.4 / 0.6 / 0.8 mm -> 0.0294 / 0.0313 / 0.0319), denser
stitching (4 vs 12 vias -> 0.0294 vs 0.0150), and the raster do not recover
the transition: the 6 mm link gives 0.134 at 0.5 mm, 0.045 at 0.25 mm and
**0.049 at 0.1 mm** (2652 unknowns, 628 s, residual 4.8e-7).  The contact is
five cells across the strip at 0.1 mm, so the planar contact resolution is
not the lever either.  `nseg` 2 -> 4 moves the link by 0.3 %
(0.1046 -> 0.1077) and `nseg = 5` is refused by the h/R guard.  The shunt
ground via at 1 GHz is `X = +5.61 ohm` (antipad), passive, and its antipad
effect is 0.169 ohm; at 5 GHz it is `+31.0 ohm` and 1.016 ohm.  So the stack,
the antipad raster and the vertical kernel are not broken as such.

## What was tried and did not fix it

1. **Loop column.**  Replace the two end welds plus the free mid tent by one
   column `h_top + h_bottom + (v0 + v1 + v2)`.  The vertical sum is
   divergence-free (the three divergences cancel exactly), but the column also
   carries the two horizontal junction charges.  `|S21|` fell to 0.076.
2. **Shared node.**  Two columns, each one horizontal plus the same uniform
   vertical sum.  The via current is the sum of the two columns, but the
   difference mode (the plate capacitance between the two strip ends) is still
   free.  `|S21| = 0.122`.
3. **Series admittance at internal ports.**  Add a 2 x 2 `1/(j omega L)` in the
   port-admittance space between the two junction nodes.  From 0.01 to 1 nH the
   answer moves by < 1 % (0.0373 -> 0.0375): the two nodes are already at
   nearly the same voltage, so a voltage-driven series element carries no
   current.  The same mechanism *does* work on a single-layer strip: a
   near-short between two interior nodes takes `|S21|` from 0.997 to 0.0083.
   So the mechanism is sound; the two-layer via is a **current** constraint,
   not a voltage admittance, which is why the lumped-link element cannot be
   built from the existing series-component path without a new dual.
4. **Augmented voltage constraint.**  Add the constraint `c^T Z I = 0` with
   `c = T^T (v0 + v1 + v2)` and a Lagrange multiplier.  `|S21| = 0.108`, but
   `|S11| = 1.067`: the saddle-point system is not passive with the ordinary
   Thevenin port readout, so the constraint is not the physical one for a
   series via.
5. **Antipad/stitching/raster/nseg** -- measured above; none is the lever.
6. **Charge-coordinate EFIE.**  Solve `(D Z D^T) q = D V` with the divergence
   matrix `D` of the old basis, `I = D^T q` (26 charge rows, rank 26 of 27 for
   the 6 mm link).  `|S21| = 0.121`, against 0.135 for the standard solve.
   The reformulation is exact on the tree space; it drops the one loop mode and
   returns the same answer.  So the series impedance is **not** a conditioning
   artifact of the current basis -- the thin-wire charge distribution is the
   model.
7. **Hybrid series-L + shunt-C.**  Re-assemble the vertical block with the
   vector potential only (`Gq = 0`) and put a lumped shunt capacitance at the
   middle node.  `C = 0` gives 0.053, `C = 0.1-0.5 pF` gives
   `|S21| = 0.244-0.261`: the right direction (the antipad capacitance is a
   shunt, not a series element), but a factor 4 short of the wire limit.
8. **Via pad.**  A 3 x 3-cell pad on L0 and L2 with a 0.75 mm antipad gives
   `|S21| = 0.073`, worse than the 0.105 without the pad: the extra pad
   capacitance to the ground dominates the current spreading.  Enlarging the
   antipad to 1.0 / 1.25 / 1.5 mm recovers only 0.087 / 0.100 / 0.100; the
   junction pad is not the lever either.

## Why a local vertical basis cannot fix it

The divergence matrix of the 6 mm link has rank 26 of 27: one solenoidal mode,
no large loop space.  The low-frequency breakdown is in the *tree* part, but
the charge-coordinate solve shows that re-parameterising the tree current does
not change the answer.  The via's series impedance is what the **thin-wire
charge basis** says it is: a short wire with a 1-D charge distribution, not a
solid conductor with a surface charge.  A local change of the vertical basis
(uniform, nseg, radius) cannot remove it, and a global charge/loop split alone
does not either; the measurements above are the record of that statement.

## Surface-via prototype (2026-12-11)

The first piece of option A is implemented in `src/mom2d/via_surface.py`:
the static azimuthal average of the free-space ring kernel,
`S0(d) = K(m)/(4 pi^2 a sqrt(1+q^2))`, and the coaxial sleeve matrix
(self + mutual) with a log-subtracted `z, z'` quadrature.  Six tests
(`tests/test_via_surface.py`) pin the numeric elliptic integral, the
`1/(4 pi d)` thin-wire limit, the logarithmic ring self-potential, the
single-sleeve self term, and the full 3-element chain against
`assemble_vertical` with a free-space kernel.  At `a = 10 um` the surface and
thin-wire free-space blocks agree to < 5 %.

For the real radius `a = 0.25 mm` the surface average **increases** the
free-space self and mutual terms (e.g. self -5333j -> -6449j, mutual
+1269j -> +2599j for the 0.51 mm chain).  Replacing the free-space part of
the signal via in the 6 mm link with the surface matrix gives
`|S21| = 0.081`, against 0.105 for the thin wire: the azimuthal average alone
moves the series link the wrong way.  The layered excess was kept at
`rho = a`; averaging it as well is the next numerical step, but the excess is
smooth and is not expected to change the sign.

The conclusion is the same as the local prototypes: the blocker is the
**junction/topology**, not the via body's azimuthal resolution.  A surface
basis on the cylinder alone does not turn the series capacitance into the
shunt capacitance a solid via has.

### Junction capacitance reference (2026-12-11)

`tools/check_junction_capacitance.py` uses the independent axisymmetric BEM
(`axisym_bem`, free-space rings, no Sommerfeld kernel) on the Gate 7 stack:
via radius 0.25 mm from z = 0 to 0.510 mm, ground at 0.254 mm with a 0.625 mm
hole, `eps_r = 3.66`.  The shunt capacitance is

| pad radius / mm | `C` / fF |
|---:|---:|
| 0.25 (no pad) | **161.9** |
| 0.375 | 190.6 |
| 0.50 | 239.9 |
| 0.625 | 312.0 |
| 0.75 | 407.5 |
| 1.00 | 650.8 |
| 1.50 | 1287.3 |

The no-pad value is the same order as the 209 fF reference (the reference via
spans 0.766 mm and uses a 2 mm outer radius; this one spans 0.510 mm).  A pad
adds *shunt* capacitance: a 0.5 mm pad is 240 fF (663 ohm at 1 GHz), a 0.75 mm
pad is 408 fF, a 1 mm pad is 651 fF.  That is why the 3 x 3-cell pad in the
job made `|S21|` worse: it added ~0.5 pF in the wrong place.

The BEM confirms the topology: the solid via's antipad capacitance is
**shunt** (162 fF), while the thin-wire series via presents ~42 fF in
**series**.  The hybrid series-L + shunt-C prototype (0.16 pF) gives 0.26,
which is the right circuit.  Resolving the **planar contact** is not enough
either: the 6 mm link at 0.1 mm (five cells across the 0.5 mm strip) gives
0.049, no better than 0.045 at 0.25 mm.  The remaining gap is the **series
charge topology** itself, which a finer planar mesh does not change.

### The surface cross is the missing piece (2026-12-11)

The via-to-strip **charge cross block** was the lever.  Its thin-wire form
evaluates `Gq` at the single point `rho = a`; the solid via's ring charge must
be averaged over the azimuth.  Free-space part:
`K(k)/(2 pi^2 eps R)` with `R^2 = (rho+a)^2 + dz^2`,
`k^2 = 4 rho a / R^2`; layered excess at `max(rho, a)`.

| structure (1 GHz) | thin wire | surface cross |
|---|---:|---:|
| 6 mm link, cross only | 0.105 | 0.555 (passivity 1.116) |
| 6 mm link, self + cross, variable excess | 0.105 | 0.591 (sigma 1.016) |
| 6 mm link, library `axis` excess (FFT job) | 0.105 | **0.549** (sigma **1.0000004**) |
| 3-level transition, dense probe | 0.029 | 0.192-0.201 (sigma 1.018) |
| 3-level transition, `solver.via_surface` FFT job | 0.0294 | **0.158** (pass 0.999998) |

The library entry point is `apply_surface_via` in `via_surface.py`; the job
option is `solver.via_surface = {"excess": "axis", "dynamic": false}`.  The
FFT and dense link answers agree to 1e-14; the multi-plane transition differs
by ~20 % between the two horizontal operators (the same difference the
thin-wire job has), so the FFT number is the production one.

**Update 2026-12-14 — the 20 % is withdrawn.**  On the pad fixture (a line over
a finite meshed ground, pad vias, no signal via) the two operators agree to
**1.4e-12** at 262 unknowns and **8.3e-13** at the Gate 7 extent (1070
unknowns).  On the **actual transition** — antipad, signal via, stitching vias,
both strips — scaled to 4/6/8 cells per side (139/231/323 unknowns), FFT and
dense agree to **1.5e-15 / 3.1e-15 / 9.9e-15** with full-width ports and
**1.7e-13 / 4.3e-15 / 1.2e-14** with the local pads
(`tools/check_fft_dense_transition.py`).  The ~20 % does **not** reproduce in
the current code.  Either the 2026-11-08 multi-plane rework removed it, or the
original pair was not like-for-like (the dense "probe" used full-width ports and
a non-passive sigma 1.018 while the FFT job used the local pads).  The sentence
"so the FFT number is the production one" is withdrawn as a statement about the
operators: the operators agree to machine precision.  Dense remains unrunnable
at full size (O(N^3)), which is a cost argument, not a correctness one.

### The static layered excess is the high-frequency fix (2026-12-11)

The activity above 2 GHz came from the **dynamic layered excess**: the static
free-space surface kernel paired with the `f`-dependent excess table is not
consistent.  Tabulating the excess at a quasi-static frequency
(`excess_f_hz = 1e6`, everything else dynamic) fixes it:

| structure | f | `|S11|` | `|S21|` | passivity |
|---|---:|---:|---:|---:|
| 6 mm link | 3 GHz | 0.179 | **0.984** | 0.99985 |
| 6 mm link | 5 GHz | 0.116 | **0.992** | 0.99850 |
| 0.5 mm transition | 1 GHz | 0.981 | 0.194 | 1.00000 |
| 0.5 mm transition | 2 GHz | 0.939 | 0.345 | 0.99995 |
| 0.5 mm transition | 3 GHz | 0.887 | 0.461 | 0.99974 |
| 0.5 mm transition | 5 GHz | 0.641 | 0.764 | 0.99477 |
| **0.25 mm Gate 7 (a3, 4 stitches)** | **1 GHz** | 0.626 | 0.780 | 1.00000 |
| **0.25 mm Gate 7 (a3, 4 stitches)** | **3 GHz** | 0.550 | 0.835 | 0.99985 |
| **0.25 mm Gate 7 (a3, 4 stitches)** | **5 GHz** | 0.652 | 0.758 | 0.99859 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **1 GHz** | 0.315 | **0.949** | 0.99999 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **3 GHz** | 0.330 | **0.9435** | 0.99926 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **5 GHz** | 0.776 | 0.629 | 0.99827 |

All rows are **passive**, residuals ~1e-9, on the production FFT path; the
0.25 mm rows are 1577-1669 unknowns and 179-300 s per point.  The series via
is now essentially ideal in the isolated link (0.98-0.99).  The **L1 return
fence** was the next lever: a 0.5 mm-pitch fence at y = 2.0/4.0 mm takes the
0.25 mm 3 GHz transition from 0.835 to **0.9435** (S11 0.330) and 1 GHz to
**0.949** (S11 0.315); a closer fence (y = 2.25/3.75) is slightly worse
(0.9365), and the fence at 0.5 mm-pitch beats the 1 mm-pitch (0.871).
The 1 and 3 GHz `|S21|` are -0.45 and -0.50 dB, at the Gate 7
`|dS21| < 0.5 dB` threshold; the remaining `|S11| = 0.31-0.33` is the
line/port/junction mismatch, not the series via.  The 5 GHz point drops to
0.629 with S11 0.776: a fence/transition resonance that is the next
diagnostic.  A longer overlap (3 mm) at 0.25 mm is worse (0.909), so the
1 mm overlap is the best of the family.

The 30 mm openEMS geometry (15 + 15 mm) with the **job line port** is not a
like-for-like comparison: its return is the bottom PEC, so the interior ground
plane floats and the 0.25 mm line reads 56.4 ohm with `|S11| = 0.33`.  The
physical model is the **full-width gap port** with the middle ground as an
ordinary conductor and edge stitching vias (the PEC side walls), as in
`ground_transition.py`.  At 1 GHz, 6603 unknowns, 1333 s with the FFT matvec
and one direct LU:

| 1 GHz | model | openEMS | Gate 7 |
|---|---:|---:|---:|
| `|S11|` | 0.1023 (`0.0674 - 0.0770j`) | 0.0162 | **FAIL** 0.086 |
| `|S21|` | 0.9947 (`0.1330 - 0.9857j`) | 0.9988 | **PASS** -0.036 dB |
| power | 0.9998 | 1.0000 | |

**This full-line number is a port-plane measurement, not the Gate 7
comparison.**  The openEMS CSV is de-embedded to the 5 mm planes; the 20+20
cell model at those planes gives the PASS table above.  The full-line S11 is
partly the 0.25 mm / 2-row line (56.44 ohm, +5.3 %) and partly the line-end
port.  Renormalising the saved 2x2 port admittance:

| `z0` / ohm | `|S11|` | `|S21|` |
|---:|---:|---:|
| 50.00 | 0.1023 | 0.9947 |
| **52.00** | **0.0872** | **0.9961** |
| 56.44 | 0.1063 | 0.9943 |

The minimum at 52 ohm is still 0.071 above the openEMS 0.016, so the
via/junction reflects; the 0.125 mm / 4-row line (53.96 ohm, +0.6 %) is not
enough by itself.  The phase is separate: `arg S21 = -82.3 deg` at the
line-end ports vs -45.1 deg at the openEMS 5 mm reference planes.

The **surface via is a negative prototype here**: `surface_via=True` gives
`|S11| = 0.795` / `|S21| = 0.606` at `nseg=2` and 0.971 / 0.238 at `nseg=6`,
against 0.102 / 0.995 for the thin wire.  The a3 job merges the via to one
cell node; this model merges it to the two strip rows at the junction edge, and
the surface cross does not compose with that node merge.  The option stays off.
The 12 mm a3 surface-via numbers remain a transition proxy, not the openEMS
comparison.  Gate 4 is still open: restarted GMRES stalls at 1e-4 on this
model; the 30 mm result uses the direct FFT-LU oracle.

The full transition with the surface self + cross is passive to 1.8 % at
1 GHz and **6.6x** the thin-wire transmission.  The activity grows with
frequency: 2 GHz `|S21| = 0.348`, sigma 1.071; 3 GHz 0.496, sigma 1.160;
5 GHz 0.786, sigma 1.133.  The cause is the **static** free-space surface
kernel paired with the dynamic layered excess: the dynamic ring correction
`(exp(-j k R)-1)/(4 pi R)` is implemented and matches a direct azimuthal
integral to 1e-15, but adding it raises the activity (1 GHz link 0.662,
sigma 1.169) rather than lowering it.  The next step is the **consistent
surface average of the layered excess** (and then the dynamic kernel), which
is the remaining high-frequency piece.  The low-frequency result is already
the first model that turns the series via from a blocker into a transmitter.

## Proposed implementation

**A. Solid-conductor via (the full-wave fix).**

1. Replace the vertical thin-wire basis by a **surface** basis on the via
   cylinder (rings/patches) with a surface charge, or couple the existing 1-D
   current to a surface-charge unknown.  The static limit must reproduce the
   axisymmetric BEM reference (`~209 fF` for the 0.625 mm antipad,
   `tools/check_antipad_capacitance.py`).
2. Keep the horizontal rooftop block and the existing `Z` assembly; the via
   block becomes a surface integral block with its own self/mutual terms.
3. Gate it on: (a) the 6 mm series link at 1 GHz -> `|S21| > 0.9`;
   (b) the A3 ground via unchanged at 1 and 5 GHz; (c) the 5 GHz transition
   unchanged (`|S21|` 0.75); (d) passivity and reciprocity at 1e-9.

**B. Constrained via link (practical Gate 7 path).**

Add a `via_link` job element with an explicit series impedance `R + j omega L`
and a current-continuity constraint between the two strip junction nodes.  The
impedance is not free: fit it to the A3 ground-via reactance (+5.61 ohm at
1 GHz, +31.0 ohm at 5 GHz for the 0.766 mm stack) and to the via-line gate
(`L = 0.059 nH` for a via with the PEC 10 mm away).  Report 1-3 GHz results as
a lumped-via model, not as the full-wave vertical basis.  This is the shorter
path to a Gate 7 comparison, but it must carry the label.

**Result (2026-12-13): B was implemented and rejected.**  The link is a
two-port series admittance between the two strip junction nodes
(`ground_transition.via_link_l_nh` / `via_link_r_ohm`, `s_matrix_y`), with the
vertical chain removed.  At the via-line `L = 0.059 nH` the 5 GHz transition
is **0.4443 / 0.8595**, worse than the thin wire 0.3414 / 0.9327.  The best
fit, `L = 2.0 nH`, reaches **0.1606 / 0.9518** but with power 0.9317 (6.8 %
loss); `L = 3.0 nH` is 0.2015 / 0.9451.  The port gap capacitance dominates and
the model is not a physical via.  A block-level chain stamp was also tried
(mass and inverse-stiffness forms, with and without a sign-flipped bottom
weld); it produced a near-open (S11 = 1.0 at 1 GHz) because the welded node
current is shared across the strip rows and cannot represent a differential
series branch.  The internal-port form is kept as a **negative prototype**
only.

## Consequences

- Gate 7 is **1 GHz PASS; 2-10 GHz open** on the junction/local-ground-return
  path (2026-12-13).  The full-wave vertical basis is not the remaining fix;
  the surface variants and B are both excluded as Gate 7 models.
- No antipad, stitching, raster, `nseg`, cell-size or port change should be
  presented as a fix: all were measured and none moves the 5 GHz transition
  below 0.16, and none passes the 6 mm link consistency check at 1/3/5 GHz.
- The next route is the AP 3b system-matrix formulation (surface coupling
  before the merge, separate junction and series-via charge), or A's
  solid-conductor surface basis.  The tool `tools/check_series_via.py`
  reproduces the measured table; the negative prototypes are intentionally not
  in the library.
