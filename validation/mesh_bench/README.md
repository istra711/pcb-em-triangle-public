# Meshing benchmark circuits

These small jobs compare the uniform, aggregated-subgrid and local-patch
options.  They are intentionally short enough to run as a matrix; they are not
production benchmark boards.

## Generate jobs

From the repository root:

```powershell
$env:PYTHONPATH='src'
python validation/mesh_bench/generate_jobs.py
```

This writes 15 jobs under `validation/mesh_bench/jobs/`.

## Circuits

| case | feature | ports |
|---|---|---:|
| `straight` | 20.32 mm × 2.54 mm line | 2 |
| `coupled` | two 2.54 mm traces, 2.54 mm gap | 4 |
| `step` | 2.54 → 1.27 mm width step | 2 |
| `stub` | open 1.27 mm × 5.08 mm stub | 2 |

Both cells divide the trace and spacing dimensions:

- **coarse:** 1.27 mm
- **fine:** 0.635 mm

Each case has:

- `*_coarse.json` — uniform coarse;
- `*_fine.json` — uniform fine reference;
- `*_fine_subgrid.json` — factor-2 aggregated basis on the fine grid;
- `*_fine_patch.json` — same, with a local fine patch around the feature
  (`coupled`, `step`, `stub` only).

## Run

```powershell
python validation/mesh_bench/run_bench.py --only straight
python validation/mesh_bench/run_bench.py --only coupled,step
python validation/mesh_bench/run_bench.py
```

Results are written to `results/summary.csv`.

The runner reports:

- wall time,
- solved unknowns,
- maximum residual,
- `max |ΔS|` against the fine-uniform reference,
- `ΔS11` in dB.

Interpretation:

- **coarse vs fine** measures the cost/accuracy of the ordinary mesh.
- **fine_subgrid vs fine** measures the current aggregated basis.
- **fine_patch vs fine_subgrid** isolates whether local patches help.
- A useful next meshing step must improve both `max |ΔS|` and wall time at a
  fixed fine reference; fewer unknowns alone are not enough.

The current subgrid path still builds the global fine raster and FFT table, so
it is expected to be slower than fine uniform even when it uses fewer
unknowns.  These circuits make that comparison explicit.

## Triangle backend

The same circuits exercise the unstructured RWG backend against the fine
raster.  The runner writes generated jobs, Touchstone files and a CSV under
`results/triangle/` (ignored by Git):

```powershell
$env:PYTHONPATH='src'
python validation/mesh_bench/triangle_bench.py --freqs 1e9
python validation/mesh_bench/triangle_bench.py --freqs 1e9 3e9 5e9 7e9 --edges-mm 0.635
```

It runs the fine uniform `*_fine.json` job as the reference, generates triangle
variants at the requested `triangle_max_edge_mm` values, and reports per
frequency:

- `max |dS|` and the maximum phase error against the raster reference,
- `max |dS|` against the finest triangle level,
- unknowns, triangles, assembly time, residual and column power.

The default edge sizes are `1.27`, `0.8975` and `0.635 mm`; the default
frequency is 1 GHz.  Use the full frequency list explicitly because every
triangle frequency point rebuilds and densely assembles the matrix.

### H-refinement at 1 GHz

Measured with the corrected structured cell count; `max |dS|` is against the
0.635 mm fine raster reference in `results/<case>/fine.s2p`.

| case | edge/mm | unknowns | triangles | assembly | max \|dS\| |
|---|---:|---:|---:|---:|---:|
| straight | 1.270 | 82 | 64 | 2.5 s | 1.3270e-2 |
| straight | 0.8975 | 187 | 138 | 4.5 s | 4.7117e-3 |
| straight | 0.635 | 356 | 256 | 7.5 s | 4.3427e-3 |
| coupled | 1.270 | 164 | 128 | 3.4 s | 1.3500e-2 |
| coupled | 0.8975 | 374 | 276 | 7.1 s | 4.7616e-3 |
| coupled | 0.635 | 712 | 512 | 13.7 s | 4.3670e-3 |
| step | 1.270 | 87 | 68 | 2.4 s | 1.8184e-3 |
| step | 0.8975 | 156 | 119 | 3.3 s | 6.0405e-3 |
| step | 0.635 | 367 | 265 | 6.3 s | 1.5303e-2 |
| stub | 1.270 | 160 | 119 | 2.9 s | 4.2255e-3 |
| stub | 0.8975 | 218 | 163 | 3.6 s | 6.1092e-3 |
| stub | 0.635 | 532 | 379 | 8.3 s | 1.3090e-2 |

The 2026-12-04 regression re-ran these points after the vectorized assembly,
analytic self-pair extraction and order-6 validation: assembly is roughly
3.7–5.1× faster and every `max |dS|` stays within 0.7 % of the pre-speedup
value.  Order 6 is now the default; order 8 remains available for the
stricter reference path (`triangle_duffy_order: 8`).

Straight and coupled converge monotonically.  Step and stub move *away* from
the 0.635 mm raster as the triangle mesh refines, which looked like a failure
until a finer raster was used: at 1 GHz the 0.635 mm triangle result agrees with
a 0.3175 mm FFT raster to `1.78e-3` (step) and `1.80e-3` (stub), while the
0.635 mm raster differs by `1.46e-2` and `1.19e-2`.  The original fine raster
is therefore the under-resolved side for the re-entrant step/stub corners, not
the triangle mesh.  The straight case also agrees with the 0.3175 mm raster to
`7.3e-3`; at 1 GHz all measured differences stay below the `0.02` target.

### Frequency matrix at 0.635 mm

`triangle_max_edge_mm = 0.635`, `max |dS|` against the 0.635 mm raster for the
four frequencies:

| case | 1 GHz | 3 GHz | 5 GHz | 7 GHz | assembly |
|---|---:|---:|---:|---:|---:|
| straight | 4.31e-3 | 1.35e-2 | 2.17e-2 | 2.89e-2 | 26.7 s |
| coupled | 4.34e-3 | 1.34e-2 | 2.17e-2 | 2.89e-2 | 72.4 s |
| step | 1.53e-2 | 1.59e-2 | 1.88e-2 | 2.34e-2 | 26.9 s |
| stub | 1.31e-2 | 9.83e-3 | 1.69e-2 | 3.36e-2 | 46.6 s |

The growth with frequency is mostly a **port-reference delay**, not
dispersion.  Fitting the straight/coupled `S21` phase error over 1/3/5/7 GHz
gives `0.724 ps` / `0.727 ps` (about 0.12 mm); the residual after removing that
delay is below `0.022 deg`.  Removing it from the transmission entries reduces
the maximum complex error to `0.0098` (straight) and `0.0090` (coupled).

The same calibration is available in the solver as a per-port one-way delay,
applied as `S' = D S D`:

```powershell
python validation/mesh_bench/triangle_bench.py --freqs 1e9 3e9 5e9 7e9 --edges-mm 0.635 --port-delay-ps 0.362 --out results/triangle_cal
```

With `0.362 ps` per port the matrix against the 0.635 mm raster becomes:

| case | 1 GHz | 3 GHz | 5 GHz | 7 GHz |
|---|---:|---:|---:|---:|
| straight | 3.43e-3 | 1.53e-3 | 9.22e-4 | 4.34e-3 |
| coupled | 3.46e-3 | 1.56e-3 | 1.65e-3 | 4.22e-3 |
| step | 1.55e-2 | 1.44e-2 | 1.61e-2 | 1.07e-2 |
| stub | 1.31e-2 | 8.58e-3 | 6.55e-3 | 1.07e-2 |

All calibrated entries are below `1.7e-2`.  This is a reference-plane
de-embedding, not a change to the physical mesh; the value depends on the mesh
and port chain, so recalibrate after changing `triangle_max_edge_mm`.

A 0.3175 mm raster confirms the same picture: the straight error at 3/5/7 GHz
is `7.25e-3`, `1.38e-2`, `1.62e-2`, and the step error is `5.18e-3`, `8.95e-3`,
`1.16e-2`.  The stub at 7 GHz is near a resonance and remains the hardest case;
the finer-raster check is `2.55e-2` there, so it is reported separately rather
than hidden by the 0.02 target.  A one-off `h = 0.45 mm` triangle run changes the
stub result by `3.2e-2` against `h = 0.635 mm` and by `5.8e-2` against the
0.3175 mm raster, while the port chain grows from five to six half-RWG edges.
That resonance is therefore **not converged** at the available dense mesh
sizes; it needs both port-reference calibration and a finer/ACA-backed model.

### Dense assembly and ACA scaling

`triangle_hmatrix_bench.py` uses a 0.5 mm microstrip line with a 0.25 mm target
edge (about 20 unknowns per mm of length).  Dense is now faster than ACA at
every measured size; the H path remains a memory option.

| N | dense assembly | dense solve | ACA assembly | ACA GMRES | ACA iterations | ACA block storage | total ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1002 | 15.2 s | 0.25 s | 59.2 s | 0.92 s | 163 | 311832 | 0.31x |
| 2002 | 45.3 s | 0.72 s | 187.1 s | 3.24 s | 276 | 727597 | 0.18x |
| 4002 | 142.8 s | 2.69 s | 434.9 s | 51.1 s | 1912 | 1638520 | 0.10x |

“total ratio” includes the O(N) permutation index added to `BlockSystem`;
without it the H block ratios would be the same to three digits.  The
2062-unknown 5 GHz filter builds in `56.9 s` (down from `385.7 s` with the
per-pair Python loop); the benchmark matrix stays within 0.7 % of the
documented `max |dS|`.  Dense remains the default;
the H path needs a scalable preconditioner or H-LU before it can compete on
speed.
An `h = 0.45 mm` straight check changes only `3.6e-3` against `h = 0.635 mm`
(and `1.51e-2` against the 0.3175 mm raster), so the far-from-resonance spatial
convergence is solid; the stub resonance is the exception.

### 45-degree jog

`triangle_bend45.py` builds a uniform-width 0.5 mm microstrip that jogs 0.5 mm
upwards through a mitered 45-degree segment.  The polygon is generated from a
buffered centreline; the triangle mesh conforms to the 45-degree edge exactly.
The reference is a 0.1 mm raster of the same polygon:

```powershell
python validation/mesh_bench/triangle_bend45.py
```

Measured at 1/3 GHz:

| edge/mm | unknowns | triangles | max dS vs raster | S21 only | triangle self-delta |
|---|---:|---:|---:|---:|---:|
| 0.20 | 263 | 195 | 6.97e-2 | 4.9e-3 | - |
| 0.15 | 398 | 291 | 7.12e-2 | 4.9e-3 | 1.8e-3 |

The raw `max |dS|` is dominated by `S11`: the 45-degree jog has a very small
reflection, and the 0.1 mm raster's staircase gives a different reflection
phase.  The triangle meshes themselves converge to `5.6e-4 / 1.8e-3`
(0.2 vs 0.15 mm at 1/3 GHz), and `S21` agrees with the raster to `4.9e-3`.
The 0.1 mm raster is therefore the limiting reference for the reflection, not
the conformal triangle edge.

### Open-stub notch filter

`triangle_filter.py` treats the existing `stub` circuit as a one-section
open-stub notch filter.  It compares a 0.635 mm triangle mesh at 1/3/5/7 GHz
with a 0.3175 mm raster and adds an 0.45 mm mesh at 7 GHz:

```powershell
python validation/mesh_bench/triangle_filter.py
```

| edge/mm | freq/GHz | unknowns | max dS raw | max dS with 0.362 ps/port |
|---|---:|---:|---:|---:|
| 0.635 | 1 | 532 | 1.80e-3 | 2.72e-3 |
| 0.635 | 3 | 532 | 5.65e-3 | 7.65e-3 |
| 0.635 | 5 | 532 | 1.14e-2 | 8.53e-3 |
| 0.635 | 7 | 532 | 2.55e-2 | 1.51e-2 |
| 0.45 | 7 | 884 | 5.77e-2 | 3.84e-2 |

The filter passes the comparison away from the stub resonance: at 1/3/5 GHz
the 0.635 mm mesh is within `1.14e-2` raw against the 0.3175 mm raster, and
port calibration brings 5 GHz down to `8.5e-3`.  At 7 GHz the 0.45 mm mesh
moves *away* from the raster (`5.77e-2` raw), so that resonance is not
converged at the available dense mesh sizes.  This is the known stub
limitation, not a hidden pass; it needs a finer reference and/or ACA-backed
mesh.

### Coupled-line bandpass

`triangle_coupled_filter.py` is a real coupled-line bandpass section: two
2.54 mm wide, 10.16 mm long traces with a 1.27 mm gap, port 1 at the left end
of the lower trace and port 2 at the right end of the upper trace; the other
ends are open.  The raster reference is 0.3175 mm:

```powershell
python validation/mesh_bench/triangle_coupled_filter.py
```

| edge/mm | freq/GHz | unknowns | max dS raw | max dS with 0.362 ps/port |
|---|---:|---:|---:|---:|
| 0.635 | 1 | 352 | 5.17e-3 | 9.65e-3 |
| 0.635 | 3 | 352 | 2.82e-3 | 1.23e-2 |
| 0.635 | 5 | 352 | 2.25e-2 | 9.45e-3 |
| 0.635 | 7 | 352 | 2.45e-2 | 1.88e-2 |
| 0.45 | 5 | 782 | 1.60e-2 | 3.82e-3 |

The raster response has `|S21| = 0.072 / 0.221 / 0.402 / 0.324` at
1/3/5/7 GHz, i.e. a bandpass maximum at 5 GHz.  At 5 GHz the 0.45 mm
triangle mesh improves the raw error from `2.25e-2` to `1.60e-2` and the
calibrated error to `3.82e-3`, so this coupled-line case shows useful
h-convergence.  It is a topology/validation geometry, not an optimised filter
design.

### Two-pole three-line coupled filter

`triangle_coupled_multisection.py` is the multi-section follow-up: three
2.54 mm wide, 15.875 mm long traces with two 0.635 mm gaps.  Port 1 is the left
end of the lower trace, port 2 the right end of the upper trace; the other four
ends are open.  The 0.3175 mm raster gives `|S21| = 0.0415 / 0.1935 / 0.5665 /
0.0439` and `|S11| = 0.9804 / 0.9435 / 0.3979 / 0.9198` at 1/3/5/7 GHz.  A
0.635 mm raster control at 5 GHz gives `|S21| = 0.5580`, and a 0.2117 mm raster
(exact `5.715/27` mm) gives `|S21| = 0.5693` / `|S11| = 0.3936`, so the
reference peak is not a fine-grid artifact:

```powershell
python validation/mesh_bench/triangle_coupled_multisection.py
python validation/mesh_bench/triangle_coupled_multisection_fine.py
python validation/mesh_bench/triangle_coupled_multisection_refine.py
python validation/mesh_bench/triangle_coupled_multisection_sweep.py
python validation/mesh_bench/triangle_coupled_multisection_raster_check.py
```

| edge/mm | freq/GHz | unknowns | max dS raw | max dS with 0.362 ps/port |
|---|---:|---:|---:|---:|
| 0.635 | 1 | 821 | 6.10e-3 | 1.06e-2 |
| 0.635 | 3 | 821 | 2.50e-2 | 1.22e-2 |
| 0.635 | 5 | 821 | 2.68e-1 | 2.57e-1 |
| 0.635 | 7 | 821 | 2.65e-2 | 2.90e-3 |
| 0.45 | 5 | 1830 | 1.85e-1 | 1.74e-1 |
| 0.3175 | 5 | 3442 | 1.50e-1 | 1.38e-1 |
| 0.2117 | 5 | 7863 | 1.05e-1 | 9.36e-2 |

The 0.2117 mm row is against the 0.2117 mm raster; all other rows use the
0.3175 mm raster.  Against the 0.3175 mm raster the 0.2117 mm mesh gives
`1.10e-1` raw / `9.77e-2` calibrated.

Away from the passband the 0.635 mm mesh is good: 1/3/7 GHz stay within
`6.1e-3 / 2.5e-2 / 2.6e-2` raw.  At 5 GHz the peak is not converged.  The mesh
series is monotone (`|S21| = 0.476 / 0.521 / 0.537 / 0.552` for
0.635/0.45/0.3175/0.2117 against the fine raster's `0.5693`), and the fine
0.2117 mm run (5400 triangles, 5781.6 s assembly) improves the raw error from
`1.50e-1` to `1.05e-1` and the calibrated error from `1.38e-1` to `9.36e-2`.
That is a real improvement (1.43x for a 1.5x finer edge, roughly first order),
but still far from the `1e-2` target and with a 3.0 % amplitude gap.

The cause is a small downward resonance shift: the 0.635 mm triangle peak sits
between 4.9 and 5.0 GHz (`|S21| = 0.502` at 4.9) while the raster peak is at
5.0 GHz.  The `S21` phase at 5 GHz is `-6.25°` for 0.2117 mm against `+4.30°`
for the fine raster; the phase zero moves from about 5.01 GHz (raster) to
4.96 GHz (0.635 mm), 4.98 GHz (0.3175 mm) and about 4.99 GHz (0.2117 mm).  A
sharp resonance turns that sub-percent electrical-length error into a large
per-frequency `S` difference.  The raster controls (`0.5580` and `0.5693`)
rule out an unstable reference, so this is a triangle-side convergence limit,
not a hidden pass.

#### Graded local refinement

`triangle_coupled_multisection_graded.py` keeps the 0.635 mm interior but adds
0.15 mm bands at the open ends (0.4 mm wide) and the gap edges (0.3 mm wide).
It has 2062 unknowns / 1440 triangles, longest edge `0.794` mm, minimum angle
`13.4°`, and assembles in 493.9 s.  It gives `|S21| = 0.5638`,
`|S11| = 0.3849`, raw `6.15e-2` / calibrated `5.57e-2` against the 0.2117 mm
raster (`6.75e-2` / `5.70e-2` against 0.3175).  That is 1.7x lower calibrated
error than the 7863-unknown global 0.2117 mm mesh at 3.8x fewer unknowns and
11.7x less assembly time.  The local refinement confirms that most of the
sharp-resonance error sits at the open ends and gap edges.  A second variant
with a 0.45 mm interior (3111 unknowns, 1008.3 s) gives raw `6.57e-2` /
calibrated `5.92e-2`, slightly worse than the 0.635 mm interior, so the residual
is not interior resolution.  A smoothstep transition variant (0.6 mm ramp,
2774 unknowns, 909.6 s) is much worse: raw `1.50e-1` / calibrated `1.38e-1`.
The larger anisotropic transition cells lose accuracy, so the abrupt
fine/coarse jump is retained.  The residual is therefore not transition
smoothing either; it is a port/open-end effect.  The remaining `5.6e-2` is a
~6-7° phase gap (`S21` `-1.89°` vs `+4.30°`); a port/open-end correction is the
next tuning step.

The dense global prototype is at its practical limit: another global 1.5x
refinement would cost many hours and ~18k unknowns.  The graded local mesh is
much cheaper and more accurate, but the passband is still not at the `1e-2`
target.  The filter itself is length-tuned, not a Chebyshev synthesis; its
matched `|S11|` is still `0.398`.

### Port and open-end calibration

`triangle_port_calibration.py` compares a straight 2.54 mm line with the same
graded mesh and line ports against a 0.3175 mm raster.  The raw `max |dS|` is
`5.65e-3 / 7.03e-3 / 8.70e-3 / 9.77e-3` at 1/3/5/7 GHz, and the `0.362 ps`
delay makes it worse (`5.67e-3 / 8.43e-3 / 1.27e-2 / 2.06e-2`), so the port
reference plane is already right.  Fitting a shunt capacitance or a series
inductance gives nonphysical/large values (`-472 fF` / `-0.472 nH`), poor line
residuals (`0.055-0.76`) and a worse filter (`0.159-0.627` vs `5.57e-2` raw).
The port is not the residual.

#### Open-end length correction

`triangle_open_end_calibration.py` uses a one-port, open-ended 2.54 mm line
with the same graded mesh.  Raw `max |dS11|` is `1.20e-2 / 6.28e-3 / 2.25e-2 /
2.36e-2` at 1/3/5/7 GHz; with `0.362 ps` it is `7.53e-3 / 6.86e-3 / 1.52e-3 /
5.66e-3`.  The raw `S11` phase-slope difference is `0.0373` mm; after the
`0.362 ps` port delay the residual is `-0.0211` mm.  That is the effective
open-end length scale.

`triangle_coupled_multisection_graded.py --open-delta-mm` shortens every open
end of the filter.  The raw delta overshoots; `0.0214` mm gives:

| filter | `S11` | `S21` | raw vs 0.3175 | raw vs fine | cal vs fine |
|---|---|---:|---:|---:|---:|
| uncorrected | 0.3849∠−10.39° | 0.5638∠−1.89° | 6.75e-2 | 6.15e-2 | 5.57e-2 |
| δ=0.0373 | 0.4192∠−22.70° | 0.5633∠+8.89° | 4.45e-2 | 4.67e-2 | 5.85e-2 |
| **δ=0.0214** | **0.3985∠−18.12°** | **0.5657∠+4.42°** | **6.31e-3** | **8.07e-3** | 1.45e-2 |
| fine raster | 0.3936∠−17.19° | 0.5693∠+4.30° | — | — | — |

The raw S-matrix is now below the `1e-2` target against both rasters (`8.07e-3`
vs the fine raster, `6.31e-3` vs 0.3175).  The `0.362 ps` calibrated error is
`1.45e-2`: after the geometry correction the phase delay is no longer the right
knob, and the raw S is the physical result.  The shortening is calibrated on a
separate line and has only been checked on this filter; validate it on another
geometry before treating it as a general rule or a solver option.

### Gmsh meshes for U-shaped and circular copper

`triangle_gmsh_shapes.py` exercises the optional Gmsh backend on shapes the
structured mesher cannot handle: a U-shaped conductor, a 64-gon circle, a ring
with a hole and a local `RefineBox`:

```powershell
python validation/mesh_bench/triangle_gmsh_shapes.py
```

| shape | triangles | area ratio | min angle | max edge | chains |
|---|---:|---:|---:|---:|---:|
| U (uniform 0.5 mm) | 540 | 1.000000 | 40.96° | 0.604 mm | 1 |
| circle (64-gon) | 1158 | 1.000000 | 24.33° | 0.685 mm | 1 |
| ring with hole | 806 | 1.000000 | 42.20° | 0.642 mm | 2 |
| U + inner-corner Box | 802 | 1.000000 | 32.52° | 0.608 mm | 1 |

The Box (0.15 mm target, 0.5 mm transition) keeps the refined edges below
`0.207` mm while the far background still reaches `0.597` mm.  In a job this is
`solver.triangle_mesher = "gmsh"` plus a `solver.triangle_refine` list; Gmsh is
optional and the default `"auto"` mesher is unchanged.

## First matrix result

Measured on the development machine, one worker, 1 GHz.  `max |ΔS|` and
`ΔS11` are against the fine-uniform reference; lower is better.

| case | variant | unknowns | time | max \|ΔS\| | ΔS11 |
|---|---|---:|---:|---:|---:|
| straight | coarse | 50 | 6.82 s | 0.0201 | +2.78 dB |
| straight | fine | 228 | 14.27 s | 0 | 0 |
| straight | fine subgrid | 172 | 14.45 s | 0.0381 | +4.35 dB |
| coupled | coarse | 100 | 9.94 s | 0.0204 | +2.92 dB |
| coupled | fine | 456 | 34.42 s | 0 | 0 |
| coupled | fine subgrid | 344 | 40.57 s | 0.0382 | +4.50 dB |
| coupled | fine patch | 376 | 38.46 s | 0.0276 | +3.35 dB |
| step | coarse | 33 | 6.47 s | 0.0136 | +0.51 dB |
| step | fine | 162 | 11.90 s | 0 | 0 |
| step | fine subgrid | 122 | 11.94 s | 0.0335 | +1.15 dB |
| step | fine patch | 132 | 12.09 s | 0.0269 | +0.90 dB |
| stub | coarse | 54 | 7.75 s | 0.0212 | +13.55 dB |
| stub | fine | 252 | 18.98 s | 0 | 0 |
| stub | fine subgrid | 188 | 19.00 s | 0.0376 | +18.93 dB |
| stub | fine patch | 212 | 18.98 s | 0.0266 | +14.42 dB |

Conclusion from this matrix: the coarse uniform mesh is faster but can be
badly wrong on a local stub; the current aggregated/local-patch basis reduces
unknowns but does not reduce wall time because it still uses the global fine
raster and FFT table.  A local-patch basis alone is not enough; the next useful
investment is a true local operator (Schur/local FFT/NUFFT/H-matrix), or a
validated coarse-mesh model for the specific structure.

## Local-patch cascade experiment

`local_patch_hybrid.py` is the first local-patch feasibility attempt.  It
splits the open-stub line into:

```text
coarse line segment | fine stub patch | coarse line segment
```

and cascades the three 2-port S-matrices:

```powershell
python validation/mesh_bench/local_patch_hybrid.py
```

Measured result:

| variant | time | S11 | max \|ΔS\| vs fine |
|---|---:|---:|---:|
| coarse uniform | 4.38 s | -34.24 dB | 0.0212 |
| fine uniform | 15.77 s | -47.80 dB | 0 |
| coarse/fine cascade | 12.58 s | -22.24 dB | 0.0751 |

The cascade is faster than fine uniform but **not accurate**.  The likely
cause is the artificial port/reference-plane discontinuity at every segment
interface.  A valid local-patch method therefore needs a true Schur/interface
formulation, not S-matrix cascading of independently solved segments.

A control run with **all three pieces at the fine cell** also failed
(S11 -20.81 dB, `max |dS| = 0.0889` versus fine uniform -47.80 dB).  The
failure is therefore not merely a coarse/fine impedance mismatch; the segment
port discontinuity itself makes S cascading invalid.

## Dense Schur validation

`local_patch_schur.py` checks the Schur algebra on the physical stub model:

```text
unknowns total=252, patch=157
full dense solve   1.282 s
Schur solve        1.667 s
max |dS|           6.52e-15
```

The Schur result is exact to machine precision, but slower because the
background is still a full dense matrix.  This is the accuracy oracle for the
next step; it is not yet a speed improvement.

## Scope

These are rectangular, planar, line-port circuits.  They do not test vias,
lumped components, finite ground planes or curved geometry.  The reference is
the uniform fine run in this matrix, not an external measurement.
