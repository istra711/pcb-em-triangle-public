# Gate 7 — 5 mm reference-plane results (2026-12-13)

> **Status 2026-12-14 (evening): Gate 7 PASSES at 1-10 GHz** with
> charge-neutral via welds and the port-free wave measurement
> (`tools/check_gate7_waves.py`, ADR 0016).  Everything below this box that
> attributes the gap to the via body, the contact, the corner basis, the
> return path, the line or the pads is **superseded**: the welds carried a
> net charge (series via `q = -2`, stitching/pad vias on full rooftops
> `q = +-1`), so the vias acted as sources/sinks to the reference; the pad
> ports never returned through the pad; and Test 1 summed the ground plane's
> current into the strip profile.  Results: `validation/gate7/waves/`.

## Gate 7 result (2026-12-14, ADR 0016)

| f / GHz | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MoM `|S11|` | 0.0072 | 0.0062 | 0.0080 | 0.0113 | 0.0152 | 0.0182 | 0.0189 | 0.0325 |
| openEMS `|S11|` | 0.0171 | 0.0157 | 0.0157 | 0.0183 | 0.0222 | 0.0263 | 0.0349 | 0.0576 |
| `dS21` / dB | +0.005 | +0.001 | -0.000 | -0.007 | -0.013 | -0.020 | -0.039 | -0.060 |
| arg S21 MoM - ref / deg | -0.5 | -1.0 | -1.4 | -2.0 | -2.6 | -3.0 | -3.8 | -4.6 |
| result | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

Margin 12 (6.5 mm plane), 0.25 mm, nseg 2, order 5, 40 cells per line, against
`ems_strip2msl_5mm.csv`.  Checks: `--nside 48` at 10 GHz 0.0316; `--margin 16`
at 5 GHz 0.0178 (PASS).  At 10 GHz an 8.5 mm plane is past the first cutoff of
the via-fenced channel (~9.2 GHz) and fails: the plane width is a physical
parameter and must match the reference box.


> **CST artifacts removed from the public repository (2026-12-14,
> license clarification pending).**  The CST project files, CST result CSVs
> and CST Python scripts formerly under `validation/gate7/cst/`, together
> with all local CST/HFSS control code and artefacts, were moved outside
> the project folder into the sibling directory
> `PCB_MoM_Triangle_external/` (ignored by git; see `.gitignore`).  The
> openEMS files in that directory remain.  CST-derived numbers in this file and in
> the documentation are marked as provisional CST-derived evidence.
> **HFSS:** no HFSS project, result or script files are tracked in this
> repository (none were ever in its history).  HFSS-derived numbers in
> this file and in the documentation are provisional until the license
> question is answered; HFSS artefact patterns are ignored by
> `.gitignore`.

All numbers are the 5 mm stripline + transition + 5 mm microstrip model with
local ground pads on both ports (`tools/check_gate7_5mm.py`).  FFT matvec and
one direct LU; residuals are `|Ax-b|/|b|` and stay at 1e-14.  The raw 2x2
admittance matrices are the `*.json` files in this directory.

Reference: `validation/reference/ems_strip2msl_5mm.csv` (openEMS, de-embedded
to the 5 mm planes).  The older `ems_strip2msl.csv` has its planes at ±10 mm:
`MeasPlaneShift` is measured from the port `start` (15 mm line, 5 mm shift), so
the original README's "5 mm" was a mislabel.  See the reference audit below.
Gate 7: `|dS11| < 0.05`, `|dS21| < 0.5 dB`, power <= 1.02.

## AP 0 — baseline (thin-wire via, 0.25 mm, local pads)

| f/GHz | model `|S11|` | ref5 `|S11|` | `dS11` | model `|S21|` | ref5 `|S21|` | `dS21`/dB | power | result |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.0283 | 0.0171 | 0.0112 | 0.9996 | 0.9993 | 0.002 | 0.99994 | **PASS** |
| 2 | 0.0755 | 0.0157 | 0.0598 | 0.9969 | 0.9999 | -0.025 | 0.99960 | FAIL |
| 3 | 0.1410 | 0.0157 | 0.1253 | 0.9893 | 0.9998 | -0.092 | 0.99855 | FAIL |
| 4 | 0.2227 | 0.0183 | 0.2044 | 0.9728 | 1.0002 | -0.241 | 0.99602 | FAIL |
| 5 | 0.3414 | 0.0222 | 0.3192 | 0.9327 | 1.0004 | -0.609 | 0.98644 | FAIL |
| 6 | 0.6610 | 0.0263 | 0.6347 | 0.7348 | 1.0009 | -2.684 | 0.97690 | FAIL |
| 8 | 0.7473 | 0.0349 | 0.7124 | 0.6608 | 1.0018 | -3.614 | 0.99516 | FAIL |
| 10 | 0.9110 | 0.0576 | 0.8534 | 0.3164 | 1.0023 | -10.015 | 0.93004 | FAIL |

## AP 1 — equivalent circuit (5 mm lines de-embedded)

| f/GHz | L model/nH | L ref/nH | dL/nH | C model/pF | C ref/pF | dC/pF | pi-fit |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.496 | -0.018 | +0.514 | -0.187 | 0.139 | -0.326 | 5.9e-3 |
| 2 | 0.535 | 0.000 | +0.535 | -0.119 | 0.113 | -0.232 | 1.0e-2 |
| 3 | 0.592 | 0.025 | +0.567 | -0.064 | -0.153 | +0.089 | 1.8e-2 |
| 5 | 1.005 | 0.081 | +0.924 | 0.030 | -0.131 | +0.161 | 1.6e-2 |

**`dL` dominates:** with the correct 5 mm reference the model has **0.5-0.9 nH
too much series inductance**, while `dC` is only -0.33...+0.16 pF.  The old
10 mm-reference fit (`dC ~ -0.9 pF`) was an artifact of comparing the 5 mm
model to the 10 mm reference; the AP 3 surface-charge route was aimed at the
wrong element.  The series-inductance excess is consistent with the phase
error (model too slow): 0.5 nH at 1 GHz is ~3.6°, 0.9 nH at 5 GHz is ~32°.
The fix must reduce the via/return series inductance, not add shunt charge.

## AP 2 — fine grid (3 GHz)

| cell/mm | `|S11|` | `|S21|` | power |
|---:|---:|---:|---:|
| 0.25 | 0.1410 | 0.9893 | 0.99855 |
| 0.125 | 0.2048 | 0.9783 | 0.99900 |

No fine-grid gain; 0.25 mm stays.

## AP 3 — surface via variants at 5 GHz

These variants target the **shunt charge**.  The corrected AP 1 fit (5 mm
reference) says the error is **series inductance**, so the surface variants are
historical probes, not the fix; they are kept because they show the
junction/cross behavior and the AP 3c link check.

| variant | `|S11|` | `|S21|` | power |
|---|---:|---:|---:|
| thin wire | 0.3414 | 0.9327 | 0.9864 |
| surface, excess=axis | 0.5717 | 0.8166 | 0.9937 |
| surface, excess=surface | 0.2676 | 0.9576 | 0.9885 |
| surface + rho_cut 0.5 mm | 0.5496 | 0.8315 | 0.9933 |
| hybrid (attached rows only, `--surface-hybrid`) | **0.2318** | **0.9645** | 0.9839 |
| hybrid + axis surface background (one-off) | 0.5659 | 0.8206 | 0.9937 |
| hybrid + junction -0.9 pF | 0.2822 | 0.9536 | 0.9890 |

Hybrid across the band (same model):

| f/GHz | 1 | 2 | 3 | 5 | 10 |
|---|---:|---:|---:|---:|---:|
| `|S11|` | 0.5481 | 0.3001 | 0.1854 | 0.2318 | 0.8463 |
| `|S21|` | 0.8364 | 0.9539 | 0.9822 | 0.9645 | 0.4438 |

The hybrid is the best 5 GHz number but is inconsistent across 1-10 GHz.

## AP 3c — 6 mm isolated link (`tools/check_series_via.py`)

| variant | 1 GHz `|S21|` | 3 GHz `|S21|` | 5 GHz `|S21|` |
|---|---:|---:|---:|
| axis (static) | 0.731 | 0.984 | 0.992 |
| variable surface | 0.092 | 0.302 | 0.558 |
| rho_cut 0.5 mm | 0.650 | 0.971 | 0.993 |
| hybrid, full variable cross | 0.093 | 0.302 | 0.572 |
| **hybrid, one-row axis fallback** | **0.731** | **0.984** | **0.993** |

The one-row fallback is the AP 3b junction/series separation: a single attached
row is the 1-D contact limit and keeps the full axis surface cross, while two
or more rows (the 5 mm transition) use the variable cross on the attached rows
only.  It recovers 3 and 5 GHz; **1 GHz remains below 0.9** (the known
series-via charge, ADR 0015).  A 0.25 mm / two-row version of the 6 mm link at
1 GHz is worse (0.549), so the failure is not the 0.5 mm mesh.  The job inputs,
reports and Touchstone files are in `validation/gate7/link/`.

## AP 5 — lumped via link (internal ports, series `R + jwL`)

`L = 0.059 nH`, `R = 0` (the via-line measurement):

| f/GHz | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `|S11|` | 0.0507 | 0.1012 | 0.1476 | 0.1764 | 0.4443 | 0.5601 | 0.4299 | 0.3022 |
| `|S21|` | 0.9987 | 0.9948 | 0.9889 | 0.9831 | 0.8595 | 0.8147 | 0.8957 | 0.9388 |
| power | 1.0000 | 1.0000 | 0.9997 | 0.9975 | 0.9362 | 0.9775 | 0.9872 | 0.9726 |

Only 1 GHz passes.  Best fit at 5 GHz: `L = 2.0 nH` -> **0.1606 / 0.9518**,
power 0.9317 (6.8 % loss); `L = 3.0 nH` -> 0.2015 / 0.9451.  The lumped link
is rejected as a Gate 7 model.  A block-level chain stamp (mass and
inverse-stiffness forms, with and without a sign-flipped bottom weld) was also
tried; it gave a near-open (S11 = 1.0 at 1 GHz) because the welded node current
is shared across the strip rows and cannot represent a differential series
branch.  See ADR 0015.

## Junction return sweep (thin wire, 5 GHz)

A shunt capacitance at both junction nodes is the calibrated local
ground-return reactance; negative C is the equivalent shunt inductance
(`L = 1/(w^2 |C|)`).

| C/pF | equivalent L/nH | `|S11|` | `|S21|` | power |
|---:|---:|---:|---:|---:|
| +0.9 | - | 0.4982 | 0.8560 | 0.9810 |
| 0 (baseline) | - | 0.3414 | 0.9327 | 0.9864 |
| -0.9 | 1.126 | **0.1633** | **0.9819** | 0.9908 |
| -1.2 | 0.845 | 0.2011 | 0.9745 | 0.9901 |
| -1.5 | 0.676 | 0.2279 | 0.9683 | 0.9895 |

The best 5 GHz value is 0.1633, still 0.11 above the 0.05 gate.  The ground-via
measurement (+31.0 ohm at 5 GHz) corresponds to 0.987 nH, i.e. the same order
as the fitted return inductance.

## Return-path / stitching (5 GHz)

The model stitches the middle ground to the bottom PEC at the ground-plane
edges.  openEMS uses a continuous PEC side wall.  Denser stitching does not
help:

| stitch step | spacing | `|S11|` | `|S21|` |
|---:|---:|---:|---:|
| 4 (baseline) | 1.0 mm | **0.3414** | **0.9327** |
| 2 | 0.5 mm | 0.3819 | 0.9130 |
| 4 local vias at ±1 mm | — | 0.3584 | 0.9259 |

Step 1 (0.25 mm) collides: two vias land on the same horizontal rooftop, which
`_merge_transform` refuses.  More stitching and local return vias are both
worse, so the return inductance is not the lever; the series excess is in the
via/junction/port itself.

## Reference audit (2026-12-13)

`MeasPlaneShift` in openEMS is measured from the port `start`:

    measplanepos = start + direction * MeasPlaneShift

The published `StripLine2MSL.m` has 15 mm lines and `MeasPlaneShift = 5000` um,
so the planes are at **±10 mm** from the transition, not ±5 mm.  The original
`ems_strip2msl.csv` is therefore the 10 mm reference.  A new run with
`meas_shift = 10000` um is `ems_strip2msl_5mm.csv` (planes ±5 mm); the AP 0
table above uses it.  The 1 GHz phase confirms the distance: −45.1° (10 mm),
−22.7° (5 mm).

The 5 mm model phase is −28.8° at 1 GHz and −157.9° at 5 GHz against the 5 mm
reference −22.7° / −113.7°; the phase error grows with frequency (−6.1°,
−12.8°, −20.3°, −44.2° at 1/2/3/5 GHz).  The plain microstrip is clean: a
20 mm model matches `ems_msl.csv` to 0.2° at 1 GHz, 0.5° at 2 GHz and 3.5° at
5 GHz; the earlier 15 mm comparison was a plane-length artifact.  The
remaining phase is the stripline/port/pad, not the microstrip kernel.

The **published Gate 7 reference** (`StripLine2MSL.m`) has **no air gap**: its
z mesh starts at `-strip_substrate_thickness = -512 um` and the zmin boundary
is PEC, so the lower ground is at -0.512 mm and the stripline is the symmetric
0.512/0.512 stack.  The **like-for-like** model `lfl_strip2msl.m` adds a
0.750 mm air gap (`-strip_substrate_thickness - 750` = -1.262 mm) and a lower
PEC at -1.262 mm; that is a different cross-section, not the Gate 7 reference.
Adding the air gap to the MoM as a second layer raises
`NotImplementedError: a vertical node must lie in layer 0` for the stitching
vias, so the MoM stays `air_gap_m = 0`, which is correct for the published
reference.  The 10 mm model at 3/5 GHz is 0.819 / 0.545 and 0.814 / 0.578,
confirming that the propagation error accumulates and the 10 mm model is not
yet a usable Gate 7 counterpart.

**Reference convergence.**  A 125 um mesh (3.18 M cells) versus the 250 um
reference changes `|S11|` by at most 0.025 (10 GHz), `|S21|` by at most
0.013 dB and the phase by at most 5.44°.  The reference is converged at the
0.05 S11 tolerance; the fine CSV is
`validation/reference/ems_strip2msl_5mm_fine.csv`.

## Sonnet Lite and HFSS line cross-checks (2026-12-13)

Sonnet Lite 17.56 (`em.exe`) was run on the stripline cross-section with
50 ohm ports (4.996541 mm long, 0.5 mm wide, 256 x 256 cells):

| cross-section | eps_eff | Z0 / ohm | S11 | S21 |
|---|---:|---:|---:|---:|
| symmetric 0.512 / 0.512 (MoM model) | 3.65891 | **51.95** | 0.0341 | 0.99942 |
| 0.512 / 0.512 + 0.750 air (like-for-like model) | 3.36765 | **63.56** | 0.2213 | 0.97520 |

The symmetric result matches the published reference and the MoM line data
(52.96 ohm, eps_eff 3.66) to 2 %.  The 63.56 ohm / 3.368 air-gap result belongs
to the **like-for-like** model `lfl_strip2msl.m`, not the published tutorial:
the tutorial's lower PEC is at -0.512 mm, so its `height=512` port matches its
line.  The lfl model's `AddStripLinePort(height=512)` launches the symmetric
mode while its line is the air-gap mode, which is why the lfl CSV is nearly
totally reflecting (`|S11| = 0.995`, `|S21| = 0.262` at 1 GHz) and is marked
unusable.

**HFSS cross-check.**  The 20 mm driven-modal line in `hfss_line2.py` includes
the `AirGap` box and the lower PEC at -1.262 mm, i.e. it is the **air-gap/lfl**
geometry, not the published tutorial.  It solves to S11 = 0.07, S21 = 1.00 at
10 GHz, phase +100 deg.  For eps_eff = 3.346 the 20 mm line phase is -439 deg
(wrap -79 deg), and +100 deg is that value after a 180 deg port-polarity flip;
for eps_eff = 3.66 it would be -459 deg (wrap -99 deg), which is not a 180 deg
flip of +100 deg.  The earlier "HFSS confirms the symmetric 3.66 mode" reading
is withdrawn: HFSS confirms the **air-gap** line, not the Gate 7 reference.
The Z0 report export is still open.

**CST 2021 cross-check (2026-12-13).**  Four 20 mm lines in CST 2021.5
(transient, waveguide ports on the full end faces, 0.5-10 GHz) resolve the
cross-section directly:

| cross-section | strip | `Z0` / ohm | `eps_eff` |
|---|---|---:|---:|
| symmetric, no air gap | PEC sheet | **52.28** | **3.6600** |
| air gap 0.750 mm, bottom PEC -1.262 | PEC sheet | **64.66** | **3.3461** |
| symmetric, no air gap | 50 um brick | 47.03 | 3.6600 |
| air gap 0.750 mm | 50 um brick | 58.84 | 3.3226 |

The symmetric PEC-sheet value 52.28 / 3.660 matches the published reference,
the openEMS port (52.03 / 3.66) and the MoM line (52.95 / 3.66).  The air-gap
value 64.66 / 3.346 matches Sonnet's 63.56 / 3.368 and the lfl model.  The
finite strip thickness lowers Z0 by 6-10 % but leaves eps_eff unchanged.
This confirms both modes and, importantly, that the Gate 7 reference is the
symmetric one; the air-gap result is the separate like-for-like model.
S-parameters, port modes, projects and build scripts:
`validation/gate7/cst/`.

An openEMS rerun of the lfl model with `AddStripLinePort(height=1262 um)` is
nearly totally reflecting (`|S11| = 0.991`, `|S21| = 0.318` at 1 GHz; 0.992 /
0.322 at 5 GHz): setting the height to the full strip-to-bottom-PEC distance
does not make the port mode match the layered substrate+air cross-section,
because the port fills the height with the substrate dielectric.  A layered
port or a different excitation is needed.  CSV/script:
`validation/gate7/cst/openems_lfl_h1262.csv`.

**CST full transition (2026-12-13).**  The CST line tools were extended to the
full 5 mm stripline + via + 5 mm microstrip geometry (discrete ports at the
±5 mm reference planes, 10 um middle ground, PEC side walls at ±3 mm).
Against `ems_strip2msl_5mm.csv`:

| f/GHz | CST `|S11|` | ref `|S11|` | `dS11` | CST `|S21|` | `dS21`/dB |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.0226 | 0.0171 | +0.0055 | 0.9998 | +0.004 |
| 2 | 0.0411 | 0.0157 | +0.0254 | 0.9992 | -0.006 |
| 3 | 0.0525 | 0.0157 | +0.0368 | 0.9987 | -0.010 |
| 5 | 0.0546 | 0.0222 | +0.0324 | 0.9990 | -0.012 |
| 10 | 0.1600 | 0.0576 | +0.1024 | 0.9889 | -0.117 |

The CST transition passes the magnitude gate at **1-6 GHz** and fails only
the 8/10 GHz S11 (4 GHz 0.0561 / +0.0378; 6 GHz 0.0567 / +0.0304).  Ports are
50 ohm; the reference is line-referenced at 52.03 ohm, so a ~0.02 S11 offset
is expected and is inside the gate.  The
1 um-ground control passes 1-6 too but is worse at 8/10 (0.1177 / 0.1803), so
the 10 GHz point is not converged.  This is decisive: the reference is
physically achievable, and the MoM's 5 GHz 0.3414 is a **via/junction model
error**, not a reference error.  Details: `validation/gate7/cst/`.

**MoM return-path experiments (2026-12-13).**  On the 5 mm model at 5 GHz:
margin 8 / 12 / 16 / 20 gives 0.4287 / 0.3414 / 0.3239 / 0.3220 (S11) and
0.8934 / 0.9327 / 0.9399 / 0.9403 (S21); stitch step 2 with the surface via
gives 0.5523 / 0.8263; a four-filament volume via gives 0.3248 / 0.9375; the
node weld gives 0.7485 / 0.6352; a one-cell strip overlap past the via plane
gives 0.7519 / 0.6322 with the two-rooftop merge, 0.7433 / 0.6417 with the
shared-edge interior merge, and 0.7433 / 0.6417 with the split-edge
half-ramp variant.  The half-ramp difference is a charge mode that the EFIE
penalizes, so the rooftop topology still cannot represent the two-sided
via connection.  None closes the gap.  Denser stitching is also *worse*
(step 2/3 -> 0.3819/0.3599 against 0.3414), so the side-wall hypothesis is
excluded by direction as well as by size.  What remains is the **local port
pad at the reference plane**, to be removed with a Thru/Reflect/Line
calibration rather than another junction basis variant.

**Two-length line audit (2026-12-13).**  The pad fixture run at 4 mm and 8 mm
gives the model's own `eps_eff` from the phase difference (the pads cancel):

| f/GHz | sl `eps_eff` | msl `eps_eff` |
|---:|---:|---:|
| 1 | 4.009 | 3.834 |
| 2 | 4.069 | 3.856 |
| 3 | 4.128 | 3.880 |
| 5 | 4.333 | 4.332 |

The stripline should be 3.660 and the microstrip ~2.94, so the model lines are
**2-10 % slow** in `eps_eff`, and the apparent value **rises with frequency**.  A
rising `eps_eff` is not dielectric dispersion in a lossless stack; it is the
finite middle-ground patch (6 mm wide, no side walls, edge-stitched) acting as
part of the return path, whose inductive reactance grows with frequency.

**The line delay is a large part of the 44 deg phase gap, not a footnote.**
Converting both 5 mm sections at 5 GHz: stripline 4.333 against 3.660 gives
+5.1 deg, microstrip 4.332 against ~2.94 gives +11.3 deg, i.e. **~16 deg of the
44 deg**.  An earlier version of this section said 5-8 deg; that counted only the
stripline.  As a lumped series/shunt pair this is about **0.35 nH and
0.13 pF** — half of the -0.68 nH the junction de-embedding asks for.  The
de-embedding used the *nominal* line parameters (52.28 / 3.66 and 56.44 / 2.94),
so the line slowness lands in the "junction" residual by construction.

**Caveat on the 52.95 ohm / 3.66 figure.**  That pair comes from the plain-line
fixture over the *analytic PEC* of the layered Green, not from the Gate 7 stack.
In the Gate 7 stack the two-length audit gives `eps_eff` 4.0-4.3, so 52.95 / 3.66
must not be quoted as the Gate 7 line without that qualifier.

**Junction de-embedding, MoM vs CST (2026-12-13).**  Removing the same 5 mm
stripline + 5 mm microstrip from both the CST and the MoM S-matrices leaves the
junction's equivalent pi (`tools/compare_gate7_deembed.py`):

| source | `Zs` at 5 GHz | equivalent `L` | shunt `C` |
|---|---:|---:|---:|
| CST full transition | 0.66 + 31.4j ohm | **+0.32 nH** | **−0.25 pF** |
| MoM full transition | 0.66 + 31.4j ohm | **+1.00 nH** | **+0.56 pF** |
| CST, 1/2/3/5 GHz | +2.1…+10.0j | +0.34…+0.32 nH | −0.52…−0.25 pF |

The physical junction is inductive with a *negative* shunt capacitance (the
antipad removes ground).  The MoM has **+0.68 nH extra series L and +0.81 pF
extra shunt C** at the same time: a slow-wave junction, not a wrong barrel.

The magnitudes are the same order as the **local port pad** (pad + one-cell
gap + pad via), which sits exactly at the ±5 mm reference plane and is
therefore *inside* the measurement, whereas the openEMS and CST ports are
de-embedded launches.

**But the pad is excluded by direct measurement.**  The pad fixture on a
straight stripline (`line_with_local_pads(kind="sl")`) gives
`|S11| = 0.0045` at 1 GHz and `0.0246` at 5 GHz — that is the whole pad, on a
matched line, with the same pad geometry as the transition.  Against the
transition's 0.3414 at 5 GHz the pad can account for at most ~7 % of the
amplitude.  (The microstrip fixture's 0.1682 is a `Z0` mismatch against the
50 ohm reference, not a pad reflection.)  The pad de-embedding is also
ill-posed with two lengths: a shunt pad makes `C_fix` small, so
`sqrt(B_fix/C_fix)` returns 63/82 ohm against 52/56 and the pad solve has
residual 0.84 — those numbers are void.  **So the +0.68 nH / +0.81 pF sits in
the junction model itself, not in the launch.**

**Corner charge tested and excluded (2026-12-13).**  `tools/check_corner_charge.py`
reads the divergences of the merged junction column directly:

| term | msl corner | sl corner |
|---|---:|---:|
| horizontal ramp `1/cell` | −4000 1/m | +4000 1/m |
| vertical end ramp `1/h` | −2611 1/m | +2611 1/m |
| **sum** | **−6611 1/m** | **+6611 1/m** |
| charge energy vs a bare ramp | **×2.73** | **×2.73** |

The two carry the *same* sign, so the discrete current is not solenoidal at the
corner.  That looked like the defect, but flipping the relative sign
(`Z_SEGMENT_SIGN = -1`) makes the corner neutral (×0.12) and the transition
**worse**: **0.4189 / 0.8981** against 0.3414 / 0.9327.  The corner charge is
therefore *not* the Gate 7 cause; the switch and the tool are kept so the
comparison can be repeated.

**The line error does not converge away (2026-12-14).**  Step 2 of the external
review.  The reference line implies `eps_eff = 2.896`
(`validation/reference/ems_msl.csv`, phase slope over 20 mm).  The model's
microstrip, measured with the two-length method, gives:

| cell/mm | strip rows | ground patch | `eps_eff` (1 GHz) | vs 2.896 |
|---:|---:|---:|---:|---:|
| 0.25 | 2 | ±3 mm (margin 12) | **3.834** | +32 % |
| 0.25 | 2 | ±5 mm (margin 20) | 3.584 | +24 % |
| 0.25 | 2 | ±7 mm (margin 28) | **3.530** | +22 % |
| 0.25 | 2 | ±9 mm (margin 36) | 3.535 | +22 % |
| 0.25 | 2 | ±10 mm (margin 40) | 3.545 | +22 % |
| 0.125 | 4 | ±5 mm (margin 40) | **3.835** | +32 % |

Two independent readings:

* **The ground patch matters, then saturates.**  Growing it from ±3 to ±7 mm
  removes a third of the error (3.83 → 3.53) and then stops.  The finite patch
  is real but it is not the whole cause.
* **Refinement does not help; it hurts.**  At the *same* 5 mm patch, halving
  the cell raises `eps_eff` from 3.584 to 3.835.  A discretisation error would
  fall.  So the residual **+22 % is a modelling error of the meshed ground**,
  not a mesh artefact.

**Correction (2026-12-14): the table above is provisional — and the corrected
value is worse.**  Two defects in the fixture were found after it was written:
`ncell` sets *both* the line length and the ground-patch length, and the cell
refinement compared margin 40 at 0.125 mm (5 mm patch) with margin 40 at
0.25 mm (10 mm patch).  With the patch now fixed at 9 mm for both line lengths
(`total_cells=36`), the microstrip gives **`eps_eff = 3.714` at 1 GHz — +28 %**
against 2.896, *higher* than the confounded 3.545.  The confound was biasing
the number downwards.

The quadrature is not the cause either.  With the patch left as it was, the
near-field order converges:

| `order` | 2 | 3 | 4 | 5 (default) |
|---|---:|---:|---:|---:|
| `eps_eff` | 1.42 | 3.15 | 3.44 | ~3.55 |

`order = 2` is simply too coarse for 0.25 mm cells against a 0.254 mm
substrate; from 3 upwards the value saturates, so the default 5 is adequate.

**Caveat that remains:** the fixed-patch design trades one confound for
another — a shorter line puts the pads further from the patch edge (2 mm
against 4 mm).  A definitive measurement needs *both* patches beyond the
saturation range (13 and 17 mm), which is a larger run.  What is already safe:
the error is real, it is not quadrature, and it is not the patch size alone.

**The definitive two-length run (2026-12-14, patches 13/17 mm, lines 12/16 mm,
order 5) fails its own exact-answer gate:** stripline **3.9306** against the
required 3.660 (+7.4 %), microstrip 3.2637.  A stripline fully embedded in
`eps_r = 3.66` cannot be denser than 3.66, so **the two-length extraction is
still miscalibrated and the microstrip number 3.2637 is void as well**.  The
direct current-profile measurement (`tools/check_stripline_mode.py`, Test 1 of
the review) gives 4.56 at ncell 40 — it fails the same gate, and further from
the material value.  Both methods are therefore unreliable for `eps_eff`; the
next step is the long-line direct run plus Test 2 (two analytic PEC planes).

Tighter stitching does not help either (stitch 4 → 2: 3.584 → 3.619 at 1 GHz,
3.770 → 3.937 at 5 GHz), so the plane is not merely under-tied — a rooftop
current sheet with edge stitching does not screen the 1.024 mm of dielectric
below it the way a PEC plane does.

Consequence: the Gate-7 model as published (margin 12) runs on a line that is
**+32 % in `eps_eff`**, i.e. the "-0.68 nH junction" of the de-embedding is
partly a line error carried into the junction by construction.  Even a
converged patch leaves +22 %, so de-embedding with *measured* line data
(step 4) removes only the part the model itself can see.

**Step 4 measured: the junction gap depends on the line assumption
(2026-12-14).**  De-embedding the same S-matrices with three line assumptions
(`tools/compare_gate7_deembed.py --sl-eps ... --msl-eps ...`), 5 GHz:

| line assumption | CST junction L | MoM junction L | gap |
|---|---:|---:|---:|
| nominal 3.66 / 2.94 (both) | 0.319 nH | 1.000 nH | **0.68 nH** |
| converged 3.93 / 3.55 (both) | 0.114 | 0.812 | **0.70 nH** |
| "measured" 4.00 / 4.29 | −0.061 | 0.616 | **0.68 nH** |

Two readings, and they matter:

* Applied to *both* solvers the assumption cancels: the gap is **0.68-0.70 nH**
  whatever the line numbers.  So the difference is not a de-embedding artefact
  of a shared assumption.
* Applied *per model* — CST with its own (nominal, correct) line and the MoM
  with its measured one — the MoM's junction falls from 1.00 to 0.81 and the gap
  becomes **~0.49 nH**.  The spread across defensible assumptions is
  **0.3-0.7 nH**.

Conclusion for the plan: the absolute junction reactance is *not* identifiable
while the line is 22 % wrong (CST's own junction swings from +0.32 to −0.06 nH
over the same assumptions).  The line must be fixed first; only then is the
junction question answerable.  The MoM-vs-CST gap is real but known only to
±0.2 nH.

**The microstrip cross-section is settled (2026-12-14).**  CST 2021.5 port mode
on the same cross-section (20 mm line, 0.5 mm strip, 0.254 mm substrate, PEC
bottom and side walls at ±3 mm; `validation/gate7/cst/projects/
microstrip_line.cst`):

| source | `eps_eff` | `Z0` |
|---|---:|---:|
| CST port mode (5.5 GHz) | **2.8498** | **52.90 Ω** |
| openEMS reference line (`ems_msl.csv`) | 2.896 | — |
| MoM, converged patch | **3.545** | 56.44 Ω (fixture) |

Two independent 3D solvers and a 2D port mode agree on 2.85-2.90; the MoM is
**+24 %** in `eps_eff` and **+6.8 %** in `Z0`.  The line error is therefore a
**MoM error, not a geometry question** — a cross-section has no box length to
argue about.  Numbers: `validation/gate7/cst/microstrip_mode.csv`.

**FFT against dense on a finite ground (2026-12-14).**  Step 1 of the external
review.  The pad fixture is the smallest structure with a *finite* middle
ground, a meshed patch, the pad vias and no signal via: 12 cells, 262 unknowns,
5 GHz.

| line | `|S_fft - S_dense|` max | phase | `|S21|` both | FFT | dense |
|---|---:|---:|---:|---:|---:|
| stripline | **1.35e-12** | 0.0000° | 0.996810 | 13.7 s | 109.3 s |
| microstrip | **1.00e-12** | 0.0000° | 0.999182 | 12.8 s | 101.9 s |

The two horizontal operators agree to machine precision, and the fixture
already contains vertical elements (the pad vias).  The same fixture at the
**Gate-7 extent** (20 cells, `margin = 12`, 1070 unknowns) still agrees:
**1.7e-13 / 8.3e-13** (stripline) and **1.2e-13 / 7.1e-13** (microstrip) at
1 / 5 GHz.

The **actual transition** settles it: antipad, signal via, stitching vias and
both strips, scaled to 4/6/8 cells per side so dense is affordable
(`tools/check_fft_dense_transition.py`):

| ports | unknowns | `|S_fft - S_dense|` max (4 / 6 / 8 cells) |
|---|---:|---|
| full width | 139 / 231 / 323 | **1.5e-15 / 3.1e-15 / 9.9e-15** |
| local pads | 133 / 225 / 317 | **1.7e-13 / 4.3e-15 / 1.2e-14** |

So the **~20 % recorded in ADR 0015 does not reproduce in the current code**
and is withdrawn as a statement about the operators.  Either the 2026-11-08
multi-plane rework removed it, or the original pair was not like-for-like: the
dense "probe" in that table used full-width ports with a non-passive
sigma 1.018, the FFT job used the local pads.  Dense remains unrunnable at full
size (O(N^3): ~16 h at 2133 unknowns) — a cost argument, not a correctness one.

Consequence for the plan: step 1 of the review is closed, and steps 2-4
(meshed ground, CST with MoM boundaries, de-embedding with measured line data)
are the live ones.

**Reference-impedance caveat.**  `calcPort(..., 'RefImpedance', 50)` leaves
`ZL_ref = 52.03`; the CSV `uf.ref/uf.inc` is line-referenced at 52.03 ohm,
not 50.  Renormalising the model to 52.03 gives 0.349 at 5 GHz against 0.341
at 50, so the 50-ohm choice is not the main error, but the reference
plane/impedance pair must still be fixed before the Gate 7 table is final.
Projects/logs: `validation/gate7/sonnet/`.

## Local-pad fixture (2026-12-13)

A straight line with a local pad at each end (`src/mom2d/pad_fixture.py`,
`tools/check_pad_fixture.py`) isolates the port pad.  The pad is a shunt
element; with the known line ABCD, `Y = (A-a)/b = (D-d)/b`:

| f/GHz | sl C_eq/pF | msl C_eq/pF | Y-check sl/msl |
|---:|---:|---:|---:|
| 1 | 0.108 | 0.105 | 0.9 % / 1.6 % |
| 2 | 0.109 | 0.107 | 0.9 % / 1.6 % |
| 3 | 0.110 | 0.109 | 1.1 % / 1.7 % |
| 5 | 0.114 | 0.119 | 1.8 % / 2.3 % |

The pad is a **shunt capacitance of ~0.11 pF**, not a series inductance.  At
5 GHz that is only j3.6 mS (~1.8 ohm shunt).  The AP 1 **0.5-0.9 nH is
therefore the via/junction/return path, not the local pad**.  TRL
port-de-embedding would remove only ~0.11 pF and cannot explain the Gate-7
phase/reflection error; the next target is the via/return model.

## Via barrel vs return loop (2026-12-13)

The field-based series impedance of the via chain under a constant current is
`Z_via = 1^T Z_vv 1` (`assemble_vertical`, same stack, `nseg=2`):

| f/GHz | Re Z_via / ohm | L_via / nH |
|---:|---:|---:|
| 1 | 0.004 | **0.134** |
| 5 | 0.092 | **0.138** |
| 10 | 0.328 | **0.110** |

The via barrel is only **~0.13 nH**.  The AP 1 series-L excess is 0.5-0.9 nH,
4-7x larger.  The excess is therefore the **return/junction loop** (middle
ground, antipad, stitching/side wall), not the via barrel.  This explains why
the via-body and surface-via variants (which change the barrel) did not fix
5 GHz, and why the local pad (0.11 pF) is irrelevant.

The openEMS reference uses **continuous PEC side walls** (`BC y=PEC`); the MoM
model approximates them with discrete edge-stitching vias.  Denser stitching
and a larger margin did not close the gap (see the CST full-transition
section), so the remaining difference is the **via-to-strip junction**, not
the side-wall density alone.

## Status

Gate 7 is **open**.  1 GHz passes with the thin-wire baseline; 2-10 GHz do not.

**Withdrawn on 2026-12-14 (see the line audit above).**  The claims that the
MoM line is "52.95 ohm / 3.66, matches the reference" and that "the remaining
0.5-0.9 nH is the via/port/return, not the line" are **withdrawn**.  They rested
on a line extraction whose values violate a hard physical bound: with every
dielectric at `eps_r = 3.66` and air above, a quasi-TEM mode cannot exceed
`eps_eff = 3.66`.  Measured were 3.93-4.33 (stripline) and 3.55-3.83
(microstrip).  The stripline is fully embedded and must return **exactly 3.66**,
so the method is miscalibrated by about +3.6 % in phase — a third of a degree
over 4 mm at 1 GHz, which the square in `eps ~ beta^2` turns into +7.4 %.
**Every `eps_eff` from the two-length fixture is void**, and so are the
conclusions drawn from it: the "line is 22-28 % too dense" figure, the
"meshed ground does not screen" explanation (that mechanism would *lower*
`eps_eff`, not raise it), and "refinement makes it worse".

**What is not affected**, because it is measured directly and not derived from
a line extraction:

* openEMS reference line: `eps_eff = 2.896` (phase slope over 20 mm).
* CST 2021.5 port mode on the same cross-section: `eps_eff = 2.8498`,
  `Z0 = 52.90 ohm` (`validation/gate7/cst/microstrip_mode.csv`).
* The MoM transition S-parameters themselves (5 GHz 0.3414 / 0.9327) and the
  CST full transition (0.0546 / 0.9990, gate passed 1-6 GHz).
* FFT against dense: 1e-15 on the transition, 1e-12 on the fixture.
* The junction de-embedding is *conditional*: the gap is 0.68-0.70 nH under a
  shared line assumption and ~0.49 nH per-model, i.e. known only to +-0.2 nH.

**Test 1 and Test 2 (2026-12-14): the core is sound, the meshed ground is
guilty.**  Both read the propagation constant **directly from the current
distribution** of a long line (`tools/check_stripline_mode.py`,
`tools/check_stripline_pec.py`), without pads in the extraction and without a
two-length difference.  The estimator is self-tested against a synthetic
profile to 1e-13.

| test | top boundary | `eps_eff` at 1 / 2 / 3 GHz | vs 3.66 |
|---|---|---|---|
| 2 | **analytic PEC** (`top="pec"`) | **3.6687 / 3.6686 / 3.6685** | **+0.24 %, flat** |
| 1 | meshed ground + stitches | 4.613 / 4.831 / 6.634 | +26 / +32 / +81 %, rising |

So the **core** — layered Green, rooftop basis, quadrature, FFT operator —
reproduces the exact answer 3.66 to 0.24 %, independent of frequency.  With the
**meshed** ground on top it breaks and the error grows with frequency.  This is
the branch the review predicted, and it retires every earlier line number: the
two-length fixture was measuring the meshed ground, not the line.

**Next** (`docs/Gate7_Befundpruefung_2026-12-14.odt`, tests 3 and 4): vary the
plane-spacing/cell ratio (0.5 / 1 / 2 / 4) and the quadrature order (6-8) to
separate the near-field integration from the vector-potential coupling, then
compare the static capacitance with the 2D cross-section
(`tools/cross_section_2d.py`, `tools/stripline_cross_section.py`).  The rise
with frequency suggests a term that grows with omega rather than a constant
quadrature bias, but that is a hypothesis until test 3 reports.

**Not the next step** (withdrawn): the via-to-strip contact model, the
charge-neutral corner basis, `junction_c_pf` and `via_link`.  They were all
evaluated against a line that is not established.

The physical reading of an `eps_eff` above the material value is **too much L
per length or too much C**.  From the fixture ratios (+24 % `eps_eff`,
+6.8 % `Z0`) and `eps ~ L C`, `Z0 ~ sqrt(L/C)`: **L/length +18.9 %,
C/length +4.3 %** — which points at the magnetic (vector-potential) coupling
between trace and meshed ground, the same term the transition's excess series
inductance would need.

**Not the next step** (withdrawn): the via-to-strip contact model, the
charge-neutral corner basis, `junction_c_pf` and `via_link`.  They were all
evaluated against a line that is not established.
