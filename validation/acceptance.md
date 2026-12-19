# Acceptance gates

A phase is done when its gate passes, not when the code runs. Gates accumulate.

## Status update 2026-12-15 (Phase 0 after ADR 0016, Phase 1 Gate 5)

- **Release v0.1.7 (2026-12-19):** Windows GUI EXE **98.4 MB** (103,220,454
  bytes), SHA-256
  `9ecf6233561d4238904bbb46c29ab801a0c770e471088fd1480ea2d0c7c39a5f`, with
  the GUI for via weld (`auto`/`neutral`/`legacy`) and far-field export
  (Run outputs, log summary with validation warning, tooltips/F1/formats
  updated, docs/gui.md and docs/testing.md).  Real-GUI automation **72/72
  checks PASS**; `tests/test_gui_state.py` **26 passed** (4 new).  Frozen-EXE
  smoke: version 0.1.7, `run --check` 0, via stub balance 0.9951 / 0.9993
  validated, via link 0.9890 vs TL 0.9884, line ports refused.  Full suite
  **765 passed in 37:26** (Windows); private CI on `303a86d`/`3f767d1`
  **success** (Ubuntu 755 passed, 10 skipped gmsh-only); public
  `public-export-check` on `074bf0a` **success**.
- **Release v0.1.6 (2026-12-19):** Windows GUI EXE **98.4 MB** (103,213,426
  bytes), SHA-256
  `90de3ef9fc28754c864a31342ca9661eb47ed2e0a8102819ecee82e1466283fa`, with
  neutral via welds, far-field export, tree/loop node welds and the
  `via_surface` deprecation.  Frozen-EXE smoke: version 0.1.6; `run --check`
  exit 0; air via stub `--currents --far-field` exit 0, balance 0.9951 /
  0.9993 validated, `weld_charge_max` 0; via link 1 GHz 0.9890 / -22.61 deg
  vs TL 0.9884 / -23.14 deg; line-port far field refused.  Full suite 761
  passed (Windows); private CI on `02e42f7` **success** (Ubuntu 751 passed,
  10 skipped gmsh-only, 17:34); public `public-export-check` on `f3fcccc`
  **success**.
- **Tree/loop with node welds; subgrid fallback removed (2026-12-19):**
  exact pivot of node welds (`_pivot_node_columns`); tent vs tree/loop
  `max |dS|` <= 3.7e-12 (FFT) / 1e-13 (dense) on the neutral interior weld
  and on the formerly refused two-row legacy node.  `auto` falls back to the
  legacy weld only per via without copper on both sides of an edge.  Full
  suite **761 passed in 36:53**.
- **Signal-via link vs transmission-line model (2026-12-19):**
  `tools/check_via_link_tl.py`, `validation/gate5/via_link_tl.json`.  6 mm
  link (microstrip -> via through antipad -> stripline with a 4.75 mm open
  stub), default neutral weld: `|S21|` 0.9890 / 0.8868 / 0.6565 vs ABCD model
  0.9884 / 0.8859 / 0.6518 at 1 / 3 / 5 GHz, phase within 0.5 / 1.5 / 3.9 deg:
  **PASS**.  Legacy weld and legacy + `via_surface` fail by 0.26-0.88 in
  magnitude or 37-102 deg in phase.  `solver.via_surface` is deprecated
  (legacy weld only).  The 2026-12-11 section below ("The static layered
  excess solves the high-frequency activity", 6 mm link 0.984 / 0.992 "series
  via essentially ideal") is **withdrawn** as a statement about the via: it
  ignored the 4.75 mm stub and was the compensation of the legacy weld.
- **Neutral interior via welds (2026-12-18, default `solver.via_weld =
  "auto"`):** split-edge half-ramps with `neutral_weight`, plus the
  `assembly.unknown_mask` terminal-support fix.  Air via stub interior via:
  `P_rad/P_accepted` **0.9951 / 0.9993 / 0.9997** PASS, mirror **2.2e-14**
  PASS (`tools/check_far_field_export.py`, 8/8 gates).  Signal via to inner
  strip, 1 GHz: `|S21|` **0.9997** (legacy 0.19); one-layer `copper_z` vs
  two-layer 3.7e-4.  Grounding via in a line: `|S21|` **0.054** vs analytic
  shunt ~0.07 (legacy 0.999).  Open: `via_surface` (calibrated on the legacy
  weld) re-evaluation; subgrid and tree/loop keep the legacy weld.  Full
  suite **758 passed in 34:35**.
- **Job-path neutral via welds (2026-12-18):** the far-field energy balance
  exposed that `job.build` did not apply ADR 0016 (`weld.neutral_weight`).
  Strip-end vias are now welded neutrally: air via stub left end = right end
  (`Zin` rel. diff **3.0e-13**, was 7 %), `P_rad/P_accepted`
  **0.9951 / 0.9991 / 0.9979** at 2 / 4 / 6 GHz (`exact` gate, 5 %) PASS.
  Interior vias (full-rooftop welds, `|q| = 1`) remain open, balance
  0.663 / 0.683 / 0.643, reported as `weld_charge_max = 1`.  Full suite
  **753 passed in 31:22**; `tests/test_far_field_export.py` **13 passed**.
- **Far-field export from jobs (2026-12-18):** `run --far-field` writes
  `mom2d.farfield.v1` (pattern at 1 m, `P_rad`, `P_accepted`, `balance`,
  directivity) at solve time; vertical via currents via the new
  `postprocess.vertical_far_field`.  Gates (`tools/check_far_field_export.py`,
  `validation/gate6/far_field_export.json`): solved delta-gap dipole far-field
  power vs MoM `0.5 Re(V I*)` **0.9942-1.0000** (free space, air over PEC at
  `lambda/4`, `lambda/2`; tol 1 %) PASS; vertical tents vs image theory
  **4.6e-12** PASS; slab-field D-continuity **7.1e-15** PASS; `line` ports
  refused PASS.  **Open (diagnostic, not gated):** via-fed air stub
  `P_rad/P_accepted` **0.663 / 0.683 / 0.643** at 2/4/6 GHz, refinement
  independent (nseg 2/4/8, `n_z` 21, cell 0.25 mm: 0.683-0.712); far field
  agrees with the analytic monopole (1.20 vs 1.12 ohm), the port reads
  `Re Zin` 1.81 ohm.  Thin-wire monopole kernel 0.89/0.96 of the short-monopole
  value and `Z_SEGMENT_SIGN = -1` (0.65-0.68) rule out the vertical kernel and
  the corner charge.  Details: `docs/notes/far-field-export.md`.  Tests:
  `tests/test_far_field_export.py` **11 passed**; regression 66 + 37 passed.
- **Release v0.1.5 (2026-12-15):** Windows GUI EXE rebuilt at **98.4 MB**
  (103,186,114 bytes), SHA-256
  `1095cbf31aa57acc4f83391400468b8d2540ffb250e6b376904d90364d83a683`,
  including the GUI speed presets and parallel terminal-thread cap on top of
  the v0.1.4 features (Tree/Loop job basis, layered far-field, Currents tab).
  Frozen-EXE smoke: version 0.1.5; `run --check` exit 0; 2-eps via solve with
  `--currents` exit 0, residual **9.66e-10**, reciprocity **2.73e-11**, column
  power **0.999993**, currents NPZ available and valid (shape
  `(1, 2, 1, 6, 12)`, finite, peak `|J| = 12.712 A/m`, via peak
  `0.002463 A`). Public export replaces v0.1.4 with v0.1.5; private CI on
  `d85094d` **success** in 13:29, public export check on `c04f317`
  **success** in 11 s.
- **GUI speed presets and parallel terminal-thread cap (2026-12-15):**
  parallel frequency pools automatically cap each worker to
  `terminal_workers = 1` (sequential runs keep 8); report and worker-plan log
  show the effective value.  Solver panel adds **Fast tol (1e-6)** preset
  (opt-in; default remains `1e-9`) and a `preconditioner` selector (`off`
  default, `schwarz` opt-in for single-plane planar irregular blocks).  Tested
  with targeted GUI-state and parallel-sweep checks **24 passed**.
- **GitHub Actions CI (2026-12-15):** private `tests.yml` now installs `pytest`
  and runs the full suite on Ubuntu/Python 3.11/NumPy 2.4: **730 passed,
  10 skipped** (gmsh-only) in **17:46** on `c1f7ad2`.  Fixes: NumPy 2.4
  `np.trapezoid`/`np.trapz` compatibility in `postprocess` and far-field tools;
  scale-aware FFT dense symmetry tolerance (old absolute `1e-15` below Linux
  BLAS rounding).  Public export workflow replaced by `public-export-check`
  (README/release-EXE SHA-256/no `src/`): **success**.
- **Release v0.1.4 (2026-12-15):** Windows GUI EXE rebuilt at **98.4 MB**
  (103,183,767 bytes), SHA-256
  `93397e1addd450e36f15f317dbd8aecaf7f9c80d912a26ad2a17e1bda2eeecb1`,
  including Tree/Loop job basis, layered far-field and surface-current maps /
  GUI Currents tab. Frozen-EXE smoke: version 0.1.4; `run --check` exit 0;
  2-eps via solve with `--currents` residual **9.66e-10**, reciprocity
  **2.73e-11**, column power **0.999993**, currents NPZ available and valid.
  Public export replaces v0.1.3 with v0.1.4.
- **Full suite after surface-current maps and GUI Currents tab:** **740 passed
  in 30:57** (`pytest -q`, 2026-12-15; 731 before the surface-current maps).
- **Surface-current maps and GUI Currents tab (2026-12-15):**
  `surface_current_density` returns complex cell-centred `Jx`/`Jy` (A/m) on the
  raster rooftop grid; `mom2d.cli run --currents` saves every solved frequency/
  excitation/copper layer and vertical via currents as `mom2d.currents.v1` NPZ
  plus report metadata.  `plot_surface_current` / `tools/plot_current_map.py`
  and the GUI **Currents** tab render dB-re-max, linear and phase maps with
  copper outline, ports, via markers and real-current arrows, and export
  PNG/PDF and CSV (with companion via CSV).  Tests `tests/test_current_map.py`
  (9 tests) and targeted GUI/CLI/state/sweep/postprocess (**71 passed**),
  job/subgrid/via-surface (**53 passed**), manual small GUI child-process
  Run/load (~5.8 s).  Scope: raster rooftop backend, non-aggregate blocks,
  explicit sweeps; triangle backend, series internal-port solves and adaptive
  sweeps are recorded unavailable rather than approximated.
- **Full suite after tree/loop job wiring and layered far-field:** **731 passed
  in 31:07** (`pytest -q`, 2026-12-15; 722 before the tree/loop job wiring and
  layered far-field additions).
- **Layered far-field (2026-12-15):** `far_field` / `radiated_power` accept
  `green=LayeredGreen` or `stackup=...` for top-interface (`layer 0, z=0`)
  horizontal currents, applying the TE/TM reflection factors `1 + R` from the
  stack input admittance.  Validation (`tests/test_postprocess.py` 7 tests,
  `tools/check_far_field_layered.py`, `validation/gate6/far_field_layered.json`):
  open homogeneous air matches free space to **3.6e-16**; PEC image at
  `lambda/4` / `lambda/2` pattern rel diff **1.5e-15 / 3.0e-15**, power ratio
  `2.303966` / `1.924018` vs analytic quadrature `2.303963` / `1.924010`
  (+1.5e-6 / +4.2e-6); grounded RO4350B slab (1.6 mm, `eps_r=4.4`, 2 GHz)
  broadside `E/E_free` matches analytic `1+R` to **2.8e-17**.  Scope:
  buried-layer sources raise `NotImplementedError`; layered `radiated_power`
  is space-wave power in the open top half-space (guided surface-wave power
  not included); full-sphere with non-PEC bottom is refused.
- **Full suite after free-space far-field:** **722 passed in 29:20**
  (`pytest -q`, 2026-12-15).
- **Full suite after ADR 0014 implementation:** **719 passed in 28:09**
  (`pytest -q`).
- **Full suite after Gate 4/6 changes:** **714 passed in 28:15** (`pytest -q`);
  the Gate-4/6 smoke checks were repeated green (see `docs/changelog.md`).
- **Full suite after ADR 0016 changes (earlier):** **702 passed in 26:32** (`pytest -q`).
- **Re-evaluation of the ADR 0016 consequences (manual checks):**
  - **Unaffected** (no via welds, or the right-end matched-line weld is already
    neutral: terminal `q=+1` with chain top `q=-1`):
    `check_two_planes.py` (PASS; reciprocity 8.07e-12, mutual decays 0.4 -> 0.8 mm),
    `check_aperture.py` (PASS; Babinet product 0.2500, resonance 0.470 lambda),
    `check_aperture_layered.py` (PASS),
    `check_multilayer.py` (NEXT -67.65/-67.59 dB, FEXT -68.71/-67.93 dB,
    reciprocity 2.52e-8, residual 7.49e-10),
    `check_msl_reference.py --freqs 1e9` (PASS; |S11| 0.0047 vs 0.0299,
    |S21| 1.0031 vs 1.0004, dS21 +0.023 dB).
  - **Re-measured with charge-neutral welds:**
    `check_ground_via.py` (default neutral, stitching on boundary ramps):
    X = **+28.076** (antipad) / **+26.958** (solid) / **+30.827** (no pour) ohm
    at 5 GHz; antipad effect 1.118 ohm, pour effect 2.751 ohm; PASS.  The old
    +31.001 / +29.985 / +30.827 ohm (1.016 / 0.175 ohm) values are superseded.
    `check_pad_fixture.py`: the old pad fixture (full-rooftop pad vias) is
    withdrawn (ADR 0016: floating 0.11 pF capacitor, ~1 % port current).  The
    neutral fixture (`--legacy-welds` reproduces the old path) gives at 5 GHz:
    sl |S11| 0.1486 / |S21| 0.9885, ImY +0.137 mS; msl |S11| 0.1588 /
    |S21| 0.9861, ImY -1.304 mS.  The Y extraction still uses nominal line
    constants (Ycheck 9-33 %); it is a port-return fixture, not a calibrated
    pad C/L result.
- **Gate 7 raw data:** `tools/check_gate7_waves_table.py` and
  `tests/test_gate7_waves_data.py` reconstruct the published Gate 7 table from
  `validation/gate7/waves/*.json` and the openEMS reference (all 8 points PASS;
  phase agrees to 0.1 deg rounding; see `validation/gate7/waves/README.md`).
- **Gate 4 closure (2026-12-15):** mask-aware overlapping Schwarz RAS
  (`src/mom2d/schwarz.py`, `solver.preconditioner="schwarz"`) on the irregular
  stub-notch benchmark (3496 unknowns, 1 GHz): plain GMRES did not converge in
  600 iterations (residual 0.148) -> **39 iterations** to 1e-6 (residual
  8.02e-7), **>= 15.4x fewer iterations**, PASS; full-plane circulant and
  near-field band remain rejected negative results.  See Gate 4 and
  `validation/gate4/schwarz_benchmark.json`.
- **ADR 0014 closure (2026-12-15):** per-layer full-stack vertical tables
  (`LayeredGreen.prepare_vertical`: same-layer and cross-layer `-r_tm` `GAzz`,
  scalar `u/v` `Gq`, cross pair scaled by `eps_src/eps_top`) plus the
  charge-normalised tree/loop basis (`vertical.tree_loop_basis`).  Gate 1
  condition ratio 3.41e4 -> 15 with same-layer L 0.292610 nH unchanged; Gate 2
  2-eps via L 0.295007-0.296979 nH across `n_z=10/18/26`, `nseg=2/4/8`
  (spread 0.70 %, worst error 4.71 % vs 0.2836 nH analytic); Gate 3 2-eps S
  reciprocity 2.73e-11, column power 0.999993; Gate 4 NEXT/FEXT unchanged
  (-67.65/-67.59, -68.71/-67.93 dB).  Robustness matrix
  (`tools/check_multidielectric_robustness.py`, `validation/adr0014/robustness.json`):
  equal-eps thickness splits identical (L 0.29560/0.29584 nH), unequal 2-layer
  L 0.312347 nH, 3-layer L 0.279376 nH, signal via to inner layer reciprocity
  1.64e-7, column power 1.000008 - PASS.  Raw data
  `validation/adr0014/multidielectric_via.json`.
- **Tree/loop vertical basis wired through the job solver (2026-12-15):**
  `solver.vertical_basis="tree_loop"` (default `"tent"`, scale
  `solver.tree_loop_scale=30`) applies `T_new = T_old @ R` on the reduced
  one-to-one vertical columns in `via_assembly.assemble_block`, covering dense
  `z` and FFT `transform`, weld/cross/port readout and `via_surface`; node
  merges (one vertical welded to several horizontal unknowns) are refused.
  Dense S max |diff| **6.109e-15** (rel 6.118e-15), FFT **1.532e-11**
  (rel 1.535e-11, residual 3.99e-10) on the two-epsilon via job; vertical `vv`
  block condition **7.782e3 -> 8.484**, reduced mixed-block condition
  **2.992e4 -> 1.298e7** at scale 30 (reported, not gated; tree scaling also
  scales the welded horizontal node current).  Tool:
  `tools/check_tree_loop_job.py`; raw data
  `validation/adr0014/tree_loop_job.json`; tests
  `tests/test_tree_loop_job.py` (5 tests) plus targeted via/FFT regression
  **52 passed in 6:46**.  Gate: PASS for S-invariance and vertical-block
  conditioning.

## Gate 0 — Contracts

**Status: PASS** — 23 tests in `tests/test_contracts.py`.

| Check | Threshold |
|---|---|
| Import has no side effects | < 1 s |
| Unit suite | all pass |
| Deferred stubs name their phase | 100% |
| Units are SI | 100% |

## Gate 1 — Discretisation

**Status: PASS** — 24 tests in `tests/test_geometry.py`.

| Check | Threshold | Measured |
|---|---|---|
| Rasteriser area error, 10 random rects | < 1% | 0.6% |
| Thin-feature rejection, 0.4-cell trace | raises | pass |
| Unknown count vs rooftop enumeration | exact | exact |
| Divergence closure on a closed patch | 0 to 1e-14 | pass |

## Gate 2 — Free-space full wave

**Status: PASS** — 9 tests in `tests/test_phase2.py`.

Scope correction: microstrip-Z0 and open-stub need a port spanning the strip
width. A delta-gap spans one cell, so it cannot terminate a line mode (measured
`|S21|` ~1e-8 on a 4-cell-wide line). Those two checks moved to Gate 5; dipole
resonance replaces them, because a point feed does validate a thin radiator.

| Check | Threshold | Measured |
|---|---|---|
| Sommerfeld identity, 3 radii | < 1e-6 | 1.4e-9 |
| Quadrature convergence | < 1e-3 | 2.6e-4 |
| Dense Z reciprocity | < 1e-10 | 1.4e-15 |
| Short dipole reactance | Im Z < 0 | -7.7 kohm |
| Dipole resonance | 0.45-0.50 lambda | 0.469 lambda |
| Radiation resistance | 45-110 ohm | ~73 ohm |

## Gate 3 — Layered Green's function

**Status: PASS on the kernel; complex images dropped** — 9 tests in `tests/test_phase3.py`.

| Check | Threshold | Measured |
|---|---|---|
| Matched stack vs `FreeSpaceGreen` | < 1e-12 | < 1e-12 |
| Air over PEC vs image formula | < 1e-12 | 1e-16 |
| Spatial kernel vs analytic image | < 1e-5 | 3e-6 |
| TM0 pole vs transcendental root | < 1e-6 | < 1e-6 |
| 25 um layer stability | finite | pass |
| Layer-split invariance | < 1e-10 | pass |

Complex images were dropped: `spatial()` costs ~4000 spectral evaluations per
point, so a dense layered assembly is minutes for a 12-unknown patch, while the
FFT path consumes `spectral()` directly. A GPOF fit would be a stage no
production path exercises.

**Validation boundary:** the eps_r > 1 TM/TE mixture is confirmed only through
the TM0 pole and the matched / air-over-PEC limits. No external field reference
for a general stackup yet; FR-4 results are plausible, not certified.

## Gate 4 — FFT acceleration

**Status: PASS (2026-12-15)** — 6 tests in `tests/test_phase4.py`, 5 in
`tests/test_schwarz.py`; benchmark data in
`validation/gate4/schwarz_benchmark.json`.

| Check | Threshold | Measured |
|---|---|---|
| FFT matvec vs dense | < 1e-9 | 8e-16 |
| Diagonal vs dense | — | 6e-16 |
| Padding invariance (circular embedding) | stable | 1e-12 |
| Scalability, one matvec | < 2 s | 12 ms at ~20k unknowns |
| Krylov convergence | < 1e-4 in < 300 iters | converges |
| **Preconditioner benefit** | **>= 2x fewer iterations** | **>= 15.4x fewer (capped)**: irregular stub-notch benchmark, 3496 unknowns, 1 GHz: plain GMRES not converged at 600 iters (residual 0.148, 47.66 s) vs Schwarz RAS 39 iters to 1e-6 (residual 8.02e-7, 3.23 s), 18 patches, build 1.20 s — **PASS** (`tools/check_gate4_preconditioner.py`) |

**Preconditioner resolution (2026-12-15).**  The earlier acceptance text listed
a circulant preconditioner as the untried candidate; the performance report had
already measured the full-plane circulant inverse from the FFT symbol and
rejected it (`validation/mesh_bench/circulant_probe.py`: **1153 → 1265**
iterations, 9.2 → 12.5 s on the 25 mm line, 0.1 mm cells).  The reason is now
explicit in the gate: the metal mask occupies only a few rows of the padded
FFT grid, so `R T^-1 R^T` does not approximate the masked inverse
`(R T R^T)^-1`.  The near-field band also remains rejected (negative result
below).  The gate is closed with a **mask-aware overlapping Schwarz RAS**
preconditioner (`src/mom2d/schwarz.py`, `SchwarzPreconditioner`):

* Partition the actual metal mask into 48-cell spatial tiles with 10-cell
  overlap (adaptive recursion if a patch would exceed 1200 unknowns).  Each
  patch matrix is the exact principal submatrix of the single-plane masked
  Toeplitz operator, assembled vectorised from the offset tables and LU-factored
  once; additive Schwarz with restricted (RAS) weights writes each unknown's
  correction back only from its core tile.
* **Benchmark geometry:** 40 mm x 0.4 mm microstrip with a 10 mm open stub at
  x = 15 mm (irregular mask), 0.1 mm cells, 0.8 mm substrate, `eps_r = 4.4`,
  1 GHz, grid 440 x 201, **N = 3496**, deterministic complex RHS (seed 3),
  GMRES restart 200, tol 1e-6, maxiter 600.
  - none: 600 iterations (capped, **not converged**), residual **1.48e-1**,
    47.66 s.
  - Schwarz RAS: **39 iterations**, residual **8.02e-7**, 3.23 s; 18 patches
    (sizes 122..578), build 1.20 s; tables 19.54 s, matvec 79.1 ms.
  - Iteration reduction **>= 15.4x** (plain did not converge within the 600
    cap; any converged plain solve needs > 600 iterations), PASS.  Full JSON:
    `validation/gate4/schwarz_benchmark.json`.
* **Integration and tests:** `FFTPortSolver` / `fft_solver(schwarz_precond=True)`
  and job option `solver.preconditioner = "schwarz"` (keys `schwarz_tile`,
  `schwarz_overlap`, `schwarz_max_patch`).  On the planar port fixture
  (113 unknowns, irregular stub) this reduces **86 → 16** GMRES iterations and
  matches the dense S-matrix to **3e-11**.  `tests/test_schwarz.py` covers the
  exact single-patch inverse, multi-plane refusal, planar terminal-strip
  inverse, port-solve iteration reduction/S agreement, and the job option.
  Scope: single-plane planar blocks (no vertical vias / welded merges);
  multi-plane or via blocks keep the near preconditioner or dense fallback, and
  an unsupported Schwarz request raises rather than silently degrading.

**Historical negative result — multi-plane near-field matrix (2026-12-12).**
`near_field_matrix` supports the `(z_i, z_j)` layer pairs (`layer_z` argument),
and `solver.preconditioner = "near"` builds the sparse
`T^H D [[A_near, cross^T], [cross, vv]] D T` and uses it in GMRES.  It is
consistent (the 0.5 mm transition gives the same S at residual 9.5e-10), but it
is **worse per iteration**: 268 → 384 on that job.  On the 30 mm reference
geometry at 5 GHz the residual at the 2000-iteration cap improves from 2.2e-4
to 4.3e-5, but the convergence rate is still far from 1e-9 (1298 s).  On the
irregular stub layout it diverged (2000 iterations, residual 1.6e-1..4.3).  The
near preconditioner stays off by default; Gate 4 is closed by the mask-aware
Schwarz path above for planar blocks.

## Gate 5 — Ports and S-parameters

**Status: PASS (2026-12-15; multi-dielectric vias implemented per ADR 0014)** —
9 tests in `tests/test_phase5.py`, the line-port tests in
`tests/test_line_port.py`, the via-launched two-port in
`tests/test_via_sparams.py` (6 tests), and the multi-dielectric tests in
`tests/test_plane_range.py` / `tests/test_multidielectric_via.py`.
Multi-dielectric vias use the per-layer full-stack vertical tables added on
2026-12-15 (Gate 1–4 results below and in ADR 0014).

| Check | Threshold | Result |
|---|---|---|
| Full-width port spans the strip | 4 of 4 rooftops | pass |
| Touchstone round trip (RI, column-major) | bit-identical | pass to 1e-11 |
| Passivity, lossless structure | <= 1.02 | pass |
| Port-level reciprocity | < 1e-9 | < 1e-9 in `tests/test_line_port.py`; **8.9e-16** on the neutral local-pad transition (2026-12-15); the old 2.4 % was the short-open Z0 extraction and is withdrawn |
| **Microstrip Z0** | < 2% | **+1.2 %** at 8 cells/height with the transverse profile free (96.54 vs 95.4 ohm); +1.8 % on the converged 4/8 mm slope — passes, with 0.2 points of room; see the 2026-10-30 entry |
| **Two-port S** (via launch) | see below | passivity 0.9998, reciprocity 7e-9, delay slope 0.99 of `-beta` |
| **Open stub resonance** | < 1% | **PASS** -- job line port, 44.5 mm at 1 GHz: 0.99864 vs 1.00073 GHz (**-0.21 %**); 15 mm reactance -95.666 vs -95.989 ohm (-0.34 %), open-end extension +0.042 mm; `tools/check_open_stub.py`, 2026-11-07 |
| **Multi-dielectric via** | ADR 0014 gates 1–4 | **PASS** (2026-12-15): tree/loop `cond` 2.48e4 -> 75 and ratio 3.41e4 -> 15 with same-layer L unchanged; 2-eps via L 0.295007–0.296979 nH vs 0.2836 analytic (spread 0.70 %, worst 4.71 %); 2-eps S reciprocity 2.73e-11, column power 0.999993; two-material board NEXT/FEXT unchanged; robustness matrix (unequal/3-layer/inner via) PASS |

**Phase 1 update (2026-12-15).**  Charge-neutral local pad ports are now
implemented (`mom2d.pad_fixture.line_with_local_pads(neutral_welds=True)` and
`transition_ground_plane(neutral_welds=True, local_msl_port=True,
local_sl_port=True)`): pad vias land on boundary ramps of the middle ground
plane instead of full rooftops, and per-row pad vias tie the pad to the plane.
On the 4+4-cell 1 GHz fixture the local-pad transition gives |S11| **0.0232**,
|S21| **0.9997**, reciprocity **8.9e-16** and power **0.99992**
(`tests/test_neutral_weld.py`).  The local ground aperture port is therefore
represented.  The old `check_pad_fixture` Y values (0.105-0.119 pF) are
withdrawn: the old pad carried ~1 % of the port current (ADR 0016).  The
multi-dielectric via (ADR 0014) was the only deferred vertical feature at the
time of that Phase 1 update; it is now implemented and measured in the
2026-12-15 ADR 0014 closure above.

### The 3-D line Z0 is +0.6 %, and the plain-line Gate 7 passes (2026-12-12)

The matched-load two-port puts **one resistor on every strip row**, so its
effective shunt load is `R_row / nrows`.  `tools/check_msl_reference.py` swept
`R_row` around `Z0` instead of `nrows * Z0`; a 2- or 4-row line then looked
like a 100-170 ohm line whose reflection minimum was outside the sweep.  With
the sweep scaled, the 0.5 mm line on 0.254 mm RO4350B gives:

| cell / mm | rows | `R_row` opt / ohm | effective `Z0` / ohm | vs Hammerstad 53.62 | `|S11|` | `|S21|` |
|---|---:|---:|---:|---:|---:|---:|
| 0.5 | 1 | 56.97 | 56.97 | +6.2 % | 0.0047 | 1.0031 |
| 0.25 | 2 | 112.88 | 56.44 | +5.3 % | 0.0041 | 1.0036 |
| **0.125** | **4** | **215.83** | **53.96** | **+0.6 %** | **0.0082** | **1.0015** |

At 0.125 mm / 4 rows the line is **53.96 ohm (+0.6 %)**; the 0.25 mm / 2-row
mesh is the under-resolved transverse profile (56.44, +5.3 %).  The plain-line
Gate 7 comparison against `ems_msl.csv` at 1 GHz is then
**`|S11| = 0.0082` vs 0.0299 (`|dS11| = 0.0217 < 0.05`)** and
**`|S21| = 1.0015` vs 1.0004 (`|dS21| = 0.010 dB < 0.5 dB`) -- PASS**.  The
phase is documented separately: the model's port planes are the line ends,
the reference planes are 5 mm in from them, so `arg S21 = -30.7 deg` against
the reference's -40.8 deg is a reference-plane statement, not a phase error in
the line.

**Multi-dielectric vias: DEFERRED (ADR 0014, 2026-11-06).**  The horizontal
stack supports any number of materials; the vertical path does not.  A via
outside layer 0 is refused, not approximated.  The cross-layer `az` kernel is
reciprocal (1.0) and homogeneous-split (6.6e-16), and the scalar kernel matches
the absolute half-space closed form (1.0), but the vertical mixed-potential
matrix is ill-conditioned: electric diagonal ~ -3500 against magnetic ~ +0.1,
net +1.3.  Across an eps jump the cancellation fails (2-eps via: -29.6 / -9.4 /
-445 / -1260 nH for nseg=4/nz=6, nseg=4/nz=12, nseg=8, nseg=16), and a
static-image split of the charge does not move it.  The fix is a charge-neutral
vertical basis, not a kernel sign or quadrature.  The restore point is
`baseline-single-eps` at `7ef28be`.  *(Superseded 2026-12-15: per-layer
full-stack tables and the tree/loop basis pass gates 1–4; see the ADR 0014
closure above.)*


**The `Z0` row was re-measured on 2026-11-02 and the retraction around it is
withdrawn.** `tools/check_microstrip_z0.py` had been claiming that the 96.5 ohm
row was "not reproducible" and that the 3.3 % residual did not refine. Both
statements were made under `--uniform`, the default before 2026-10-30, which
cannot let charge concentrate at the strip edges. Re-run with the variational
profile at a fixed 0.4 mm width:

| cells across | rows | `C'/Ham` | `Z0` | vs Hammerstad |
|---|---|---|---|---|
| 1 | 1 | 0.948 | 98.64 | +3.4 % |
| 2 | 2 | 0.949 | 98.61 | +3.4 % |
| 4 | 4 | 0.971 | **96.54** | **+1.2 %** |

An even row count cannot test the profile: for a symmetric strip it is
constrained to `[a, a]`, which *is* uniform, hence the 0.07 % move at 2 rows.
The first genuine freedom is 4 rows (`[a, b, b, a]`), and it halves the error.
The 2-D FD cross-section settles that the gap is real and is transverse
resolution: `C' = 60.88 pF/m` at 60 cells across against Hammerstad 61.13
(−0.40 %) and the model's 59.32 at 4 rows (−2.9 %).

**Two earlier explanations in this file are retracted.** I first blamed the
*orientation* of the feed (a planar series gap being wrong for a microstrip),
then a failure to launch a travelling wave. Direct measurement refutes both.

**What the measurements show** (12x4 cells, 2 cells above PEC, 2 GHz):

| Measurement | Value | Interpretation |
|---|---|---|
| current per column, x = 0 -> 11 mm | 1.50 -> 0.12 A/m | flows the full length, decays smoothly |
| Z11 | -j666 ohm | open-circuit input of an open-ended line |
| \|S11\| | 1.000 | a 50 ohm source sees a capacitor |
| \|S21\| | 0.012 | correct for a 0.07-wavelength open stub |

An 11 mm open-ended line at 2 GHz *is* a capacitor. Near-total reflection is the
right answer, not a defect. The feed works.

**The one real defect found and fixed:** the port `direction` sign flipped the
current but not the voltage, making the impedance matrix antisymmetric
(Z12 = -54j, Z21 = +54j), which is impossible for a reciprocal network. Both
ports now use direction = +1, giving Z12 = Z21.

**What Gate 5 still needs**, none of it mysterious:

1. A port plane that is a real cut in the metal. Today the metal is continuous,
   so a port is a measurement plane, not a discontinuity: neither a matched
   termination nor a short can be represented.
2. A line of at least a quarter wavelength, so Z0 = sqrt(Z11^2 - Z12^2) is not a
   difference of two nearly equal large numbers.
3. A mesh near the 20 cells per substrate height the Z0 criterion assumes. The
   current tests run at 2, which is an order of magnitude too coarse.
4. A 50 ohm termination. Without lumped resistors this needs a resistor sheet or
   an absorbing boundary, neither of which exists.

Gate 5 stays OPEN. It is blocked on missing physics, not on a bug: a microstrip
port is a vertical current through the substrate (strip on one side, the
dedicated ground layer on the other), and this solver has no vertical direction.
`GAzz` and `GAzx` return `NaN` (they used to be a copy of the TE value and a
zero), and `assemble_dense` evaluates the kernel with source and observer in the
same plane. `spectral()`, however, now handles **any two planes inside layer 0**:
the four-image transfer passes its reduction, reciprocity and image-theory gates
at ~1e-15 (see the ADR). See `docs/adr/0002-vertical-ports.md` for the plan.

**Two-port S-parameters, 2026-10-28 — measured and gated.**

`src/mom2d/via_sparams.py` builds a 1-cell-wide line with a via at each end, drives
each port's delta gap (1 V) with the other gap shorted (a 0 V gap *is* the shorted
contact), and reads both port currents. `tests/test_via_sparams.py` (6 tests,
50 s); `tools/check_via_line_sparams.py` prints the sweep.

| Check | Threshold | Measured |
|---|---|---|
| Reciprocity `Y12 == Y21` (two *different* solves) | 1e-6 | 7e-9 |
| Passivity `abs(S11)^2 + abs(S21)^2` | <= 1 | 0.9998 |
| Through limit, 1 cell: `S21` real part | > 0.9 | +0.96 |
| Transmission `abs(S21)` | > 0.9 | 0.986 .. 0.990 |
| Return loss `abs(S11)` | < 0.25 | 0.169 .. 0.139 |
| Return loss does not grow with length | < +0.02 | -0.030 |
| Delay slope `d(arg S21)/dL` over `-beta` | 0.90 .. 1.05 | 0.969 (4 mm), 0.991 (10 mm) |

    ncell   L/mm   |S11|   |S21|   argS21    pass    slope/-beta
    1       0.4    0.169   0.986   -0.232    0.9998  --
    5       2.0    0.159   0.987   -0.263    0.9998  0.83
    10      4.0    0.156   0.988   -0.334    0.9998  0.97
    25     10.0    0.139   0.990   -0.552    0.9998  0.99

The delay is read as a *slope*, not an absolute phase: the reference plane sits at
the via feet, so a constant `-0.23 rad` offset remains at 1 GHz and cancels in the
difference. Short lines are dominated by the fixed via reactance, which is why the
slope is only meaningful from ~10 cells.

**Three conventions were wrong on the way, each caught by a check rather than by
argument:**

1. `z_to_s(inv(Y))` is invalid for this DUT: the ports are in series through the
   strip, so `Y` is singular and no Z-matrix exists. `inv` of a nearly-singular
   matrix produced a large Z whose S was accidentally bounded, which is why it
   looked plausible (passivity 0.9998) while putting a pi on `S21`.
2. The `Y -> S` identity that *is* valid for any `Y` -- `(I - Z0 Y)(I + Z0 Y)^-1`
   -- gives `Z_s/(2 Z0 + Z_s)` and `2 Z0/(2 Z0 + Z_s)` exactly for the series
   case (checked by algebra). Fixing this alone left the pi.
3. The pi was a **port polarity**: the raw `Y` had `Y11 == Y12`, where any series
   DUT requires `Y11 == -Y12`. It was already reciprocal, so the only diagonal
   transform that restores the structure without breaking reciprocity is
   `diag(1, -1)`. The through limit pins the choice: one cell must read `S21 ~ +1`,
   and it does.

Also established, and worth keeping: a series `Z_ref` added to a port's matrix
diagonal *does* act (`I1` goes from `-j0.1006` to `0.0108+0.0034j`), but the port's
own diagonal is charge-dominated (`~-j895` ohm at 1 GHz), which makes the
perturbation easy to misread as a no-op.

Still open in Gate 5 at this point: the open-stub resonance, which needs a
termination the solver does not have. (Closed 2026-11-07 through the job line
port; see the open-end section at the end of this file.)

**The remaining launch error is the port itself (2026-10-28).** `|S11|` is
0.14-0.17, about 8x the 0.019 the via inductance alone predicts. Measured with
`tools/check_port_reflection.py`, 10 cells at `Z0` = Hammerstad:

| | 0.5 GHz | 1 GHz | 2 GHz |
|---|---|---|---|
| `abs(S11)` | 0.080 | 0.156 | 0.281 |
| `Im Z_in` [ohm] | -14.7 | -25.6 | -32.9 |
| `C_eff` [pF] | 0.54 | 0.53 | 0.51 |
| `abs(S11)` / via-only | 8.6 | 8.4 | 7.5 |

`Im Z_in` is *negative* at every frequency and `C_eff` is constant to 6 %, so the
excess is a **shunt capacitance of ~0.53 pF at each port** -- not the via's
inductance (0.28 nH per post), and 7x the via's geometric side capacitance
(~0.07 pF). The line itself only carries 0.12 pF over 4 mm.

The discriminator that matters is refinement. Segmenting the via more finely
*increases* `C_eff` instead of converging it:

| `nseg` | 6 | 8 | 12 | 16 |
|---|---|---|---|---|
| `C_eff` [pF] | 0.475 | 0.539 | 0.603 | 0.617 |

+30 % across the sweep. A physical capacitance converges; this does not. It is the
same defect the project already rejected in `ModalPort` -- a cell-localised source
whose charge singularity sharpens under refinement -- now appearing in the delta
gap at the via foot. So the error is **not** in the via, the junction or the line:
it is the port model. The fix is a real gap of **fixed** physical height, whose
capacitance is finite and convergent, with only the mesh refined around it -- the
rule that was already written down when `ModalPort` was abandoned.

`tools/check_port_reflection.py` fails today by design (it requires `C_eff`
constant in frequency, converged in `nseg`, *and* independent of the gap height).

### The finite gap was tried, and it is not enough (2026-10-29)

`via_sparams.via_line_two_port(gap_m=...)` now spreads the drive over the last
`gap_m` of the via -- the fix this section predicted would work -- with the port
current taken as the reaction-consistent `b^T x`. `gap_m = 0` reproduces the delta
gap *exactly* (S11 = -0.045041-0.149500j, S21 = 0.933131-0.323616j), so the old
behaviour is a regression case rather than a fork.

It halves the excess and then stops:

| | delta gap | finite gap 0.2 mm |
|---|---|---|
| `abs(S11)` at 1 GHz | 0.156 | **0.076** |
| `C_eff` | 0.53 pF | **0.26 pF** |
| drift, `nseg` 8 -> 32 | +30 % (6 -> 16) | **+39 %** |
| depends on the drive geometry | -- | **yes, 136 % over `h_g` = 0.05..0.4 mm** |

| `gap`/mm | 0.05 | 0.10 | 0.20 | 0.40 |
|---|---|---|---|---|
| `C_eff`/pF | 0.893 | 0.481 | 0.358 | 0.229 |

So the **prediction in the previous paragraph is retracted**: a fixed-height
electric gap does *not* remove the divergent capacitance. The reasons are now
measured, not guessed:

1. The impressed field *steps* at the gap edge, and that step is a charge
   singularity, so the capacitance still grows with refinement (+39 % over
   `nseg` 8 -> 32).
2. A gap of height `h_g` is itself a lumped capacitance `~ K/h_g` (measured
   `K ~ 0.07 pF mm`), so the answer depends on an arbitrary modelling parameter
   and cannot be converged to.

The cure has to be a source that charges nothing: the **magnetic frill** of the
coax aperture, whose field is divergence-free in the aperture plane. That is a
design of its own (an ADR), not a patch to this one, and the port is the last
thing between the solver and a trustworthy S-parameter.

### The magnetic frill (ADR 0007, 2026-10-29)

`src/mom2d/frill.py` implements the frill: a coax of inner radius `a` (the via)
and outer radius `b` (the antipad) opening in the ground plane, with the TEM
aperture field as the source. The axial field it imposes on the via,

    E_z(z) = (1/(2 ln(b/a))) ( e^{-jkR_a}/R_a - e^{-jkR_b}/R_b ),

is checked against a direct quadrature of the annulus (**3.2e-14**) and against
its `1/d^3` far-field decay, so the formula is not taken on trust.

| `nseg` | `abs(S11)` | `Z_in` [ohm] | passivity |
|---|---|---|---|
| 8 | 0.0970 | 99.81 + 18.50j | 0.9995 |
| 16 | 0.0979 | 99.87 + 18.67j | 0.9995 |
| 32 | 0.1009 | 100.18 + 19.25j | 0.9992 |

**+4 % over a 4x refinement**, against +39 % for the electric gap, and the
dependence is now on the *antipad radius* -- a physical parameter -- instead of on
a numerical gap height: `abs(S11)` 0.093 / 0.098 / 0.106 / 0.125 for
`b` = 0.2 / 0.3 / 0.5 / 1.0 mm.

The port current had to change with it: `b^T x` is the coax current only if the
frill is the exact aperture field, and with the homogeneous-substrate
approximation it is not -- it adds ~10 nH of phantom reactance (`abs(S11)` 0.31
and `Im Z_in` 64.6 ohm). Reading the via's current *at the aperture* instead gives
0.098 and 18.7 ohm.

Still open: `Z_in = 99.9 + 18.7j` where the DUT should be `96.5 + 3.6j`, so
~2.4 nH of launch reactance is unaccounted for. It is converged, so it is not
discretisation; the candidates are the launch's own inductance and the
homogeneous-substrate approximation in the frill. **S-parameters stay unquoted**
until that is separated -- but the mesh-dependence that blocked them is gone.
`tests/test_frill.py` (9 tests) gates the field formula and the convergence.

**Z0, first measured number (2026-10-28).** Items 1, 2 and 4 above are no longer
the route. `Z0` does not need a port, a long line or a termination: it is
`sqrt(L'/C')` with both per-unit-length quantities read from the model's own
quadratic forms on a short terminated strip (`src/mom2d/line.py`,
`tools/check_microstrip_z0.py`, `tests/test_line.py`):

- `L'` -- interior slope of the uniform-current mode's magnetic energy between a
  2 mm and a 4 mm strip. With terminal ramps that mode is divergence-free, so
  there is no charge term to cancel against.
- `C'` -- interior slope of the uniform-charge mode (linear current ramp,
  divergence `1/length` on every cell): `C = w^2 / (u^T P u)`.
- The slope between two lengths removes both end effects (missing far mutual
  inductance; fringing charge at the ends) to first order. A single 2 mm strip
  reads `L'` 17 % low and `C'` 13 % high -- the same finite-vs-per-unit-length
  trap that produced the retracted "factor 3.8" below, met again and this time
  caught by lengthening the strip until the number stopped moving.

| `w/h = 0.5`, 100 MHz | model | Hammerstad | ratio |
|---|---|---|---|
| `L'` (8 cells/height) | 0.5529 uH/m | 0.5565 | 0.994 |
| `C'` (8 cells/height) | 59.32 pF/m | 61.13 | 0.971 |
| **`Z0` (8 cells/height)** | **96.5 ohm** | 95.4 | **1.012** |
| `eps_eff` | 2.948 | 3.057 | 0.964 |
| `eps_eff`, image kernel (full `eps_r` fill) | 4.30 | 4.4 | 0.977 |

**It refines.** At two and four cells per substrate height the same measurement
gives `Z0` = 98.6 (1.034); at eight it gives 96.5 (1.012). So the 3.4 % was mesh
discretisation, and 1.2 % at 8 cells/height is inside the 2 % criterion. The
20 cells/height the criterion nominally assumes is out of reach here: the
8-cell case takes 485 s and the assembly scales about quadratically.

A prediction that was **wrong** and is retracted: I expected the coarse bias to
be the uniform-across-the-width profile, and added a variational transverse
refinement to remove it. It changes nothing, to four digits, at `n_y = 2` and 4 —
for a symmetric strip the uniform profile *is* the energy minimiser, because
`M . 1` is proportional to `1` whenever the rows are equivalent
(`test_variational_minimum_of_a_symmetric_form_is_uniform`). The refinement stays
because it is the right tool for *asymmetric* cross-sections, but it is not what
closes this gate; refinement is.

The image-kernel row is the contrast that shows the layered `C'` sees the
air/dielectric interface: fill all space with `eps_r` and `eps_eff` comes back
as 4.30 instead of 2.95.

**Absolute impedance test — conclusion revised 2026-10-28.** The earlier reading
("a systematic factor of ~3.8 in the impedance scale") is **retracted**. It came
from comparing finite structures against infinite or per-unit-length formulas.

The decisive measurement: impose a *uniform* charge on a plate and integrate
`Gq` directly. The answer is a finite integral, so no approximation is involved.

| quantity | value | ratio to `h/eps0` |
|---|---|---|
| `h/eps0` (infinite plate) | 2.2588e8 | 1.0000 |
| analytic static kernel, finite plate | 1.5279e8 | 0.6764 |
| **solver `Gq`, same integral** | **1.5279e8** | **0.6764** |

The solver's charge kernel reproduces the analytic kernel to **four decimal
places**. The 0.676 is the edge effect of a finite plate, not an error.

So the plate capacitance of 2.67e-13 F is **89% of the properly computed finite
value** (0.676 x 4.43e-13 = 2.99e-13) — a discretisation error at 1 mm cells,
not a scale bug.

**The microstrip and monopole comparisons that produced the 3-4x are therefore
invalid**: a per-unit-length line formula applied to a stub only 2.75 widths
long, and a thin-wire formula applied outside its range. The pattern is the same
one that produced two false test failures earlier — the analytic reference, not
the solver, was wrong.

What survives: the plate's weak dependence on `h` was never explained and still
isn't; and no finite-structure reference has yet been used that is exact by
construction.

 **A second, independent blocker, measured 2026-10-27.** Putting the same
microstrip on a real 4-layer FR-4 stack (0.20 mm prepreg, eps_r = 4.3,
tan_d = 0.02) did not assemble. `LayeredGreen.spatial()` costs 2.5 ms per call,
and the near-field quadrature in `pair_bases` calls it thousands of times per
self-term, giving ~20 s per pair and ~45 minutes of dense fill at N = 136.

The cause is that `spatial()` rebuilt the quadrature nodes *and* the whole stack
of reflection coefficients for every radius, although they depend on the radius
only through `s_max`. `spatial_assembly()` hoists that setup and caches it by
`(frequency, s_max)`, batching radii with similar range:

| | before | after |
|---|---|---|
| per radius | 2.5 ms | 0.33 ms |
| 12000 radii | 30 s | 4.0 s |
| one self-term | ~20 s | ~4 s |

**The speedup exposed a convergence defect that the speed was hiding.** Holding
the node count at 2000 and changing `s_max` from 4.79 to 8.0 moves the
reference value by **22% at r = 1e-2 m** and **146% at r = 5e-2 m**. Pinning the
evanescent step and refining (n_s = 2000 -> 32000 at `s_max` = 8) converges to
0.02%, so the default quadrature is simply under-resolved near the TM
surface-wave pole. The Gate 3 oracles could not see this: they use homogeneous
stacks, which have no pole, and the `z = 0` reduction never samples the interior.

So the FR-4 assembly is affordable but **not yet trustworthy**: the Sommerfeld
integral needs a pole-aware contour or adaptive refinement before any result
from this stack should be believed.

**Resolved 2026-10-27: radial tabulation.** The cost was never the pair count.
One near pair evaluates the Green's function at ~30 000 radii, each a k-space
sum. The excess over the free-space term is smooth (only the direct
`e^{-jk0 r}/4 pi r` is singular), so `prepare()` tabulates it once on a uniform
radial grid and `spatial_assembly` interpolates.

| | before | after |
|---|---|---|
| self pair | 6.3 s | **14 ms** |
| near pair | 12.6 s | **14 ms** |
| far pair | 6.4 s | **8.7 ms** |
| N = 136, end to end | >52 min (killed twice) | **108 s** |

Two bugs had to be fixed to get there, and both were silent:

- `_pair_polar` substitutes **1.0 m** for zero radii and discards those entries
  afterwards. Any range check on `rho.max()` therefore rejected *every* call,
  so the table was never used.
- The table covered the grid diagonal; radii beyond it fell back to the exact
  path without saying so.

Table vs exact path: `GA` **5e-8**, `Gq` **6.4e-4**.

**TM is the branch that actually breaks.** With batching in place, the vector
kernel `GA` agrees with the reference to **1e-8**, but the scalar kernel `Gq`
disagrees by **6.2% at r = 1e-4 m**.

The first explanation — floating-point overflow in `tan(kz t)` — is **wrong and
retracted**. The large-`k` limits are correct: `f_te -> 1`, and
`f_tm -> 1 + (eps_r-1)/(eps_r+1) = 1.62`, which is exactly the interface
reflection and not a numerical artefact.

The real cause is that the TM tail decays only as `1/k`, so the Sommerfeld
integral is **conditionally convergent**: the truncation error oscillates with
the range and does not shrink when the grid is refined. Measured at
r = 1e-4 m, truncating at `k_max * r = K` and comparing against K = 320:

| K | 40 | 80 | 160 |
|---|---|---|---|
| error | 9.6% | 0.7% | 5.5% |

Non-monotonic. This is truncation, not resolution: no number of extra nodes
fixes it.

**Fixed 2026-10-27, analytically.** `exc(k) = (f-1)/(2 j kz)` tends to
`(f_inf - 1)/2k` with `f_inf = lim f` (1 for TE, `1 + (er-1)/(er+1)` for TM),
so the omitted tail is closed form:

    ∫_{kmax}^inf J0(kr) dk = (1 - ∫_0^K J0(u) du) / r,   K = kmax r

evaluated exactly with the Struve identity
`∫_0^K J0 = K J0(K) + (πK/2)(J1 H0 - J0 H1)`. Two things were needed beyond
that, both measured rather than assumed:

- a **range floor**: the asymptote only holds once `kz t` saturates, so
  `s_max >= arccosh(50/(t kz0))`. Without it, large radii (small `s_max`) got a
  correction extended from a range where `f != f_inf`, which is why the first
  attempt still disagreed by 53%;
- the reference path now **pins the evanescent step** like the batched path, so
  the two agree instead of differing by their node counts.

| truncation | before | after |
|---|---|---|
| K = 40 | 9.6% | **0.05%** |
| K = 80 | 0.7% | 0.47% |
| K = 160 | 5.5% | 0.37% |

Batched vs reference: **GA 8e-9, Gq 0.37%**. The Gate 3 oracles are unaffected
(their `f_inf = 1`, so the correction is identically zero) — an independent
check that the fix is not papering over anything.


The full-width port does fix the earlier point-feed defect: it transmits where
the single-cell delta-gap gave |S21| ~ 1e-8, it is just the wrong *orientation*
of feed for a microstrip.

### `Z0` reproduces; the check's default did not (2026-10-30)

Step 1b of the accuracy plan (report, Section 13.3) was to fit
`Z0(h) = Z0(0) + c h^p` over 4, 6 and 8 cells per substrate height and show that
the residual extrapolates away. It does, but not in the cell size alone, and
getting the two apart took a wrong retraction first.

**The measurement, with the transverse profile free** (the library default,
`line_parameters(variational=True)`):

| cells/height | rows across | `L'`/Ham | `C'`/Ham | `Z0`/ohm | deviation |
|---|---|---|---|---|---|
| 2 | 1 | 1.014 | 0.948 | 98.61 | +3.4 % |
| 4 | 2 | 1.014 | 0.949 | 98.61 | +3.4 % |
| 6 | 3 | 1.000 | 0.964 | 97.16 | +1.8 % |
| 8 | 4 | 0.994 | 0.971 | 96.54 | +1.2 % |

**The same sweep with the profile held uniform** (`--uniform`): 98.61, 98.61,
98.60, 98.59 ohm — flat, 1.4 points higher. The difference is not noise: with one
or two rows across the strip the profile has no freedom at all (the edges *are*
the only rows), so the uniform answer is forced; from three rows up the charge
can concentrate at the edges and both `L'` and `C'` move.

**The retraction, and its withdrawal.** An entry dated 2026-10-30 in an earlier
draft of this section retracted the 96.5 ohm row as non-reproducible. That was
wrong. The row reproduces exactly — 96.5389 ohm, `L'` 0.5529, `C'` 59.3248 — and
it always did. What did not reproduce was the *command*: `check_microstrip_z0.py`
declared `--variational` as `store_true`, so running it without flags measured
the uniform model, while the table it documents was measured with the flag on.
The CLI default disagreed with the library default, and I trusted the CLI.

Fixed: `tools/check_microstrip_z0.py` now defaults to the variational profile and
takes `--uniform` to reproduce the old, biased number. The lesson is the one
Section 11.3 already states in another form — a factor that is constant across
every input is a convention error until proven otherwise — and its corollary: a
measurement is only reproducible together with the flags that produced it.

**Where the refinement lives.** "The residual is mesh discretisation" was right;
"in the cell size" was not. Between 4 and 8 cells the cell shrinks by 2× and the
number of rows across the strip doubles, and it is the rows that carry the
convergence: 98.61 (2 rows) → 97.16 (3) → 96.54 (4). Twenty cells per height
would buy 20 rows across a 0.4 mm strip only because the grid is uniform — an
expensive way to buy transverse resolution.

**The length pair, which the gate does not name.** Interior slopes over three
pairs, same mesh:

| profile | cells | 2/4 mm | 4/8 mm | 8/16 mm |
|---|---|---|---|---|
| uniform | 4 | 98.61 (+3.35 %) | 99.13 (+3.90 %) | 99.17 (+3.93 %) |
| variational | 6 | 97.16 (+1.83 %) | 97.69 (+2.39 %) | — |
| variational | 8 | 96.54 (+1.21 %) | **97.10 (+1.77 %)** | — |

The uniform series is converged (last two pairs to 0.03 %), so 2/4 mm is
end-loaded by 0.5 points. The variational series shows the same 0.5-point step
between the first two pairs. Consequence: **+1.2 % is the 2/4 mm number at 8 cells. On the converged 4/8 mm
pair the same model reads 97.10 Ω (+1.77 %)** — inside the 2 % criterion, but
with 0.23 points of room rather than 0.8. `tools/check_z0_lengths.py`.

**An independent third number.** `tools/cross_section_2d.py` solves the same
cross-section by finite differences — no Green's function, no basis, no matrix
element in common — and gives `C'` = 60.84–61.14 pF/m for a box from 4 h to 12 h,
against Hammerstad's 61.13 and the model's 59.32 (8 cells, variational). So the
model's capacitance is 2.9 % low and the reference is right; the remaining gap is
the model's, not the formula's. (The solver reproduces Hammerstad's 83.6 pF/m at
`w/h = 1` to 0.3 % as a sanity check.)

### The spectral table is part of the answer (2026-10-30)

Step 4 of the plan asked whether the via result depends on `n_z`. It does, at the
few-percent level. `tools/check_nz_resolution.py`, same frill port at 1 GHz,
`ncell = 10`, `nseg = 8`, `b` = 0.3 mm:

| `n_z` | `|S11|` | `Re Z_in` | `Im Z_in` | time |
|---|---|---|---|---|
| 9 | 0.0970 | 99.81 | 18.50 | 17 s |
| 13 | 0.0960 | 99.82 | 18.30 | 3 s |
| 21 | 0.0957 | 99.94 | 18.21 | 10 s |
| 41 | 0.0939 | 99.96 | 17.86 | 61 s |

The `n_z = 9` row reproduces the reported 99.81 + 18.50j exactly, which is the
check that the tool measures the same thing. The resistance is stable to 0.15 %;
the **reactance moves 3.5 %** and `|S11|` moves 3.2 % between the default table
and 41 planes, monotonically. The gate in the plan was 1 %: it fails.

Consequence: the 15.1 Ω excess reactance carries a ±0.6 Ω table uncertainty, and
the 5 % agreement between the port reactance and `ω(2L_via + L_strip)` is at the
edge of what the table can resolve. Raising `n_z` costs 61 s at 41 planes, so it
should be raised before the port is calibrated further — otherwise the port fit
absorbs a table artefact and reports it as physics.

### Raising the table changes the port conclusion (2026-10-30)

The default is now `n_z = 41` (`via_sparams.via_line_two_port`, 61 s per build).
Re-running the frill convergence table there changes what it says:

| `nseg` | `|S11|` (`n_z` = 9) | `|S11|` (`n_z` = 41) | `Im Z_in` (41) | passivity (41) |
|---|---|---|---|---|
| 8 | 0.0970 | 0.0939 | 17.86 | 0.9995 |
| 16 | 0.0979 | 0.0959 | 18.26 | 0.9986 |
| 32 | 0.1009 | **0.1144** | **22.01** | **0.9963** |

At the coarse table the frill drifts 4 % over the 8 → 32 refinement; at the fine
one it drifts **22 %**, and passivity falls to 0.9963. The 4 % was not the port
converging — it was the table smoothing the port's own non-convergence.

**Retracted:** "the magnetic frill converges under refinement (4 % over a 4×
mesh change)". It is still the best of the three feeds (the electric gap drifts
39 % over the same sweep), but it does not converge, and the S-parameters remain
unquotable for a second reason — not only the 15 Ω excess reactance but the
`nseg` dependence itself.

The frequency sweep at the new default barely moves at the quoted points
(frill 4 mm at 1 GHz: 0.0970 → 0.0939; 10 mm: 0.264 → 0.262; gap 4 mm:
0.076 → 0.078), so `docs/figures/report/data/sweep.csv` is regenerated and the
trends stand.

**What is left, and it is the next task:** the port chapter's figures
(`fig07`, `fig08c`, `fig10b`) and the antipad sweep were measured at `n_z = 9`
and still show the old values. They are labelled as such in their captions. A
full re-quote needs the gap `nseg` sweep and the antipad sweep at `n_z = 41`
(four builds, ~4 min) and a pass over the quoted numbers in both reports. Doing
it piecemeal would leave the text and the figures disagreeing, which is exactly
what this record exists to prevent.

### The launch geometry cannot supply the reactance (2026-10-30)

Step 2 of the plan assumed the 14.3 Ω excess was a launch (probe) inductance.
It is not. `tools/probe_reactance.py` solves the magnetostatics of the actual
current path on an axisymmetric geometric grid — via of radius 0.1 mm through
0.8 mm of FR-4, return current spreading radially on the ground plane from the
0.3 mm antipad — and integrates `1/2 INT A.J`:

| model | `L` | `X` at 1 GHz |
|---|---|---|
| via + radial return (this solve) | **0.235 nH** | 1.5 Ω |
| classic via-to-plane, `mu0 t/2pi [ln(2t/a)-1]` | 0.284 nH | 1.8 Ω |
| required by the measurement (retracted 2026-11-06: the line supplies 12.9 ohm) | 2.3 nH | 14.3 ohm |

Stable to 1 % over box sizes from 4 h to 8 h, and 0.83 of the classic value,
which is what a finite radial return should give.

**Hypothesis falsified.** The geometry supplies a factor ten less inductance
than the measurement needs, so the excess is not a series inductance of the
launch. The remaining suspect is the source itself: the frill is a magnetic
current on a homogeneous-medium aperture and the port impedance contains its
self-reaction — the same family of artefact as the 10 nH of phantom reactance
that the `b^T x` port current produced before the definition moved to the
aperture.

Consequence for the plan: Step 2 is no longer "model the probe". It is to put
the aperture in the real layered medium and see whether the source reaction
falls; if it does not, the port-current definition is next.

**Retraction (2026-11-06): the 2.3 nH is the line inductance.** The frill DUT
(10 cells, 4 mm line, `nseg = 8`, 1 GHz) measures `X = 17.855 ohm`. The parts
are `2 L_via = 0.5672 nH` and `L_line(4 mm, uniform mode) = 2.0491 nH`, i.e.
`X = 16.439 ohm`. The residual is 1.42 ohm = 0.226 nH (8.6 %), inside the same
15 % band as `test_via_port.test_reactance_is_the_sum_of_its_parts`. The 14.3
ohm "excess" compared the DUT to `2 L_via` only, so it counted the line's
2.05 nH (12.9 ohm) as a port artifact; 12.9 + 1.4 = 14.3. There is no 2.3 nH
source excess, and no layered frill is needed to remove it. See
`docs/notes/layered-frill.md`.


### The excess is not a de-embeddable series element (2026-10-30)

Step 2c assumed the 14.3 Ω could be fitted and removed as one series inductance
per port. `tools/deembed_port.py` does it properly — S to ABCD, remove
`T_series^-1` at both ports, back to S (verified on a synthetic two-port: a
2.3 nH series element at each port is removed to `|S11| = 3e-17`) — and the fit
over 1–3 GHz chooses **L = 0 on both lengths**: adding any series inductance
*makes* the de-embedded reflection worse.

An earlier version fitted `Z_in` directly and reported L = 2.565 nH (4 mm) vs
1.662 nH (10 mm), a 43 % drift — a fit, not a calibration, which is the gate the
plan wrote. The ABCD version shows the drift was an artefact of the wrong
construction, not evidence about the port.

**Gate failed in the informative direction:** a two-port series element cannot
represent the excess. Either it is distributed over the transition (not at the
ports), or it is in the source, which is where the magnetostatic bound already
pointed.

Consequence: Step 2c as specified is closed by measurement. The remaining Step 2
work is the source: the aperture in the real stack, and then the port-current
definition.

### The medium cannot explain the excess either (2026-10-30)

Step 2a proposed replacing the homogeneous frill field with the layered one.
`tools/check_frill_medium.py` measures the size of that door before building it:
the same stack, the same geometry, only the *source* permittivity varied over a
bracket that spans anything an interface correction could produce
(4.4 → 3.06 → 1.0).

| source `eps` | `|S11|` | `Re Z_in` | `Im Z_in` |
|---|---|---|---|
| 4.400 | 0.0939 | 99.96 | 17.86 |
| 3.057 | 0.0939 | 99.96 | 17.86 |
| 1.000 | 0.0939 | 99.96 | 17.86 |

Spread: 0.00 Ω in the resistance, 0.02 % in the reactance. The frill field is
quasi-static over 0.1–1 mm at 1 GHz, so changing the medium it is evaluated in
changes nothing.

There is a reason, and it is worth writing down: the frill is a **magnetic**
current ring, dual to a vertical magnetic dipole, which radiates **TE**. At a
dielectric interface `r_TE → 0` as `k → 0`, while the TM coefficient tends to
`(eps1 - eps2)/(eps1 + eps2)`. A dielectric-only stack is nearly transparent to
this source.

**Step 2a is closed as a dead end.** The layered frill would move the answer by
less than 0.01 Ω. With 2c closed the same way, and the probe falsified by the
magnetostatic bound, every physics candidate for the 14.3 Ω is now excluded. What
is left is the construction of the port: how a current is read from a source that
is not the exact aperture field — the same family as the 10 nH of phantom
reactance the `b^T x` definition produced before the definition moved to the
aperture (Section 9.4).

### The port current is read on the best plane, and it is not TEM (2026-10-30)

If the reactance were a reference-plane artefact, moving the plane the current is
read on would move it by `j omega L` of the via in between. `port_plane` in
`via_line_two_port` does exactly that (tools/check_port_plane.py, nseg = 8,
0.1 mm per segment):

| plane | z / mm | `|S11|` | `Re Z_in` | `Im Z_in` | `Im` vs plane 0 |
|---|---|---|---|---|---|
| 0 | 0.0 | 0.0939 | 99.96 | 17.86 | — |
| 1 | 0.1 | 0.0991 | 99.89 | 18.93 | +1.07 |
| 2 | 0.2 | 0.1042 | 99.83 | 19.98 | +2.12 |
| 3 | 0.3 | 0.1083 | 99.75 | 20.81 | +2.95 |
| 4 | 0.4 | 0.1125 | 99.64 | 21.66 | +3.80 |

Three things come out of this.

1. **The plane matters at all**, which a clean TEM port would not allow: the
   current moves by about 1 ohm of reactance per 0.1 mm. The via carries roughly
   a 5 % non-TEM component.
2. **The aperture plane is already the minimum.** Moving toward the strip makes
   the reactance worse, not better, so the definition in use is the best of the
   family and cannot be retuned to absorb the excess.
3. **The slope is about 0.95 ohm per 0.1 mm — 1.5 nH/mm**, four times the
   physical via inductance (0.35 nH/mm). A standing-wave or evanescent component,
   not a piece of the via.

Reading: the 14.3 ohm is a **discontinuity reactance of the aperture itself**.
The model computes it self-consistently from the frill, and every alternative
explanation has now been measured and excluded — probe inductance (factor ten
short), de-embedding (no series element), medium (0.00 ohm), reference plane (the
best plane is in use).

That closes the internal line of enquiry. Whether the aperture's discontinuity
reactance is *right* for this geometry cannot be settled from inside the model:
it needs an external reference. That is Gate 7, and it is now the next thing to
do rather than the last.

### Z0 re-measured at the fine transverse mesh (2026-12-11)

`tools/check_microstrip_z0.py` was rerun on the current code at three meshes.
`w/h = 0.5` (0.4 mm on 0.8 mm FR-4), 100 MHz, five-point variational profile:

| cell / mm | cells across | `C'/Ham` | `Z0/Ham` | `Z0` / ohm | `eps_eff` | time |
|---:|---:|---:|---:|---:|---:|---:|
| 0.4 | 1 | 0.948 | 1.034 | 98.652 | 2.938 | 3 s |
| 0.2 | 2 | 0.949 | 1.033 | 98.606 | 2.941 | 14 s |
| 0.1 | 4 | 0.971 | **1.012** | **96.533** | 2.948 | 161 s |

The **+1.2 %** row is reproducible with the current code (96.533 vs 95.413
ohm); the four-column run took 161 s, not the 620 s in the tool's docstring.
The residual is `C'` 2.9 % low, i.e. transverse resolution: the 2-D
finite-difference cross-section at 60 cells across is 0.4 % low, so the coarse
row is the limitation, not the measurement.  The older retraction of the
+1.2 % number is not confirmed by this run; what is retracted is only the
claim that the **coarse** mesh already reaches it (it reads +3.3-3.4 %).

## Gate 6 — Loss and radiation

**Status: PASS (2026-12-15).** Dielectric loss is gated over 1–10 GHz and
`tan_d` = 0.01–0.04; dielectric + strip-sheet attenuation is gated over
1–10 GHz; raised-dipole radiation above PEC matches image theory at
`h = lambda/4` and `h = lambda/2`.  The historical single-frequency entries
below are kept as record.

### Gate 6 closure: band / tan_d loss and radiation (2026-12-15)

The old two-length checks (`tools/check_loss_gate.py`,
`tools/check_copper_loss.py`) pass only at 1 GHz.  Over the band they read
dielectric ratios 0.952 / 1.965 / 3.811 / −0.122 at 1 / 2 / 5 / 10 GHz and
copper+impedance-ground ratios 0.993 / 1.617 / 2.915 / −0.237: the launch
normalisation `|S21|/sqrt(1-|S11|^2)` does not cancel a via/frill launch that
radiates or excites other modes.  The old closed form was also a factor 2 too
high: `P_loss = (1/2) R_s I^2 / w` and `P = (1/2) Z0 I^2` give
`alpha_c = P_loss/(2P) = R_s/(2 Z0 w)`, not `R_s/(Z0 w)`.  Both old checks are
kept as historical record, not as the band gate.

**Dielectric loss, frequency and `tan_d` (`tools/check_loss_band.py`).**
Homogeneous stripline (`eps_r = 3.66`, cell 0.25 mm, `ncell = 80`, order 5)
between two analytic PEC planes; complex `gamma` from the strip current
profile (`mom2d.mode_port.gamma_from_profile`), no port normalisation.  Exact
TEM reference `alpha_d = (k0/2) sqrt(eps_r) tan_d` [Np/m].

| f / GHz | `tan_d` | alpha measured | alpha exact | ratio | lossless alpha (`tan_d=0`) |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.01 / 0.02 / 0.04 | 0.2005 / 0.4010 / 0.8019 | 0.2005 / 0.4010 / 0.8019 | 1.000 | 0.0000 |
| 2 | 0.01 / 0.02 / 0.04 | 0.4010 / 0.8020 / 1.6037 | 0.4010 / 0.8019 / 1.6038 | 1.000 | 0.0000 |
| 5 | 0.01 / 0.02 / 0.04 | 1.0026 / 2.0051 / 4.0096 | 1.0024 / 2.0048 / 4.0096 | 1.000 | 0.0000 |
| 10 | 0.01 / 0.02 / 0.04 | 2.0050 / 4.0098 / 8.0184 | 2.0048 / 4.0096 / 8.0192 | 1.000 | 0.0000 |

All 16 combinations PASS (12 lossy ratios 1.000 within 10 %; four lossless
points `alpha = 0.0000` ≤ 0.005 Np/m).

**Dielectric + strip copper over the band (`tools/check_copper_loss_band.py`).**
Series-gap microstrip `w = 0.40 mm`, `h = 0.80 mm`, `eps_r = 4.4`, `tan_d =
0.02`, `Z0(Ham) = 95.41 ohm`, `eps_eff(Ham) = 3.057`, PEC ground, one-row
strip with `sheet_z = (1+j) R_s` on the dense assembly, cell 0.40 mm,
`ncell = 160`, order 5, current-profile window 24..56 (away from open end and
gap).  Reference `alpha_d(Hammerstad) + alpha_c`, with the corrected
`alpha_c = R_s/(2 Z0 w)`.

| f / GHz | alpha measured | alpha_d | alpha_c | alpha ref | ratio | beta |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.4205 | 0.3191 | 0.1081 | 0.4272 | **0.984** | 36.74 |
| 2 | 0.7799 | 0.6382 | 0.1529 | 0.7910 | **0.986** | 73.41 |
| 5 | 1.8009 | 1.5955 | 0.2417 | 1.8372 | **0.980** | 182.69 |
| 10 | 3.2944 | 3.1909 | 0.3418 | 3.5327 | **0.933** | 362.24 |

All 4 frequencies PASS within 10 %.  Scope: the ground is a PEC (the
`bottom="impedance"` ground boundary is covered separately by
`tests/test_impedance_ground.py`), and the wide-strip `alpha_c` uses the
discretised one-row strip's uniform current.  The 160-cell line is required:
the 80-cell fit window lies too close to the gap at 10 GHz and reads 3.458
(ratio 0.979) instead of the converged 3.294.

**Radiation against image theory (`tools/check_radiation.py`).** Horizontal
half-wave dipole at 5 GHz, cell 1 mm.  Free space: resonance 28.1 cells
(0.469 lambda), `R = 71.589 ohm`.  On 0.254 mm RO4350B: resonance 17.1 cells
(0.608x), `R = 0.0177 ohm` (ratio 2.5e-4 against free space), so the thin
substrate image suppresses radiation.  Raised in air over an analytic PEC:

| height | resonance | R / ohm | R / R_free | image theory | error | result |
|---|---:|---:|---:|---:|---:|---|
| `lambda/4` | 27.0 cells | 79.697 | 1.113 | 1.171 | −5.0 % | PASS |
| `lambda/2` | 28.9 cells | 72.908 | 1.018 | 0.945 | +7.7 % | PASS |

The image-theory reference is the upper-hemisphere integral for a horizontal
half-wave dipole plus its opposite image: `P_raised/P_free = 2 <sin^2(kh
cos theta)>`, averaged over elevation and azimuth with the dipole pattern
(1.171 at `lambda/4`, 0.945 at `lambda/2`; `image_dipole_factor` in
`tools/check_radiation.py`).  Both raised cases PASS within 10 %.  This gates
input radiation resistance at resonance.  The free-space far-field /
`radiated_power` extractor in `postprocess.py` is implemented and validated
against the analytic short-dipole power (ratio **0.999933**, hemisphere/full
**0.500014**, null/broadside **6.1e-17**; `tools/check_far_field.py`,
`validation/gate6/far_field.json`).  The layered path (`green=LayeredGreen` or
`stackup=...`) applies TE/TM reflection factors from the stack input admittance:
PEC image pattern rel diff **1.5e-15/3.0e-15** and power-ratio error
**1.5e-6/4.2e-6** at `lambda/4`/`lambda/2`, grounded RO4350B slab broadside
analytic `1+R` diff **2.8e-17**, open homogeneous air **3.6e-16**
(`tools/check_far_field_layered.py`, `validation/gate6/far_field_layered.json`).
Layered support is top-interface only (buried sources raise) and its
`radiated_power` is space-wave power in the open top half-space, excluding
guided surface waves.

`tests/test_gate6.py` covers `gamma_from_profile`, the factor-2 copper
formula, the dielectric reference and the image-theory integral.

---

`tan delta` has been carried in the kernel since phase 3 (`eps = eps0 eps_r (1 -
j tan d)`) and had never been measured. `tools/check_loss_gate.py` measures the
attenuation from two line lengths, so the launch cancels, and compares with
Hammerstad's dielectric formula.

The naive ratio is useless and worth recording: `-ln(|S21_2|/|S21_1|)/(l2-l1)`
reads **5.42 Np/m** against 0.319 expected, a factor 17. It is not loss — the
port reflects, and reflects differently at the two lengths, so the ratio
measures mismatch. Normalising by the power that actually enters the line,

    alpha = -ln( (|S21|/sqrt(1-|S11|^2))_2 / (|S21|/sqrt(1-|S11|^2))_1 ) / (l2-l1)

gives **0.3034 Np/m** against Hammerstad's **0.3191** at 1 GHz, `tan d = 0.02`,
4 and 10 mm, `n_z` = 41 — ratio **0.951**, inside the 10 % gate.

What this does and does not cover: the *dielectric* loss of the kernel is right
to 5 % at 1 GHz. Copper loss is still absent (zero-thickness metal), radiation
is not modelled, and the gate has only been run at one frequency and one `tan
delta`. Those are the remaining halves of Gate 6.

### Copper loss added, and the ground is still missing (2026-10-31)

`src/mom2d/conductor.py` adds a surface impedance ``Z_s = (1+j) R_s`` to the
strip, ``R_s = sqrt(omega mu0 / (2 sigma))``, as the same local overlap the
resistive sheet uses but *complex* and applied along the whole line. It is
threaded through ``assemble_dense`` -> ``assemble_block`` -> ``via_line_two_port``
(``sheet_z=``), so the two-length attenuation measurement is unchanged.

At 1 GHz, copper, ``tan d = 0.02``, the same 4/10 mm lines:

| ground factor | `alpha_total` | want (`alpha_d + alpha_c`) | ratio |
|---|---|---|---|
| 1 (strip only) | 0.5148 | 0.5353 | **0.962** |
| 2 (strip + ground) | 0.7248 | 0.5353 | 1.354 |

`alpha_c = R_s/(Z0 w) = 0.2162` Np/m, ``R_s = 8.250 mOhm/sq``. The strip-only
case passes the 10 % gate (0.962). The doubled case is an **upper bound, not a
measurement**: the ground is a PEC in the layered kernel, so its own dissipation
is absent, and doubling the strip's sheet assumes the ground current equals the
strip current. It does not -- the ground current spreads -- which is why 2.0
overshoots by 35 %.

So Gate 6 now has both halves *measured* for the strip, and one honest gap: the
**ground return's** copper loss. Closing it needs an impedance boundary in the
layered Green's function (the reflection coefficient at the ground becomes
`(eta cos(theta) - Z_s)/(eta cos(theta) + Z_s)`), not a second sheet. Until then
the quoted total attenuation is a lower bound by the ground's share.

### The ground return, closed with an impedance boundary (2026-10-31)

`LayeredGreen(bottom="impedance", bottom_z_s=Z_s)` puts the surface impedance in
the *kernel* instead of on a second sheet. The spectral admittance at the bottom
wall is `1/Z_s` for both polarisations (the TM and TE wave impedances are both
`Z`), and the stack recursion is unchanged, so `plane_admittances` handles it
with no special case.

Limits, tested in `tests/test_impedance_ground.py`:

| `Z_s` | expected | measured |
|---|---|---|
| `1e-12` | PEC, `r = -1` | -1.000000000 |
| `1e12` | PMC, `r = +1` | +1.000000000 |
| `0.5 + 0.5j` at normal incidence | Fresnel `(Z_s - eta)/(Z_s + eta)` | matches to 1e-12 |

Note what the second row is: `Z_s -> infinity` is a **magnetic wall**, not the
radiating open. An open boundary is a radiation condition, not a surface
impedance -- the first version of the test assumed otherwise and failed, which
is recorded here rather than quietly fixed.

**The attenuation, with the ground in the kernel** (1 GHz, `tan delta = 0.02`,
`R_s = 8.250 mOhm/sq`):

| model | `alpha_total` | want | ratio |
|---|---|---|---|
| PEC ground, strip sheet only | 0.5148 | 0.5353 | 0.962 |
| impedance ground + strip sheet | **0.5313** | 0.5353 | **0.993** |

`alpha_c` measured `0.2122` against the closed form `0.2162` (ratio 0.981). The
ground's share is `0.0165` Np/m, 8.4 % of the strip's, which is the right order
for `h = 0.8 mm` against `w = 0.4 mm`: the ground current spreads over roughly
`w + 2h` and its current density is correspondingly lower. **PASS**, and the
"lower bound" caveat is gone.

## Gate 7 — End-to-end credibility

**Status: PASS at 1-10 GHz (2026-12-14, ADR 0016).**  Charge-neutral via
welds (`mom2d.weld`, `transition_ground_plane(neutral_welds=True)`) and the
port-free wave measurement (`tools/check_gate7_waves.py`) against
`ems_strip2msl_5mm.csv`, `|dS11| < 0.05`, `|dS21| < 0.5 dB`:

| f / GHz | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MoM `|S11|` | 0.0072 | 0.0062 | 0.0080 | 0.0113 | 0.0152 | 0.0182 | 0.0189 | 0.0325 |
| openEMS `|S11|` | 0.0171 | 0.0157 | 0.0157 | 0.0183 | 0.0222 | 0.0263 | 0.0349 | 0.0576 |
| `dS21` / dB | +0.005 | +0.001 | -0.000 | -0.007 | -0.013 | -0.020 | -0.039 | -0.060 |
| arg S21 MoM - ref / deg | -0.5 | -1.0 | -1.4 | -2.0 | -2.6 | -3.0 | -3.8 | -4.6 |
| result | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

Max `|dS11|` 0.025 (10 GHz), max `|dS21|` 0.06 dB.  The phase difference
(-0.5 to -4.6 deg) is inside the reference's own convergence (-5.44 deg at
10 GHz, 125 um against 250 um).  The status paragraphs below are history.

**Superseded status (2026-12-13):** the 5 mm reference-plane transition PASSES the magnitude gate at
1 GHz only (`|dS11| = 0.012`, `|dS21| = 0.007 dB`); 2-10 GHz is open on the
via/junction/return-current model (2026-12-13).  The earlier 1-2 GHz PASS used
the full-width ports; the unified local-pad baseline below has 2 GHz FAIL.**
The line-mode audit (below) shows the published Gate 7 reference and the MoM
line are both the symmetric 52/3.66 mode; the separate like-for-like model
with a 0.750 mm air gap is 63.6-64.7/3.35-3.37, but its height=512 port is
mismatched, so that CSV is unusable.  The Gate 7 pair is like-for-like.
The **CST full transition** (below) passes the magnitude gate at 1-6 GHz and
fails only 8/10 GHz S11, so the 2-10 GHz MoM failure is confirmed as the
**via/junction model**, not the reference.

### Line-mode audit: published reference vs like-for-like air-gap model (2026-12-13)

The stripline cross-section was solved independently in Sonnet Lite, HFSS and
CST 2021.  CST gives two clean controls (20 mm line, waveguide ports, PEC
sheet strip):

| cross-section | `Z0` / ohm | `eps_eff` | matches |
|---|---:|---:|---|
| symmetric, grounds at ±0.512 mm, no air gap (published tutorial) | **52.28** | **3.6600** | openEMS port 52.03/3.66; MoM line 52.95/3.66 |
| air gap 0.750 mm, bottom PEC at -1.262 mm (lfl model) | **64.66** | **3.3461** | Sonnet 63.56/3.3677 |

The **published Gate 7 reference** (`StripLine2MSL.m`) is the symmetric
cross-section: no air gap, zmin PEC at -0.512 mm.  Its port 52.03/3.66 matches
its line, and the MoM 52.95/3.66 matches it.  The **like-for-like model**
(`lfl_strip2msl.m`) adds the 0.750 mm air gap and is the 64.66/3.346 (CST) /
63.56/3.368 (Sonnet) line, but its `height=512` port launches the symmetric
mode; the lfl CSV is nearly totally reflecting (`|S11| = 0.995`, `|S21| =
0.262` at 1 GHz), which is why `ems_strip2msl_lfl_coarse_UNUSABLE.csv` is
marked unusable.
The Gate 7 table uses the symmetric tutorial reference, so the MoM's
`air_gap_m=0` is correct for Gate 7; the 0.5-0.9 nH remains the via/return.
Do not mix the lfl air-gap model into the Gate 7 table.  S-parameters, port
modes, projects and build scripts: `validation/gate7/cst/`.

### CST full-transition check (2026-12-13)

The CST line tools were extended to the full 5 mm stripline + via + 5 mm
microstrip geometry (discrete ports at ±5 mm, 10 µm middle ground, PEC side
walls at ±3 mm).  Against the 5 mm openEMS reference:

| f/GHz | CST `|S11|` | ref `|S11|` | `dS11` | CST `|S21|` | `dS21`/dB |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.0226 | 0.0171 | +0.0055 | 0.9998 | +0.004 |
| 2 | 0.0411 | 0.0157 | +0.0254 | 0.9992 | -0.006 |
| 3 | 0.0525 | 0.0157 | +0.0368 | 0.9987 | -0.010 |
| 4 | 0.0561 | 0.0183 | +0.0378 | 0.9988 | -0.012 |
| 5 | 0.0546 | 0.0222 | +0.0324 | 0.9990 | -0.012 |
| 6 | 0.0567 | 0.0263 | +0.0304 | 0.9985 | -0.021 |
| 8 | 0.0990 | 0.0349 | +0.0641 | 0.9942 | -0.066 |
| 10 | 0.1600 | 0.0576 | +0.1024 | 0.9889 | -0.117 |

The CST transition **passes the magnitude gate at 1-6 GHz** and fails only
the 8/10 GHz S11.  Ports are 50 ohm; the reference is line-referenced at
52.03 ohm, so a ~0.02 S11 offset is expected and is inside the gate.  The
1 µm-ground control passes 1-6 GHz too but is worse at
8/10 (0.1177/0.1803), so the 10 GHz point is not converged.  The reference is
therefore physically achievable, and the MoM's 5 GHz 0.3414 is a
**via/junction model error**, not a reference error.  MoM return-path
experiments at 5 GHz: margin 8/12/16/20 gives 0.4287/0.3414/0.3239/0.3220;
stitch step 2/3 gives 0.3819/0.3599 (denser is *worse*); a 0.125 mm grid gives
0.3213; antipad 0.375/1.0 mm gives 0.4040/0.3373; four-filament volume via
0.3248; node weld 0.7485; one-cell strip overlap 0.7519 (two-rooftop) / 0.7433
(shared-edge interior), and the split-edge half-ramp variant also 0.7433, the **area contact** 0.3787,
and a **charge-neutral corner** (relative sign flipped, corner charge ×2.73 ->
×0.12) gives 0.4189.  **None closes the gap**, so the baseline 0.3414/0.9327 is
a local optimum and every geometric and basis degree of freedom has now been
measured.  The `nseg` series is decisive: `nseg = 2` has no node in the
middle-ground plane yet is the best value, and refining *increases* the
inductance, so the model **systematically over-inducts** — the return path is
too weak, not the via too coarse.

The decisive control is the **vertical discretisation**: `nseg = 2 / 3 / 4 / 6`
gives **0.3414 / 0.3952 / 0.4105 / 0.4504**.  At `nseg = 2` the via chain has
no node in the middle-ground plane (z = 0.254), yet that is the *best* value.
A resolution error would improve with `nseg`; here the inductance grows, so the
model **systematically over-inducts** — the return path is too weak, not the
via too coarse.  This also removes the last "just refine it" avenue.
An **area contact** (via welded onto the terminal ramp *and* the adjacent full
rooftop, i.e. a Kirchhoff node over the half cell it physically covers) gives
**0.3787**, also worse.  The **corner charge** was measured next
(`tools/check_corner_charge.py`): the horizontal ramp gives −4000/+4000 1/m and
the vertical end ramp −2611/+2611 1/m, the **same sign**, so the corner charge
energy is ×2.73.  Neutralising it (`vertical.Z_SEGMENT_SIGN = -1`, ×0.12) makes
the transition **worse**: 0.4189/0.8981.  So the corner charge is *not* the
cause either, and the baseline is a local optimum: every geometric and basis
degree of freedom has been measured.  What remains is the **return path being
too weak**, quantified by the CST junction de-embedding as **−0.68 nH and
−0.81 pF**, and refining *increases* both.

**FFT against dense on a finite ground (2026-12-14).**  Step 1 of the external
review, on the pad fixture: a line over a *finite* meshed ground patch, pad
vias present, no signal via, 12 cells, 262 unknowns, 5 GHz.

| line | `|S_fft - S_dense|` max | phase | `|S21|` | FFT | dense |
|---|---:|---:|---:|---:|---:|
| stripline | **1.35e-12** | 0.0000° | 0.996810 | 13.7 s | 109.3 s |
| microstrip | **1.00e-12** | 0.0000° | 0.999182 | 12.8 s | 101.9 s |

The operators agree to machine precision, and the fixture already contains the
mixed charge block through the pad vias.  At the **Gate-7 extent** (20 cells,
`margin = 12`, 1070 unknowns) they still agree: 1.7e-13 / 8.3e-13 (stripline)
and 1.2e-13 / 7.1e-13 (microstrip) at 1 / 5 GHz.  And on the **actual
transition** — antipad, signal via, stitching vias, both strips, scaled to
4/6/8 cells per side (139/231/323 unknowns) — they agree to **1.5e-15 /
3.1e-15 / 9.9e-15** with full-width ports and **1.7e-13 / 4.3e-15 / 1.2e-14**
with the local pads (`tools/check_fft_dense_transition.py`).

The **~20 % recorded in ADR 0015 does not reproduce** in the current code and is
withdrawn as a statement about the operators.  Either the 2026-11-08 multi-plane
rework removed it, or the original pair was not like-for-like (the dense
"probe" used full-width ports with a non-passive sigma 1.018, the FFT job used
the local pads).  Dense stays unrunnable at full size (O(N^3)) — a cost
argument, not a correctness one.  Step 1 of the external review is therefore
**closed**.

**The line is 22-32 % too dense and does not converge (2026-12-14).**  Step 2.
Reference anchor from `ems_msl.csv` itself: `eps_eff = 2.896` (phase slope,
20 mm, `|S21| = 0.99825`).  Two-length method at 1 GHz, microstrip in the
Gate-7 stack:

| cell/mm | rows | ground | `eps_eff` | vs 2.896 |
|---:|---:|---:|---:|---:|
| 0.25 | 2 | ±3 mm | **3.834** | +32 % |
| 0.25 | 2 | ±5 mm | 3.584 | +24 % |
| 0.25 | 2 | ±7 mm | **3.530** | +22 % |
| 0.25 | 2 | ±10 mm | 3.545 | +22 % |
| 0.125 | 4 | ±5 mm | **3.835** | +32 % |

The patch explains a third of the error and saturates; halving the cell at the
same patch makes it *worse*; tighter stitching also makes it worse (4 → 2:
3.584 → 3.619).  The residual **+22 % is a modelling error of the meshed
ground** — a rooftop current sheet with edge vias does not screen the 1.024 mm
of dielectric below it like a PEC plane.  The published model (margin 12) runs
on **+32 %**, so part of the "-0.68 nH junction" is line leakage by
construction.

**Correction (2026-12-14): the table above is superseded.**  The fixture had
two defects: `ncell` sets *both* the line length and the ground-patch length
(so "4 vs 8 mm line" was "5 vs 9 mm patch"), and the cell refinement compared
margin 40 at 0.125 mm (5 mm patch) with margin 40 at 0.25 mm (10 mm patch).
`line_with_local_pads(..., total_cells=36)` now fixes the patch at 9 mm for both
lengths.  With the patch fixed at 9 mm the microstrip gives
**`eps_eff = 3.714` at 1 GHz — +28 %**, *higher* than the confounded 3.545, so
the confound was biasing it downwards.  The quadrature is excluded too: with the
old fixture the near-field order gives 1.42 / 3.15 / 3.44 / ~3.55 at
order 2/3/4/5, i.e. it saturates and the default 5 is adequate.  Remaining
caveat: the fixed-patch design moves the pads relative to the patch edge; a
definitive run needs patches of 13 and 17 mm.

**Test 1 / Test 2 (2026-12-14): core sound, meshed ground guilty.**  Both tests
read the propagation constant directly from the current distribution of a long
line, no pads in the extraction, no two-length difference, estimator
self-tested to 1e-13:

| test | top boundary | `eps_eff` (1 / 2 / 3 GHz) | vs 3.66 |
|---|---|---|---|
| 2 | analytic PEC (`top="pec"`) | **3.6687 / 3.6686 / 3.6685** | +0.24 %, flat |
| 1 | meshed ground + stitches | 4.613 / 4.831 / 6.634 | +26 / +32 / +81 %, rising |

The core reproduces the exact answer to 0.24 %; the meshed ground breaks it and
the error grows with frequency.  Tools: `tools/check_stripline_mode.py`,
`tools/check_stripline_pec.py`; gate:
`tests/test_eps_bounds.py` (the stripline exact-answer test is
`xfail(strict=True)` until fixed).  Next: tests 3 (plane-spacing/cell ratio,
quadrature 6-8) and 4 (static C against the 2D cross-section).

**Junction de-embedding (2026-12-13).**  Removing the same 5+5 mm lines from
the CST and MoM S-matrices (`tools/compare_gate7_deembed.py`) isolates the
junction: CST `Zs = 0.66 + 31.4j ohm` (**L = 0.32 nH**, shunt **C = −0.25 pF**);
MoM `L = 1.00 nH`, shunt **C = +0.56 pF**, same real part.  The physical
junction is inductive with *less* shunt capacitance than a straight line (the
antipad removes ground), so the MoM has **+0.68 nH and +0.81 pF at once** — a
slow-wave junction.  The MoM's own lines are also **7 % slow**: the two-length
pad-fixture audit gives `eps_eff` 4.01/4.07/4.13/4.33 (stripline) and
3.83/3.86/3.88/4.33 (microstrip) at 1/2/3/5 GHz against 3.660/~2.94, rising
with frequency, which is the finite edge-stitched middle-ground patch acting as
part of the return path.  At 5 GHz that is **~16 deg** of the 44 deg phase gap
(5.1 deg stripline + 11.3 deg microstrip, i.e. ~0.35 nH and 0.13 pF), not the
5-8 deg an earlier revision counted from the stripline alone.  The local port pad is
**excluded** by direct measurement: the same pad on a straight stripline gives
`|S11| = 0.0246` at 5 GHz, so at most ~7 % of the transition's 0.3414.  The
+0.68 nH / +0.81 pF therefore sits in the **junction model itself**.
`tools/deembed_gate7_port.py` is the scaffold for a Thru/Reflect/Line set (the
two-length pad solve is ill-posed: 63/82 ohm against 52/56, residual 0.84).
Artifacts: `validation/gate7/cst/`.

### The 5 mm reference planes: full-width-port PASS at 1-2 GHz (2026-12-12)

This table used the full-width edge ports.  The current Gate 7 table is the
unified local-pad baseline in "Gate 7 closing plan, AP 0-AP 5" below; it moves
2 GHz to FAIL.

The openEMS CSV is de-embedded to **5 mm from the transition**, so the
like-for-like geometry is 5 mm of stripline + transition + 5 mm of microstrip,
not the full 15 + 15 mm lines.  The 5 mm model (20 + 20 cells, 0.25 mm, 2139
unknowns, 146 s per point, FFT matvec + direct LU):

| f | model `|S11|` | openEMS `|S11|` | `|dS11|` | model `|S21|` | openEMS `|S21|` | `|dS21|` | Gate 7 |
|---:|---:|---:|---:|---:|---:|---:|---|
| **1 GHz** | **0.0132** | 0.0162 | **0.0030** | **0.9999** | 0.9988 | **0.010 dB** | **PASS** |
| **2 GHz** | **0.0519** | 0.0129 | **0.0390** | **0.9984** | 0.9992 | **0.006 dB** | **PASS** |
| 3 GHz | 0.1408 | 0.0113 | 0.1295 | 0.9893 | 0.9997 | -0.091 dB | FAIL S11 |
| 5 GHz | 0.4488 | 0.0202 | 0.4287 | 0.8892 | 1.0000 | -1.020 dB | FAIL |
| 10 GHz | 0.8464 | 0.0612 | 0.7852 | 0.4547 | 1.0017 | -6.86 dB | FAIL |

Power is 0.9999 at 1 GHz.  Phase is documented separately: the model's 1 GHz
`arg S21 = -30.1 deg` against -45.1 deg includes the transition group delay.
The plain line at 5 GHz also passes with the calibrated modal port
(`|S11| = 0.0199` vs 0.0299, `|S21| = 0.9756` vs 0.9978, -0.195 dB), so the
3-10 GHz gap is the via/antipad/return-current model, not the port or the mesh.

**The 30 mm full-line model's `|S11| = 0.102` is the line-end port plane, not
the reference plane.**  Its Y renormalises to 0.087 at 52 ohm; the 5 mm model
at the actual openEMS planes is 0.0132.  The 30 mm full-line number is a
port-plane measurement, not the device reflection.

**Modal and matched-port attempts are not usable.**  The 5 mm line is too
short for the two-plane stripline modal read (1 GHz `S11 = 0.0654`,
`S21 = 0.9983`, power 1.0009).  The 10 mm matched model (per-row load vias,
stripline modal) gives 1 GHz `S11 = 0.0606`, `S21 = 0.9911` (power 0.9860)
and 5 GHz `S11 = 0.7032`, `S21 = 0.3912` (power 0.6476); the 5 GHz result is
non-passive.  The 5 mm full-width edge table above is the Gate 7 result; the
3-10 GHz via/return is open.

**Port-reference diagnostic (2026-12-12).**  The 5 mm **3-layer microstrip
line without the via** reads `S11 = 0.281` at 5 GHz with the bottom-PEC line
port; the single-layer line on the same mesh is 0.072.  A **local-ground gap
port** (0.5 mm pad on the strip layer, via to the middle ground, driven
differentially against the line) gives **0.101** on the same 3-layer line.
The 5 mm transition's 0.449 is therefore roughly port (~0.18) + via (~0.17) +
line Z0; a 0.5 mm edge fence does not change it (0.453).  `Port.negative_olds`
is the library hook for the differential/local-ground port
(`tests/test_port_load.py`).

**Local-ground ports are integrated on both ends.**  At 5 GHz the 5 mm
transition with `local_msl_port=True` reads `|S11| = 0.359`,
`|S21| = 0.928` (power 0.9896) against 0.449 / 0.889 before.  Adding the same
pad at the stripline end (`local_sl_port=True`, pad via upwards to the middle
plane) gives **`|S11| = 0.341`, `|S21| = 0.933`** (power 0.9864); the
stripline pad alone contributes ~0.018, while the 5 mm stripline line with the
standard line port reads 0.133.  The remaining via/transition term is ~0.24.

**The via body is a negative prototype.**  Eight filaments on the 0.25 mm
cylinder with a shared strip node (`allow_shared_h`) give 5 GHz
`|S11| = 0.622` (all filaments to both junction rows) / **0.806** (nearest
row) against 0.341 for the thin wire.  The assembler's single-radius rule
forces the filaments to r = 0.25 mm, so they overlap on the cylinder.  A
workaround with all verticals at 0.05 mm and a separate 0.25 mm cylinder
radius (`via_body_radius_m`) gives **0.3975 / 0.9144**, still worse than
0.341 / 0.933.  The true per-element-radius assembly now groups the verticals
by radius (0.05 mm filaments, 0.25 mm pads/stitches; `vv`/`cross` per group,
cross-group via-via coupling as a block-diagonal approximation).  The true via
body gives **0.3928 / 0.9118**, still slightly worse than **0.341 / 0.933**.
The via surface-current distribution is not the 5 GHz bottleneck; the
remaining ~0.24 is the ground return / antipad / junction.  An antipad sweep
at 5 GHz (0.4 / 0.8 / 1.0 mm -> 0.349 / 0.335 / 0.337 against 0.341 at the
published 0.625 mm) shows no lever, and the a3-style cell-node weld with two
cells of microstrip overlap before the via is worse (0.749 / 0.635).  The
thin-wire edge weld remains the 5 GHz model (0.341 / 0.933, openEMS
0.0202 / 1.0000); the 3-10 GHz junction/return is still open.  The full-width
1-2 GHz table above is historical; the unified local-pad table below is the
current Gate 7 table.

### Gate 7 closing plan, AP 0-AP 5 (2026-12-13)

The plan `docs/Gate7_Abschlussplan.odt` was worked through AP 0-AP 6.  The
unified table (`tools/check_gate7_5mm.py`, Y matrices in `validation/gate7/`,
summary in `validation/gate7/SUMMARY.md`) is below.  **Reference-plane
correction (2026-12-13, `Gate7_Annahmen_Pruefplan.odt`):** `MeasPlaneShift` is
measured from the port `start`, so the published `ems_strip2msl.csv` has its
planes at **±10 mm**, not ±5 mm.  A new run with `meas_shift = 10000` um gives
`validation/reference/ems_strip2msl_5mm.csv`; the table below uses that 5 mm
reference.  The 1 GHz point still passes (dS11 0.0112); 2-10 GHz still fail.
The old 10 mm table is kept in `validation/reference/README.md` for the 10 mm
model.

| f/GHz | model `|S11|` | ref5 `|S11|` | `dS11` | model `|S21|` | `dS21`/dB | power | result |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.0283 | 0.0171 | 0.0112 | 0.9996 | 0.002 | 0.99994 | **PASS** |
| 2 | 0.0755 | 0.0157 | 0.0598 | 0.9969 | -0.025 | 0.99960 | FAIL |
| 3 | 0.1410 | 0.0157 | 0.1253 | 0.9893 | -0.092 | 0.99855 | FAIL |
| 4 (control) | 0.2227 | 0.0183 | 0.2044 | 0.9728 | -0.241 | 0.99602 | FAIL |
| 5 | 0.3414 | 0.0222 | 0.3192 | 0.9327 | -0.609 | 0.98644 | FAIL |
| 6 (control) | 0.6610 | 0.0263 | 0.6347 | 0.7348 | -2.684 | 0.97690 | FAIL |
| 8 (control) | 0.7473 | 0.0349 | 0.7124 | 0.6608 | -3.614 | 0.99516 | FAIL |
| 10 | 0.9110 | 0.0576 | 0.8534 | 0.3164 | -10.015 | 0.93004 | FAIL |

- **AP 0.** The local-pad baseline reproduces the published 5 GHz
  0.3414 / 0.9327 (power 0.9864); residuals are 1e-14.  The local pads improve
  5 GHz (0.449 -> 0.341) but move 2 GHz from 0.052 to 0.076, so 2 GHz is FAIL in
  the unified table.  The control points are 4 GHz 0.2227 / 0.9728, 6 GHz
  0.6610 / 0.7348 and 8 GHz 0.7473 / 0.6608; there is no narrow resonance dip
  between the mandatory points.
- **AP 1.**  De-embedding the 5 mm lines against the **5 mm reference** and
  fitting a symmetric pi gives `dL = +0.51 ... +0.92 nH` and
  `dC = -0.33 ... +0.16 pF`; the model has **too much series inductance**, not
  too little shunt capacitance.  The old 10 mm-reference fit
  (`dC = -0.78 ... -0.91 pF`) was an artifact of comparing the 5 mm model to
  the 10 mm reference; the AP 3 surface-charge route was aimed at the wrong
  element.  Pi-fit residual is 6-18 mU.  The 0.5 nH at 1 GHz is ~3.6° of phase,
  the 0.9 nH at 5 GHz ~32°, consistent with the measured phase error.
  **Mode note:** the Sonnet/CST cross-check shows the published openEMS
  reference is the **52.03-ohm symmetric 3.66** line; the 63.56-ohm result is
  the separate like-for-like air-gap model (`lfl_strip2msl.m`), whose
  height=512 port is mismatched.  The model's line is therefore the right one
  for Gate 7, and the fitted series L is the **via/port**, to be removed by TRL
  de-embedding; the lfl air-gap model is not the primary fix.
- **Pad fixture (2026-12-13).**  A straight line with a local pad at each end
  isolates the port pad (`src/mom2d/pad_fixture.py`,
  `tools/check_pad_fixture.py`).  The pad is a **shunt capacitance of
  0.105-0.119 pF** from 1 to 5 GHz (stripline and microstrip), with a 1-2 %
  Y-consistency check.  At 5 GHz that is only j3.6 mS.  The AP 1
  **0.5-0.9 nH is therefore the via/junction/return path**, not the local
  pad; TRL de-embedding would remove only ~0.11 pF and is not the main fix.
  The next target is the via/return model.
- **Via barrel vs return (2026-12-13).**  The field-based constant-current
  via impedance `Z_via = 1^T Z_vv 1` gives **L = 0.134 / 0.138 / 0.110 nH**
  at 1/5/10 GHz.  The via barrel is only ~0.13 nH; the AP 1 0.5-0.9 nH is
  4-7x larger, so the excess is the **return/junction loop** (middle ground,
  antipad, stitching/side wall), not the barrel.  This is why the via-body
  and surface-via variants did not fix 5 GHz.  openEMS uses **continuous PEC
  side walls** (`BC y=PEC`); the MoM model approximates them with discrete
  edge stitching.  Next: the via-to-strip overlap / solid-conductor junction,
  not another barrel or side-wall variant.
- **AP 2.** 0.125 mm cells at 3 GHz give **0.2048 / 0.9783** against
  0.1410 / 0.9893 at 0.25 mm.  No fine-grid gain; the error is in the
  transition, and 0.25 mm stays.
- **AP 3a/3b.**  These variants target the old ΔC diagnosis; with the
  corrected AP 1 fit (series inductance dominates) they are historical probes.
  Surface via with `excess="axis"` gives 5 GHz
  **0.5717 / 0.8166**.  The variable excess (`excess="surface"`) gives
  **0.2676 / 0.9576** (S21 passes); `rho_cut = 0.5 mm` gives 0.5496 / 0.8315;
  the attached-row hybrid (`--surface-hybrid`) gives **0.2318 / 0.9645**
  (power 0.9839), the best 5 GHz S11.  Across the band the hybrid is
  inconsistent: 1 / 2 / 3 / 10 GHz are
  0.5481 / 0.3001 / 0.1854 / 0.8463 (S21 0.8364 / 0.9539 / 0.9822 / 0.4438).
  An axis surface background is worse (0.5659 / 0.8206), and adding the
  1.13 nH junction return to the hybrid is worse (0.2822 / 0.9536).  Denser
  ground stitching is also worse: step 2 (0.5 mm) gives 0.3819 / 0.9130 and
  four local vias at ±1 mm give 0.3584 / 0.9259 against 0.3414 / 0.9327 at
  step 4 (1 mm); step 1 collides on one rooftop.
- **AP 3c.** The 6 mm isolated link must have `|S21| > 0.9` at 1/3/5 GHz.  The
  axis form gives **0.731 / 0.984 / 0.992**; the variable surface gives
  0.092 / 0.302 / 0.558, the `rho_cut` blend 0.650 / 0.971 / 0.993, and the
  full variable hybrid 0.093 / 0.302 / 0.572.  The AP 3b one-row junction rule
  (single attached row -> full axis cross; two or more -> variable attached
  rows) gives **0.731 / 0.984 / 0.993**.  **3 and 5 GHz pass; 1 GHz remains
  below 0.9** (the series-via charge).  A 0.25 mm / two-row link at 1 GHz is
  worse (0.549), so the failure is not the 0.5 mm mesh.
- **AP 5.** The `via_link` lumped model (fixed series `R + jwL` between the two
  strip junction nodes, current continuity through two internal ports) at the
  via-line value `L = 0.059 nH` gives 1 / 2 / 3 / 4 / 5 / 6 / 8 / 10 GHz:
  `|S11| = 0.0507 / 0.1012 / 0.1476 / 0.1764 / 0.4443 / 0.5601 / 0.4299 /
  0.3022`, `|S21| = 0.9987 / 0.9948 / 0.9889 / 0.9831 / 0.8595 / 0.8147 /
  0.8957 / 0.9388`.  Only 1 GHz passes; 5 GHz is worse than the thin wire.
  The best 5 GHz fit, `L = 2.0 nH`, reaches **0.1606 / 0.9518** but with
  6.8 % loss (power 0.9317); `L = 3.0 nH` is 0.2015 / 0.9451.  The lumped
  link is a **negative prototype**, not a Gate 7 model.
- **Junction return.** A calibrated shunt reactance at both junction nodes
  (negative C is the equivalent local ground-return inductance) confirms the
  same scale: at 5 GHz, `C = -0.9 pF` (L = 1.13 nH) gives
  **0.1633 / 0.9819** (power 0.9908); `-1.2 pF` 0.2011 / 0.9745 and
  `-1.5 pF` 0.2279 / 0.9683; `+0.9 pF` is worse, 0.4982 / 0.8560.  The
  ground-via measurement (+31.0 ohm at 5 GHz, 0.99 nH) is the same order, but
  the best value is still 0.11 above the 0.05 gate.
- **AP 6.** This section, `docs/changelog.md`, `docs/adr/0015-series-via-charge.md`,
  `README.md` and `validation/gate7/SUMMARY.md` carry the results; the Y
  matrices and the scripts are under `validation/`.  The full suite is
  693 tests (25:40, 2026-12-13): 691 passed, 2 job-level surface-via tests
  failed because the hybrid coupling was implicit; making it an explicit
  `surface_hybrid` opt-in fixes them (`test_via_surface_job.py` 3/3, 279 s;
  together with the 23 targeted tests, 26 passed in 330 s).  The other 690
  tests were already green.

**Conclusion.** Gate 7 remains **open**.  The 1 GHz point is robust; 2-10 GHz
fail.  **The corrected AP 1 fit (5 mm reference) gives 0.5-0.9 nH too much
series inductance.**  The Sonnet/CST line cross-check resolves the two
cross-sections: the **published Gate 7 reference** (`StripLine2MSL.m`, no air
gap) is the **symmetric 52.03/3.66** line, and the MoM **52.95/3.66** matches
it.  The **63.56/3.368** result is the separate like-for-like air-gap model
(`lfl_strip2msl.m`), whose height=512 port launches the symmetric mode while
its line is the air-gap mode; that CSV is unusable.  The fitted 0.5-0.9 nH is
the **via/port**, not the lfl air-gap line.  The AP 3 surface-charge variants were aimed at the old shunt-C diagnosis and
are historical.  **AP 3b is partially implemented:** the one-row junction rule
passes the 6 mm link at 3/5 GHz (0.984 / 0.993) and keeps the 5 mm transition
at 0.2318 / 0.9645 at 5 GHz; the 1 GHz link is 0.731.  AP 5 is negative.  Next:
the **via-to-strip area contact** (the junction de-embedding shows MoM 1.00 nH
against CST 0.32 nH; the CST via has a half-disk contact, the MoM via welds to
a single strip edge), then a fresh AP 1 and the Gate 7 table.  The local port
pad is excluded (0.0246 on a straight stripline), and denser stitching, a finer
grid, a different antipad, a volume via and a two-sided half-ramp basis have
all been measured and none closes the gap.

### Reference audit: the openEMS planes are at 10 mm, not 5 mm (2026-12-13)

The plan `docs/Gate7_Annahmen_Pruefplan.odt` was checked against the published
script `C:\openEMS\matlab\Tutorials\StripLine2MSL.m` and the port code:

- `line_length = 15000` um, `MeasPlaneShift = 5000` um.
- `AddStripLinePort`/`AddMSLPort` compute
  `measplanepos = start + direction * MeasPlaneShift`, i.e. the shift is from
  the **port start**, not from the transition.  The planes are therefore at
  **±10 mm**, not ±5 mm.
- `calcPort(..., 'RefImpedance', 50)` means both references are 50 ohm.
- Boundaries: x PML, **y PEC**, z PEC/MUR; substrate width 6 mm; the substrate
  box is 0.512 mm below the stripline and 0.254 mm above the middle ground.
  The published tutorial's zmin PEC is at **-0.512 mm** (no air gap); the
  separate like-for-like model `lfl_strip2msl.m` adds a **0.750 mm air gap**
  (bottom PEC at -1.262 mm).

The 1 GHz phase confirms the plane distance: the reference is −45.1°; a 10 mm
model gives −53.4°, a 5 mm model −30.1°.  A second openEMS run with
`meas_shift = 10000` um (planes at ±5 mm) is saved as
`validation/reference/ems_strip2msl_5mm.csv`; it gives −22.7° at 1 GHz.  The
5 mm model's phase is −28.8°, so the 5 mm reference is the correct counterpart
and the old `ems_strip2msl.csv` is the 10 mm reference.

The 5 mm reference and model table (using `ems_strip2msl_5mm.csv`):

| f/GHz | model `|S11|` | ref5 `|S11|` | dS11 | model `|S21|` | ref5 `|S21|` | dS21/dB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.0283 | 0.0171 | 0.0112 | 0.9996 | 0.9993 | 0.002 |
| 2 | 0.0755 | 0.0157 | 0.0598 | 0.9969 | 0.9999 | -0.025 |
| 3 | 0.1410 | 0.0157 | 0.1253 | 0.9893 | 0.9998 | -0.092 |
| 5 | 0.3414 | 0.0222 | 0.3192 | 0.9327 | 1.0004 | -0.609 |
| 10 | 0.9110 | 0.0576 | 0.8534 | 0.3164 | 1.0023 | -10.015 |

The 1 GHz pass remains; 2-10 GHz still fail.  The phase error, however, grows
with frequency: model minus reference −6.1° at 1 GHz, −12.8° at 2 GHz, −20.3°
at 3 GHz, −44.2° at 5 GHz.  That is not a fixed via delay; it is the local
port/pad/via transition.  The plain microstrip check
is clean: a **20 mm** model (planes ±10 mm) matches `ems_msl.csv` to 0.2° at
1 GHz, 0.5° at 2 GHz and 3.5° at 5 GHz; the earlier 15 mm comparison was a
plane-length artifact.  The remaining phase is therefore in the local
port/pad/via transition, not the microstrip kernel.

The **published tutorial** has no air gap; the current
`transition_ground_plane` uses a homogeneous 1.278 mm layer with the PEC
0.512 mm below the stripline, which matches the published reference.  The
**like-for-like** model `lfl_strip2msl.m` adds a 0.750 mm air gap; adding it
as a second layer raises `NotImplementedError: a vertical node must lie in
layer 0` for the stitching vias, so the lfl air-gap model is not yet
representable.  The reference is slightly active at 10 GHz
(`|S21| = 1.0023`).

**Reference convergence.**  A 125 um mesh (3.18 M cells) against the 250 um
reference changes `|S11|` by at most 0.025 (10 GHz), `|S21|` by at most
0.013 dB and the phase by at most 5.44°.  That is inside the 0.05 S11
tolerance, so the reference is converged for Gate 7; the fine CSV is
`validation/reference/ems_strip2msl_5mm_fine.csv`.

**Sonnet Lite, HFSS and CST line cross-checks (2026-12-13).**  Sonnet Lite 17.56
(`em.exe`) on the same stripline cross-section, 0.5 mm wide, 4.996541 mm long,
50 ohm ports:

| cross-section | eps_eff | Z0 / ohm |
|---|---:|---:|
| symmetric 0.512 / 0.512 (published tutorial) | 3.65891 | **51.95** |
| 0.512 / 0.512 + 0.750 air (like-for-like model) | 3.36765 | **63.56** |

CST 2021.5 confirms both with a 20 mm line and waveguide ports: **52.28 /
3.660** (symmetric) and **64.66 / 3.346** (air gap); see the line-mode audit
above and `validation/gate7/cst/`.

The symmetric result matches the published tutorial and the MoM line data
(52.96 ohm, eps_eff 3.66) to 2 %.  The **mode identification** is the key:
openEMS's port reports `port.ZL = 52.03` ohm, and the published tutorial's
lower PEC is at -0.512 mm, so port and line are both the symmetric 3.66
mode.  The 63.56 ohm / 3.368 result is the **separate like-for-like model**
`lfl_strip2msl.m` with the 0.750 mm air gap; its height=512 port launches the
symmetric mode while its line is the air-gap mode, which is why
`ems_strip2msl_lfl_coarse_UNUSABLE.csv` is unusable.  The MoM model's
52.95 ohm / 3.66 is therefore the **right line for Gate 7**; the remaining
44 deg phase error at 5 GHz is the **via/port**, not the air-gap line.

**HFSS cross-check.**  The 20 mm driven-modal line in `hfss_line2.py` includes
the AirGap box and the lower PEC at -1.262 mm, i.e. it is the **like-for-like
air-gap** geometry, not the published tutorial.  It solves to S11 = 0.07,
S21 = 1.00 at 10 GHz, phase +100 deg.  The air-gap line phase over 20 mm is
-439 deg (wrap -79 deg); +100 deg is that value after a 180 deg port-polarity
flip.  The symmetric 3.66 line would be -459 deg (wrap -99 deg), not a 180 deg
flip.  HFSS therefore confirms the **air-gap** line, not the published
reference; the Z0 report export is still open.

**Reference-impedance caveat.**  openEMS's own port reports `port.ZL = 52.03`
ohm and `calcPort(..., 'RefImpedance', 50)` leaves `ZL_ref = 52.03`; the CSV
`uf.ref/uf.inc` is line-referenced at **52.03 ohm**, not 50.  Renormalising
the model to 52.03 gives 0.349 at 5 GHz against 0.341 at 50, so the 50-ohm
choice is not the main error, but the reference plane/impedance pair must be
fixed for the final table.  Projects/logs: `validation/gate7/sonnet/`.

### The 30 mm full-line measurement (2026-12-12)

The 30 mm geometry is now the published openEMS one: 15 + 15 mm lines, 0.5 mm
wide, 0.254 / 0.512 mm substrates, `eps_r = 3.66`, via radius 0.25 mm,
antipad 0.625 mm, middle ground as an ordinary conductor with the hole, 6.5 mm
wide with 60 edge stitching vias (the PEC side walls), and full-width gap
ports.  6603 unknowns, **1333 s** with the FFT matvec and one direct LU
(`tools/check_gate7_30mm.py`).

| 1 GHz | model | openEMS | difference | Gate 7 |
|---|---:|---:|---:|---|
| `S11` | `0.0674 - 0.0770j` (`|S11| = 0.1023`) | `0.0121 - 0.0107j` (`|S11| = 0.0162`) | **0.086** | **FAIL** (0.05) |
| `S21` | `0.1330 - 0.9857j` (`|S21| = 0.9947`) | `0.7055 - 0.7070j` (`|S21| = 0.9988`) | **-0.036 dB** | **PASS** (0.5 dB) |
| power | 0.9998 | 1.0000 | | |

The S11 gap is mostly the line, not the transition: the 0.25 mm / 2-row line
is 56.44 ohm (+5.3 %) while the openEMS line is about 52 ohm.  The same model
at 0.125 mm / 4 rows gives 53.96 ohm (+0.6 %).  Renormalising the saved 2x2
port admittance separates the two effects:

| `z0` / ohm | `|S11|` | `|S21|` | `|dS11|` | `|dS21|` / dB |
|---:|---:|---:|---:|---:|
| 50.00 | 0.1023 | 0.9947 | 0.0862 | -0.0360 |
| **52.00** | **0.0872** | **0.9961** | **0.0711** | **-0.0235** |
| 56.44 | 0.1063 | 0.9943 | 0.0901 | -0.0396 |

The minimum at 52 ohm is still 0.071 above the reference: the via/junction
reflects, not only the line.  The S21 magnitude is already inside the Gate 7
threshold.  The phase is documented separately: `arg S21 = -82.3 deg` at the
line-end ports against -45.1 deg at the openEMS 5 mm reference planes.

**The surface-via path is a negative prototype here.**  The a3 breakthrough
(`surface_via=True`) gives `|S11| = 0.795` / `|S21| = 0.606` at `nseg=2` and
0.971 / 0.238 at `nseg=6`, against 0.102 / 0.995 for the thin wire.  The a3
job uses a cell-node merge at one cell; this model uses a two-row node merge at
the junction edge, and the surface cross does not compose with it.  The option
stays off.

The job's lumped line port is **not** a like-for-like port: with the same
30 mm geometry it reads `|S11| = 0.33`, because its return is the bottom PEC
and the interior ground plane floats.  The full-width gap port with edge
stitching is the physical model; the earlier 12 mm a3 surface-via numbers are
a transition proxy, not the openEMS comparison.

### Reference search, 2026-10-30

What the search found, and what it implies for the order of work.

**Candidates.**

1. **openEMS, "Stripline to MSL Transition" tutorial** (wiki.openems.de,
   CC-BY-SA). The geometry is given as a runnable script, not a figure:
   `line_length` 15 mm, `msl_width` 0.5 mm on 0.254 mm, `strip_width` 0.5 mm on
   0.512 mm, `eps_r` 3.66 (RO4350B), `tan_delta` 1e-3 at 2.45 GHz, via radius
   0.25 mm, antipad 0.625 mm, f_max 10 GHz, reference plane 5 mm from the
   transition. The published result is a plot of `|S11|`/`|S21|` (return loss
   > 23 dB to 20 GHz). **This is the best reproducibility on offer**: a public
   script that regenerates the geometry exactly, from an independent method
   (FDTD, against our MoM).
2. **toammann/Multilayer_SMA2Microstrip** (GitHub, CC0). Measured and simulated
   SMA-to-microstrip on a 6-layer FR4 stack, with KiCAD/FreeCAD/openEMS models
   and VNA data. Reproducible in principle; the geometry includes a *connector*,
   which is outside this solver's class.
3. **IEEE P370** (open-source de-embedding + "gold-standard" library). The
   library is fixtures (2x-thru, open, short, load) for de-embedding, not a DUT
   with a via. Useful for processing a future coupon, not as a reference itself.

**Two prerequisites this exposed, and they change the order.**

* **Every via transition to a second layer needs two horizontal metal planes.**
  The stripline-to-MSL structure has a buried stripline and a top microstrip.
  `README` lists "one z-plane of horizontal unknowns per run — multi-plane
  structures are implemented but untested (A3)", and a grep of `src/`, `tests/`
  and `tools/` finds no `layer_z_m` with more than one entry: the capability has
  never been exercised. Gate 7 cannot start with a via transition until it is.
* **A measured coupon needs Gate 6 first.** The model is lossless — no copper
  loss, and `tan delta` is carried in the kernel but never gated. Comparing
  `|S21|` against a measurement would fail on the loss alone, by design. Against
  another *simulation* with ideal ports and a small loss tangent (openEMS at
  1-5 GHz), that problem does not arise.

**Recommended target and order.**

1. Exercise multi-plane assembly on a trivial two-plane structure (a strip on
   layer 0, a strip on layer 1, one via): does it assemble, is it reciprocal, is
   the block conditioned? This is the A3 gate that was never run.
2. Reproduce the openEMS stripline-to-MSL geometry and compare `|S11|` and
   `|S21|` at 1-5 GHz against the published curve. Gate 7's criterion
   (`|dS11| < 0.05`, `|dS21| < 0.5 dB` to 10 GHz) cannot be met above ~3 GHz
   while the port carries 2.3 nH of unresolved reactance, so the first pass is
   diagnostic: it says whether the *kernel and geometry* are right, with the
   port's known error subtracted.
3. Only then a measured coupon (Gate 6 first, so the loss is modelled).

The value of the openEMS case is that it is a *model*, not a measurement: both
sides have idealised ports, so a disagreement points at the physics rather than
at a connector.

### A3 is not "untested", it is unusable — and the reference exists (2026-10-30)

**The reference is generated.** The openEMS tutorial was run headlessly with the
installed Octave (`C:\openEMS\octave-4.2.2`), 70 s for 529,935 FDTD cells, and
the S-parameters exported as numbers rather than read off a picture:
`validation/reference/ems_strip2msl.csv`, 1601 points 0-10 GHz, with the model
and the regeneration recipe in the README beside it. `|S11|` is -35.8 dB at
1 GHz, `|S21|` -0.01 dB, phase slope -45 deg/GHz (0.125 ns across 29 mm), which
is the right order for `eps_eff ~ 2.8` — the reference checks itself.

**The A3 question is answered, and the answer is worse than "untested".**
`pair_bases` passed a *single* `z` for both source and observer, so a second
plane was never wired through the kernel at all. That is now fixed (both planes
are passed, and `z != 0` falls back from the tabulated path to `spatial`). Then
two two-plane structures were run and neither finished: 80 unknowns exceeded
30 minutes, and a reduced 20-unknown version exceeded 40.

`tools/check_multiplane_cost.py` measures why, in seconds:

| entry point | planes | per radius |
|---|---|---|
| `spatial_assembly` (tabulated) | `z = z' = 0` | **10 µs** |
| `spatial` (reference) | `z = z' = 0` | 5.8 ms |
| `spatial` (reference) | `z = z' = 0.4 mm` | **33 ms** |

A factor 3,300 between the tabulated path and a buried plane, and a near pair
passes hundreds of radii per call: 20 unknowns already implies ~45 minutes,
which is exactly what was observed. A 15 mm two-plane transition would be hours
to days.

So multi-plane needs a **table over `(rho, z, z')`**, not a plumbing fix. That is
a kernel extension of the same order as the original radial tabulation, and it
is the real gate in front of any two-plane comparison.

**The table is built and validated; the assembly is still too slow.** `prepare`
now takes `planes=[...]` and tabulates one radial table per `(z, z')` pair
(4 pairs for two planes, 13 s at `n = 200`). Against the reference integral:

| pair | `GA` rel. error | `Gq` rel. error |
|---|---|---|
| 0.00 / 0.00 mm | 5.8e-5 | 5.6e-2 (n = 200) |
| 0.00 / 0.40 mm | 2.0e-4 | 2.5e-4 |
| 0.40 / 0.40 mm | 5.7e-4 | 4.5e-4 |

So the tabulation is right. But the assembly of the same 20-unknown two-plane
structure **still exceeded 30 minutes** with a coarse table and `prepare`
disabled, which means the cost is in the per-pair work, not in the table or the
prepare step. That is a second, separate problem (most likely the per-cell-pair
call pattern) and it is not solved.

What is committed: `prepare(..., planes=...)`, a pair-keyed table, and a
`spatial_assembly` that uses it (and says which planes are missing instead of
raising "z = 0 only"). The `z = 0` path is unchanged -- 172 tests pass. What is
*not* committed as done: a usable multi-plane assembly. Gate 7's two-plane
comparison stays blocked, now with a precise reason and a measured table
underneath it.

**The table was never consulted.** With the table in place the assembly was still
over 30 minutes, and the reason was one line: `_green_pair` routed to
`spatial_assembly` only when *both* planes were zero and sent every other pair to
the direct integral. Per pair, measured:

| pair | before | after |
|---|---|---|
| near, same plane | 9.8 ms | 9.8 ms |
| near, cross plane | **358,627 ms** | **9.4 ms** |
| far, cross plane | 30,937 ms | 3.2 ms |

A factor of 38,000 on the near cross-plane pair. With that fixed, a 32-unknown
two-plane structure assembles in **272 s** with reciprocity 2.2e-16, where
before it did not finish in 30 minutes.

So multi-plane is usable at small sizes, and the cost is now dominated by
`prepare` (one radial table per plane pair).

**What that does and does not establish.** `tools/check_two_planes.py` assembles
a 40-unknown two-plane structure in 264 s and it is reciprocal to 8e-12 -- the
block is well formed. The *physical* checks in the same script (planes see
different environments, mutual impedance falls with separation) are **vacuous as
built**: both strips are 1.2 mm long, the average of the self-impedances is
~0.004j ohm, and the mutual term rounds to zero, so "planes differ" compares two
zeros. A driven structure -- a strip with a source and a return path, not a
floating sheet -- is needed before those checks mean anything.

So: multi-plane assembles and is reciprocal; its physics is not yet validated.
That is the state, and it is a real step from "raises `z = 0 only`".


**Consequence for Gate 7.** The chosen reference needs two planes, so it cannot
be compared yet. The first external comparison will therefore be the
**single-plane** half of it -- the 0.5 mm microstrip on 0.254 mm RO4350B, which
this solver can model today -- with the transition deferred until the `(z, z')`
table exists. The reference data for that case is the microstrip half of the
same model and can be generated from it.

### The horizontal port does not transmit (2026-10-30)

The first attempt at a plain microstrip two-port fails, and the failure is
informative. `ModalPort` on the end-edge rooftops, driven through `solve_ports`
(the construction `tests/test_phase5.py` uses), gives an almost open circuit on
every configuration tried:

| kernel | strip at | `|S11|` | `|S21|` | `Z11` |
|---|---|---|---|---|
| `LayeredGreen` | `z = 0` | 1.0000 | 0.0007 | -j4753 ohm |
| `PecGroundGreen` | `z = h` | 1.0000 | 0.0058 | -j1348 ohm |

The second row is the configuration the port path was written for, so this is
not a convention mismatch in a new module -- the port itself does not launch a
travelling wave along a line.

What that means for the record: the "full-width port" was validated on an *open
stub* (the `-j666 ohm` input impedance of an electrically short open line,
Section 10), never on a *through* line. Every S-parameter this project has
quoted -- including the via-launched ones -- comes from `via_line_two_port`,
which drives the via, not from this port. So the horizontal port is a second
"implemented but never exercised for what it is needed" case, like A3.

Consequence: the microstrip reference (`validation/reference/ems_msl.csv`) is in
the repository and self-checked, but there is no working two-port to compare it
against yet.

**And the port is not merely weak, it is not the line at all.** Driving one port
of an open stub and reading its own impedance, for three lengths at 1 GHz:

| cells | L | `Z11` | `|Z11|` | analytic `-jZ0 cot(beta L)` | ratio |
|---|---|---|---|---|
| 8 | 1 mm | -j4687 | 4687 | 1738 | 2.7 |
| 16 | 2 mm | -j4448 | 4448 | 810 | 5.5 |
| 32 | 4 mm | -j4316 | 4316 | 390 | 11.1 |

`|Z11|` is **independent of the length** -- it falls 8 % while the line grows by
4x. A stub's impedance must fall as `1/L`. What the port measures is a fixed
shunt capacitance of about **34 fF** (1/(omega*4687) at 1 GHz), i.e. the charge
on the port rooftop, not the wave on the line.

The **delta gap**, for comparison, does the opposite and is equally wrong:

| port | 8 cells (1 mm) | 16 cells (2 mm) | analytic |
|---|---|---|---|
| delta gap | 0.4 ohm | 0.4 ohm | 1738 / 810 ohm |
| modal (full width) | 4687 ohm | 4448 ohm | 1738 / 810 ohm |

0.4 ohm is a short: the one-cell gap shorts the line, which is the defect this
file already records for the delta gap as a *feed*. So neither horizontal port
launches a wave -- one shorts the line, the other measures the charge on its own
edge.

This also corrects the earlier reading of the modal port: the "-j666 ohm, the
correct open-circuit input of a short open line" in Section 10 was that same
capacitance at a different geometry, not the stub. The number looked right; the
mechanism was never the one claimed.

So the horizontal port does not launch the line at all, and the "full-width port
fixes the point-feed defect" statement in this file refers to the *via* path,
where the excitation is the vertical chain. The horizontal path needs a
redesign -- drive the line's own mode (`line.py` already builds the uniform
current and uniform charge modes) rather than a lumped voltage on an edge
rooftop, and measure the current where the mode is clean.

### The modal decomposition turns the same current into a line (2026-10-30)

The redesign above was implemented as post-processing, `src/mom2d/mode_port.py`:
two planes, `I(x) = A e^{-gamma x} + B e^{+gamma x}`, `Gamma_V = -(B/A) e^{2 gamma x}`,
`Z(x) = Z0 (A e^{-gamma x} - B e^{+gamma x}) / (A e^{-gamma x} + B e^{+gamma x})`.
It needs no new assembly and no new port -- only the solved current.

**First, the profile itself, and a retraction.** The earlier reading in this
file -- "the current falls 1.00 to 0.17 across four cells, so the line is not
represented" -- was measuring the *source region*. On the 32x4 strip the full
profile is

| plane | 0 | 2 | 6 | 10 | 14 | 18 | 22 | 26 | 30 |
|---|---|---|---|---|---|---|---|---|---|
| `abs(I)/abs(I0)` | 1.000 | 0.552 | 0.461 | 0.389 | 0.317 | 0.246 | 0.174 | 0.103 | 0.031 |

From plane 2 onward it is **linear** (slope -0.149 per mm) and extrapolates to
zero at **4.07 mm** on a 4.0 mm stub: that is a quasi-static open stub, exactly
the `sin(beta(L-x))` the decomposition assumes. The jump between planes 0 and 2
is the gap's local charge, which is what the lumped ports were reading all along.

**The open-stub gate, measured** (`tools/check_mode_port.py`, planes 3 and NX-4,
`Z0 = 53.62`, `eps_eff = 2.829`, `beta = 35.25 rad/m`, 1 GHz):

| L | `abs(Gamma)` | `arg Gamma` | `-2 beta L` | `abs(Z_in)` | analytic `-jZ0 cot(beta L)` | ratio |
|---|---|---|---|---|---|---|
| 1 mm | 1.0000 | -3.85 deg | -4.04 deg | 1596 | 1520 | 1.05 |
| 2 mm | 1.0000 | -7.91 deg | -8.08 deg | 776 | 759 | 1.02 |
| 4 mm | 1.0000 | -16.00 deg | -16.16 deg | 381 | 378 | 1.01 |

`|Gamma| = 1.0000` at every length, the phase is within 0.2 deg of `-2 beta L`,
and `|Z_in|` falls as `1/L` (log-log slope **-1.032**, want -1). **PASS.**

So the decomposition is a working *measurement plane*: it reads the wave, not the
source's charge, and the reference plane it defines is real. It is not yet a
*port*, because S-parameters need a matched termination and there is none.

**The termination, tried twice, and why neither can work.**

*Series sheet along the last two cells* (`R_s = Z0 w / l = 107.2 ohm/sq`): the
reflection stays `|Gamma| = 1.0000` even at `R_s = 500`. The reason is physical,
not numerical: an open stub has a **current node** at its end (the profile above
is 0.031 of `I0` there), so a series resistor has almost no current to dissipate.

*Delta-gap load at the end plane* (`Z += R g g^T`, `g = cell` on the end
rooftops): swept from 0 to 1e9 ohm, `|Gamma|` stays 1.0000 and the phase moves
0.5 deg. The load that would match the *gap* is about **18 kohm** (the matrix
entry scale), not the line's 53 ohm -- the same 34 fF of gap capacitance, one
level down.

A matched termination of a microstrip is a **shunt to ground**: a *vertical*
current, which the planar rooftop basis cannot represent. It needs a vertical
element with a lumped resistance (the `vertical.py` / `via_assembly.py` chain
already carries the basis and the strip coupling). That is the next
construction, and until it exists the line's S-parameters are predicted from
`(Z0, gamma)`, not measured.

### The shunt load terminates the line, and its minimum is `Z0` (2026-10-30)

The construction above works: a vertical chain (`via_sparams._chain`) welded to
the strip's end ramp by `assemble_block`, with a lumped resistance added to the
welded unknown. The unknowns of `BlockSystem.z` are physical currents (the `S`
rescaling buys that), so a series resistor at the junction is exactly
`Z[w, w] += R` -- no cell factor. Tool: `tools/check_matched_line.py`.

The gate needs no `Z0` in the loop. `R = 0` is a short, `R = inf` the open, and
the **minimum of `|Gamma|` over `R` is the line's own `Z0`**. Measured on a 1-row
strip (0.125 mm on 0.254 mm RO4350B), 32 cells (4 mm), 1 GHz, via radius 0.04 mm,
4 segments:

| R / ohm | `abs(Gamma)` | `arg Gamma` / deg |
|---|---|---|
| 0 (short) | 1.0000 | +164.45 (want +164.49) |
| 50 | 0.3667 | +164.63 |
| 100 | 0.0381 | +168.54 |
| 106 | 0.0094 | -177.59 |
| **108** | **0.0030** | -97.27 |
| 110 | 0.0101 | -32.90 |
| 150 | 0.1633 | -16.95 |
| 1e6 (open) | 0.9998 | -16.23 (want -15.51) |

Parabolic fit through the three smallest samples: **R = 107.95 ohm**. Hammerstad
for this geometry: **103.89 ohm**, i.e. **+3.9 %**. That is the mesh bias this
project already measured, not a new error: `line.py` records 3.4 % at two cells
per substrate height and 1.2 % at eight, and this run is at two.

`abs(B/A)` equals `abs(Gamma)` at every sample -- the decomposition's own
consistency check (a single reference plane has one reflection).

So the line now has a **matched termination**. Three consequences:

1. `Z0` is measurable from the reflection minimum, with no formula in the loop.
2. A two-port can be terminated, so S-parameters for a plain line become
   possible (the next construction: drive port 1, terminate port 2, de-embed to
   the reference planes openEMS uses).
3. The residual `abs(Gamma) = 0.003` at the optimum is the via's series
   reactance and the end fringing, not a mismatch of the line.

### The two-port, and the openEMS microstrip comparison (2026-10-31)

The two-port is the composition of the two pieces above: drive port 1 (the
full-width delta gap), terminate port 2 (the shunt load), read `S11` from the
modal decomposition at the reference plane and `S21` from the load voltage,

    S21 = V2 / V1 = I_load * R        (V1 = 1)

which is a measurement, not `e^{-gamma L}` substituted in: the load current comes
from the solve and its phase carries the propagation plus the junction.
Implementation: `src/mom2d/two_port.py`, gate `tools/check_msl_reference.py`.

**Self-test** on the 4 mm 1-row strip at 1 GHz, `R = 107.95`:

| quantity | measured | expected |
|---|---|---|
| `abs(S11)` | 0.0024 | ~0 (matched) |
| `abs(S21)` | 1.0002 | 1 (lossless) |
| `arg S21` | -7.67 deg | -7.76 deg (`-beta L`) |
| `abs(S11)^2 + abs(S21)^2` | 1.0005 | 1 |

**The comparison** on the reference's own geometry -- 0.5 mm on 0.254 mm
RO4350B, 15 mm, lossless, 0.5 mm cells (one row), the load chosen at each
frequency by the reflection minimum:

| f / GHz | R_opt / ohm | `abs(S11)` | `abs(S21)` | ref `abs(S11)` | ref `abs(S21)` | dS11 | dS21 / dB |
|---|---|---|---|---|---|---|---|
| 1 | 56.99 | 0.0049 | 1.0032 | 0.0299 | 1.0004 | -0.025 | 0.024 |
| 2 | 56.59 | 0.0031 | 1.0043 | 0.0277 | 0.9998 | -0.025 | 0.039 |
| 5 | 55.75 | 0.0039 | 0.9923 | 0.0299 | 0.9978 | -0.026 | -0.048 |

Gate (`abs(dS11) < 0.05`, `abs(dS21) < 0.5` dB): **PASS at all three points.**

The phase slope agrees to **1.6 % per millimetre** (2.019 against
2.052 deg/GHz/mm), which is the number that tests `eps_eff` rather than the
port.

**Two limits, recorded with the result rather than after it.**

* The line is **one cell wide** at 0.5 mm cells, so the transverse current is
  uniform by construction -- the constraint the Z0 work already identified. The
  `R_opt` of 56-57 ohm against Hammerstad's 53.6 (+5-6 %) is that constraint.
* The comparison is a **magnitude** check. The reference's phase includes about
  2.4 mm of feed at each end (its own self-check: 19.9 mm of electrical length
  for a 15 mm line), which this two-port does not have. Comparing phases needs
  the reference planes aligned first, and that is not done here.

So Gate 7's first external number exists and passes, on the single-plane
microstrip half of the reference. The via transition still needs the `(rho, z,
z')` table, and the phase comparison still needs the feed de-embedded.

### The open stub at resonance (2026-10-31)

A lossless open stub is a short at `beta L = pi/2`, so `|Z_in|` passes through
zero. That tests the **propagation constant across the band**, which the
microstrip comparison only checked as a slope at three points. The termination
is what made it reachable. Tool: `tools/check_stub_resonance.py`, 32x4 cells
(4 mm), 1 GHz steps from 8 to 12 GHz:

| f / GHz | `beta L` | `abs(Gamma)` | `arg Gamma` / deg | `abs(Z_in)` / ohm |
|---|---|---|---|---|
| 8.0 | 1.128 | 1.0000 | -128.04 | 26.13 |
| 9.0 | 1.269 | 1.0000 | -144.05 | 17.40 |
| 10.0 | 1.410 | 0.9999 | -160.06 | 9.43 |
| 10.5 | 1.481 | 0.9999 | -168.06 | 5.61 |
| 11.0 | 1.551 | 0.9999 | -176.07 | 1.84 |
| 11.5 | 1.622 | 0.9999 | +175.93 | 1.91 |
| 12.0 | 1.692 | 0.9998 | +167.93 | 5.67 |

`|Z_in|` minimum at **11.242 GHz** against the predicted
`c/(4 L sqrt(eps_eff)) = 11.139 GHz` (**+0.92 %**), and `|Gamma| = 1` at every
frequency (min 0.9998, the model is lossless). **PASS.** The `|Z|` at 8 GHz,
26.13 ohm, is within 2 % of `-j Z0 cot(beta L) = -j 25.6`.

### The buried stripline: two planes with a reference (2026-10-31)

The `(rho, z, z')` table lets the horizontal kernel evaluate at an interior
plane, so a stripline is representable: strip at `z = 0.512 mm` with
`top="pec"` (the upper ground at `z = 0`) and `bottom="pec"` (the lower ground at
`z = 1.024 mm`). Tool: `tools/check_stripline.py`, 4 mm x 0.5 mm, 4 rows,
`w/b = 0.488`, 1 GHz:

| per-via R / ohm | `abs(Gamma)` | `abs(S21)` |
|---|---|---|
| 148.28 | 0.1891 | 0.9944 |
| 180.06 | 0.0949 | 1.0007 |
| 211.83 | 0.0214 | 1.0044 |
| 254.20 | 0.0807 | 1.0074 |
| 317.75 | 0.1890 | 1.0098 |

Four vias in parallel: minimum at **54.76 ohm**, Cohn's centred-stripline
formula **52.96** (**+3.4 %**), `abs(Gamma) = 0.018`, `abs(S21) = 1.005`.
**PASS.** The first *buried* strip this solver has measured.

**The full stripline-to-MSL transition is not representable, and this is
recorded rather than approximated.** Its middle ground plane has a *local*
aperture (the antipad, radius 0.625 mm) around the via, and this kernel assumes
infinite uniform planes. A hole in a ground plane is a different class of
problem from a layered stack -- it needs either a local basis on the aperture or
a domain decomposition, not another plane. So `ems_strip2msl.csv` stays unused
and Gate 7's via transition stays open for a stated reason.

### The offset stripline: the asymmetric interior plane (2026-11-02)

The centred stripline is symmetric: the strip sits `b/2` from each plane, so the
two image series have the same length and a mistake in one can cancel against the
other. Move the strip to `h1` above one plane and `h2 = b - h1` below the other
and that symmetry is gone, which is the case the centred gate cannot see.

Same harness, `tools/check_offset_stripline.py`: 32 x 4 cells of 0.125 mm,
`b = 1.024 mm`, `w = 0.500 mm` (`w/b = 0.488`), `eps_r` 3.66, 1 GHz, `n_z = 11`,
`order = 2`.

**The reference shares no code with the MoM.** `tools/stripline_cross_section.py`
solves the cross-section by finite differences - no Green's function, no basis
functions, no matrix element in common. It is first-order convergent (the field
is singular at the strip edge), so it is quoted as the Richardson value
`2 Z0(2n) - Z0(n)`; the observed order is 1.97, and the centred result is
+0.34 % above Cohn with the gate's grid pair (`n = 20 -> 40`; +0.39 % at
`n = 40 -> 80`). Its own selftest also pins `h1 -> b - h1` symmetry (0.05 %),
independence from the far wall (0.001 %) and monotonicity towards the nearer
plane.

| `h1/b` | MoM `Z0` | FD `Z0` | absolute | `dMoM` | `dFD` | `d` error |
|---|---|---|---|---|---|---|
| 0.50 | 55.125 | 53.137 | +3.74 % | - | - | - |
| 0.30 | 49.254 | 47.349 | +4.02 % | -5.871 | -5.787 | -0.083 |
| 0.20 | 41.074 | 39.353 | +4.37 % | -14.050 | -13.784 | -0.267 |

**PASS on the change with offset**, which is the quantity the asymmetry tests:
the residuals are 0.08 and 0.27 ohm against a 2 % gate (1.10 ohm). **The
absolute level is not claimed to pass a 2 % band**: it is +3.7 to +4.4 %, the
same bias the centred gate already carried against Cohn (+3.4 %), reported here
rather than corrected.

**One thing is left unexplained and is recorded as such.** The bias *grows* with
offset. It is not the vertical discretisation: `n_z` 11 -> 21 with `order`
2 -> 3 moves the worst case by 0.06 % (41.074 -> 41.051). The termination via
lengthens as `h2` grows (0.512 -> 0.7168 -> 0.8192 mm), and the one-port
reflection fit sees the load resistor in series with that via, so the via's
reactance is a plausible cause - but it has not been measured in isolation, so it
stays a hypothesis. The gate above is unaffected either way, because it compares
differences taken with the same harness.

### Broadside-coupled striplines: the odd mode (2026-11-02)

The offset gate moves the strip between the planes; it does not put metal on
two planes at once. A **broadside pair** does: two sheets at `z_a` and `z_b`
between the same grounds, driven in phase (even) or antiphase (odd). The even
mode is the weak test -- the sheets shield each other and each sits near its own
ground. The odd mode puts the field *between* the sheets, and that is the
coupling this asks about.

Tool: `tools/check_broadside.py`; reference `tools/stripline_cross_section.py`
extended to two sheets with independent potentials (even `C = Q1 + Q2`, odd
`C = Q1` per strip). `b = 1.024 mm`, `s = 0.256 mm`, `eps_r` 3.66, 1 GHz,
`ncell = 24`, `n_z = 11`, `order = 2`.

| rows | `w` | mode | FD `Z0` | MoM `Z0` | `abs(Gamma)` | odd/even FD | MoM | error |
|---|---|---|---|---|---|---|---|---|
| 2 | 0.25 mm | even | 49.425 | 51.689 | 0.0212 | | | |
| 2 | 0.25 mm | odd | 43.938 | 46.764 | 0.0089 | 0.8890 | 0.9047 | **1.57 %** |
| 3 | 0.375 mm | even | 42.220 | 43.935 | 0.0270 | | | |
| 3 | 0.375 mm | odd | 33.857 | 35.625 | 0.0098 | 0.8019 | 0.8109 | **0.89 %** |

**PASS** on the odd/even ratio (gate 3 %), and it improves with the wider strip
(1.57 % -> 0.89 %), which is the direction a discretisation error should take.
The absolute levels carry +4.1 to +6.4 %, the same harness bias the centred and
offset gates carry (+3.4 %, +3.7 to +4.4 %), and are reported rather than
corrected. The control -- the same harness with **one** layer at `z = 0.384 mm`
-- returns 74.845 against the FD's 71.436 (**+4.77 %**, `abs(Gamma) = 0.0125`),
so the harness itself is calibrated before the two-plane numbers are quoted.

**A failure worth recording.** The first version terminated only the first row
of each strip. The remaining rows were left open, the reflection never dipped,
and `abs(Gamma)` was 1.0000 at every guess. The odd/even *ratio* then came out
identical to the reference (0.8890 against 0.8890) and the gate printed **PASS**
-- because a total reflection is scale-invariant and cancels in the ratio. That
is the exact failure mode a ratio-only gate invites, and it is why the control
and `abs(Gamma)` are printed. Every row is now terminated, and each termination
is checked by the dip.

**Termination geometry.** A via from the lower strip down to the bottom plane
crosses the upper strip's plane, and two vias to opposite grounds at the same
`(x, y)` overlap in `z` and would short the pair. Layer 0 therefore terminates
at `x = length + 0.5 cell` and layer 1 at `length + 1.5 cell`, both beyond both
strips, each welded to its row's terminal rooftop. The half-cell offset is the
same class of approximation the stripline gate already carries.

### Two traces on two layers: NEXT agrees, FEXT does not (2026-11-02)

A 3-layer board: trace on L1 (`z = 0`), trace on L2 (`z = 0.254 mm`), ground on
L3 (`z = 0.508 mm`), traces 10 mm long and 2 mm apart, one cell wide. Port 1
drives L1; ports 2, 3 and 4 are 50 ohm loads at L2-near, L1-far and L2-far.
Reference: `tools/coupled_line.py`, a 2-D finite-difference capacitance matrix
plus the multiconductor transmission-line equations (no shared code).

| f | quantity | solver | 2-D | difference |
|---|---|---|---|---|
| 1 GHz | S21 NEXT | -43.2 dB | -40.0 dB | 3.3 dB |
| 1 GHz | S41 FEXT | -46.1 dB | -58.5 dB | **12.4 dB** |
| 1 GHz | S31 through | -0.8 dB | -0.5 dB | 0.3 dB |
| 1 GHz | S11 | -12.4 dB | -18.9 dB | 6.5 dB |
| 3 GHz | S21 NEXT | -38.6 dB | -34.1 dB | 4.5 dB |
| 3 GHz | S41 FEXT | -40.3 dB | -52.7 dB | **12.4 dB** |

**Partial pass, recorded as partial.** NEXT is within 3-4.5 dB, the through
within 1.5 dB, but FEXT is ~12 dB high and in the solver FEXT is almost equal to
NEXT. For a quasi-TEM line with unequal modal velocities FEXT should be well
below NEXT, so the solver is producing a symmetric coupling the reference does
not. Candidates, in the order worth testing: (a) the strip is one cell wide, so
the transverse current is uniform and the odd-mode edge concentration is
missing; (b) the 2-D model keeps only the quasi-TEM mode; (c) a residual
coupling path at the termination vias (three vias share two rows).

The convention matters here: both models use the solver's port definition, a
**1 V ideal source** with `S21 = V2/V1`, not 50 ohm power waves, so `|S31|`
near one means "through" and `sum |S|^2 = 1` does not apply.

**Follow-up, 2026-11-02: the transverse profile is supported, not proven.** The
suspicion was that the 1-cell-wide strip (uniform transverse current) causes the
FEXT/NEXT equality. Four rows per trace is the first row count that can move a
symmetric profile, and it needs a *bundle* port. Two attempts:

* per-row sources behind `Z0/n` -- **invalid**, measured: unitarity `1.9e2`,
  `S11 = +15.9 dB`. Independent rows are not an equipotential port; driving each
  with its own source does not make them one.
* ideal 1 V on every row (per-row loads) -- the convention
  `tools/check_stripline.py` already uses. Reciprocity and unitarity cannot gate
  a transfer matrix, so this is diagnostic only.

| geometry | cells across | MoM FEXT/NEXT | 2-D FEXT/NEXT | ratio of ratios |
|---|---|---|---|---|
| 0.5 mm wide, 10 mm apart, 10 mm long | 1 | 1.00 | 0.105 | **0.105** |
| 2 mm wide, 12 mm apart, 6 mm long | 4 | 1.17 | 0.77 | **0.658** |

The discrepancy collapses from ~10x to ~1.5x when the strip is resolved
transversely, which is the direction the hypothesis predicts -- but the two
geometries differ, so it is evidence, not a clean before/after. The clean
measurement (four rows at 0.125 mm cells, the same 0.5 mm width) is ~1.5 h per
frequency and has not been run.

### The transition is assembled, and the return current is measurably absent (2026-11-01)

`src/mom2d/transition.py` now assembles the whole structure: the stripline
plane, the microstrip plane, the via split at the antipad, the annulus aperture,
the via-aperture and strip-aperture couplings, the weld of the two via halves,
and two driven ports. It runs and it is lossless. At 1 GHz, 6+6 cells,
`margin` 3 rows, `n_z = 11`, `order = 2`:

| quantity | value |
|---|---|
| `S11` | 0.8629 - 0.3934j |
| `S21` | 0.3052 - 0.0860j |
| `abs(S11)^2 + abs(S21)^2` | 1.0000 |
| `cond` after `equilibrate` | 2.5e5 |
| unknowns / runtime | 43 / 162 s |

**This is not a physical result, and no comparison against
`ems_strip2msl.csv` is made.** `tools/check_transition.py` measures why:

    |C_via|   = 9.3286e-06
    |C_strip| = 3.8955e-19
    ratio     = 4.176e-14

A solve with and without the strip coupling agrees bit for bit. The antipad's
dominant effect -- it interrupts the ground *return current* under the strip --
is therefore absent from the model.

The cause is a kernel gap, not a tolerance. The equivalence principle needs the
magnetic Green of **one** region with the aperture plane open on the aperture
side; this kernel cannot express that:

| configuration | meaning | `abs(ga)` at z = 0 / 100 / 254 um |
|---|---|---|
| `top="pec", bottom="open"` | source **on** a PEC | 5.8e-7 / 4.7e-15 / 1.2e-14 |
| `top="open", bottom="pec"` | source at the open surface | 1.1e-5 / 6.9e-6 / 1.0e-13 |
| `top="open", bottom="open"` | homogeneous | 1.0e-4 / 1.0e-4 / 9.7e-5 |

`_transfer` with `r1 = -1` and `z' = 0` cancels identically at every observer
plane: a magnetic current on a PEC has its image co-located with the opposite
sign. `top="open"` instead adds a half-space on the aperture side, which is the
*other* region -- a double count.

**Retraction.** The previous entry suspected `_spatial_interior` of being
broken because the coupling came out at 1e-14. That is wrong: in a homogeneous
medium the interior kernel reproduces `mu0 * direct` to four digits at
`z = z' = 100 um` and `500 um`. The kernel is fine; the PEC boundary is the
problem.

**Redirect.** Because the interior-plane kernel works, the transition needs no
one-sided Green: the middle ground can be discretised as what it is, a
conductor with a hole on an interior plane, with ordinary rooftop currents. The
layered kernel already evaluates `(z_obs, z_src)` pairs for any `prepare(...,
planes=...)`, so this needs only the hole's rasterisation and a statement about
the ideal-PEC boundary far from it.

**Node merge.** A via in a 2-row strip was first welded with weights `1/ny`.
That imposes the split. Kirchhoff says only `I_via = sum_k I_row_k`, so
`_merge_transform` now emits one column per row and the split comes out of the
solve; `tests/test_merge_split.py` gates the asymmetric case against an
independent Lagrange-multiplier solve. On the symmetric strip the two agree bit
for bit, which is why the S-parameters above are unchanged from the first
attempt.

### The middle ground as a conductor: the transition transmits (2026-11-01)

The redirect above is implemented in `src/mom2d/ground_transition.py`. Three
horizontal planes on one layered kernel and one continuous via through the hole,
no equivalence principle:

    z = 0.000 mm   microstrip strip
    z = 0.254 mm   middle ground minus the antipad (ordinary rooftop currents)
    z = 0.766 mm   stripline strip
    z = 1.278 mm   bottom PEC, air above

The whole 1.278 mm is **one** layer. That is required, not convenient: the
interior-plane kernel is single-layer (source and observer in `[0, t0]`), and a
first attempt with three layers and the stripline at `z = 0.766` assembled and
returned **NaN** -- a silent out-of-support failure. The tutorial's dielectric is
one box, so the faithful stack is also the supported one.

1 GHz, 5+5 cells, 0.25 mm, `margin = 2`, 6 via segments:

| case | `S11` | `S21` | power | `cond` | unknowns |
|---|---|---|---|---|---|
| antipad 0.625 mm | -0.0199 - 0.0935j | 0.9676 - 0.2337j | 0.9999 | 2.0e5 | 103 |
| hole 0.300 mm | -0.0235 - 0.1040j | 0.9644 - 0.2420j | 0.9999 | 2.2e5 | 131 |

Reciprocity `|Y01 - Y10| / |Y| = 1.0e-9` (two independent solves), matrix
symmetry `5.5e-16`, Hermitian residual `1e-6` of `|Z|`.

`|S21| = 0.9954` here against **0.3171** for the same geometry in the two-region
model. That difference is the ground return current, and it is the check that the
first model was missing the physics rather than merely mis-scaled.

**A wrong expectation, corrected.** The first version of the gate asserted that
shrinking the hole to 0.30 mm would short the via (`|S21| <= 0.7`). Measured
0.9943, **FAIL**. The expectation was wrong: a 50 um gap between the via
(`r = 0.25 mm`) and the ground is a small *capacitance*, so its impedance is
high. The correct observable is that shrinking the hole *raises* the reflection:
`|S11|` 0.0956 -> 0.1067 (+12 %). `tools/check_transition_ground.py` now asserts
that.

`ems_strip2msl.csv` remains unused. Three things stand in front of it and none is
a tuning knob: the ground truncation (`margin`) is a convergence parameter that
has not yet been shown to move nothing; the antipad is rasterised to 4-16 cells
against openEMS's 25 um edge mesh, and the hole's shape is the object under test;
and the via at `r = 0.25 mm` in a 0.254 mm substrate is at the edge of the
thin-wire model. The next gate is `--margin` convergence plus a finer cell at the
hole, before any `|DeltaS11| < 0.05` / `|DeltaS21| < 0.5 dB` claim.

**The first of those is now closed** (2026-11-01, `tools/check_transition_convergence.py`,
1 GHz, 5+5 cells):

| middle plane | margin | unknowns | `S11` | `abs(S21)` |
|---|---|---|---|---|
| stitched | 2 | 109 | -0.0201 - 0.0946j | -0.0410 dB |
| stitched | 3 | 147 | -0.0203 - 0.0948j | -0.0412 dB |
| floating | 2 | 103 | -0.0199 - 0.0935j | -0.0403 dB |
| floating | 3 | 141 | -0.0201 - 0.0943j | -0.0409 dB |

`margin` 2 -> 3 moves `S11` by **0.0003** (stitched) / 0.0008 (floating) and
`S21` by **0.0003 dB** / 0.0007 dB -- two orders inside `|dS11| < 0.05`,
`|dS21| < 0.5 dB`. And stitching changes the answer by only 0.0005 / 0.0003 dB,
because this plane is ~10x the feature while the stub's pour was ~1.5x. So the
concern raised by `ground_via.py` is **checked and retired for the transition**:
the earlier number stands, on a measured plane.

What remains before the reference: the antipad rasterisation (4-16 cells against
a 25 um edge mesh) and the fat-via caveat.

### The like-for-like openEMS run is not usable, and that closes a question (2026-11-01)

`tools/openems/lfl_strip2msl.m` runs the tutorial geometry at the size the MoM
assembles (`line_length = 1250 um`) with the *same* 250 um uniform mesh and no
edge refinement, so the only variable is FDTD vs MoM. It converges (energy to
-51 dB) and gives

| case | `S11` | `S21` | `abs(S11)^2 + abs(S21)^2` |
|---|---|---|---|
| openEMS, 250 um uniform | 0.9943 - 0.0254j | 0.2397 + 0.1064j | **1.058** |
| MoM, margin 3, stitched | -0.0203 - 0.0948j | 0.968 - 0.234j | 1.0000 |

The FDTD matrix is **non-passive** (1.058 > 1): its two ports are not
consistently normalised at two cells across the strip and two across the via.
It cannot adjudicate the MoM, and the MoM is passive to 1e-4 by construction.

So there is **no common discretisation** where both are trustworthy on a 2.5 mm
transition: FDTD needs tens of cells per feature plus a PML domain behind it,
the MoM is affordable at ~100 unknowns (~10 cells total). The tutorial's 15 mm
geometry is the smallest where FDTD means anything, and that is the geometry the
dense MoM cannot assemble -- the cost problem Gate 7 already identified. The
coarse CSV is kept as
`validation/reference/ems_strip2msl_lfl_coarse_UNUSABLE.csv` so the number is on
record without being mistakable for a reference.

### An independent solver, certified (2026-11-01)

A via through a **circular** antipad is axisymmetric, so it is a 2-D problem in
`(rho, z)` and can be solved by a surface integral equation -- rings of constant
charge on the conductors, free-space Green's function from a complete elliptic
integral. `src/mom2d/axisym_bem.py` shares nothing with the planar MoM: not the
kernel, not the basis, not the quadrature, not the boundary treatment.

It is certified before it judges anything (`tests/test_axisym_bem.py`):

| case | exact | n=8 | n=16 | n=32 |
|---|---|---|---|---|
| conducting sphere | `4 pi eps0 a` | 0.98470 | 0.99608 | **0.99901** |
| zero-thickness disc | `8 eps0 a` | 0.97834 | 0.98913 | **0.99455** |

Reference number for the transition's antipad (via `r = 0.25 mm` spanning
`-0.254 .. +0.512 mm`, hole `r = 0.625 mm`, `eps_r = 3.66`, outer radius 2 mm):

| n | `C_vac` | `C` in the substrate |
|---|---|---|
| 16 | 56.70 fF | 207.5 fF |
| 24 | 56.93 fF | 208.4 fF |
| 32 | **57.04 fF** | **208.8 fF** |

Convergence is ~1/n, extrapolating to `57.1 +- 0.2 fF` vacuum (~**209 fF**), and
the outer radius is checked: 2 mm and 4 mm agree to 0.5 % at `n = 32`.
`tools/check_antipad_capacitance.py` reproduces it.

**This is a reference, not yet a validation.** The comparison still has to be
made: the MoM's via is a thin wire (no cylinder surface) and its plane is a
rectangle in a layered medium, so `C_MoM` must come from the low-frequency fit
of `Z_in(omega)` that `ground_via.py` already computes. That fit against
~209 fF is the next gate, and it is the first one in this project whose
reference shares nothing with the solver under test.

**Attempted, and it is not a number yet (2026-11-02).** Three measurements, two
withdrawn claims:

* A contact port returns `Z_in = -0.041j` ohm (39 nF) and the solve is *exact*
  (residual 6.3e-11, cond 7.5e7, matrix finite). The 39 nF is therefore a
  property of the model, three orders above the 10-200 fF this geometry can
  have: an assembly error in the free-ended via, not a port limitation. The
  earlier reading of that number as "the port reads a short" is withdrawn.
* The quantity across a **zero-width** gap has no converged value: the BEM's
  capacitor across a zero-width split grows 0.266 -> 0.466 -> 0.665 nF for
  8 -> 14 -> 20 panels per edge. No mesh defines it, in either solver.
* The **finite-gap** reference stands and is ready:
  `tools/check_antipad_capacitance_bem.py`, via `r = 0.25 mm` with its tip
  0.25 mm above the bottom plane, annulus at 0.254 mm, plane at 0.512 mm:
  **162.3 fF** at a 0.45 mm hole and **150.6 fF** at 0.625 mm (`n = 24`).
  (This split geometry is vacuum-only: the annulus separates two dielectrics,
  so a single `eps_r` factor would be wrong there.)

What the attempt produced instead of a number is a guard:
`mom2d.solve_check.checked_solve` certifies a solve with `cond(Z_eq)` and
`||Z_eq x_eq - b_eq|| / ||b_eq||` and refuses to return when either is bad. It
replaces the inline solve in `ground_via.shorted_stub_z` (which reports the same
conditioning, 2.6e5, and the same impedance, so nothing was re-tuned) and is
covered by `tests/test_solve_check.py` (11 tests). The next step is to find the
factor of 3000 in the free-ended via with those diagnostics, not to build a new
port.

**Resolved (2026-11-02): the factor of 3000 is the low-frequency breakdown.**
Bisecting the model one component at a time, a *bare via* already gives 155 nF,
so neither the annulus nor the stitching is implicated (a floating annulus
changes nothing at all). The vertical matrix itself is right: its diagonal is
`1/(ω·4πε₀·ε_r·a)` to an order of magnitude, it is symmetric, the residual is
1e-13, and raising `ε_r` from 1 to 4 takes `|Im Z|` down by 3.4 (the charge term
is `1/ε_r`, as it must be).

The conditioning is the breakdown. With the PEC 10 mm away it falls as
`1/(k₀ℓ)²` over six decades — 4.1e8, 4.1e6, 4.1e4, 7.4e2 at 0.01, 0.1, 1,
10 GHz — which is the charge block being singular on the charge-free mode. A
residual of 1e-13 on a matrix with `cond ≈ 1e8` is still a wrong answer: the
near-null mode amplifies the port current by the factor that separates the two.

And the port does not measure a capacitance at all. `tools/check_via_lf_breakdown.py`
drives the last element (the contact) and sweeps: the reactance of the thin-layer
case is `-101j`, `-250j`, `+0.89j`, `-7.7j` ohm at 0.01, 0.1, 1 and 10 GHz — capacitive
at three points, inductive at the fourth, so neither a capacitor nor an inductor. The
`C` read off the capacitive points is 158 pF, 6.4 pF, 2.1 pF: three values with no
trend. (With the bottom PEC 10 mm away the same port returns a clean `L = 0.059 nH`,
constant over three decades; the well-behaved limit is the one with nothing nearby to
couple to.) A via that touches the plane through the port, with a free top, is a
shorted stub, and inverting `Im Z` as a capacitor is what produced both 39 nF and
155 nF. So the ~209 fF reference cannot be compared through this port at any
frequency, and the gate stays open for a property of the port rather than a suspicion
about the assembly.

`assemble_block` now accepts a via-only problem (no horizontal unknowns), which
it did not — it asked a zero-cell space for a plane table — and
`tests/test_via_only_block.py` (6 tests) pins the vertical block on its own,
including the direction of the `ε_r` scaling. That test failed first with my own
assertion backwards, which is why it is kept.

A bug worth recording from building it: the first version summed the charge over
*all* conductors, which is zero by induction, and the result looked like a
dependence on the outer boundary (56.5 -> 53.5 fF as R grew). The capacitance is
the charge on the **driven** conductor only.




### The single-layer limit is now enforced, and it withdraws a claim (2026-11-01)

Both two-point kernels -- horizontal (`_spatial_interior`) and vertical
(`prepare_vertical`) -- are single-layer: built over `[0, t0]`, with everything
below entering only as a bottom-wall reflection. That was always true; it was not
*enforced*.

* `_spatial_interior` accepted any `z` and returned **NaN**. A three-layer
  transition probe assembled without an error and produced a non-finite matrix.
* `vertical_kernel` / `vertical_kernel_rho` **clipped** `z` into the staggered
  grid. Measured in a 0.512/0.512 mm stack: the layered excess was `-1.122e-3` at
  `z = 0.7`, `0.9` and `1.0 mm` -- constant -- while the totals moved only
  through the free-space direct term, which is added outside the table. A via
  deeper than `t0` looked plausible and had no layered physics at all.

Both now raise `NotImplementedError`, naming the layer thickness and pointing at
ADR 0008. `z = t0` stays legal (a via touching the ground is the common case, and
the stagger stops half a cell short). `tests/test_plane_range.py` pins the
refusals and that boundary.

**Retraction.** `tools/check_stripline.py` put its via chain at `z = h1 ... 2 h1`
in a `Layer(h1), Layer(h1)` stack, so `t0 = h1` and **all three via nodes were in
the clipped regime**. The buried-stripline gate's `+3.4 %` against Cohn was a
line whose end vias were a clamped lumped load, not vias. The line `Z0` part is a
horizontal-plane result at `z = t0` and stands; the **via loading is withdrawn**.
The two halves of a stripline share one dielectric, so the honest stack is a
single layer of `2 h1`, which puts the chain inside `[0, t0]`; the tool now uses
that form and the gate is re-measured.

**Re-measured, and the claim survives.** With the single-layer stack (chain
`0.512 -> 1.024 mm` inside `t0 = 1.024 mm`, so the vias are real):

| | old (clamped vias) | new (supported stack) |
|---|---|---|
| minimum `abs(Gamma)` | 0.018 | 0.0156 |
| `R` at the minimum | 54.76 ohm | 54.77 ohm |
| vs Cohn 52.96 | +3.4 % | +3.4 % |
| `abs(S21)` at the optimum | 1.005 | 1.0044 |

So the `+3.4 %` was not an artefact of the clipping -- but it was obtained in a
regime where it *could* have been, and it is only quotable now that the stack has
been corrected. The line `Z0` and the via-loaded minimum agree to 0.01 ohm
across the two forms.

### A 3-layer board with one dielectric (2026-11-01)

`stackup.collapse_homogeneous` returns the single-layer equivalent of a stack
whose layers all share `eps_r`, `tan_delta` and `mu_r`, and `None` otherwise.
Because the fields in a homogeneous medium do not depend on where the bookkeeping
interfaces are drawn, this is exact, and it puts every plane and every via inside
`[0, t0]`.

Measured: the collapsed and layered forms agree to **1.45e-7 relative** on the
planes both support (different reflection cascades, four orders below the +1.2 %
`Z0` gate), and a plane at `z = 0.4 mm` in a 0.2 + 0.3 mm stack raises before
collapsing and is evaluated after. `tests/test_collapse_homogeneous.py` pins
both, and pins the refusals when the materials differ.

What that means concretely: RF on the first two copper layers with a solid
ground on the third **is representable today** if the dielectric between them is
one material, including a via from the second layer down to that ground. Two
different dielectrics still need the multilayer kernel.

### A ground via from L1 to L3 through an L2 antipad (2026-11-01)

`src/mom2d/ground_via.py`, `tools/check_ground_via.py`. L1 strip, L2 pour with an
antipad, L3 as the bottom PEC, one homogeneous dielectric, one via from the strip
down to L3 -- spanning exactly `[0, t0]`, i.e. the case the single-layer
restriction used to refuse. It assembles and is passive at 5 GHz (122/144/51
unknowns, ~4 min each, `cond ~1e4`):

| run | `Z_in` stitched | `Z_in` floating |
|---|---|---|
| antipad 0.45 mm | 0.116 + 30.99j | 0.125 + 30.42j |
| solid pour | 0.077 + 29.97j | 0.126 + 30.31j |
| no pour | 0.124 + 30.82j | 0.124 + 30.82j |

**Finding 1 -- an unstitched plane is not a ground.** Removing the *entire* pour
moved the reactance by 1.3 % while it floated, and the antipad moved it by
0.11 ohm. A floating finite patch cannot carry the strip's return current, so the
strip's reference stayed at L3 in all three runs. Two stitching vias (a via merge
from the pour to L3, which the merge machinery already supports) raise the
antipad's effect ~9x to **1.01 ohm**, with the right sign (filling the hole
lowers the reactance). This also qualifies `ground_transition.py`, whose middle
plane is likewise unstitched -- larger relative to its feature, but the same
open question.

**Finding 2 -- the absolute value is not a board result.** At `cell = 0.25 mm`
and `d1 = 0.254 mm` the L1-L2 gap is **one cell**, so the microstrip over the
pour is unresolved: the three runs give 30.99 / 29.97 / 30.82 where a resolved
`h = 0.254 mm` (`Z0 ~ 41`) and `h = 0.766 mm` (`Z0 ~ 77`) should separate by
~10 ohm. The cross-layer coupling is not the problem (`|Z01|/|Z00| = 0.097`);
the discretisation is. Resolving it needs `cell ~ 60 um` and ~16x the unknowns.

So the gate asserts the **response** and not the value, and no `Z_in` from this
tool is quoted as a board result.







### Radiation: the kernel does radiate, and the image cancels it (2026-10-31)

The report used to say "radiation is not modelled". That was imprecise: the open
top boundary *is* a radiation condition -- the Sommerfeld integral carries the
branch cut -- and what had never been measured is whether a radiating structure
radiates through it. `tools/check_radiation.py`, horizontal dipole at 5 GHz:

| case | resonance | `R` | `X` |
|---|---|---|---|
| free space | 28.1 cells = 0.469 lambda | **71.589 ohm** | -2.324 |
| on 0.254 mm RO4350B | 17.1 cells = 0.286 lambda | **0.0145 ohm** | -0.997 |

Three checks, all **PASS**:

1. Free-space `R = 71.6` ohm against the 73 ohm of a thin half-wave dipole --
   the same anchor Gate 2 used.
2. The slab shortens the resonance to 0.610 of the free-space length, which is
   the dielectric loading.
3. `R` collapses to 0.0145 ohm. That is **not** a failure: the dipole sits
   `h = 0.254 mm` above the ground at 5 GHz, `h/lambda = 1/236`, and the image
   must suppress the radiation by `~(2 pi h/lambda)^2 = 7.1e-4`. Measured ratio
   `2.0e-4`, the same order.

So the radiation path is exercised and the image theorem is reproduced. What is
*not* measured is radiation from a structure whose height is comparable to the
wavelength -- a patch or a raised dipole -- which is where surface waves and the
slab's radiation efficiency would be tested. That is a new structure, and it is
not claimed here.

## Vertical thin-wire gate — monopole over the PEC (2026-10-28)

The first vertical structure solved end to end: 10 tent bases on one cylinder,
`L = 20 mm`, `a = 0.1 mm`, ground 25 mm below the top interface, delta-gap feed
of 1 V at the base node, 100 MHz. Implementation: `src/mom2d/monopole.py`,
gate: `tests/test_monopole.py` (fast, static kernel), reproducible layered run:
`tools/check_monopole.py`.

| path | `|Zin|` | ratio |
|---|---|---|
| layered Sommerfeld kernel | 5981.2 Ω | 0.973 |
| closed-form static kernel | 5946.2 Ω | 0.967 |
| `2*pi*eps0*L/(ln(L/a) - 1)` | 6148.4 Ω | 1.000 |

**PASS**: 2.7 % from the analytic value, 0.6 % between the two kernels.

### Two retractions from the first attempt

1. **Wrong reference.** The first pass compared against
   `4*pi*eps0*L/(ln(2L/a) - 1)`, which is a different convention and is 1.7x
   smaller than the standard `2*pi*eps0*L/(ln(L/a) - 1)`. The "3x discrepancy"
   was largely this.

2. **Unresolved quadrature.** A single Gauss rule per segment cannot resolve a
   ridge of width `a = 0.1 mm` inside a 2 mm segment, and the result does not
   converge — it *falls* as the rule is refined: 23538 (8 nodes), 15281 (16),
   10838 (20), 7360 (32). Subdividing each segment into panels of size `~a`
   converges: 6115 (6), 5981 (10), 5974 (16).

Neither was a kernel defect. This was verified directly: the layered kernel and
the closed-form static kernel agree to **0.1-0.3 %** at every point on the wire
and to **1 %** at every quadrature order, so the disagreement was always between
two of my own scripts.

`TestThinWireMonopole.test_single_panel_is_unresolved` pins the second failure
so it cannot come back silently: a coarse rule that happens to look reasonable
is not convergence.

## Vertical self-term: quadrature was never converged (2026-10-28)

The same ridge defect was present in `ZRooftop.self_terms`, which used one
60-node Gauss rule over the whole tent, and it was invisible to the check that
was supposed to guard it: `check_vertical_selftest.py` compared the *table*
against the analytic kernel **at the same nodes**. Both sides shared the
quadrature error, so the reported residual (4e-5 / 4e-4) measured only the
tabulation, and the docstring's claim that "the numbers do not move between
n = 40 and n = 80" was never tested.

Measured, 2 mm tent, a = 0.1 mm:

| rule | `isca` error vs converged |
|---|---|
| global n = 40 | 3.6e-03 |
| global n = 60 (old default) | 1.6e-03 |
| global n = 200 | 1.4e-04 (still moving) |
| panels m = 8 | 9.2e-06 |
| panels m = 16 | 1.4e-09 |

The quadrature error at the old default was **four times larger than the table
error being gated**. `self_terms` now subdivides into panels of size ~a
(`n_panels = max(4, ceil(height/a))`) and accepts an injected `kernel` so the
convergence gate runs without building a table.

Gates: `tests/test_vertical_selftest.py` (fast, static kernel) and
`tools/check_vertical_selftest.py` (true convergence + table residual).
Table vs converged integral: ivec 3.8e-05, isca 4.2e-04.

## Vertical table: horizontal-separation (rho) axis (2026-10-28)

`prepare_vertical(f_hz, n_z=..., radius_m=..., rho_m=[...])` now tabulates the
kernel over `(rho, z, z')`, and `vertical_kernel_rho(rho, z, z', f)` interpolates
it. This is what couples two vertical elements at different `(x, y)` — the
prerequisite for any real via.

The spectral work does not depend on `rho`, so all radii share one k-quadrature
and the extra cost is a matrix multiply: 13 radii build in the same 61 s as one.

Oracle: the closed-form static kernel (exact, no quadrature; the full-wave
correction is ~1e-3 on a millimetre structure at 100 MHz).

| quantity | result |
|---|---|
| `GAzz` at every node, `rho` = 0.1 ... 12 mm | 0.1 – 0.6 % |
| `GAzz` at midpoints between log-spaced nodes | worst 0.8 % |
| `Gq` up to `rho` = 2.4 mm | 0.1 – 0.5 % |
| `Gq` at `rho` = 12 mm | 20 %, but only 1 % of the direct term |

`Gq` at large `rho` is ill-conditioned by construction: `1/R - 1/R_i` is a small
difference of two large numbers (4.2 out of 83 at `rho` = 12 mm), so its
*relative* error grows while its absolute contribution does not. Gates are
written against the direct-term scale for this reason.

**Bug found while gating this (mine, not the kernel).** The radial index was
computed as `(rho - rho0) / dr`, which assumes a uniform grid. With log-spaced
radii every point past the second landed on the wrong plane, so the table
appeared to be wrong by up to 60 % — and looked exactly like a kernel defect.
The lookup now searches the grid. `test_midpoints_match_static_kernel` pins it.

Gate: `tests/test_rho_axis.py` (4 tests, 1.8 s).

## Multi-element vertical assembly (2026-10-28)

`assemble_vertical(elements, green, f_hz, n_panels=None, n_z=41)` in
`src/mom2d/via_assembly.py` builds the dense `Z` for tents on *different*
columns, coupling them through `vertical_kernel_rho`. One table build covers the
self-term (`rho = a`) and every pair separation.

Gate: three tents on two columns, `(0, 0)` and `(0.6 mm, 0)`, 4 mm layer,
100 MHz. The oracle is an independent assembly using the closed-form static
kernel.

| element | layered | static | rel |
|---|---|---|---|
| `Z[0,0]` | `4.39e-05 - 1.0202e+05j` | `-1.0202e+05j` | 5.3e-06 |
| `Z[0,1]` | `4.39e-05 + 1.4428e+04j` | `+1.4427e+04j` | 9.0e-05 |
| `Z[1,2]` | `4.39e-05 + 2.4718e+03j` | `+2.4707e+03j` | 4.4e-04 |

**Worst element 4.4e-04.** Cross-column coupling is 8.4 % of the self term, so
the rho path is exercised rather than silently zero.

Two defects found while gating this, both mine:

1. **Duplicate radius entries.** A coincident pair contributes `rho = 0`, and
   the radius grid was clamped *after* `np.unique`, leaving `[a, a]` — a zero
   span, and every lookup on that interval returned NaN. Clamp first, then
   unique.
2. **`n_z` default is expensive.** The k-range is set by the smallest image
   distance (`layer/n_z`), so `n_z = 41` on a 4 mm layer drives `k_max` to
   4.1e5 and one build took 59 s. `n_z` is now a parameter; the gate runs at 13
   and takes 3.8 s with the same 4.4e-04 agreement. The assembly itself is 1 ms
   for both — the cost is entirely the table.

Gate: `tests/test_via_assembly.py` (5 tests, 3.8 s).

## Horizontal-to-vertical block, and the ADR 0003 retraction (2026-10-28)

`assemble_cross(space, verticals, green, f_hz, layer_z_m, ...)` in
`src/mom2d/mixed_assembly.py` builds the block that connects a strip to a via.
It is the scalar term only:

    Z[k, i] = (1/j*omega) * INT_A INT_z Gq (x,y; z, z_h) q_h q_v

**ADR 0003 is closed by retracting its premise.** It claimed the corner needed
the mixed vector kernel `GAzx`. With a diagonal vector dyadic the vector term of
the cross block is `J_h . G^A . J_v = 0` � orthogonal currents, no off-diagonal
entry. The corner coupling is the charge that piles up where the via meets the
strip, carried by `Gq`, which was already gated.

The sign question the ADR called a binary choice for an oracle is settled by a
symmetry instead: in a homogeneous layer over a PEC `r_TM == r_TE`, so a
*difference* kernel must vanish. Measured (`tools/check_mixed_convention.py`):

| | homogeneous air/PEC | air/FR4/PEC |
|---|---|---|
| `&#124;transfer(r_TM) - transfer(r_TE)&#124;` | <= 1.1e-17 | 3.4e-06 .. 5.5e-05 |
| `&#124;transfer(-r_TM) - transfer(r_TE)&#124;` | 3.3e-03 .. 5.5e-01 | nonzero |

Only the non-negated form vanishes where TM and TE coincide. The negated form
belongs to `GAzz`'s image convention, not to a mixed kernel.

### Gate

| Check | Threshold | Measured |
|---|---|---|
| Independent quadrature, same rule, no shared code | 1e-6 rel | < 1e-9 |
| Quadrature order 5 vs 8, near corner | < 2e-2 | 5.0e-03 |
| `Z * j*omega` independent of frequency (charge term) | 1e-12 | 1e-12 |
| Layered table vs closed-form image kernel at 1 MHz | < 5e-2 | 1.1e-02 |
| Vector term of an orthogonal shape pair | exactly 0 | 0.0 |
| Coupling decays with strip-via distance | > 5x | pass |

Gate: `tests/test_mixed_assembly.py` (7 tests, 21 s). The 1 MHz row builds the
Sommerfeld table at `n_z = 13`; the other tests inject the closed-form kernel so
they run in milliseconds.

### Two defects found while gating this, both in the gate

1. **The oracle halved its z weights twice.** `_gauss` already returns weights
   for the unit interval, and the test then scaled by `0.5 * (hi - lo)` again.
   The oracle read 9.10 where the module read 20.85 and a 4001-point trapezoid
   read 20.84 � the module was right. This is the eighth hand-written oracle in
   this project that was wrong while the code was right; the rule stays: prefer
   a reference that can be recomputed another way before editing the code.
2. **The test put the strip on the ground plane.** In this code the layer runs
   from `z = 0` (strip surface, open) down to `z = t` (PEC), so the image of `z'`
   is `2t - z'`. Using the conventional `z + z'` made the comparison 10x off at
   every radius, which looked like a table defect. It was a geometry error in
   the test, and it explains the `10x` signature: the wrong image plane.

### Still open (not `GAzx`)

`GAxx` uses the TE reflections only; the TM part of the horizontal vector
potential is expected to be absorbed into the scalar kernel. The difference
scales as `(k0/k)^2`, invisible to quasi-static gates but relevant to radiation.
The test that would settle it is a half-space `E_x` from a vertical dipole
against `-grad(phi)`, with Fresnel coefficients written from the interface
conditions. Recorded in ADR 0003; not needed for a quasi-static port.

## Strip/via junction and the via port (2026-10-28)

The thing a port needs before it can exist: a microstrip that hands its current
to a via, and a via that hands it to the ground layer. ADR 0006 has the full
story; the gates are `tests/test_via_port.py` (21 tests, ~190 s).

Three pieces had to be built, and the first two were missing for a reason that
had nothing to do with ports:

- `ZSegment` — a tent with the peak anywhere, so a via carries current at *both*
  terminals (a plain tent carries none at either end).
- terminal ramps — `RooftopSpace(..., terminals=((layer, axis, edge, iy),))` adds
  an unknown whose peak sits **on** the strip's end edge. A rooftop's current
  always tapers to zero one cell past its peak, so without this the current at a
  strip end cannot be represented at all. Opt-in, because an *open* end must keep
  zero current there.
- `assemble_block` — `[[Z_hh, Z_hv], [Z_vh, Z_vv]]`, rescaled to total currents
  (`S = diag(cell..., 1...)`) and welded with `T^H Z T` where a column carries
  the strip's end ramp and the via's top ramp as one unknown.

### The failure that took the day

The junction first read as an **open circuit**: a 1-cell loop (feed post at one
strip end, shorting post at the other) measured `-j46129 Ω` at 10 MHz and
`-j463 Ω` at 1 GHz, where a shorted line must be `+j0.04 Ω` and `~= +j4 Ω`.

It was traced, not guessed:

| Evidence | Reading |
|---|---|
| Each half alone: grounded post reproduces `j*omega*L` 1 MHz..10 GHz | the post and the weld were fine |
| All block eigenvalues capacitive, smallest `-j134 Ω` | the matrix had no magnetic mode |
| `u_h^T Z_hh u_h = -j7033` for a *uniform* strip current | the horizontal block was charging a dipole |
| Refinement `-425 -> -466 -> -526 -> -577 Ω` (0.4 -> 0.05 mm cell) | a *prescribed* charge, not a stub |
| Static kernel reproduces the short | the Sommerfeld table was not at fault |

Cause: the rooftop welded to the via keeps its falling half-cell, so a unit
junction current deposits `1/cell` of divergence there regardless of the voltage.
That charge sits in series with the loop and diverges as the cell shrinks. With
the terminal ramp the same loop reads `0.016 + j17.2 Ω`.

Two hypotheses were checked against a prediction and **retracted**: that the stub
converges away (refinement made it worse) and that quadrature accuracy caused it
(the charge term is stable to `1.6e-4` between orders 3 and 13, while the series
signal is `1e-3` of it).

### Gate

| Check | Threshold | Measured |
|---|---|---|
| Terminal support one cell, one divergence sample | exact | exact |
| A terminal edge needs exactly one occupied side | raises | raises |
| Open end carries no current without a terminal | 1e-12 | 0.0 |
| Grounded post, static kernel vs `j*omega*L` | within 50 % | ratio 1.43 |
| Grounded post, layered kernel at 1 GHz | within 25 % | +4.5 % |
| Block reciprocity | 1e-7 | 1.3e-9 |
| Weld carries equal current on both sides | 1e-12 rel | pass |
| Shorted line inductive | `Im > 0`, `Re < 0.2 Im` | `+j17.2`, `Re = 0.016` |
| Open line capacitive | `Im < 0` | pass |
| Reactance grows with length | 1.3 .. 2.2 for 2x | 1.74 |
| Port reactance = `omega*(2 L_via + L_strip)`, independent parts | 15 % | 5 % |
| Uniform mode carries no charge (layered kernel) | `abs(Re/Im) < 1e-3` | 1.7e-6 |
| `L'` independent of the cell at fixed width | 1e-3 rel | < 1e-3 |
| Interior `L'` vs Hammerstad, `w/h = 0.5, 1` | 0.95 .. 1.10 | 1.014, 1.015 |
| Short strip reads low (end-effect trap, pinned) | 0.70 .. 0.90 of slope | 0.82 |

### The magnitude: a finite-strip end effect, not a bias -- `Z0` is next

Two earlier versions of this paragraph are retracted: "a fifth of `mu0*h/w`"
(wide-strip limit used as the reference, 5x off at `w/h = 0.5`) and "a 15-25 %
bias in the horizontal vector block" (Hammerstad's infinite-line `L'` compared
with a strip 2.5 substrate heights long). Lengthening the strip removes the
"bias" by itself -- total `L`/length vs Hammerstad: 0.828 (2 mm), 0.921 (4 mm),
0.976 (8 mm), 1.007 (16 mm) -- and the interior slope `(L(2l) - L(l))/l` reads
**1.011 / 1.014 / 1.015 / 1.008** for `w/h = 0.25 / 0.5 / 1 / 2`. A few percent
*above* is the right side: the current is held uniform across the width, and a
constrained current reads high by the variational principle.

The conditioning story is also dead: the uniform mode (ramps on both end edges)
has zero divergence everywhere, so `u^T Z u` is purely magnetic (charge residue
`1.7e-6` at 1 GHz), stable to 0.1 % across cells and 2 % across 0.1 -> 10 GHz,
with the image kernel and the Sommerfeld table agreeing to 4 digits.

The port's reactance then adds up from independent parts:
`X = 9.89 ohm` measured vs `omega*(2 L_via + L_strip) = 9.35` (5 %).

Tenth hand-written reference that was wrong while the code was right. Rule: before
comparing a finite structure with a per-unit-length formula, show the quantity has
converged in length. `tools/check_line_inductance.py` prints all three reference
columns; `src/mom2d/line.py` holds the reference, the uniform mode and the slope.
`Z0 = sqrt(L'/C')` from the model's own `L'` and `C'` is measured in the Gate 5
section above: 98.6 ohm vs Hammerstad's 95.4 at one cell across the width.

## G4 — Four-port against the 2-D coupled-line reference (2026-11-03)

**Status: FAIL at every row count (6 rows: 3.50 dB). The earlier PASS (1.80 dB)
came from a bundle-termination error and is retracted — see below.**

Two traces, 6 mm long, 2 mm gap (centres width + gap), L1 at z = 0 and L2 at
z = 0.254 mm over a ground at 0.508 mm, eps_r 3.66, 0.5 mm cells, 1 GHz, four
bundled ports (one at each end of each trace). The dense path is the reference;
`--horizontal fft` runs the same gate through the operator plus the dense
terminal strip. `tools/check_g4.py`.

The reference is `tools/coupled_line.py`: an independent FD Laplace solve for
the capacitance matrix, `L = mu0 eps0 inv(C_vac)`, then one matrix exponential
over the length with 50 ohm at every port. It shares no code with the solver.

| rows/trace | width | unknowns | NEXT | FEXT | FEXT/NEXT | ratio-of-ratios |
|---|---|---|---|---|---|---|
| 1 | 0.5 mm | 34 | −52.06 / −45.68 | −52.36 / −64.44 | −0.30 / −18.77 dB | 0.119 (18.5 dB) FAIL |
| 4 | 2 mm | 208 | −52.11 / −42.81 | −46.37 / −46.61 | +5.74 / −3.79 dB | 0.334 (9.5 dB) FAIL |
| 6 | 3 mm | 324 | −41.69 / −41.79 | −40.18 / −43.78 | +1.51 / −1.99 dB | **0.669 (3.50 dB) FAIL** |

(MoM / 2-D.) The trend over transverse resolution is still visible in the
ratio — 18.5, 9.5, 3.5 dB — but it no longer closes the gate. What the
corrected ports buy instead is the *absolute* agreement: at six rows the
through is 1.0235 against 1.0232 and NEXT −41.69 against −41.79 (0.1 dB), the
quantity the gate never tested. **Caveat:** with a fixed 0.5 mm cell the width
follows the row count, so this is a resolution *series*, not a controlled sweep
at constant width.

### The bundle termination was wrong (retraction)

The bundle port loaded each row with `Z0/n`. The rows are in parallel across
the strip, so `n` loads of `Z0/n` present `Z0/n²` — 3.1 Ω instead of 50 Ω at
four rows, a near short. The correct per-row value is `n·Z0`.

| geometry | through, `Z0/n` | through, `n·Z0` | 2-D |
|---|---|---|---|
| 4 rows, 0.5 mm wide, 0.125 mm cells | 0.200 | 0.975 | 0.979 |
| G4, 6 rows | 0.2362 | 1.0235 | 1.0232 |

**Consequence:** the earlier "G4 passes at 6 rows (1.80 dB)" was produced by
the mis-terminated bundle and is retracted. With the corrected load the gate
fails at every row count, while the absolute through and NEXT agree with the
reference to 0.03 % and 0.1 dB.

### The port model matters more than the operator

Putting the four ports on the FFT path was the plan for G4, and it failed for a
reason worth recording. The FFT operator is a convolution of **full cell
rooftops** (`shape_value` is a two-cell tent), so a port welded to a via must
sit at a rooftop's peak. On a 5 mm strip at 1 GHz with one via at each end:

| weld | Zin |
|---|---|
| terminal (half-rooftop on the copper's end edge) | 0.007 + 15.9j ohm |
| full cell rooftop | 0.002 - 2723j ohm |

The full-rooftop weld is an **open**: the via sits at the tent's centre and the
current it injects splits into two equal, opposite halves. Mapping a terminal
onto its support cell gives a 9.8e-2 matvec error, so the operator raises on a
terminal rather than approximating it.

### The terminal strip, and running G4 on the FFT path

The operator now covers only the terminal-free prefix (`n_full`) of the
horizontal unknowns, and `assemble_block(horizontal="fft")` adds the terminal
rows and columns densely (`hft`, `htf`, `htt`; `assembly.assemble_partial` is
the same loop, quadrature and `prepare` call as `assemble_dense`). The matvec
splits at `n_full`:

    h_f = H_fft u_f + hft u_t + C_f^T v
    h_t = htf u_f + htt u_t + C_t^T v
    g   = C_f u_f + C_t u_t + V v

`assemble_block` asserts that `space.unknowns[:n_full]` equals
`RooftopSpace(space.cells)`, because the operator would otherwise act on a
different unknown order than the dense strip.

Measured (`tools/check_g4.py --horizontal fft`, which runs the comparison before
the gate): on a 56-unknown two-trace 4-port with eight terminals, max
`|S_dense - S_fft| = 1.01e-13` and worst GMRES residual `9.6e-13`; at the gated
6-row resolution (324 unknowns, 252 full + 24 terminal) the FFT path returns the
same S-matrix digits as the dense one, ratio 0.669, 3.50 dB. The strip costs
`2 n_full n_t + n_t^2` dense pairs, which is the price of the working port and
is stated with the measurements.

Cost at that size, both measured on this machine: dense 294.0 s to assemble plus
1.0 s for four direct solves; FFT 63.7 s to assemble plus 12.6 s for the
two-plane tables and 11.8 s for four GMRES solves — 3.3x end to end, with the
strip and the table build still a large share at 324 unknowns.

**Retraction.** This section previously said the operator "cannot carry the
working port" and that "G4 therefore runs dense". Both statements are now false:
the port reaches the FFT path, and G4 passes through it. The earlier conclusion
was correct only while the terminal strip did not exist.

### The 2-D reference had a closed lid (retraction, 2026-11-03)

The report said that on the literal 50 mm / 10 mm board the solver's NEXT of
−50.9 dB "is not the coupling ... it is discretisation noise", and that "at
10 mm there is nothing to see". That was wrong. The solver has no noise term —
it solves `Z I = V` deterministically — and the number that was wrong was the
reference's.

`tools/coupled_line.py` capped the air box at 6b with a **grounded** wall. A
grounded lid over the grounded floor makes the cross-section a parallel-plate
guide, so the static field decays exponentially along x. Measured:

| evidence | value |
|---|---|
| Cm drop 5 mm → 10 mm | 85× |
| Cm drop 10 mm → 20 mm | 6800× |
| decay rate vs `π/(b + t_air)` | 0.885 /mm vs 0.883 /mm |
| Cm(10 mm) change, lid 6b → 20b | 33× |

The air grid is now geometrically stretched (`t_air = 80`, converged to 0.2 %
against 160) with real side-wall clearance (`margin = 20`, converged to 0.2 dB
on NEXT from 10 to 30 mm). The corrected reference gives `Cm(10 mm)/C =
1.49e-3` and NEXT = −60.9 dB for the literal board, against −102.7 dB with the
lid. Calibration: in vacuum the FD gives C11 = 26.07 pF/m against Hammerstad's
26.2 pF/m (0.8 %).

The solver on that board is resolution-limited and converging toward the
corrected reference, not toward −100 dB: NEXT −52.7, −55.9, −57.8 dB at 1, 0.5
and 0.25 mm cells (50, 100, 200 cells along the line), against −60.9 dB from
the corrected reference. The through also moves (−0.9, −4.2, −6.6 dB) because
the driven gap is one cell long, so the absolute levels carry a port-model
error that is not converged at this size; the coupling level is.

On a 25 mm line the separation sweep is −38.0, −59.8, −65.4 dB at 2, 5 and
10 mm — the algebraic law — and flattens to −61 dB only at 20 mm, which is the
model's own floor. The report's −50.9 dB was an earlier variant with a driven
via at the near port (210 unknowns); the current 208-unknown tool gives
−55.9 dB at 0.5 mm. Neither is noise.

G4's *ratio* moves only 0.2 dB when the lid changes, so the gate verdicts
stand; the absolute 2-D columns moved ~6 dB and the table above is corrected.

### The board at 10 mm is port-limited (2026-11-03)

`tools/check_board.py` runs the literal board: 50 mm, 10 mm centres, 0.5 mm
wide, four via-fed ports, 210 unknowns. It gives **NEXT −51.0 dB** at 1 GHz —
the figure the old report called noise — with FEXT −48.7 dB and through 0.623.
Three measurements place it:

| quantity | value |
|---|---|
| 2-D **line** coupling (open-lid reference) | NEXT −60.9 dB, FEXT −79.7 dB |
| bare via pair, 10 mm, same lumped port model | **−46.7 dB** |
| via pair at 2 / 5 / 10 / 20 mm | −34.5 / −42.0 / −46.7 / −51.0 dB |

The via pair alone couples more strongly than the board's NEXT, and its
separation series is smooth. So at 10 mm the four S-parameters are dominated by
the **lumped via ports**, not by the line coupling. That is a property of the
port model (a 1 V source across one basis function inside the via) and it is
why the absolute levels move with the cell while the ratio does not.

The honest answer to the design question is therefore: the two lines couple at
about −61 dB (NEXT) and −80 dB (FEXT), and the current via-fed 4-port cannot
see it because its ports hand over 10–14 dB more. Resolving the line coupling
needs a wave/mode port or a larger separation, not a finer mesh.

On the FFT path the same board returns identical S-parameters (worst GMRES
residual 8.3e-13) but costs more than dense at 210 unknowns: 24.9 s assembly
plus 117.8 s of tables against 112.1 s dense. The tables scale with
`(2nx−1)(2ny−1)`, so the board crossover is above this size. The 0.25 mm
refinement of the board (two rows, 422 unknowns) was abandoned — the dense
assembly did not finish in 46 min of CPU — which is exactly the size where the
FFT path has to take over.

### A line port isolates the coupling (2026-11-03)

`Port(..., horizontal=True)` puts the source and load on the strip's own end
ramp, and `assemble_block` accepts an empty vertical list, so the 4-port can be
built with **no vias**. On the 6 mm / 2.5 mm case the through matches the 2-D
reference to 2 % (0.973 against 0.979); a one-row line between two 50 Ω line
ports is reciprocal to 2e-4 and passes 0.13 of power
(`tests/test_line_port.py`).

Literal board at 10 mm:

| ports | NEXT | FEXT | through |
|---|---|---|---|
| via (the board) | −51.0 dB | −48.7 dB | 0.623 |
| **line (no via)** | **−65.3 dB** | −66.7 dB | 0.617 |
| 2-D reference | −60.9 dB | −79.7 dB | 0.780 |

The line port drops NEXT by 14 dB — the via-fed figure was port coupling. The
residual 4.4 dB on NEXT is the one-row transverse profile, as far as this
measurement can say.

At four rows the port types disagree: on the 2 mm-wide, 4 mm-centre 6 mm 4-port
the through matches in both (via 1.0162, line 1.0137, 2-D 1.0188) but
NEXT/FEXT read −52.11/−46.37 dB through vias and −55.28/−69.45 dB on the line
ramps — 23 dB apart on FEXT with the same through. So the multi-row absolute
coupling is not yet trustworthy.

**The planned 3 dB absolute gate is not met**: 4.4 dB on the one-row 10 mm
board, 6.9 dB at 2.5 mm, and the four-row spread above. It is recorded as a
failure, not tuned away. Only the one-row line port is unambiguous at present.

### Transverse refinement: which port survives it

Fixed 2 mm width, 2 mm gap, 6 mm long, cell 0.5 → 0.25 mm (4 → 8 rows):

| rows | ports | NEXT | FEXT | through |
|---|---|---|---|---|
| 4 | via | −52.11 | −46.37 | 1.0162 |
| 8 | via | **−43.52** | −40.91 | **1.0187** |
| 4 | line | −55.28 | −69.45 | 1.0137 |
| 8 | line | −54.95 | −68.57 | 1.0141 |
| — | 2-D | −42.81 | −46.61 | 1.0188 |

The via port converges (NEXT 0.7 dB from the reference, through 0.01 dB); the
line port does not move and stays 12 dB low, so a multi-row line port is not
viable — its lumped series resistors force a uniform current at the end edge
that the mode does not have. Only the one-row line port is meaningful.

*Both halves of that paragraph are retracted (2026-11-04).*  The 4 → 8 row
comparison kept the via spacing and the strip width tied to the mesh; a real
0.5 → 0.25 mm refinement doubles the via count and moves the "converged" via
port by 6.5 dB.  And the line port did not move because *its* load was a
diagonal `n * Z0` per row; with the rank-one load the multi-row line port
converges (0.33 dB at 2× refinement).  See "The port is one resistor" below.

**FEXT stays 3.6–5.7 dB high** while NEXT and the through are right; that is
the quantity failing G4.

Direct port coupling was the first explanation (the far port's via is 6.3 mm
from the driven via, where the bare pair transfers −43.8 dB), and a length
series **refutes it**: 6 / 12 / 24 mm at the same width and gap give FEXT
−40.18 / −33.83 / −26.99 dB against −43.78 / −38.90 / −34.10 from the 2-D, so
the excess *grows* (+3.6, +5.1, +7.1 dB) where a length-independent via path
would shrink it. NEXT does the same (+0.10, +2.55, +7.01 dB), while the
FEXT/NEXT ratio converges (+1.51, +0.96, +0.12 vs −1.99, −1.56, +0.02 dB).

The through phase matches at every length (arg S31 −6.7/−6.4, −13.8/−13.5,
−33.0/−33.4°), so the propagation constant is right; the coupled phase drifts
(57.1/66.3, 33.9/48.8, −1.5/28.6°). The substrate was the next candidate (a
TM0 surface wave the quasi-TEM model lacks), and a control at εr = 1 **refutes
it too**: at 24 mm NEXT is 11.4 dB low and FEXT 7.4 dB high, against +7.0/+7.1
at εr 3.66.

Both explanations are measured and rejected; the disagreement is in the
coupled level itself, and the next tool is a modal wave port on the same
geometry.

### The port is one resistor — and the absolute level is unarbitrated (2026-11-04)

Four measurements on the 6-row / 3 mm / 5 mm-centre 4-port.

1. The lumped port is **one resistor** across the strip (`Z0 u u^T`), not a
   diagonal `n * Z0` per row. Row currents at the loaded end now split
   `max/min = 4.5` instead of 1.03; the S-matrix is unchanged to four digits
   at 6 / 12 / 24 mm, so the termination profile is not the cause.
2. **One via is not a port**: a single via at the strip centre gives through
   0.0103 (a 3 mm strip point-contacted at one row is nearly open).
3. **The via fence is not a fixed geometry**: one via per row doubles the via
   count when the mesh halves, and 0.5 → 0.25 mm moves NEXT −41.69 → −35.18 dB
   and FEXT −40.18 → −34.45 with the through unchanged. *Retraction:* "the via
   port is the one that converges" was a coincidence of fence density.
4. **The line port converges and disagrees with the 2-D**: 0.5 mm gives NEXT
   −55.81 / FEXT −62.60 dB and 0.25 mm gives −55.48 / −62.03 dB (0.33 / 0.57 dB
   move), through 1.019 vs 1.023 from the 2-D, which reads −41.79 / −43.78.

The gap is static: at 10 MHz the line port reads −95.30 / −103.31 dB against
−81.07 / −83.21 dB — the same 14–20 dB. Both sides are converged in their own
mesh (2-D: k = 0.0229 / 0.0230 / 0.0231 at n = 24 / 48 / 96; MoM: 0.3 dB under
2× refinement) and differ by ~8× in coupling coefficient.

**G4 therefore stays FAIL, now as *unarbitrated***: the two formulations
disagree by 14–18 dB on a quantity both claim to compute, and neither an
absolute crosstalk number nor the 2-D reference may be quoted until a third,
independent static solver decides between them.

The third solver was then built (`tools/check_mutual_capacitance.py`, energy
instead of charge) and does not decide: it reads k = −0.0059, but its single
strip is 9.7 % above `tools/cross_section_2d.py` (244.1 against 222.5 pF/m) and
its C12 is a 0.8 % difference of three energies, so it fails its own 2 % gate.
It does show that two finite-difference formulations of the same static problem
disagree 4× on C12, which is why the reference stays unquoted.

#### Resolved the same day: the reference's interface permittivity (2026-11-04)

`coupled_line.face()` read the permittivity at the *source node*, so at the
interface row (z = 0, `eps_r`) every face up into the air was counted as
dielectric. Read at the face instead, the matrix becomes:

| quantity | before | after | independent |
|---|---|---|---|
| C11 (3 mm, b 0.508, εr 3.66) | 278.1 | **235.9** | 236.2 Hammerstad |
| C12 | −8.36 | **−2.11** | −2.10 energy solver |
| k | −0.0229 | **−0.0065** | −0.0064 energy |

The old gate (C11 at εr = 1) could not see it, because with ε = 1 the node and
the face are the same. With the fix, the line port and the 2-D agree on NEXT to
**1.0–1.4 dB** at 6 and 12 mm (−55.81/−48.96 against −54.39/−49.97); FEXT
differs by −7.5, −3.5, +3.4 dB over 6/12/24 mm, a sign change that is a phase
difference, not a level bias. The via fence now fails by 12.7/15.2/20.3 dB, so
G4 fails on its **port**. Board at 10 mm: **NEXT −72.6, FEXT −82.1 dB** (was
−60.9) *(superseded — these used a broken `C_vac`; the correct values are
−66.1 / −64.7, see "the vacuum matrix was not vacuum" below)*.

**The gate is therefore no longer "unarbitrated": the reference was wrong, the
solve was right about the line coupling, and the open item is the via-port and
the 4.5 dB at 24 mm.**

#### The via port: one via on a pad, and the launch is part of the answer (2026-11-04)

A port is now **one via welded to every row of the strip end** — a Kirchhoff
node, `I_via = Σ I_k` — not one via per row. The fence moved 6.5 dB under
refinement (it adds metal); the node via moves 1.0–1.5 dB:

| 6 mm, εr 3.66 | NEXT | FEXT | through |
|---|---|---|---|
| fence 0.5 / 0.25 mm | −41.69 / −35.18 | −40.18 / −34.45 | 1.0235 / 1.0262 |
| node via 0.5 / 0.25 mm | −66.08 / **−65.02** | −55.97 / **−54.46** | 1.0256 / 1.0264 |
| lumped 0.5 / 0.25 mm | −55.81 / **−55.48** | −62.60 / **−62.03** | 1.0190 / 1.0192 |
| 2-D corrected | −54.39 | −55.06 | — |

The two real launches are 10 dB apart on NEXT with the through agreeing to
0.4 %: the launch is part of the answer. A bare via pair 5 mm apart transfers
−41.95 dB, the same order as the line coupling at 6 mm, so the two paths add or
cancel. **Port of record: the lumped strip-to-ground port** — a two-terminal
element from the strip end to the ground plane, which is what the requirement
asks for, and the only model that also matches the reference on NEXT.

G4 read on it with the corrected reference: FEXT/NEXT ratio-of-ratios is
**−6.1 / −4.5 / −1.0 dB** at 6 / 12 / 24 mm — passes the 3 dB gate at 24 mm,
fails at 6 and 12, where FEXT is only −62.6 / −54.0 dB and a small phase error
becomes several dB. The open item is that FEXT phase; the port is no longer it.

#### …and the "vacuum" matrix was not vacuum (2026-11-04, same day)

The interface fix above broke the vacuum pass: `face()` read `eps_r` directly
instead of honouring the `vacuum` flag, so `C_vac` came out dielectric. Through
`L = μ0ε0 inv(C_vac)` the inductance was ~3× too small and the phase velocity
vacuum-like even at εr = 3.66 — the through phase was about half of what it
should be. The reference's only gate (at εr = 1) is blind to it, again.
`test_coupled_line.py` now asserts `C_vac` does not move with εr.

With both passes right:

| 1 GHz | MoM NEXT | 2-D NEXT | Δ | MoM FEXT | 2-D FEXT | Δ |
|---|---|---|---|---|---|---|
| 6 mm | −55.81 | −51.26 | −4.55 | −62.60 | −59.22 | −3.38 |
| 12 mm | −48.96 | −46.62 | −2.33 | −53.95 | −51.98 | −1.97 |
| 24 mm | −42.90 | −42.03 | −0.88 | −43.73 | −42.84 | −0.89 |

Through matches in magnitude and phase at every length (+0.161/+0.646/+2.605 dB,
−6.4/−13.3/−31.4° against +0.164/+0.649/+2.594 dB, −6.4/−13.5/−33.4°).

**G4 PASSES**: FEXT/NEXT ratio-of-ratios **+1.17 / +0.37 / −0.02 dB** at
6/12/24 mm, inside the 3 dB gate at all three lengths. The absolute residual is
0.9–4.6 dB and decreases with length (the port/end region, largest where the
line is shortest); the ratio is flat to 1.2 dB.

Board at 10 mm, 50 mm long: **NEXT −66.1 dB, FEXT −64.7 dB**. The earlier
−72.6/−82.1 was measured with the broken vacuum and is retracted.

**The board itself is now solved**: 50 mm, 0.5 mm wide, 10 mm centres, 1 GHz,
line ports, 202 unknowns — the 2.5D solve gives **NEXT −65.29 dB, FEXT
−66.70 dB** against the corrected 2-D's −66.13 / −64.74 (0.8 and 2.0 dB apart,
through 0.617 against 0.646). First time the literal design has run through the
solver rather than only the reference, and the short-line residual (4.6 dB at
6 mm) has dropped below 2 dB at the board's own scale.

**With via launches it is a different board.** One via per port (210 unknowns)
reads **NEXT −51.02 dB, FEXT −48.70 dB** with the through agreeing to 0.04 dB.
The bare via pair at 10 mm transfers −46.72 dB, so at this spacing the launch,
not the lines, sets the floor: 14.3 / 18.0 dB above the line coupling and within
5 dB of the isolated pair. At 10 mm the *via* separation is the lever; the line
spacing only pays once the launch improves.

| launch | NEXT | FEXT | through |
|---|---|---|---|
| none (2-D reference) | −66.13 | −64.74 | 0.646 |
| full-width lumped | −65.29 | −66.70 | 0.617 |
| single via per port | −51.02 | −48.70 | 0.623 |
| bare via pair, no lines | −46.72 | — | — |

#### De-embedding: the residual is not at the port (2026-11-04)

`tools/deembed_4port.py` reads the total current at inboard planes — no wave
decomposition, both models driven by 1 V on port 1 with 50 Ω elsewhere. At
6 mm, 3 mm wide, 5 mm centres, 1 GHz:

| x | MoM I1 | 2-D I1 | MoM I2 | 2-D I2 | ΔI1 | ΔI2 |
|---|---|---|---|---|---|---|
| 1.0 mm | −33.34 | −33.40 | −92.02 | −87.47 | +0.06 | −4.55 |
| 3.0 mm | −33.62 | −33.66 | −99.07 | −93.86 | +0.04 | −5.20 |
| 5.0 mm | −33.78 | −33.80 | −100.21 | −96.97 | +0.02 | −3.25 |

The **driven** current matches to 0.06 dB at every plane; the **coupled**
current is 0.57–0.60 of the 2-D's and does not recover inboard. So the residual
is **not port-local** — it is a 1.75× mutual-coupling factor between the
full-wave solve and the quasi-static reference. Retracted: “a fixed port-local
addition of about −59 dB” (that was magnitudes only, without phase).

By-product: `mode_port.current_profile` multiplies the rooftop coefficients by
the cell width although they are already total currents — without the factor
the driven current matches the 2-D, with it the result is 2000× low. Every
caller takes a ratio, so no S-matrix was affected; the convention is now
documented.

#### All sixteen S-parameters (2026-11-05)

`tools/board_sparams.py` prints the full 4×4 in dB, as the **true scattering
matrix** (1 V behind 50 Ω at every port, `S = 2V − 1`) — not the ideal-source
transfer of the table above, whose “through” is V(L)/V(0) with the input
mismatch left in. 50 mm, 0.5 mm wide, 10 mm centres, 1 GHz:

| | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| **P1** | −7.71 | −63.15 | −0.81 | −61.76 |
| **P2** | −63.15 | −35.15 | −61.76 | −0.00 |
| **P3** | −0.81 | −61.76 | −7.71 | −63.15 |
| **P4** | −61.76 | −0.00 | −63.15 | −35.15 |

(2-D reference; the solve with the lumped launch gives −6.94 / −62.08 / −0.98 /
−63.49 / −29.70 / −0.00.)

Reciprocity 4.4e-16 and `Σ|S|² = 1.0000` per column: the board absorbs nothing.
The −0.81 dB through is the 78 Ω line in 50 Ω ports (S11 = −7.71 dB = 17 %
reflected, 0.83 + 0.17 = 1); the buried L2 line is essentially 50 Ω (S22
−35 dB, S24 −0.00 dB). Via launches move the couplings to −47.85 / −45.53 dB
with the through and reflection almost unchanged.

**Even/odd does not arbitrate on this pair (2026-11-05).** `board_sparams.py`
prints `S11 ± S12` as even/odd: 118.7/118.3 Ω (2-D) against 129.5/130.0 Ω
(solve), splits of 0.28 % and 0.33 % with opposite sign. That is not a physical
sign: the pair is asymmetric (a 78 Ω surface line against a 50 Ω buried one), so
an in-phase drive does not excite a pure even mode. The symmetric broadside
pair already passes its odd/even gate at 0.9–1.6 %; the board needs a symmetric
lateral pair, which is the next geometry to build. The 1.75× mutual gap stays
open.

Port positions: `docs/figures/report/board_ports.png` — P1 (0, 0.25) and P3
(50, 0.25) on L1, P2 (0, 10.25) and P4 (50, 10.25) on L2, each via down to the
ground at z = 0.508 mm.

**External check (2026-11-05).** A CST run of the exported STEP disagreed on
S13/S24. Two causes were identified and one defect of ours recorded:

- the STEP carries no material, and S13 runs from **−2.74 dB at εr = 1** to
  −0.45 dB at εr = 4.6 (−0.81 dB at 3.66); S22 identifies the assignment at a
  glance (−6.4 dB in vacuum, −35 dB at 3.66);
- the structure is **mesh-sensitive** in CST (0.5 mm trace, 35 µm copper,
  0.508 mm slab), so a coarse run moves with the mesh;
- a **QUCS** model of the same coupled line reproduces the numbers here. That is
  an independent check of the quasi-TEM side only (QUCS and the 2-D reference
  are the same model class); the 2.5D solve sits 1–2 dB from both.

**Export defect, found and fixed (2026-11-05):** `board_bodies()` used to write
L2 and the vias inside the substrate solid without subtracting, so the STEP had
overlapping volumes and a CAD import could resolve the dielectric over the
copper. The dielectric is now split around the buried copper (ten
`substrate_*` pieces on the board), `tests/test_export_presets.py` asserts that
no two box bodies overlap and that the pieces plus L2 reproduce the slab
volume, and `exports/board.step` re-exports as 17 closed solids / 426.056 mm³.
Vias remain inserts (a cylinder cannot be subtracted without a CAD kernel) and
are documented, with the εr / L2 / mesh checklist, in `docs/step_exports.md`.

#### The symmetric pair: the modal split has the wrong sign (2026-11-05)

A coplanar pair makes `S11 ± S12` a true even/odd decomposition. Both models
build it: `build_model(coplanar=True)` and the 2-D at h2 = 0 — which needed a
reference fix, because a conductor was keyed by its z-row and two traces on one
row collapsed into one (`test_coplanar_traces_are_two_conductors`).

| L | 2-D odd/even | 2.5D odd/even |
|---|---|---|
| 6 mm | 0.99616 | 1.00239 |
| 45 mm | 0.90433 | 1.10526 |

The 2-D puts the odd-mode impedance below the even, as it must (C_odd > C_even
for C12 < 0); the solve puts it above, by 0.6 % at 6 mm and 10.5 % at 45 mm.
Both are reciprocal to 1e-13 and unitary, so the two formulations disagree on
the **sign** of the modal split — stronger than the 1.75x on the coupled
current, and the same effect seen as +10 dB of NEXT on the via board.

**Open:** convention error or a genuine sign in the MoM's mutual term. The next
test is static and sign-carrying: drive line 1, read the open-circuit voltage on
line 2 (no standing wave).

#### The sign is real (2026-11-05)

The even/odd ratio can flip sign through the phase of S12, so it cannot arbitrate
alone. `tools/check_mutual_sign.py` reads the open-circuit transfer impedance
`Z = z0(I+S)(I−S)⁻¹`, i.e. definitely "drive line 1, read the voltage on line 2".
6 mm coplanar pair, 1 GHz:

| | \|S†S − I\| | Z11 | Z21 | arg Z21 |
|---|---|---|---|---|
| 2-D | 8.9e-16 | −j110.6 | −j0.968 | −90.0° |
| 2.5D | 1.6e-3 | −j104.3 | −0.185 + j0.429 | +113.3° |

For C12 < 0, `Z21 = (1/jω)(C⁻¹)21` is negative imaginary — the 2-D gives that,
the solve gives the opposite sign. The 2.5D S is also not unitary (1.6e-3), which
is physical radiation but bounds the port accuracy at ~1e-3. At 45 mm, where the
split is 10 %, radiation cannot explain the sign. **Open:** the MoM's mutual term
has the opposite sign; next is a geometry whose C12 is closed-form, so the sign
has an oracle.

**10 MHz makes it exact.** `|S†S − I| = 1.7e-7` there, and `Z21/Z11` reads
+9.178e-3 (2-D) against −4.348e-3 (solve): the solve's mutual term is 2.11× too
small and inverted.

**Failed fix, reverted:** making the passive-port voltage sign edge-aware
(near = −Z0·I) flips Z21 to match, but breaks unitarity (`|S†S − I|` 1.6e-3 →
4.0) because the far-end driven ports then disagree with their loads. The
convention is not simply near-vs-far. Next: derive it and pin it with a 2-port
whose S is analytic (a series impedance), before touching working code.

#### Resolved: the passive-port voltage sign (2026-11-05)

The load enters the diagonal as +Z0, so the node equation is V + Z0·I = source
and at **every passive port** V = −Z0·I; the code read +Z0·I in four places.

| | 10 MHz Z21/Z11 | arg | \|S†S − I\| |
|---|---|---|---|
| 2-D | +9.178e-3 | −90.0° | 6.7e-16 |
| 2.5D before | −4.348e-3 | +90.2° | 1.7e-7 |
| 2.5D after | **+5.246e-3** | **−90.0°** | **7.3e-13** |

Coplanar odd/even: 2-D 0.99616 / 0.90433, solve 0.99762 / **0.90476** at
6 mm / 45 mm — the split now agrees to **0.05 %** at 45 mm, with absolute
impedances within 3.4 %. **Retraction:** “the MoM’s mutual term has the opposite
sign” — the port readout did. The 6 mm Z21/Z11 is still 1.75× low: that is the
short-line end region, not the coupling. All published magnitudes are unchanged;
phases of coupled terms flip by 180°.

#### The short-line residual is the port pair (2026-11-05)

`tools/check_coupling_residual.py`, complex `S21(2-D) − S21(solve)`: −55.93 /
−55.51 / −59.47 dB at 6 / 12 / 24 mm — a **fixed** term while the coupling
itself grows 9 dB. Halving the problem: doubling the port spacing (5 → 10 mm)
drops it to **−67.36 dB**, 11.4 dB = **1/d²**, with the phase unchanged at
76.1°. A distributed coupling error would do neither. The line coupling is
right; the residual is the direct port-to-port path, −56 dB at 5 mm, and it is
why short-line absolute crosstalk must quote the port spacing.

#### Multilayer kernel, stages 1–3 (2026-11-05)

`LayeredGreen.two_point_spectral` now evaluates the four-image transfer in any
layer from the reflections at that layer's faces; `spectral` is the `layer = 0`
case and delegates, so the whole suite exercises it. Gates: **exact regression**
0.0 (bit for bit), **reciprocity** 0.0 on a two-material stack with both points
buried, **homogeneous reduction** 1.06e-14. The first `_down_admittance` version
was wrong at the last layer and the regression caught it at 7.8e305.
**Not done:** the cross-layer form (L1↔L2), which raises `NotImplementedError`;
gate 4 and every board stackup need it.

**Cross-layer: attempted and withdrawn (2026-11-05).** Continuation of the
source-layer field with (V, I) chains: TE reciprocal to 1.3e-13 and exact on a
homogeneous stack (3e-13), but TM **not** reciprocal (0.3–5.3 on a 4.4/2.2/3.0
stack). A homogeneous stack cannot test an interface, so that gate was blind.
The TM second variable is `eps dG/dz / kz²` and the `kz^-2` jumps; the candidate
fix is to carry `eps dG/dz` itself. Code removed, not shipped.

**Second TM hypothesis, also refuted (2026-11-05).** Carrying `eps dG/dz` (normal
D) with its own chain matrix: TE 1.3e-13, TM **10.7** (worse). So neither
`(V, yV'/kz)` nor `(V, eps V')` matches this scalar kernel. The code's TM
reflection is the negative of the scalar-potential Fresnel coefficient -- which
is why GAzz needs `-r` and Gq uses `+r` -- so a continuation must first state
which quantity it carries. Next: the analytic half-space-to-half-space
transmission, one line, decides it. Not integrated.

**Analytic interface: TE confirmed, TM unpinned (2026-11-05).** Two half-spaces
meeting at one plane have `G = (1+r) exp(-j kz1 z') exp(+j kz2 z)/(2 j kz1)`,
V continuity only. TE reproduces it to 2.6e-4 / 4.8e-4 / 1.6e-5 at
kr = 0.7 / 30 / 600; TM gives 3.1e-3 / 6.8 / 0.48. The analytic's reflection is
the admittance one; the scalar potential's is its negative, and GAzz uses `-r`
while Gq uses `+r`. **No test pins either** — every TM test is PEC, vacuum or
homogeneous, all blind to the sign at a dielectric interface. Next: pin that
reflection (and cross-check by duality), then re-run the cross-layer gate.

**TM reflection pinned by duality (2026-11-05).** The duality in ADR 0008 is
exact in the code: for (eps_r, mu_r) = (4.4, 1)/(2.2, 1) against its dual
(1, 4.4)/(1, 2.2), `r_TM(primary) = -r_TE(dual)` with ratio **1.0000** at
kr = 0.7/5/30/200/600. (The bottom face is not comparable: PEC maps to PMC, so
only the top face is a valid test.) Route to cross-layer: map to the dual stack,
run the validated TE continuation, map back; what remains is the amplitude
mapping, a few lines against the half-space closed form.

**Dual-stack route measured and closed (2026-11-05).** The reflection identity is
exact but the kernels do not map by a constant: Gq(primary)/GAxx(dual) runs
6.85e15 / 3.08e15 / 1.62e16 at kr = 0.7 / 30 / 600, and /Gq(dual) runs 0.336 /
0.250 / 0.412. Duality is a statement about the dyadic Green's function, not the
scalar potential. Cross-layer therefore needs the ADR's own u/v Wronskian
construction, gated first on the half-space closed form.

**And the naive `u` is wrong (2026-11-05):** the four-image form above the source
gives `G(z2)/G(z1) = 0.4667` against 0.9983 for `exp(-jkz z) + r1 exp(+jkz z)` —
53 % apart, because that form is a particular solution plus a homogeneous part,
not `u(z)` times a constant. `u` must be extracted with the `z'` dependence
removed. Recorded so the next attempt does not restart from that pair.

#### Integration P0/P1: the job file (2026-11-05)

`mom2d run job.json -o out.s2p --report report.json` is implemented
(`src/mom2d/job.py`, ADR 0013). It accepts rectangular full-length copper on one
or more layers, one dielectric, lumped-strip and via-fed ports; it **refuses**
a second dielectric, a trace that does not reach the domain edge, and any
feature under one cell — each as a `JobError` before assembly. The report
carries cell size, cells, unknowns, the GMRES residual per frequency,
reciprocity and per-column power.

Gate (`tests/test_job.py`, 6 tests): a 2-port line solves at residual 8.3e-10,
reciprocity 1.7e-13, column power 1.0000; the Touchstone round-trips at 50 Ω
with the right port count; the CLI returns 0 and 2 correctly; all three refusal
paths fire.

This is the interface VisualopenEMS would call. It does **not** change what the
solver can model — the multilayer limit above still holds.

#### Cross-layer kernel: the derivation is done, the convention switch is not (2026-11-06)

The u/v Wronskian form of ADR 0008 was implemented and measured on two copies of
the stack, with the source and observer on either side of the interface:

    g(z, z') = u(z<) v(z>) / (p_s W_s),   W = u v' - u' v,  p = eps (scalar), mu (TE)

| gate | result |
|---|---|
| homogeneous reduction, 2 equal layers vs `_transfer` (summed thickness), both directions, kr = 0.05...8 k0 | 7e-15 TM, 1.4e-14 TE |
| reciprocity, 3.66 / 9.8 stack | 1.9e-15 TM, 1.5e-15 TE |
| reciprocity, 4.4 / 2.2 stack | 8.6e-16 TM, 2.1e-15 TE |

The discriminator that made TM work was constancy of `p*W` across the interface:
with the field admittance `w*eps/kz` it varies (0.059 / 0.357 / 1.11 at
kr = 0.5 / 2 / 8 k0), with the potential admittance `eps*kz` it is constant to
1e-6. So the scalar kernel continues `(V, eps V')`, which is what the earlier
`(V, eps V')` attempt lacked — it had been applied on the field recursion.

**Shipped (2026-11-06), both halves.** `Gq` continues `(phi, eps dphi/dz)`
everywhere: the same-layer four-image path, the cross-layer u/v construction, and
the **spatial** transform (`_spatial_interior`, `_spatial_interface_loop`,
`_fast_tables`). GAxx is unchanged (TE); GAzz across layers is NaN (tripwire).

The first measurement was a false negative and is recorded as one: switching only
the spectral path changed the board not at all, because the solver runs through
the spatial transform. With the spatial half switched, the 50 mm / 10 mm 4x4
(transfer convention, 1 GHz) reads **NEXT / FEXT −66.52 / −64.20 dB**, from
−65.29 / −66.70. Against the independent 2-D reference (−67.06 / −65.66) that is
NEXT **1.8 → 0.5 dB** closer and FEXT 1.0 → 1.5 dB farther; the true-S values are
−63.3 / −63.9 (was −62.9 / −64.5), and the via-launch row moves −51.0 → −50.8 and
−48.7 → −45.8 dB. The fit is not the reason to keep it: the spectral and spatial
kernels disagreed with each other, and a non-reciprocal kernel cannot be right.

**Gate 4 passes (2026-11-06).** A stripline stub on L2 between PEC planes at
z = 0 and z = b, shorted at the far end by a via welded to every row, fed at the
near end by a lumped port, against `j Z0 tan(beta l)` with the zero-thickness
stripline `Z0 = 30 pi / sqrt(er) / (w/b + 0.441)`:

| l | Z_in | j Z0 tan(beta l) | error |
|---|---|---|---|
| 10 mm | +j15.16 | +j14.65 | 3.5 % |
| 20 mm | +j37.42 | +j35.73 | 4.8 % |
| 30 mm | +j93.74 | +j89.67 | 4.5 % |

Purely reactive to 1.7e-6 Ω, same sign. `tools/check_stub.py`, gated by
`tests/test_stub.py` (2 tests). The residue is the one-cell strip's edge profile
and the short via's inductance, which the closed form does not contain.

**The cross-layer spatial transform is written and the job path now accepts a
second dielectric (2026-11-06).** `_spectral_pair` evaluates the u/v kernel for
arrays of k and any two layers, normalised in the **source layer** so every
exponential is `exp(-j kz * distance)`; the layer-0 normalisation overflowed in
the spatial tail. `_spatial_any` builds the Sommerfeld transform on it with one
k grid per call (chunked `J0(k r)` outer product) and a range sized by the
nearest positive reflection length, so a plane on an interface is not sent to an
unbounded range. A 4-pair 2-material table takes 35 s (9 s per pair) against the
14 minutes for nine pairs. `prepare` averages the two orderings of each pair --
both are built anyway -- so the tabulated kernel is symmetric at its nodes to
1e-13. Measured: one layer 3e-11 GAxx / 1e-10 Gq against the validated paths,
two bookkeeping layers vs one slab 4e-11 / 1e-10.

The assembled operator keeps an **interpolation** residue, not a kernel one: the
two directions store the excess against their own direct term, so linear
interpolation leaves 4e-8 in Z and 8.6e-7 in S for the 2-layer 4-port job. That
is pinned in `tests/test_job.py` at 1e-6 rather than smoothed away; the
one-layer path stays at 1e-12 because its kernel is bitwise identical both ways.
The same test now runs in ~50 s instead of 14 minutes (residual 7.5e-10, column
power 0.99999995), and `tests/test_multilayer_kernel.py` pins the kernel gates.

**The two-material path has an independent gate (2026-11-06).**
`tools/check_multilayer.py` solves the same geometry twice: through the job path
(two copper layers, four lumped ports, a true S-matrix) and through the 2-D FD
cross-section, whose `capacitance_matrix` now takes `eps_layers` — a piecewise
ε(z). The vacuum pass stays vacuum, so `L = μ₀ε₀ C_vac⁻¹` is unchanged.
20 mm, 0.5 mm traces, 10.5 mm centres, ε 3.66 over 9.80, 1 GHz:

| | job | 2-D | diff (dB) |
|---|---|---|---|
| S11 | −11.98 | −12.73 | 0.75 |
| through | −0.28 | −1.64 | 1.36 |
| NEXT | −67.65 | −67.59 | **0.07** |
| FEXT | −68.71 | −67.93 | **0.78** |

The coupling — what the multilayer kernel is for — is 0.07 / 0.78 dB from the
reference. The through and S11 carry the impedance difference between the
quasi-TEM 2-D and the MoM, the same few-percent `Z0` gap the single-material
board has. Job reciprocity 2.9e-8, residual 5.8e-10, column power 0.999998.

### Coupon flow phase 3 -- de-embedding (2026-11-07)

The two-line extraction is gated on a synthetic line (`gamma` 2.8e-14, `Zc`
3.3e-15) and on the actual coupon at 10/20 mm, 1 GHz, 0.4 mm on 0.508 mm/3.66:

| quantity | de-embedded | 2-D calculator | error |
|---|---|---|---|
| `eps_eff` | 2.6575 | 2.6578 | **-0.01 %** |
| delay | 108.75 ps | 108.76 ps | **-0.01 %** |
| `Zc` | 88.62 ohm | 84.93 ohm | **+4.3 %** |

The propagation is launch-free; the 4.3 % on `Zc` is the launch, which the
`sqrt(B/C)` read assumes negligible.  Gate: `eps_eff`/delay < 1 %, `Zc` < 5 %
with the launch stated.  Full TRL (X != Y) remains open.  See
`docs/notes/stackup-coupon-flow.md`, `src/mom2d/deembed.py`,
`tools/deembed_line.py`, `tests/test_deembed.py`.

### Multi-frequency job sweep -- fixed (2026-11-07)

The phase-4 correlation exposed a job bug: `build()` assembled the dense
terminal strip (`hft`/`htf`/`htt`) and the cross/vertical blocks at
`freqs[0]`, and `run_job` only rebuilt the FFT operator.  In a [1, 2] GHz
sweep the 2 GHz point read `|S11| = 0.9996`, `|S21| = 0.0022`, against a
single-frequency 2 GHz solve of `|S11| = 0.086`, `|S21| = 0.99`.
`build(job, freq_hz=...)` now reassembles per frequency;
`test_job.test_sweep_matches_a_single_frequency` pins the 2 GHz point.

The corrected correlation against `ems_msl.csv` passes:

| f/GHz | `Zc`/ohm | `eps_eff` | `dS11` | `dS21`/dB | `dphase`/deg |
|---|---|---|---|---|---|
| 1 | 56.12 | 2.8324 | 0.0299 | -0.003 | 0.62 |
| 2 | 56.64 | 2.8324 | 0.0277 | 0.002 | 1.23 |
| 5 | 55.68 | 2.8314 | 0.0298 | 0.019 | 3.17 |

The openEMS S21 phase is the full 19.9 mm structure (15 mm line plus ~2.4 mm
of feed each end; `validation/reference/README.md`), not the 5 mm port plane.
With that length all three gates pass; the residual phase is the reference's
`eps_eff` (~2.94) against the coupon's 2.83, a 3.9 % difference.

### The open end through the job line port (2026-11-07)

The job creates terminals only where a port needs them (ADR 0013): a copper
band without a port has no terminal, so an interior strip's far end is an open
circuit. `tests/test_job.py` pins the contract (interior copper accepted; a
port whose band does not reach an edge refused). The open end is measured with
a one-port stub driven by the same lumped line port the coupon uses,
`tools/check_open_stub.py`, 0.5 mm on 0.254 mm RO4350B, cell 0.25 mm, at 1 GHz.
The line parameters are the coupon two-line extraction: `Zc` 56.124 ohm,
`eps_eff` 2.8324.

| L | measured `Zin` | ideal `-j Zc cot(beta L)` | effective length |
|---|---|---|---|
| 15 mm | -95.6655j ohm | -95.9890j ohm | 15.0417 mm (+0.042 mm, +0.28 %) |
| 44.5 mm | +0.1189j ohm | -0.0656j ohm | 44.5932 mm (+0.093 mm, +0.21 %) |

The quarter-wave resonance is **0.99864 GHz** against the ideal **1.00073 GHz**,
a **-0.21 %** shift, inside the 1 % gate: **PASS**. The 0.04-0.09 mm effective
extension is the expected open-end fringing scale (Hammerstad estimates 0.10 mm
for this width); the 44.5 mm point is the gate, the 15 mm point checks that the
input reactance follows the line (it matches the ideal at the 0.34 % level).

The earlier 2026-10-31 11.24 GHz point was a `|Gamma|` scan on the modal
decomposition plane, which the same record says is "not yet a port" (no matched
termination); the Gate 5 row stayed open for that reason. The measurement above
is the job's lumped line port and its S11, and it is the evidence for the row.
Bends and strong coupling are still unvalidated, so the full hairpin is not
claimed; this closes the open end only.

### Coupled-line pair with open ends -- the hairpin first step (2026-11-07)

Two 0.5 mm traces, 0.5 mm gap (centre-to-centre 1.0 mm), 15 mm long, on
0.254 mm RO4350B (`eps_r` 3.66), cell 0.25 mm, both driven at `x = 0` with the
job line port and both left open at `x = 15 mm` (no terminal). The 2-port job
has 360 unknowns and residual 6.37e-10. The independent reference is
`tools/coupled_line.py`; this slice added `s_open_2port` to it: the same FD
capacitance matrix and multiconductor line, but with `I(L) = 0` at both far
ends. No solver code is shared. The 2-D matrix is C11 105.053 pF/m,
C12 −3.563 pF/m, Cm/C11 3.39e-2 -- a strongly coupled pair.

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.539707 − 0.841520j | +0.570378 − 0.821159j | 0.0368 |
| `S21` | +0.019928 + 0.012781j | +0.015738 + 0.010931j | 0.0046 |
| `S11` phase | −57.34 deg | −55.23 deg | 2.11 deg |
| even `S11+S21` | 1.000000, −55.97 deg | 1.000000, −54.12 deg | phase 1.85 deg |
| odd `S11−S21` | 1.000000, −58.68 deg | 1.000000, −56.31 deg | phase 2.37 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS** (0.0368, 0.0046,
2.11 deg). The 2-D reference is quasi-TEM: its open end is ideal and its ports
have no launch, so the 0.037 / 2.1 deg is the combined open-end/launch and
reference difference, not a fitted offset. The even/odd split is 2.71 deg in
the 2-D and 2.20 deg in the job, i.e. the coupling is reproduced while the
common phase carries the difference. The one-port open end was already gated
at -0.21 % (`tools/check_open_stub.py`); this adds the coupling. The full
hairpin (U-bend, feed line, strong-coupling geometry) is the next step and is
not claimed. Tool: `tools/check_open_coupled.py`; design note:
`docs/notes/hairpin.md`.

### Speed: direct small-N solve and process-parallel sweeps (2026-11-07)

Two exact speed paths, both gated:

- **Direct solve.** `FFTPortSolver` forms the loaded operator by N matvecs and
  LU-factors it once per load set; the factorisation is reused across the port
  drives. `solver.direct_max` (default 256) selects it. The 138-unknown base
  line matches the iterative S to < 1e-9
  (`test_job.test_direct_solve_matches_gmres`). The 534-unknown 44.5 mm open
  stub was *slower* with the direct matrix (534 matvecs against restarted
  GMRES at a near-null), so the threshold stays 256 and that case, like the
  360-unknown coupled pair, stays iterative. The direct path is for the small
  problems where the matrix is cheap and exact.
- **Process-parallel sweeps.** `run_job(..., workers=N)` and
  `python -m mom2d.cli run job.json --workers N` dispatch the independent
  frequencies to a process pool in job order; each worker gets one BLAS thread.
  The two-frequency S-matrix is identical to the sequential run to 1e-12
  (`test_job.test_parallel_sweep_matches_sequential`). The CLI default is 1 and
  CI stays sequential.

The GPU remains out of scope: the GTX 1060 is fp64-limited (1/32 of fp32,
ADR 0011), the solver is complex128 and the Sommerfeld sum cancels. The
kernel-table cache, interface-plane representation and FFT mixed block are the
next CPU levers. Details and reproduce commands: `docs/notes/speed.md`.

### Adaptive frequency sweep (optional, 2026-11-07)

The explicit `sweep.f_hz` run is unchanged. The optional path is
`mom2d run job.json --adaptive` or the `sweep` subcommand; the job's
`sweep.f_hz` is the seed grid. Each seed interval's midpoint is solved and
compared with the linear interpolation of the endpoint complex S-matrices;
intervals above `tol` are bisected, the resonance guard bisects where
`Q > q_max`, and `max_points`/`min_step_hz` stop the loop. The report carries
`converged` and `max_error`, and the CLI prints the same report.

| check | gate |
|---|---|
| `test_sweep` smooth vs dense | interpolation error < 2*tol; converged |
| Lorentzian without the guard | narrow pole resolved; converged |
| Q guard | guarded run adds points |
| max points | non-converged reported; count capped |
| batch solver | `n_solves` equals the sum of the batches |
| `test_job` adaptive + CLI | opt-in; default unchanged; ≥3 adaptive points |

The adaptive batches use the same process pool as `run_job(workers=N)`; the
CLI and CI default to one worker. Full suite: 382 tests. The report ODTs remain
the previous B snapshot; this section and `docs/notes/speed.md` are the current
record.

### CLI switches and job-level adaptive (2026-11-07)

The command line now exposes the sweep controls without changing the default
`run` path:

- `--check`/`--dry-run` build and validate the job only; no Touchstone; exit 2
  on refusal.
- `--quiet`/`--summary` suppress the report JSON or print one line; the full
  JSON is still available via `--report`.
- `--f-min/--f-max/--n-points` and `--freqs` override the frequency list.
- `--direct-max` and `--z0` override the solver threshold and port reference.
- `--cache`/`--resume` store/reuse one S-matrix per (job, frequency); the job
  key excludes `sweep`, so only a frequency-list change reuses the solves, and
  keys the effective `z0`/`direct_max` so a 75 ohm run never reads 50 ohm data.
- `--plot` writes an S-parameter PNG; `--batch` runs several job files and
  writes one output per job.
- `--progress`/`--verbose` emit per-frequency lines on stderr; `--version`
  prints the package version.
- `run --adaptive` opts in to the adaptive sweep seeded from `sweep.f_hz`;
  plain `run` stays explicit. `sweep` is always adaptive.
- the job's `sweep.adaptive` block supplies the adaptive defaults; the CLI
  flags `--tol`, `--q-max`, `--max-points` and `--min-step` override them on
  both `run --adaptive` and `sweep`.

| check | gate |
|---|---|
| `tests/test_cli.py` (10) | check, summary/quiet, frequency override, z0/direct, cache/resume (and z0 isolation), plot, batch, batch check, version, job-level adaptive |
| default `run` | unchanged explicit `sweep.f_hz`, full report JSON |

The switches are in `src/mom2d/cli.py`, `src/mom2d/job.py`,
`src/mom2d/cache.py` and `src/mom2d/plot.py`. Both report ODTs were rebuilt at
baseline `2ff6d0e`: EN 57 pages, DE 60 pages, Section 13.19, TOCs 88/88
headings located. The 382-test note above is the earlier snapshot at
`45b3630`; this section and the ODTs supersede it.

The first full-suite run of this slice (391 tests, 2277.6 s) failed
`test_cli_adaptive_flag_and_sweep`: the CLI refactor parsed `run --adaptive`
but dropped the flag before dispatch, so the run silently used the two seed
frequencies, and `sweep` did not accept `--tol`.  Both are fixed; the rerun of
that test passes (313.4 s).  The same review found two further holes, now
gated: `batch --check` dereferenced a missing `args.job`, and the cache key
ignored the effective `z0`, so `--z0 75 --resume` could relabel 50 ohm data.
`tests/test_cli.py` gained `test_batch_check` and a 75 ohm cache-isolation
assertion (10 tests, 682.6 s).  The commit gate is the full suite: **392 tests
OK in 2695.0 s** (2026-11-07).

### Nested kernel table (2026-11-07)

The profile of the 15/25 mm coupon at 1 GHz (0.25 mm cell) put **44.9 s of the
49.3 s assembly** in `prepare`, and **34.9 s** of that in `plane_reflections`
called once per radius.  The per-radius interface loop made three reflection
passes per radius, one of them an unused non-scalar TM pass.

`_spatial_interface_nested` fixes the evanescent step at `_FAST_DS`, builds one
global k-grid, and slices each radius's prefix; TE and scalar TM are evaluated
once.  `spatial` and `_spatial_interface_loop` remain the per-radius reference.
The change is a quadrature change, not an identity, so it has its own gates:

| quantity (1 GHz, 0.25 mm cell) | per-radius | nested | gate |
|---|---|---|---|
| table build, 25 mm domain | 34.6 s | 2.4 s (14.6x) | not timed in CI |
| 15 mm coupon run (build + solve) | 51.2 s | 18.8 s (2.7x) | not timed in CI |
| GA vs reference | - | 8e-12 of scale | 1e-9 |
| Gq vs reference | - | 1.3e-4 of scale | 5e-4 |
| 6 mm four-port coupon max abs dS | - | <5e-5 | 5e-5 |

The full coupon correlation was rerun at 1/2/5 GHz: `|dS11|` =
0.0299/0.0277/0.0298, `|dS21|` = -0.003/0.002/0.019 dB, `|dphase|` =
**0.68/1.48/2.88 deg**, all inside 0.05 / 0.5 dB / 5 deg.  The phase moved from
0.62/1.23/3.17 deg; the de-embedding amplifies the kernel change, so the new
values replace the old ones in the record.

This retracts the earlier judgment on `_spatial_interface_binned`: 4.2x was not
worth a 2e-4 kernel change, but 14.6x is worth 1.3e-4 with the end-to-end S
gate.  The exact 15/25 shared-table cache was not run; by radius count a
fixed-step prefix needs 6667 radii for 25 mm instead of 8000 for the pair
(about 1.2x), so it was not pursued.

Gates: `test_phase6_kernel.TestNestedInterfaceTable` and
`test_coupon.test_nested_table_changes_s_within_gate`.  Full suite: **394 tests
OK in 1210.3 s** (2026-11-07), down from 2695.0 s for 392 tests — the nested
table also removed the table cost from every job-based test, 2.2x end to end.
Both ODTs were rebuilt at baseline `b93ee65`: EN 58 pages, DE 62 pages,
Section 13.20, TOCs 89/89 headings located.

### Hairpin U-bend at 1 GHz (2026-11-07)

The first-step pair is joined at `x = L` by a vertical strip of width
`w = 0.5 mm`; the arms and strip are one conductor. The job has 374 unknowns
and residual 5.48e-10. The independent reference is
`tools/coupled_line.py::s_connected_2port`: the same 2-D capacitance matrix and
multiconductor line, with a floating joint at the far ends (`V1 = V2`,
`I1 + I2 = 0`), the zero-length bend limit.

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.022151 + 0.014143j | +0.054244 + 0.032255j | 0.0369 |
| `S21` | +0.537472 - 0.842872j | +0.510084 - 0.857806j | 0.0312 |
| `S11` phase | +32.56 deg | +30.74 deg | 1.82 deg |
| `S21` phase | -57.47 deg | -59.26 deg | 1.79 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS**. Unitarity 4.6e-7,
reciprocity 1.4e-13, column power 1.000000. Tool: `tools/check_u_bend.py`.

The gate is 1 GHz. At 2 GHz `|dS21|` = 0.0549 and `dphase` = 3.15 deg; at 5 GHz
`|dS11|` = 0.0971, `|dS21|` = 0.1102, `dphase` = 6.36 deg, outside the 1 GHz
gate. The square bend is not claimed broadband; the feed line and the
strong-coupling geometry remain open.

The reference anchor is `test_coupled_line.ConnectedPair` (even open, odd short;
unitarity). Full suite: **395 tests OK in 1247.2 s** (2026-11-07). Both ODTs
were rebuilt at baseline `0c87691`: EN 59 pages, DE 63 pages, Section 13.21,
TOCs 90/90 headings located.

### Coupled feed line and far-port polarity (2026-11-07)

Three coplanar 0.5 mm traces, 0.5 mm apart, 15 mm long: feed at the bottom, two
hairpin arms above, arms open at `x = 0` and joined by a flush bend at
`x = L`; feed ports at both ends. 546 unknowns, residual 9.34e-10. Reference:
the 3-conductor FD matrix (`C11` 105.049, `C12` -3.552, `C13` -0.440 pF/m;
feed-arm1 3.38e-2) and `s_feed_hairpin` (near feed port, arms open; far feed
port, arms floating joint).

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.016833 + 0.029030j | +0.027577 + 0.047225j | 0.0211 |
| `S21` | +0.862503 - 0.504939j | +0.861340 - 0.505076j | 0.0012 |
| `S11` phase | +59.88 deg | +59.70 deg | 0.18 deg |
| `S21` phase | -30.35 deg | -30.39 deg | 0.04 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS**; unitarity 1.26e-6,
reciprocity 1.41e-13, column power 0.999999. 2 GHz also passes (0.0400, 0.0032,
0.35 deg); 3 GHz S21 0.0067 and both phases 2.02 deg pass, but `|dS11|` =
0.0556 is just outside 0.05 and is recorded, not claimed.

The slice found a **far-port polarity defect**: a right-edge line port returned
`S21 = -exp(-j beta L)` (a straight 15 mm line read +149.6 deg at 1 GHz). The
coupon de-embedding hid it because the line parameters are invariant under the
sign. `Port.sign` now applies `diag(1,-1)` to right-edge line ports (the same
polarity the via S already used); `test_job.test_far_line_port_uses_standard_s21_sign`
pins the corrected -30.4 deg. The coupon correlation is unchanged
(0.68/1.48/2.88 deg).

Gate tool: `tools/check_hairpin_feed.py`. Reference anchors:
`test_coupled_line.FeedHairpin` (matched through, 3-conductor reciprocity and
unitarity). Full suite: **398 tests OK in 1455.9 s** (2026-11-08). Both ODTs
were rebuilt at baseline `55d124e`: EN 60 pages, DE 64 pages, Section 13.22,
TOCs 91/91 headings located.

### PIFA feasibility and the non-port via weld (2026-11-08)

A PIFA-like job now builds: a 28 × 10 mm patch over a 5 mm air layer, a
shorting wall of 20 vias at `x = 0` (1 mm spacing, radius 0.25 mm, no ports),
and one interior feed via at `(14.5, 5.5)` mm with a 50 ohm via port. The job
has 554 unknowns (1 mm demo mesh) and residual 8.2e-10 to 9.9e-10.

`job.build` now creates an edge half-rooftop terminal for every edge via,
whether or not a port names it, and welds an interior via to the X and Y
rooftops at its own cell as a Kirchhoff node. Before this, the non-port via
was refused with `0 terminals`. Gate:
`test_job.test_grounded_via_on_patch_builds`.

| f/GHz | `|S11|`/dB | Re `Zin`/Ω | Im `Zin`/Ω |
|---|---|---|---|
| 2.0 | -1.819 | 9.782 | 46.298 |
| 2.2 | -0.058 | 0.319 | 47.793 |
| 2.4 | -0.269 | 1.739 | 55.811 |
| 2.6 | -0.409 | 2.973 | 61.715 |

Passivity `max |S11|` = 0.993. The load is **unmatched**: Re `Zin` is
0.3–10 ohm and Im `Zin` +46 to +62 ohm; the probe alone is about 44 ohm
inductive at 2.6 GHz. A 0.5 mm run (2226 unknowns, feed 5.25 mm) at 2.4 GHz
reads -0.025 dB, 0.131 + 45.531j; it is a convergence check, not a design.

The plot is `docs/figures/pifa_s11.png`; the note is `docs/notes/pifa.md`; the
tool is `tools/pifa.py`. The ground is the **infinite** bottom PEC; there is no
radiation pattern, gain, efficiency, coax launch, copper loss, or finite-ground
edge. The PIFA input impedance is a feasibility result, not a matched antenna.

Full suite: **399 tests OK in 1259.1 s** (2026-11-08).

### Port documentation and real-project usability (2026-11-08)

The 3D port atlas is in `docs/notes/ports-3d.md` and
`docs/figures/ports3d/` (seven constructions: line, via, via delta gap, via
electric gap, magnetic frill, modal, horizontal delta). It is a
construction/reference atlas, not a job menu.

The job JSON is the production boundary. **Only `line` and `via` are job port
types.** `line` is the edge-fed lumped strip-to-ground port; `via` is the
via-fed lumped top-element port (`h/R >= 0.5`, single dielectric, no antipad).
The magnetic frill is the accurate via source in the `via_sparams` API, not a
job type; the delta/electric gaps are legacy/failed via sources; the modal port
is a measurement model; the horizontal delta gap is legacy; `ThruCalibration` is
a stub. No via-length compensation switch is implemented; the job `via` port is
not the frill. The PIFA demo uses a `via` port plus non-port shorting vias.

The complete usability table is in `docs/notes/ports-3d.md`. The report ODTs
include the same table and the line/via/frill 3D constructions. Both ODTs were
rebuilt at baseline `506f0e5`: EN 64 pages, DE 67 pages, Section 9.6, TOCs
92/92 headings located; version 1.6.

### Inner-layer signal via and dense multi-plane (2026-11-08)

A via can now stop on an inner copper layer (`vias[].to_layer = k`) instead of
the bottom PEC; the chain runs from the source layer to the target layer and is
welded at both ends. `solver.horizontal = "dense"` selects the dense multi-plane
assembly (the FFT path remains one-plane).

Gates:

- `test_job.test_buried_stripline_dense`: top ground / stripline / bottom PEC,
  164 unknowns, 1 GHz; `|S21| = 0.988`, passivity within 1e-3, `S21` phase
  `-16.3°` vs the homogeneous stripline `-13.8°` (2.5°).
- `test_job.test_signal_via_to_inner_layer`: top trace → signal via → inner
  trace, both ends welded; 25 unknowns, 3 vertical elements; `S21 = 0.086 +
  0.168j`, reciprocal to 1.3e-10, passive.

The MathWorks GCPW-to-stripline comparison is **not** done. The signal via and
dense path are available, but the GCPW port, antipad/clearance, multi-plane FFT
(the dense path is too slow for the 0.05 mm board) and the example's numeric
S-parameter data are still missing. Note: `docs/notes/inner-via.md`.
Full suite: **401 tests OK in 1366.3 s** (2026-11-08).

### Interior copper planes, multi-plane FFT and mid-plane weld (2026-11-08)

`copper_z_mm` places a copper layer at an arbitrary z inside one dielectric
layer. When all dielectric layers have the same eps_r, one equivalent layer
with interior copper planes is the same transverse problem. The FFT operator
was already multi-plane (`build_tables` fills every ordered
`(z_obs, z_src)` pair); the job `horizontal="fft"` path now exercises it. A
bottom-terminated via that crosses an inner ground is welded to that plane at
its chain node when the plane has copper at the via cell, and passes through a
clearance cell. Port construction selects the copper rectangle that reaches
the domain edge when a row also carries an interior plane, and uses the cell
containing the port y (`floor`) instead of the nearest index - the old `round`
put y = 0 in row 18 while a one-row trace occupied row 17.

Gates:

- `test_job.test_single_layer_stripline_multiplane_fft`: the 164-unknown buried
  stripline as one equivalent layer with `copper_z_mm = {"1": 0.25}` and the
  multi-plane FFT; 30.8 s, `|S21| = 0.9878`, phase -16.3 deg, matching the
  dense two-layer result.
- `test_job.test_single_layer_copper_z_inner_via`: the signal-via test in one
  equivalent layer; 25 unknowns; `S21 = 0.086319 + 0.168836j`, matching the
  two-layer dense value to 1e-5.
- `test_job.test_grv_midplane_weld_matters`: a bottom-terminated GRV through
  an inner ground changes its input reflection by more than 1e-3 when the via
  cell is copper (weld) rather than a clearance.
- `test_job.test_copper_z_validation`: a `copper_z_mm` layer without copper or
  outside the stack is refused at load time.

Full suite: **405 tests OK in 1782.6 s** (2026-11-08).

### Top-layer shunt and series R/L/C components (2026-11-08)

A `lumped` entry is either a **shunt** or a **series** top-layer component.
Both use `Z(f) = R + j 2 pi f L + 1/(j 2 pi f C)` (R in ohm, L in nH, C in
pF).  A shunt entry places one terminal on the top copper and the other on the
reference ground through an internal via; `Z u u^T` is stamped on the via's
top branch current and the component adds no S column.  A series entry bridges
a deliberate x- or y-oriented gap in the top copper: the two gap edges become
interior terminal ramps and two internal ports, the component is the 2x2
admittance `Y_c = (1/Z)[[1,-1],[-1,1]]` between them, and
`mom2d.multiport.s_matrix_y` eliminates the internal ports via a port-
admittance Schur complement.  The right internal port uses the same -1 wave
sign as a right-edge line port.

Only `layer: 0` is accepted.  The gap may be x- or y-oriented; the two nodes
must share the perpendicular coordinate.  A diagonal gap, a series component
on continuous copper, an inner-layer component and a package/footprint
parasitic model are not represented; the internal-port voltages/currents are
not exported.

Gates:

- `test_load.TestComponentImpedance`: the R + jwL + 1/(jwC) formula, pure L/C,
  and the zero/negative/f = 0 refusals.
- `test_job.test_lumped_shunt_rlc_changes_s_and_is_passive`: a 6 mm top-layer
  microstrip with a shunt R = 50 ohm, L = 1 nH and C = 1 pF at 1 GHz; each
  changes S11/S21 by more than 1e-4, S21 = S12 to 1e-9, the L/C column sums
  are 1 within 1e-3, and the R run is passive.
- `test_job.test_lumped_shunt_dense_and_fft_agree`: the same C with dense and
  multi-plane FFT, agreeing to 1e-7.
- `test_job.test_lumped_component_validation`: layer 1, a cell without
  top-layer copper, and an all-zero R/L/C are refused.
- `test_job.test_series_short_matches_no_gap`: a continuous 6 mm line versus
  the same line split by a 0.5 mm gap and bridged by a 1e-6 ohm series
  resistor; the through and reflection agree to 0.03, S21 = S12 to 1e-9, the
  lossless column sum is 1 within 1e-3, and dense/FFT agree to 1e-7.
- `test_job.test_series_y_oriented_short_matches_no_gap`: a vertical trace
  with via ports and a y-oriented gap; the 1e-6 ohm short matches the
  continuous line to 0.05, the report records `axis: "y"`, and dense/FFT
  agree to 1e-7.
- `test_job.test_series_rlc_changes_s_and_is_passive`: the split line is open
  (`|S21| < 0.1`) without a component; series R = 50 ohm, L = 1 nH and C =
  1 pF each change S21 by more than 1e-3, are reciprocal, and the L/C column
  sums are 1 within 1e-3.
- `test_job.test_series_validation`: layer 1, a diagonal/non-shared gap,
  x1 <= x0, all-zero R/L/C, and continuous copper are refused.

The test board `tools/test_pcb_lumped.py` puts one x-oriented 0.5 pF series
capacitor and one y-oriented 1 nH series inductor on a 5.5 x 3.5 mm corner
trace with line ports at the left and right edges.  At 0.25 mm (80 unknowns,
multi-plane FFT) it reads S11/S21 of -0.46/-9.99 dB at 1 GHz, -2.12/-4.13 dB
at 2 GHz, -17.15/-0.09 dB at 5 GHz and -6.95/-0.98 dB at 10 GHz.  The 3D
picture is `docs/figures/test_pcb_lumped_3d.png`; the S plot and Touchstone
are `docs/figures/test_pcb_lumped_s.png` and `test_pcb_lumped.s2p`; the note
is `docs/notes/lumped.md`.

The 1.7 ODTs were rebuilt at baseline `e3c71a7`: EN 66 pages, DE 71 pages,
Section 14, TOCs 97/97 headings located (20 figures, 52 tables).

### Touchstone-file lumped components (2026-11-09)

A `lumped` entry `type: "sparam"` reads a Touchstone file.  `kind: "shunt"`
takes a 1-port file and stamps `1/Y_in` on the via branch; `kind: "series"`
takes a 2-port file and feeds its direct 2x2 admittance to the existing
`s_matrix_y` internal-port solve.  The reader handles Touchstone 1.x/2.0
`[Version]`, `[Number of Ports]`, `[Two-Port Data Order]` 12/21,
`[Reference]`, Hz/kHz/MHz/GHz, S/Y/Z and RI/MA/DB.  The file path is relative
to the job; its SHA-256 is part of the per-frequency cache key.  Interpolation
is component-wise in S and extrapolation is refused; a non-passive file, a
wrong port count, a missing file and a 1/2-port mismatch are refused at load
time.  A 3+ port file is read but not wired; differential/mixed-mode data
needs a port mapping.

Gates:

- `test_touchstone`: units, RI/MA/DB, Y parameter, per-port reference,
  2-port order 12/21, interpolation/range, passivity, and the direct S-to-Y
  form (the series Z is singular, so the inverse-Z route is invalid).
- `test_job.test_sparam_shunt_matches_resistor`: a 1-port S11=0 file at 50 ohm
  reproduces the 50 ohm R/L/C shunt, dense and FFT.
- `test_job.test_sparam_series_matches_resistor`: a 2-port series-50 ohm file
  reproduces the 50 ohm R/L/C series, dense and FFT.
- `test_job.test_sparam_interpolation_and_validation`: a 1.5 GHz solve between
  file points; a 3 GHz point outside the range, a wrong port count, a
  non-passive file and a missing file are refused.

The S-parameter reader changes the project's Touchstone export to the standard
v1.1 order 21 (`S11 S21 S12 S22`), and `read_touchstone` reads it back.

The 1.8 ODTs were rebuilt at baseline `3fb4acb`: EN 68 pages, DE 72 pages,
Section 15, TOCs 101/101 headings located (20 figures, 53 tables).

The 1.9 ODTs were rebuilt at baseline `b3d7711`: EN 69 pages, DE 73 pages,
Section 16, TOCs 105/105 headings located (20 figures, 56 tables).

### Staged logging and the 50 mm coupled section (2026-11-09)

`--log-level {off,normal,verbose,full}` and `--log-file` were added to the
job/CLI.  Stage events are flushed and only emitted at boundaries:
sweep start/done, grid/masks, space, vias, ports, assemble start/done, build
done, solve start, frequency done.  `full` adds RSS; `off` is the default.
The measured overhead on the 50 mm 1.0 mm run was 60.9 s off vs 60.6 s full
(~0.5 %, within noise).  `tests/test_logging.py` pins the levels, file output,
CLI option and the full job stage sequence.

The 50 mm section of benchmark 5.3.4.4 is in
`tools/benchmark_coupled_50mm.py` (two 2.54 mm traces, 5.08 mm gap, 1.651 mm
FR-4, four line ports, 6 mm launch pads).

| cell | unknowns | build | solve | wall | S11 | S21 | S31 | S41 |
|---|---:|---:|---:|---:|---|---|---|---|
| 0.5 mm | 2,875 | 295.5 s | 502.7 s | **798.2 s** | 0.2604 | 0.9646 | 0.0268 | 0.0274 |
| 1.0 mm | 621 | 37.2 s | 23.4 s | 60.6 s | 0.1700 | 0.9844 | 0.0281 | 0.0288 |

The 0.5 mm four-port 50 mm run completes in 13.3 min.  The previously silent
200 mm four-port failure is now localized to a long build/assemble stage; it
still did not complete in the 40 min test window.  The 50 mm 1.0 mm result is
coarse (2.5 cells across a trace); 0.5 mm has 5 cells across.

Full suite: **448 tests OK in 1650.9 s** (2026-11-10).

### Desktop GUI, Gerber import and raster copper (2026-11-10)

`src/mom2d/gui/` is a Tkinter job editor and Touchstone viewer.  It edits the
stackup, grid/sweep and solver settings, imports Gerber copper layers, places
line ports on a raster preview, runs the CLI as a child process, and plots the
result.  The optional GUI extra is Matplotlib; Tkinter is stdlib.

Gerber support is RS-274X copper: C/R/O/P apertures, D01/D02/D03, G36/G37
regions, G02/G03 arcs, dark/clear polarity, metric/inch and absolute/
incremental coordinates.  Aperture macros, step-and-repeat and drill data are
reported and skipped.  STEP import reads the XY/Z bounding box only; it is for
the board outline, not copper.

The job format gained `grid.extent_mm`, `copper_masks` (`.npz` boolean arrays,
row 0 at the lower y edge) and an OR with rectangular copper.  Edge ports work
from a raster's contiguous edge run, and the same whole-cell/edge-port refusals
apply.  A raster layer can be simulated from the CLI without the GUI.

New gates: `test_gerber` (5 tests: draws, units, clear polarity, regions,
macro warning), `test_layout_masks` (4: mask round trip, extent snapping,
mask job build/solve, shape refusal) and `test_gui_state` (6: CLI hook, job
round trip, overhanging rectangle, Gerber import/auto ports, port picking,
STEP outline).  Test collection is 445 tests; the 430-test historical suite
above remains the snapshot at `b3d7711`.

The 1.10 ODTs were rebuilt at baseline `63c8e23`: EN 71 pages, DE 75 pages,
Section 17, TOCs 109/109 headings located (20 figures, 58 tables).

The 1.11 ODTs were rebuilt at baseline `9c74deb`: EN 72 pages, DE 76 pages,
Section 18, TOCs 113/113 headings located (20 figures, 59 tables).

The GUI example `examples/gui/coupled_200mm/` uses the IEEE-EMC 5.3.4.4 top
Gerber at 1.0 mm (206 x 16 cells, 1,821 unknowns, four launch-pad ports).
`--check` completes in 95.4 s; the full 1 GHz solve is the 1,022.8 s run in
Section 16.3.  The bottom PEC is the solver boundary; the bottom/outline/drill
Gerbers are reference files only.

`examples/gui/coupled_100mm/` and `coupled_50mm/` use the same cross-section
and launch geometry with 100 mm and 50 mm coupled lengths.  At 1.0 mm they are
106 x 16 / 1,021 unknowns (check 58.2 s, solve 126.3 s) and 56 x 16 / 621
unknowns (check 38.5 s, solve 61.3 s).  The GUI Layout tab also draws the
solver cell grid on request and reports the cell column/row under a click.

### Aggregated subgrid basis (2026-11-10)

The first optional meshing improvement is `src/mom2d/subgrid.py`, enabled by
`--mesh subgrid` / `solver.subgrid: {"factor": 2}`.  It keeps fine unknowns at
metal edges, gaps, terminals and ports and aggregates smooth interior rooftop
unknowns; the reduced system is `P^T A P`.  It works on the dense block and on
a reduced-basis wrapper around the existing FFT operator.

The prototype does **not** yet reduce the global fine raster or the FFT kernel
table, and it refuses vias and lumped/series components.  `examples/gui/coupled_50mm`
at 1 mm reduces 621 to 453 unknowns with factor 2 in a 36 s check; the 6 mm
validation line reduces 138 to 102 with a maximum S change of about 0.03.
`--mesh uniform` restores the original path.  The design and next steps are in
`docs/adaptive-meshing.md`.

New gates: `tests/test_subgrid.py` (3 tests: reduced unknowns and S sanity,
CLI check, reduced FFT path).  Full suite: **448 tests OK in 1650.9 s**
(2026-11-10).

### GUI subgrid view and runtime hint (2026-11-10)

The GUI exposes `uniform` / `subgrid` and the factor in the **Meshing** box.
With `subgrid` active, the Layout tab's **subgrid view** runs the same
`build_aggregation` routine on the current layer and draws x-rooftop groups in
green and y-rooftop groups in blue.  The view is a display of the aggregate
basis supports; the fine raster and the global FFT table remain, and the status
line reports aggregate/fine counts.

The same setup box calls `Project.estimate_mesh`, which builds the raster and
rooftop space without assembling the matrix.  It reports the cell and unknown
counts (fine and reduced for subgrid) and selects the nearest of the measured
50/100/200 mm, 1 GHz full-run references by x-cell count.  The hint scales by
`(unknowns/reference)^1.5`, applies the frequency count and effective worker
count, and shows a 0.5x-2x range.  For subgrid it uses the fine-grid scale and
a wider 0.5x-4x range, because the reduced unknown count is not yet a measured
full-run speedup and assembly plus the global FFT table still use the fine
grid.  It is explicitly a rough hint, not a benchmark claim: dense, adaptive
and via cases are flagged where the estimate can be optimistic.  The Run tab
writes `runtime hint: ...` to the log before the child CLI command is started;
`space done`/`assemble start` call the pre-reduction count `fine_unknowns`, and
the later `subgrid done` line reports the reduced count.
The Run tab also has a `status / s` heartbeat interval (`off`, 10, 30 or 60 s);
each heartbeat logs the GUI elapsed time and last-output age, with the stage
name only when it changes, which makes a silent assembly or Krylov phase
visibly alive without repeating the full solver line or changing solver output.
The child solver additionally emits `solve port start`, `solve iteration` and
`solve port done` lines.  The iteration line is throttled to the first
iteration and then about once per 10 s and carries the solved unknown count,
iteration number, relative residual and elapsed time; the port-done line adds
the final iteration count.  These are real GMRES/BiCGStab numbers, not GUI
estimates.

The diagnostic also found a real iteration-cap bug: SciPy GMRES treats
`maxiter` as the number of restart cycles, so the job's `maxiter: 20` ran
4,000 inner iterations, and `maxiter: 2000` could run 400,000.  The FFT and
reduced-GMRES wrappers now convert the job's inner-iteration budget to the
corresponding restart-cycle count.  A bounded 50 mm / 0.5 mm subgrid
diagnostic still showed slow reduced-system convergence: port 2 reached
4,000 inner iterations and a residual of 7.5e-6 in 577 s, so the subgrid
prototype can be much slower than the uniform path even after the cap.  This
is a measured limit, not a claimed speedup.

A full 50 mm / 1 mm side-by-side on the GUI example gives the same conclusion:

| path | unknowns | solver time | S11 | S21 | S31 | S41 |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 621 | 60.55 s | -15.39 dB | -0.14 dB | -31.04 dB | -30.82 dB |
| subgrid factor 2 | 453 | 64.88 s | -13.28 dB | -0.22 dB | -30.59 dB | -31.05 dB |

The four subgrid ports converged to 9.99e-10 in 538-543 iterations.  The
maximum linear `|dS|` against uniform is 0.144, with S11 moving by 2.11 dB.
Subgrid therefore reduces unknowns but does **not** yet give a runtime or
accuracy win at this size; use the uniform path for numerical results until
the basis/preconditioner work is finished.

### Explicit local fine patches (2026-11-10)

`solver.subgrid.patches` now accepts `[[x0_mm, y0_mm, x1_mm, y1_mm], ...]`.
Every rooftop whose two-cell support touches a patch is kept fine; untouched
interior rooftops still aggregate.  The GUI exposes the same list in
**Grid & sweep -> Meshing**, draws patches as dashed orange boxes, and the
report records the patch list.  This is the first local-patch layer; the fine
global raster and FFT table are still built.

New gate: `test_subgrid.test_explicit_local_patch_keeps_fine_unknowns` checks
that a patch increases both fine and reduced unknowns while the solve still
converges.  Focused run: **4 subgrid + 7 GUI-state tests** pass.

New gate: `test_gui_state.test_estimate_mesh_matches_build` compares uniform
and subgrid cell/unknown counts with the built job report.  Full suite:
**461 tests OK in 1761.96 s** (2026-11-11); latest GUI settings CI run
`42976746356` succeeded in 9m2s.

### Meshing benchmark circuits (2026-11-10)

`validation/mesh_bench/` contains 15 generated jobs for four small circuits:
straight line, coupled pair, width step and open stub.  Each has a coarse
1.27 mm job, a fine 0.635 mm job, and fine aggregated-subgrid jobs; the
coupled/step/stub cases also have local-patch variants.  `run_bench.py`
compares wall time, unknowns, residual and `max |ΔS|` against the fine-uniform
reference and writes `results/summary.csv`.

The full matrix is measured on the development machine, one worker, 1 GHz:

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

The coarse mesh is faster but can be badly wrong (the stub S11); the aggregated
and local-patch bases reduce unknowns but do not reduce wall time because the
global fine raster and FFT table remain.  This is the quantitative gate for
choosing a true local operator (Schur/local FFT/NUFFT/H-matrix) or a validated
coarse model, rather than more basis-only subgridding.

The first local-patch cascade experiment (`local_patch_hybrid.py`, coarse line
| fine stub patch | coarse line) gave:

| variant | time | S11 | max \|dS\| vs fine |
|---|---:|---:|---:|
| coarse uniform | 4.38 s | -34.24 dB | 0.0212 |
| fine uniform | 15.77 s | -47.80 dB | 0 |
| coarse/fine cascade | 12.58 s | -22.24 dB | 0.0751 |

The cascade is faster than fine but fails accuracy; the artificial
port/reference-plane discontinuity at the segment interfaces is the likely
cause.  Simple S-matrix cascading is therefore not a valid local-patch solver.
A control run with all three pieces on the fine grid also failed
(S11 -20.81 dB, `max |dS| 0.0889`), so this is not only a coarse/fine mode
mismatch.  A true Schur/interface formulation is still required.

### GUI build stamp (2026-11-11)

The GUI derives a build stamp from Git at startup: `git rev-list --count HEAD`,
short hash, commit timestamp and a `source modified` flag when tracked source
files differ.  Without Git it falls back to the package version and source
timestamp.  The stamp is shown at the top of the window, in the title and in
About, so a stale running GUI is visible without inspecting the log.

### GUI solver setup line (2026-11-11)

The GUI now writes a `solver setup: ...` line to the Run log before starting the
child process.  It reports cells, solved unknowns, ports, frequency points and
mesh mode independently of the child log level.  Build/solve stage details
remain gated by `log_level=verbose|full`; `normal` shows frequency start/end
and `off` is silent apart from the GUI heartbeat and setup/END lines.

### GUI job settings and relative paths (2026-11-11)

GUI display/log settings are now persisted in the job file under `gui`:
`show_grid`, `show_real`, `show_subgrid`, `show_db`, `log_level`,
`heartbeat_s`, `touchstone`, `report`, and the window geometry.  Touchstone
and report paths are written relative to the job directory and resolved back
against that directory when the job is opened.  `copper_masks[].file` and the
optional Gerber source remain relative as before.

New gate: `test_gui_state.test_gui_settings_and_paths_roundtrip` checks the
relative path and setting round trip.  Focused GUI-state suite: **11 passed**.

### Mesh advisor and GUI end-to-end check (2026-11-11)

The GUI now shows an orange **mesh advice** line.  It checks the narrowest
copper run against the cell size, flags subgrid as experimental, and reminds
the user to validate coarse results against a refined cell.  The UI help panel
and F1 shortcut document Check/Run, automatic patches, real traces, runtime
hints, heartbeat/END output and the remaining limitations.

`validation/gui_e2e.py` runs the 50 mm and 100 mm examples through the uniform
FFT path in temporary copies, without modifying the examples:

| example | cell | unknowns | ports | time | residual |
|---|---:|---:|---:|---:|---:|
| coupled_50mm | 1 mm | 621 | 4 | 62.6 s | 9.88e-10 |
| coupled_100mm | 1 mm | 1021 | 4 | 122.2 s | 8.66e-10 |

Both cases passed the four-port/Touchstone/residual contract.  The advisor also
reported the narrowest-feature warning and the experimental-subgrid warning.

### Two coupled traces: feature tests (2026-11-11)

`tests/test_coupled_trace_features.py` covers the two-trace geometry
(1 mm traces, 1 mm gap, 6 mm long, four line ports):

- automatic local patches are generated inside the extent and leave a
  meaningful uniform interior;
- saving/loading a subgrid job preserves `auto_patches` and the patch list,
  runs under the CLI job path, and keeps the four-port solve finite/passive;
- `local_patch_s()` with a dense coupled model matches the full dense S-matrix
  to `1e-10`.

Focused run: **3 passed** in 31.4 s.

`src/mom2d/schur.py` now provides the Schur-complement algebra, and
`tests/test_schur.py` checks it against direct solves, including multiple
right-hand sides.  `local_patch.py` provides `PatchBox` / `local_patch_s`
using the same interface.  `s_matrix(..., schur_keep=...)` now exercises the
same elimination on the dense port path; `test_line_port` checks the resulting
S-matrix against the full dense solve to 1e-10.  A physical stub check
(`validation/mesh_bench/local_patch_schur.py`) gives 252 total unknowns,
157 patch unknowns, full dense solve 1.282 s, Schur solve 1.667 s, and
`max |dS| = 6.52e-15`.  The algebra is exact, but the background is still a
full dense matrix, so this is not a speed path.  The next gate must connect
the Schur block to a local assembled/FFT background.













### GUI automation benchmark (2026-11-11)

`validation/gui_automation.py` now drives the real Tk application rather than
the project model directly.  It loads a temporary copy of the 50 mm example,
checks automatic/manual patches, mesh advice, Help, zoom preservation, job and
GUI-setting round trips, then starts real child-process Check and Run jobs and
verifies the setup/stage/END log lines, Touchstone/report outputs and the
Results tab switch.  It needs a desktop display and is intentionally outside
the headless pytest suite.

Run on clean build **246** (`ac52ac4`, commit time 2026-11-11 18:07:25 +0100):

| action | measured |
|---|---:|
| App construction | 1.18-1.31 s |
| load 50 mm example | 0.19-0.21 s |
| apply automatic patches | 0.14-0.15 s |
| Help open + close | 0.04 s |
| draw/display toggle (mean) | 0.26 s |
| save job | 0.009 s |
| reload job | 0.22-0.25 s |
| small-board Check | 5.45 s |
| small-board Run | 6.31 s |
| 50 mm uniform GUI Run | 64.52 s |

The quick gate is **36/36 checks passed**.  With the optional 50 mm GUI Run it
is **38/38 passed**.  The 50 mm run used the uniform FFT path, 621 unknowns and
four ports, with maximum residual `9.88e-10`; this is consistent with the
earlier `validation/gui_e2e.py` reference (62.6 s).  Automatic patches on the
same example are 3 rectangles, reducing 621 fine unknowns to 524 subgrid
unknowns, but the advice still labels that path experimental.

The important result is the split: GUI actions are sub-second, while the
50 mm solver run is about a minute.  The GUI is not the bottleneck, and the
current aggregated/local-patch basis has still not demonstrated a speed or
accuracy win.  **Decision: freeze GUI feature growth; use uniform meshes for
quantitative work and stop further basis-only local-patch optimization.**  If
runtime is the product requirement, the next funded step must be a true local
operator (local assembly/FFT/Schur or NUFFT) with a measured speed/accuracy
gate, not more GUI or basis tuning.  Otherwise the next step is external
reference/accuracy validation on uniform jobs.

### 50 mm runtime budget (2026-11-11)

A verbose uniform-FFT run of the 50 mm example was profiled on build 247
(56 x 16 cells, 621 unknowns, four line ports, one frequency):

| stage | time | share |
|---|---:|---:|
| horizontal assembly / terminal strip | 38.07 s | 62% |
| FFT offset tables | 13.29 s | 22% |
| four GMRES port solves | 9.98 s | 16% |
| total internal solve time | 61.17 s | 100% |

The 621-unknown model has no verticals, so the assembly time is the dense
terminal strip (`hft`, `htf`, `htt`) rather than the horizontal convolution.
`hft` and `htf` are reciprocal transposes but are currently filled by two
independent `assemble_partial` passes.  The FFT table build and the terminal
strip are therefore the first runtime targets; the Krylov solve is already the
smallest share.  Any optimization must preserve the uniform reference
S-parameters, not merely reduce the wall clock.

### Reciprocal terminal strip, first runtime step (2026-11-11)

`_terminal_strip` now assembles the full/terminal block once and stores its
transpose for the reverse block.  The dense `assemble_block` path uses the same
upper-triangle reciprocal convention, so the dense and FFT paths no longer
disagree because two quadrature directions produced slightly different values
for the same physical entry.  The tiny FFT-path test now matches the dense
matrix to `3.5e-16` in matvec and `1.4e-13` in S; the terminal block is exactly
the corresponding transpose.

Measured on the same 50 mm uniform case:

| stage | before | after |
|---|---:|---:|
| assembly / terminal strip | 38.07 s | **21.47 s** |
| FFT tables | 13.29 s | 14.1 s |
| four port solves | 9.98 s | 10.5 s |
| internal total | 61.17 s | **46.09 s** |
| command wall time | 64.6 s | **49.6 s** |

The assembly stage fell by 43.6%; the total fell by roughly 24%.  The S-matrix
against the pre-change 50 mm reference differs by `max |dS| = 9.53e-8`
(`max relative 3.9e-7`), with residual `9.877e-10`.  That shift is the dense
reference's own directional quadrature asymmetry being replaced by one
canonical reciprocal value, not a new physical effect.  The gate is the
existing 50 mm residual plus this explicit baseline comparison; the next
optimization must not add a larger S shift.

Focused gates: `test_fft_ports_path` **5 passed**; the four dense-vs-FFT
lumped/SPARAM job tests **4 passed**.  Full suite: **462 passed in 1598.32 s**
(2026-11-11).  The remaining 50 mm budget is now assembly ~21.5 s, FFT tables
~14 s and solve ~10.5 s; the table path is the next runtime target.

### Cached quadrature nodes (2026-11-12)

The full-profile run exposed the real assembly hotspot: `_gauss01` recomputed
Gauss-Legendre nodes and weights through `leggauss` for every cell pair, and
`_cell_quad` rebuilt the same cell quadrature repeatedly.  The 50 mm profile
had 62,625 `leggauss` calls and 60,231 `_cell_quad` calls.  Both are
deterministic functions of `(n)` and `(ix, iy, grid, order)`; they are now
LRU-cached.  `GridSpec` is frozen/hashable and the returned arrays are only
read, so this is an exact optimization, not a new approximation.

Same 50 mm uniform run:

| stage | after reciprocal strip | after quadrature cache |
|---|---:|---:|
| assembly / terminal strip | 21.47 s | **10.96 s** |
| FFT tables | 14.1 s | **4.5 s** |
| four port solves | 10.5 s | 10.0 s |
| internal total | 46.09 s | **25.51 s** |
| command wall time | 49.6 s | **29.0 s** |

Against the original pre-optimization 50 mm run (64.6 s wall), this is a
**2.2x** wall-clock improvement.  The S-matrix is unchanged from the previous
canonical reciprocal-strip result (`max |dS| = 9.53e-8` against the original
reference, residual `9.877e-10`); the cache does not introduce a new S shift.
The next 50 mm budget is now approximately assembly 11 s, tables 4.5 s and
solve 10 s.  Full suite after the cache: **462 passed in 1273.74 s**
(2026-11-12).

### The series via at low frequency: the job transition transmits above ~4 GHz only (2026-12-11)

The three-copper-level job (L0 microstrip, L1 pour with an antipad, L2
stripline, one through-via, ports at opposite ends) is passive and reciprocal
at 1 GHz, but it reflects: `|S11| = 0.9996`, `|S21| = 0.0294` on the 0.5 mm
topology check.  The two halves alone are not the problem:

| structure (same stack, cell and ports) | `|S11|` | `|S21|` |
|---|---:|---:|
| 6 mm microstrip on L0, PEC below | 0.0766 | 0.9971 |
| 6 mm stripline on L2, L1 pour | 0.0470 | 0.9989 |
| 12 mm microstrip or stripline (earlier split runs) | 0.10-0.15 | 0.99 |
| 3-level transition, 1 GHz | 0.9996 | 0.0294 |
| 3-level transition, 5 GHz | 0.6568 | 0.7486 |

`tools/check_series_via.py` reproduces the table.  The transition improves with
frequency, not with geometry:

| f / GHz | `|S11|` | `|S21|` |
|---|---:|---:|
| 1 | 0.9996 | 0.0294 |
| 3 | 0.9921 | 0.1247 |
| 5 | 0.6009-0.6568 | 0.7486-0.7936 |

The antipad radius and the stitching are **not** the cause: `r = 0.4`, `0.6`
and `0.8 mm` give `|S21| = 0.0294 / 0.0313 / 0.0319`, and denser stitching
(12 stitch vias instead of 4) gives 0.0150 instead of 0.0294.  The bare
two-layer via link is also poor at 1 GHz
(`|S21| = 0.134` with no L1, 0.105 with L1, 0.109 with a solid L1), and a via
port driven directly into the L2 line returns `|S21| = 0.0168`.  Even merging
the L0 and L2 junction rooftops into one current unknown (no vertical basis at
all) gives 0.063-0.132, so the blocker is the **series junction charge**, not
the hole, the stitching or the via mesh alone.

The shunt case is healthy at the same frequency.  `tools/check_ground_via.py`
at 1 GHz: `X = +5.608` ohm (antipad), `+5.439` (solid), `+5.707` (no pour),
antipad effect 0.169 ohm; at 5 GHz: `+31.001 / +29.985 / +30.827` ohm and
1.016 ohm.  A via to ground has its capacitance **in parallel** with the short,
so it does not block; a via between two strips sees the same charge as a
**series** element and reflects.

This is the low-frequency breakdown already measured in ADR 0008: the vertical
EFIE's charge block is singular on the charge-free mode, and the near-null mode
turns the series via into an effective ~0.1-0.2 pF series element below its
self-resonance (~2.5-4 GHz).  The A3 gate passes above it; the job-level
transition does not below it.

**Consequences for Gate 7.**  The openEMS comparison can start at 5-10 GHz
now, where the transition transmits and the A3 gate is valid.  The 1-3 GHz
part needs a **junction/pad surface model** (or a constrained via link),
not another antipad/stitching variation, not a charge-coordinate rewrite and
not the via body's azimuthal average alone: the charge-coordinate prototype
`I = D^T q` gives `|S21| = 0.121` against 0.135, and the surface-averaged via
body gives 0.081 against 0.105.  Both are negative, so the series impedance
is the junction topology, not conditioning or the body's ring resolution.
ADR 0015 records the prototypes and the two remaining implementation options.
The independent axisymmetric BEM (`tools/check_junction_capacitance.py`) gives
the solid via's **shunt** capacitance: 162 fF with no pad, 240 / 408 / 651 fF
for 0.5 / 0.75 / 1.0 mm pads.  The thin-wire series value is ~42 fF, so the
topology is wrong in the job model, and a pad adds the wrong kind of
capacitance.  Resolving the planar contact is not enough either: the 6 mm link
at 0.1 mm (five cells across the strip) gives 0.049, no better than 0.045 at
0.25 mm.  The remaining full-wave work is the **series charge topology** (a
surface-charge formulation), not the via body, the pad or the contact mesh.

**The surface cross is the first real fix (2026-12-11).**  Averaging the
via-to-strip `Gq` over the via ring instead of using the point `rho = a`:

| structure, 1 GHz | thin wire | surface cross |
|---|---:|---:|
| 6 mm link, cross only | 0.105 | 0.555 |
| 6 mm link, self + cross | 0.105 | **0.591** (sigma 1.016) |
| 3-level transition | 0.029 | **0.192-0.201** (sigma 1.018) |

The transition is passive to 1.8 % (within the 2 % gate) and 6.6x the
thin-wire transmission.  Above 2 GHz the static free-space surface kernel
paired with the dynamic layered excess becomes active: 2 GHz `|S21| = 0.348`
(sigma 1.071), 3 GHz 0.496 (1.160), 5 GHz 0.786 (1.133).  The dynamic ring
correction is implemented and matches the direct integral to 1e-15, but it
raises the activity (link 0.662, sigma 1.169); the **consistent surface
average of the layered excess** is the remaining high-frequency piece.

**Job integration.**  `solver.via_surface` (default off) calls
`apply_surface_via` on the signal via's self and cross blocks for both the
dense and FFT paths.  The 6 mm link reproduces the dense answer in the FFT
job (`|S21| = 0.5486`, passivity 0.99998, residual 3e-14).  The 3-level
transition at 1 GHz gives `|S21| = 0.158` on the production FFT path
(passivity 0.999998, residual 1e-9, 27 s), against 0.0294 for the thin wire.
The FFT/dense difference reported here (~20 %) **does not reproduce in the
current code and is withdrawn** as a statement about the operators: the scaled
transition agrees to 1.5e-15 / 3.1e-15 / 9.9e-15 with full-width ports and to
1.7e-13 / 4.3e-15 / 1.2e-14 with the local pads, and the pad fixture to
1.4e-12 (see the Gate 7 section, `tools/check_fft_dense_transition.py`).  The
original pair was not like-for-like — the dense probe used full-width ports
with a non-passive sigma 1.018 while the FFT job used the local pads.  The FFT
number remains the production one because it is affordable, not because dense
is wrong.

**The static layered excess solves the high-frequency activity (2026-12-11).**
Tabulating the via's layered excess at a quasi-static frequency
(`excess_f_hz = 1e6`) while the free-space surface kernel stays static makes
the model passive at 1-5 GHz:

| structure | f | `|S11|` | `|S21|` | passivity |
|---|---:|---:|---:|---:|
| 6 mm link | 3 GHz | 0.179 | **0.984** | 0.99985 |
| 6 mm link | 5 GHz | 0.116 | **0.992** | 0.99850 |
| 0.5 mm transition | 1 GHz | 0.981 | 0.194 | 1.00000 |
| 0.5 mm transition | 2 GHz | 0.939 | 0.345 | 0.99995 |
| 0.5 mm transition | 3 GHz | 0.887 | 0.461 | 0.99974 |
| 0.5 mm transition | 5 GHz | 0.641 | 0.764 | 0.99477 |
| 0.25 mm Gate 7 (a3, 4 stitches) | 1 GHz | 0.626 | 0.780 | 1.00000 |
| 0.25 mm Gate 7 (a3, 4 stitches) | 3 GHz | 0.550 | 0.835 | 0.99985 |
| 0.25 mm Gate 7 (a3, 4 stitches) | 5 GHz | 0.652 | 0.758 | 0.99859 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **1 GHz** | 0.315 | **0.949** | 0.99999 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **3 GHz** | 0.330 | **0.9435** | 0.99926 |
| **0.25 mm Gate 7 (0.5 mm fence)** | **5 GHz** | 0.776 | 0.629 | 0.99827 |

The series via is essentially ideal in the isolated link (0.98-0.99); the
remaining transition reflection (`|S11| = 0.31-0.33` at 1/3 GHz) is the
**line/port/junction mismatch**, not the via.  The 0.5 mm L1 fence is the
lever (4 stitches 0.835 -> 1 mm pitch 0.871 -> 0.5 mm pitch 0.9435 at 3 GHz);
a closer fence is slightly worse (0.9365) and a 3 mm overlap is 0.909.  The
1 and 3 GHz `|S21|` are -0.45 / -0.50 dB, at the Gate 7 `|dS21| < 0.5 dB`
threshold.  The 5 GHz point (0.629, S11 0.776) is a fence/transition
resonance and the next diagnostic.

**The 30 mm reference geometry is not yet solvable at 0.25 mm.**  With the
0.5 mm fence and the surface via at 5 GHz: 2363 unknowns, 1194 s, residual
**2.2e-4** (unconverged), S11 0.998 / S21 0.037.  This is a GMRES/Gate 4
limitation, not a transition result; the 12 mm a3 geometry is the converged
Gate 7 proxy until the preconditioner is in place.  The reference is
unchanged: `validation/reference/ems_strip2msl.csv`, 0-10 GHz.

**First reference-geometry probe (2026-12-11).**  The openEMS geometry
(15 mm stripline + 15 mm microstrip, 0.5 mm lines, 0.625 mm antipad) was built
at 0.5 mm and 5 GHz: `|S11| = 0.724`, `|S21| = 0.685` (-3.3 dB), `arg S21 =
+166.0 deg`, against the reference's 0.020 / 1.000 / +134.6 deg.  The 0.25 mm
run of the same geometry did not finish in 900 s (the known dense/FD cost), and
the 0.5 mm strip is only one cell wide, so this is **not** a Gate 7 result: the
port/line mismatch dominates before the via is reached.

A reduced 0.25 mm run (2 mm domain width, 4 stitch vias) did finish:
2127 unknowns, 429 s, `|S11| = 0.633`, `|S21| = 0.770` (-2.3 dB),
`arg S21 = -176.2 deg`, residual **5.6e-4** (above the 1e-9 target).  Finer
does help the magnitude slightly (0.685 -> 0.770) but not the phase or the
convergence, so this is still **not** a Gate 7 result.  The remaining gap at
5 GHz is the transition itself, not just the raster.
