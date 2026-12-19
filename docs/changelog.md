# Changelog

## 2026-12-19 - Release v0.1.7: GUI for via welds and far-field export; documentation

- Version bumped to **0.1.7** in `pyproject.toml` and `src/mom2d/__init__.py`.
- **GUI (`src/mom2d/gui/`):** the Solver tab has a **via weld** selector
  (`auto`/`neutral`/`legacy`, stored as `solver.via_weld`) and a **Run
  outputs** box with *Export far field* and theta/phi steps (`--far-field
  <touchstone>.farfield.npz`, `--far-field-theta-step/phi-step` stored under
  `gui.far_field`).  A Run logs the far-field summary per frequency/port
  (P_rad, P_accepted, balance + check, peak field, directivity) and says
  `VALIDATED` only when the energy balance passed with neutral welds,
  otherwise `WARNING`; unsuitable jobs (adaptive sweep, line ports, triangle
  backend, PEC top, legacy weld) are flagged before the solve
  (`Project.far_field_preflight`).  `Project.via_notes` warns on `legacy`
  welds, the interior-via snap and a deprecated `solver.via_surface`; the
  solver setup line names `via weld=...`.  Steps that do not divide 90/360
  are refused by Run/Apply (`angle_grid`), while saving a job falls back to
  5 deg.  Tooltips, F1 quick help and the *Formats and limitations* dialog
  describe the new controls, the neutral welds and the far-field limits.
- **Tests:** `tests/test_gui_state.py` gains four tests (via-weld round trip,
  via notes, far-field preflight, GUI settings + log text; 26 passed in the
  module); `validation/gui_automation.py` adds real-GUI checks (air via stub
  with *Export far field*: `--far-field` passed, NPZ written, log
  `far field VALIDATED`, `via weld=auto` setup text, job stores and reloads
  the settings, `legacy` warns, a theta step not dividing 90 is refused):
  **72/72 checks PASS**.
- **Docs:** `docs/gui.md` (workflow, GUI settings, new section *Via welds and
  far-field export*, automation) and `docs/testing.md` (current test count,
  far-field/via checks and the two validation tools).
- **EXE:** built into `gui_exe_release_v0.1.7/`, **98.4 MB** (103,220,454
  bytes), SHA-256
  `9ecf6233561d4238904bbb46c29ab801a0c770e471088fd1480ea2d0c7c39a5f`.
  Frozen-EXE smoke: `--version` -> `mom2d 0.1.7`, `run --check` exit 0, via
  stub with `--currents` + `--far-field` balance 0.9951 / 0.9993 validated,
  `weld_charge_max` 0, via link 1 GHz 0.9890 / -22.61 deg vs TL 0.9884 /
  -23.14 deg, line-port far field refused.
- Full suite **765 passed in 37:26** (Windows, Python 3.11); targeted
  `test_gui_state.py` 26 passed, `test_gui_results.py` 5 passed, GUI automation
  72/72 checks PASS.
- CI: private `tests` on `303a86d` and `3f767d1` **success** (Ubuntu: **755
  passed, 10 skipped** gmsh-only, 15:12 / 11:02); public
  `public-export-check` on `074bf0a` **success** (one intermediate commit
  without the EXE failed as expected and was completed in the next commit).

## 2026-12-19 - Release v0.1.6: Windows GUI EXE with neutral via welds and far-field export

- Version bumped to **0.1.6** in `pyproject.toml` and `src/mom2d/__init__.py`.
- Built via `packaging/build_windows_exe.ps1` into `gui_exe_release_v0.1.6/`:
  **98.4 MB** (103,213,426 bytes) single-file PyInstaller EXE, SHA-256
  `90de3ef9fc28754c864a31342ca9661eb47ed2e0a8102819ecee82e1466283fa`.
- Contents since v0.1.5: far-field export (`run --far-field`), charge-neutral
  strip-end and interior via welds by default (`solver.via_weld`), the
  terminal-support assembly fix, tree/loop node welds, `via_surface`
  deprecation and the transmission-line via-link gate.  **S-parameters of
  jobs with vias change** (correction); `via_weld = "legacy"` reproduces
  v0.1.5.
- Frozen-EXE smoke test: `--version` -> `mom2d 0.1.6`; `run --check` exit 0;
  air via stub with `--currents` and `--far-field` exit 0, residual 0,
  `weld_charge_max` 0, via placed at (1.5, 2.25) mm, balance 0.9951 / 0.9993
  (validated, `weld_neutral`), currents NPZ `(2, 1, 1, 12, 60)` finite;
  6 mm via link at 1 GHz `|S21|` 0.9890 / -22.61 deg (TL model 0.9884 /
  -23.14 deg); line-port job: far-field export refused, solve exit 0.
- Public export: `release/mom2d-gui-v0.1.6-windows-x64.exe` replaces v0.1.5;
  README link, size, version notes and SHA-256 updated.
- CI: private `tests` on `02e42f7` **success** in 18:15 (Ubuntu: **751 passed,
  10 skipped** gmsh-only, in 17:34); public `public-export-check` on `f3fcccc`
  **success** ("public export OK: mom2d-gui-v0.1.6-windows-x64.exe, 103213426
  bytes").

## 2026-12-19 - Tree/loop basis takes node welds; subgrid weld fallback removed

- `via_assembly._pivot_node_columns`: a vertical welded to several horizontal
  columns (the neutral split-edge interior weld, or the legacy multi-row cell
  node) is re-coordinatised exactly (`s = sum_k w_k x_k` becomes the pivot
  column, `T -> T R1`, `R1` invertible) before `_tree_loop_transform`; the job
  no longer refuses node merges with `vertical_basis = "tree_loop"`.  Tent vs
  tree/loop: `max |dS|` 3.7e-12 / 3.6e-12 (FFT, two/one dielectric), 1e-13
  (dense), also on the formerly refused two-row legacy node.
- The blanket "subgrid -> legacy weld" fallback is removed: subgrid refuses
  vias anyway, and the fallback had put `subgrid.auto` jobs that refine
  nothing (plain raster) on the legacy weld (`weld_charge_max = 1`).  `auto`
  now falls back only per via without copper on both sides of an edge.
- Tests: `test_tree_loop_job` (pivot algebra test, node-weld acceptance with
  tent equality, invariance on the default weld), `test_far_field_export`
  (tree/loop on the neutral weld equals tent); targeted **29 passed**.  Full
  suite **761 passed in 36:53** (includes the `via_surface` deprecation and
  the transmission-line via-link test).

## 2026-12-19 - `via_surface` deprecated; signal-via link against a transmission-line model

- New independent gate `tools/check_via_link_tl.py`
  (`validation/gate5/via_link_tl.json`): the 6 mm signal-via link of
  `tests/test_via_surface_job.py` against an ABCD transmission-line model
  (Hammerstad microstrip 53.6 ohm / `eps_eff` 2.832, Cohn stripline 34.7 ohm,
  1.25 mm and 4.75 mm open stubs, 0.3 nH via).  Default job (neutral weld,
  thin-wire via): `|S21|` **0.9890 / 0.8868 / 0.6565** at 1 / 3 / 5 GHz vs
  model 0.9884 / 0.8859 / 0.6518, phase within **0.5 / 1.5 / 3.9 deg** -> PASS
  (tol 0.02, 6 deg).  Legacy weld: 0.105 / 0.338 / 0.620, phase off by
  95-102 deg.  Legacy weld + `via_surface`: 0.731 / 0.984 / 0.993, phase off
  by 37-53 deg (leading phase at 1 GHz).
- **`solver.via_surface` deprecated.**  It compensated the legacy full-rooftop
  weld from outside; its "essentially ideal" 0.98-0.99 link transmission
  (2026-12-11) hid the 4.75 mm stripline stub, which the model shows must
  pull `|S21|` down with frequency.  On the neutral weld it over-corrects
  (3 GHz 0.044, non-passive).  It now runs only with `via_weld = "legacy"`
  (to reproduce old results) and raises a `JobError` otherwise.  Gate 7
  (`check_gate7_waves.py`) never used it.
- Tests: `tests/test_via_surface_job.py` sets the legacy weld for the
  historical surface-via numbers, checks the deprecation and adds the
  transmission-line comparison at 1 GHz; `test_via_surface_job` +
  `test_via_surface` **14 passed**.

## 2026-12-18 - Charge-neutral interior via welds (default), terminal support fix

- **`solver.via_weld`** (`auto` default / `neutral` / `legacy`): an interior
  via moves onto the nearest cell edge of its row (cell-centred vias take the
  edge towards the domain centre, so mirror images stay mirror images); the
  edge becomes a `split_edges` pair of half-ramps welded as a neutral node
  (`weld.neutral_weight`, `I_v = I_L - I_R`); `to_layer` vias split the
  target layer too.  `auto` keeps the legacy full-rooftop weld for subgrid,
  `via_surface`, tree/loop and vias without copper on both sides of an edge,
  listed in the report (`via_weld_legacy`); new report fields `via_weld`,
  `via_positions_mm`.
- **Assembly fix:** `assembly.shape_cells` took a terminal ramp's support from
  the copper mask, so an interior half-ramp was assembled as the full rooftop.
  New `assembly.unknown_mask` gives a terminal ramp its single support cell
  from the `terminal` sign (unchanged at domain edges), used by dense,
  terminal-strip, mixed (via) assembly and the far field; the terminal mirror
  shortcut is skipped when split edges exist.
- **Results (air via stub):** interior via balance **0.9951 / 0.9993 /
  0.9997** at 2 / 4 / 6 GHz, mirror pair **2.2e-14**, smooth in position and
  cell size (legacy weld: 0.66, `Zin` 8x off).  S-parameters: a 0.2 mm signal
  via to an inner strip at 1 GHz transmits **0.9997** (legacy 0.19); a
  grounding via in a line shorts it, `|S21|` **0.054** (analytic ~0.07,
  legacy 0.999); thin-wire link via 0.989 (legacy 0.105).
- `via_surface` was calibrated on the legacy weld and over-corrects on the
  neutral one (3 GHz: `|S21|` 0.044, power 1.0009); it stays on the legacy
  weld until re-evaluated.
- Tests that pinned the legacy weld were updated with the reason in place
  (`test_multidielectric_via`, `test_job` inner-via pair, `test_via_surface_job`,
  `test_tree_loop_job`); see the ADR 0016 follow-up.  New tests in
  `tests/test_far_field_export.py` (15 passed).  `tools/check_far_field_export.py`:
  **8/8 gates PASS** (new: interior balance, interior mirror).  Full suite
  **758 passed in 34:35**.

## 2026-12-18 - Job path: charge-neutral strip-end via welds (ADR 0016), far-field balance closes

- **Defect found by the far-field energy balance:** `job.build` welded every
  via with a fixed weight `+1` (strip-end vias) or to full rooftops (interior
  vias, `cell_node`), although ADR 0016 requires charge-neutral weld columns
  and `weld.neutral_weight` implements them; only `ground_transition`,
  `ground_via` and `pad_fixture` used it.  A left-end via had `q = -2`: two
  mirror-image air stubs read `Zin` 12.05 + 227.55j vs 13.95 + 243.16j ohm at
  4 GHz (7 %), and the far field closed the energy balance only to 0.85-0.87.
- **Fix:** strip-end (edge) vias are welded with `weld.neutral_weight`; the
  left end now equals the right end (`Zin` rel. diff **3.0e-13**) and the
  air stub closes the balance **0.9951 / 0.9991 / 0.9979** at 2 / 4 / 6 GHz.
  New report field `weld_charge_max` (0 = all welds neutral); far-field
  summary field `weld_neutral`.  `far_field_export.VERTICAL_SIGN = +1` pinned
  by the same balance (`-1`: 0.89 / 0.81 / 1.65).
- **Still open:** interior vias (full-rooftop welds, `|q| = 1`, balance 0.66)
  need a terminal created at the via cell (ADR 0016); until then they are
  reported (`weld_charge_max = 1`, `weld_neutral = false`), not validated.
- `tools/check_far_field_export.py` gains the gates
  `edge_via_balance_exact_5pct` and `edge_via_mirror_1e-9` (all 6 gates PASS);
  `tests/test_far_field_export.py` **13 passed** (mirror/neutral-weld and
  interior weld-charge tests).  Full suite after the fix: **753 passed in
  31:22** (plus the 2 new tests).

## 2026-12-18 - Far-field export from solved jobs (`run --far-field`)

- New CLI option `mom2d.cli run job.json --far-field out.farfield.npz`
  (`--far-field-theta-step`, `--far-field-phi-step`, default 5 deg) and
  `run_job(far_field_path=...)`: at solve time, with the model in memory, the
  far field at 1 m (`E_theta`/`E_phi` on the upper half-space), radiated
  space-wave power, available/accepted port power, `balance = P_rad/P_accepted`
  with a `balance_check` (`exact` / `upper_bound` / `not_checked`), peak field
  and directivity are written per frequency and port excitation as
  `mom2d.farfield.v1` NPZ (`src/mom2d/far_field_export.py`,
  `load_far_field`).  The report gets a `far_field` summary.  Refused with
  `--adaptive` and with a frequency cache, like `--currents`.
- New `postprocess.vertical_far_field`: far field of vertical (via) tent
  currents in one dielectric layer over PEC, derived by reciprocity from the TM
  plane-wave field of the slab with the stack's own `R_TM`.
- Validation (`tools/check_far_field_export.py`,
  `validation/gate6/far_field_export.json`, `tests/test_far_field_export.py`
  11 tests): far-field power of solved delta-gap dipoles vs MoM `0.5 Re(V I*)`
  **0.994-1.000** (free space, PEC at lambda/4 and lambda/2); vertical tents vs
  image theory **4.6e-12**; slab field D-continuity **7e-15**.
- **Findings, recorded not calibrated** (`docs/notes/far-field-export.md`):
  `line` ports have no modelled feed current and do not close the energy
  balance (air microstrip `balance` 10-35, S-matrix non-passive at 5 GHz on a
  1 mm grid), so the export refuses them.  Via-fed air stubs give `balance`
  **0.64-0.71**, independent of nseg/`n_z`/cell: the via port's `Re Zin` is
  ~1.5x the radiated power of the solved currents while the far field matches
  the analytic monopole; the vertical kernel (thin-wire monopole 0.89-0.96)
  and the corner-charge sign are ruled out.  `balance_validated` is therefore
  `false` for every job today.
- Regression: `test_cli`, `test_current_map`, `test_postprocess`, `test_job`
  **66 passed**; `test_sweep`, `test_gui_state` **37 passed**.

## 2026-12-15 - Release v0.1.5: Windows GUI EXE with speed presets and parallel terminal-thread cap

- Version bumped to **0.1.5** in `pyproject.toml` and `src/mom2d/__init__.py`.
- Built via `packaging/build_windows_exe.ps1` into project-local
  `gui_exe_release_v0.1.5/`: **98.4 MB** (103,186,114 bytes) single-file
  PyInstaller EXE, SHA-256
  `1095cbf31aa57acc4f83391400468b8d2540ffb250e6b376904d90364d83a683`.
  This release includes the GUI speed presets added after v0.1.4 (automatic
  `terminal_workers = 1` per parallel frequency worker, opt-in **Fast tol
  (1e-6)** preset, `preconditioner` selector `off`/`schwarz`) on top of all
  v0.1.4 features: Gate 4/6/ADR 0014 support, opt-in Tree/Loop job basis,
  layered top-interface far-field/PEC validation, and surface-current maps with
  NPZ/CSV/PNG export and the GUI **Currents** tab.
- Frozen-EXE smoke test: `-m mom2d.cli --version` -> `mom2d 0.1.5`;
  `run --check` exit 0 (40 unknowns, 2 layers, 3 vias, effective
  `terminal_workers = 1`); two-epsilon via job solve with `--currents` exit 0
  (residual **9.66e-10**, reciprocity **2.73e-11**, column power **0.999993**,
  currents NPZ available with 2 ports/layer 0/3 vertical elements, shape
  `(1, 2, 1, 6, 12)`, all finite, peak `|J| = 12.712 A/m`, via current peak
  `0.002463 A`, loaded successfully by `load_current_maps`).
- Public export updated: `release/mom2d-gui-v0.1.5-windows-x64.exe` replaces
  v0.1.4; README link, size, version notes and SHA-256 updated. Gate 7
  solver-test page remains English and no GitHub Releases were created.
- Private CI on `d85094d` (the code commit underlying this release): **success**
  in 13:29; public `public-export-check` on `c04f317`: **success** in 11 s.

## 2026-12-15 - GUI speed presets and parallel terminal-thread cap

- **Parallel sweeps cap terminal threads automatically.** `job._parallel_worker_job`
  creates a per-worker job copy with `terminal_workers = 1` whenever the
  frequency pool runs more than one process; a sequential run keeps the
  configured single-process value (8 by default).  The worker plan log and the
  report now record the effective `terminal_workers`.
- **GUI Fast tol preset.** The Solver panel adds **Fast tol (1e-6)**, which sets
  `solver.tol` to the measured fast GMRES value (`1e-6`; 0.1 mm reference:
  136.3 s at `1e-9` -> 65.9 s, max `|dS| = 1.6e-7`).  It is opt-in; the default
  remains `1e-9`, and direct Toeplitz/BTTB/LU paths ignore the tolerance.
- **GUI Schwarz-RAS selector.** The Solver panel exposes `preconditioner`
  (`off` default, `schwarz` opt-in) for the validated overlapping RAS
  preconditioner on large irregular single-plane planar blocks; vias and
  multi-plane stacks remain out of scope and are refused by the solver.
  `Project.solver` defaults `preconditioner` to `off`; saved jobs round-trip the
  value.  Tooltips, GUI help and `docs/gui.md` document the scope and the
  automatic terminal-thread cap.
- Verification: `tests/test_gui_state.py` and the targeted parallel-sweep tests
  **24 passed** (`test_job` parallel helper + sequential/parallel/auto S-matrix
  equality with the terminal-thread cap).  The published v0.1.4 EXE predates
  these follow-up controls; a future v0.1.5 rebuild would include them.

## 2026-12-15 - Fix GitHub Actions CI

- Private `tests.yml` now installs `pytest` (the workflow previously failed in
  ~25 s with `No module named pytest`), uses `actions/checkout@v5` and
  `actions/setup-python@v6` (removes the Node.js 20 deprecation warning), and
  allows 90 minutes for the suite.
- NumPy 2.4 compatibility: `postprocess._trapz` uses `np.trapezoid` when
  present and falls back to `np.trapz` on NumPy 1.x; far-field/radiation tools
  and tests use the same helper.  `test_fft_ports_path` checks dense-matrix
  symmetry with a scale-aware tolerance (the old absolute `1e-15` was below
  Linux BLAS rounding for entries ~775, relative ~1.5e-16).
- Public export workflow: the copied solver pytest workflow cannot run because
  `src/` is intentionally excluded from the public repository; it is replaced
  by a lightweight `public-export-check` validating that README links the
  single release EXE with matching SHA-256 and that no `src/` directory is
  present.  Public CI run: **success** in 11 s.
- Private CI run on commit `c1f7ad2` (Linux, Python 3.11, NumPy 2.4):
  **730 passed, 10 skipped** (gmsh-only tests skipped) in **17:46**.

## 2026-12-15 - Release v0.1.4: Windows GUI EXE with tree/loop, layered far-field and Currents tab

- Version bumped to **0.1.4** in `pyproject.toml` and `src/mom2d/__init__.py`.
- Built via `packaging/build_windows_exe.ps1` into project-local
  `gui_exe_release_v0.1.4/`: **98.4 MB** (103,183,767 bytes) single-file
  PyInstaller EXE, SHA-256
  `93397e1addd450e36f15f317dbd8aecaf7f9c80d912a26ad2a17e1bda2eeecb1`.
  This release includes the opt-in Tree/Loop job basis, layered top-interface
  far-field/PEC validation, and the surface-current maps with NPZ/CSV/PNG
  export and GUI **Currents** tab introduced after v0.1.3.
- Frozen-EXE smoke test: `-m mom2d.cli --version` -> `mom2d 0.1.4`;
  `run --check` exit 0; two-epsilon via job solve with `--currents` exit 0
  (residual **9.66e-10**, reciprocity **2.73e-11**, column power **0.999993**,
  currents NPZ available with 2 ports/layer 0/3 vertical elements, peak
  `|J| = 12.712 A/m`, loaded successfully by `load_current_maps`).
- Public export updated: `release/mom2d-gui-v0.1.4-windows-x64.exe` replaces
  v0.1.3; README link, size, version notes and SHA-256 updated. Gate 7
  solver-test page remains English and no GitHub Releases were created.

## 2026-12-15 - Surface-current maps, NPZ export and GUI Currents tab

- **Full suite after surface-current maps and GUI Currents tab:** **740 passed
  in 30:57** (`pytest -q`, 2026-12-15; 731 before this feature).
- **Core API (`src/mom2d/current_map.py`, re-exported by
  `postprocess.surface_current_density` and `mom2d.surface_current_density`).**
  `surface_current_density(space, currents, layer=0)` evaluates complex
  cell-centred `Jx`/`Jy` (A/m) on the raster rooftop grid (`0.5*coeff` at each
  support-cell centre, including terminal half-rooftops).  `old_currents_from_solution`
  converts a `BlockSystem` solution (horizontal old currents divided by the cell,
  vertical line currents unchanged); `vertical_current_map` packages vertical
  basis currents with top/bottom/peak/radius geometry.  `CurrentMaps` holds
  all frequencies/excitations/layers and stores versioned compressed NPZ
  (`mom2d.currents.v1`) with metadata; `save_current_csv` and
  `save_vertical_currents_csv` export CSV.  Unavailable exports are written as
  metadata with `available=false` and a reason instead of failing the run.
- **Job/CLI integration.** `run_job(..., currents_path=...)` captures currents
  inside the existing solve (including worker processes) and writes the NPZ
  plus a `currents` metadata block in the report.  `mom2d.cli run ... --currents
  out.currents.npz` exposes it; adaptive sweeps with `--currents` are refused
  with a clear message (use an explicit frequency list), and current export
  cannot be combined with a frequency cache.  Current capture works for the
  raster rooftop backend and reports unavailable reasons for the triangle
  backend, series internal-port solves and reduced aggregate blocks.
- **Plotting/GUI.** `plot.current_plot_values`, `draw_surface_current`,
  `plot_surface_current`, `mask_outline_segments` provide dB-re-max/linear/phase
  rendering, copper outline, ports, via markers and real-current arrows at the
  peak-cell phase.  `tools/plot_current_map.py` renders/exports a saved NPZ.
  The GUI adds a **Currents** tab with *Load currents...*, *Save current plot...*,
  *Export CSV...*, excitation/frequency/layer selectors, dB/linear/phase view and
  vector toggle; Run exports the NPZ automatically for explicit sweeps and loads
  it into the tab.  The currents path and view settings persist in the job's
  `gui` block relative to the job file.  Tests: `tests/test_current_map.py`
  (9 tests) plus GUI/state/CLI/sweep/job targeted regressions **71 + 53
  passed**; manual GUI child-process Run/load verified (5.8 s small job).
- **Scope/limits:** raster rooftop backend only; triangle RWG current maps are
  not implemented; buried/aggregate current mapping is reported unavailable.
  Surface current vectors are complex; the phase view uses the locally dominant
  component and arrows use the real current at the peak-cell phase.

## 2026-12-15 - Layered-substrate far field and radiated power

- **Full suite after tree/loop job wiring and layered far-field:** **731 passed
  in 31:07** (`pytest -q`, 2026-12-15; 722 before the tree/loop job wiring and
  layered far-field additions).
- `far_field` and `radiated_power` in `src/mom2d/postprocess.py` accept an
  optional `green=LayeredGreen` (or `stackup=...`, which builds an
  open-top/PEC-bottom stack).  For horizontal currents on the top interface
  (layer 0, `z=0`) the free-space-like base field is decomposed into TE/TM
  polarization and multiplied by `1 + R_TE(theta)` / `1 + R_TM(theta)`, using
  the stack input admittance seen from the open top half-space at
  `k_rho = k_top sin(theta)`.  This covers PEC image theory and grounded
  dielectric slabs; `radiated_power` integrates the space-wave Poynting flux
  over the top half-space with the top-medium impedance (PEC bottom allows the
  full-sphere flag identically; non-PEC bottom refuses it).
- Scope/limits: top-interface currents only (buried sources raise
  `NotImplementedError`), top half-space requires `green.top="open"`, and the
  layered result is the space-wave field above the substrate -- guided
  surface-wave power is not included.  `conductor_loss`/`dielectric_loss`
  remain stubs.
- Validation (`tests/test_postprocess.py`, **7 passed**;
  `tools/check_far_field_layered.py`;
  `validation/gate6/far_field_layered.json`): open homogeneous air matches
  free space to **3.6e-16**; PEC image at `lambda/4` / `lambda/2` pattern rel
  diff **1.5e-15 / 3.0e-15**, power ratio **2.303966 / 1.924018** vs analytic
  quadrature **2.303963 / 1.924010** (+1.5e-6 / +4.2e-6); grounded RO4350B
  slab (1.6 mm, `eps_r=4.4`, 2 GHz) broadside `E/E_free` matches analytic
  `1+R` to **2.8e-17** (`P_slab=1.2076e-10 W` vs free `8.7779e-9 W`).

## 2026-12-15 - Tree/loop vertical basis wired through the job solver

- `assemble_block` accepts `vertical_basis="tree_loop"` (default `"tent"`),
  `tree_loop_scale` (default 30) and per-via `vertical_groups`.  The helper
  `_tree_loop_transform` constructs `T_new = T_old @ R` on the reduced columns:
  each vertical row becomes `B` (`tree_loop_basis`), horizontal rows and welds
  are carried along, so dense `z`, FFT `transform`, cross blocks, RHS/currents
  and `via_surface` stay basis-invariant.  Node merges (one vertical welded to
  several horizontal unknowns) are refused explicitly in both `assemble_block`
  and the job build.
- Job option `solver.vertical_basis="tree_loop"` (and `solver.tree_loop_scale`)
  is parsed and validated before assembly; report records `vertical_basis` and
  `tree_loop_scale`.  The default tent path is unchanged.
- Validation (`tests/test_tree_loop_job.py`, 5 tests; targeted via/FFT suite
  **52 passed in 6:46**; `tools/check_tree_loop_job.py`;
  `validation/adr0014/tree_loop_job.json`): two-epsilon via job dense S max
  |diff| **6.109e-15** (rel 6.118e-15), FFT **1.532e-11** (rel 1.535e-11,
  residual 3.99e-10); vertical `vv` block condition **7.782e3 -> 8.484**.
  Honest caveat: the reduced mixed block condition is **2.992e4 -> 1.298e7**
  at scale 30 because tree scaling also scales the horizontal node current at
  the weld; reported, not gated, default stays tent.

## 2026-12-15 - Release v0.1.3: Windows GUI EXE with free-space far-field

- **Full suite:** **722 passed in 29:20** (`pytest -q`, 2026-12-15) after the
  free-space far-field changes.
- Version bumped to **0.1.3** in `pyproject.toml` and `src/mom2d/__init__.py`.
- Built via `packaging/build_windows_exe.ps1` into project-local
  `gui_exe_release_v0.1.3/`: **98.4 MB** (103,136,377 bytes) single-file
  PyInstaller EXE, SHA-256
  `ad048b6d47d0a74bbadb86bb0ce3cc1db9c730e3cdc364ef34cbd34bc1ca403a`.
- Frozen-EXE smoke test: `-m mom2d.cli --version` -> `mom2d 0.1.3`;
  `run --check` exit 0 on the two-epsilon via job (40 unknowns, 3 vertical
  elements, FFT path); solve exit 0 with residual **9.66e-10**, reciprocity
  **2.73e-11**, column power **0.999993**, valid Touchstone and report.
- Public export updated: `release/mom2d-gui-v0.1.3-windows-x64.exe` replaces
  v0.1.2; README link, size and SHA-256 updated. Gate 7 solver-test page remains
  English and no GitHub Releases were created.

## 2026-12-15 - Free-space far-field and radiated power in `postprocess.py`

- Replaced the `far_field` and `radiated_power` stubs with the free-space
  horizontal-rooftop radiation integral.  The rooftop cell moments are
  evaluated analytically (separable rect/linear-ramp phase integrals, stable at
  `k -> 0`), the far field is projected transverse and returned in Cartesian
  components at 1 m; `radiated_power` integrates the Poynting flux over the
  upper hemisphere (`hemisphere=True`, default) or the full sphere.
- Scope: free-space planar currents at `z = 0`; layered-substrate/PEC-ground
  far-field evaluation is not part of this post-processing vector.
  `conductor_loss`/`dielectric_loss` remain stubs.
- Validation (`tests/test_postprocess.py` 3 tests, `tools/check_far_field.py`,
  `validation/gate6/far_field.json`): short x-rooftop radiated power matches
  the analytic electric-dipole formula to **0.999933**; hemisphere/full
  **0.500014**; null/broadside field **6.1e-17**; far field matches an
  independent direct surface quadrature to <2e-5 relative.

## 2026-12-15 - Release v0.1.2: slim Windows GUI EXE

- Version bumped to **0.1.2** in `pyproject.toml` and `src/mom2d/__init__.py`.
- Built via `packaging/build_windows_exe.ps1` into project-local
  `gui_exe_release_v0.1.2/`: **98.4 MB** single-file PyInstaller EXE, SHA-256
  `0be6b13f195203241de1eb47087db6df9540ee29f435cc8abf57557d29df4364`.
  Fixed the build script's PowerShell 5 handling of PyInstaller stderr under
  `$ErrorActionPreference = "Stop"` (decide by process exit code while keeping
  the log).
- Frozen-EXE smoke test: `-m mom2d.cli --version` -> `mom2d 0.1.2`;
  `run --check` exit 0; two-frequency solve exit 0 with residual 0,
  reciprocity 3.33e-16, valid Touchstone and report.
- Public export updated: `release/mom2d-gui-v0.1.2-windows-x64.exe` replaces
  v0.1.1; README link, size and SHA-256 updated. Gate 7 solver-test page remains
  English and no GitHub Releases were created.

## 2026-12-15 - ADR 0014 implemented: multi-dielectric vias pass gates 1-4

- **Full suite after ADR 0014:** **719 passed in 28:09** (`pytest -q`).
- **Full-stack vertical tables in `LayeredGreen`.**  For stacks with more than
  one dielectric layer, `prepare_vertical` builds per-layer `z` tables and
  `vertical_kernel`/`vertical_kernel_rho` interpolate the correct layer pair
  for any `(z, z')`: same-layer and cross-layer pairs use the TM-current image
  (`-r_tm`) for `GAzz`; the cross pair is scaled by `eps_src/eps_top` to make
  it reciprocal and reduces to the same-layer transfer for equal layers
  (spectral homogeneous split 2.8e-16).  `Gq` uses the scalar `u/v`
  continuation with a common top-layer direct reference.  Nodes outside the
  whole stack are still refused; the single-layer vertical path is unchanged.
- **Robustness matrix (`tools/check_multidielectric_robustness.py`,
  `validation/adr0014/robustness.json`).**  Equal-eps thickness splits
  0.25/0.55 and 0.55/0.25 both give L=0.29560/0.29584 nH; unequal 2-layer
  (0.25 mm eps 4.4 / 0.55 mm eps 2.2) L=0.312347 nH; 3-layer (0.20/0.30/0.30
  mm eps 4.4/3.0/2.2) L=0.279376 nH; signal via to inner layer 2 across two
  interfaces (N=25): residual 1.47e-14, reciprocity 1.64e-7, column power
  1.000008, |S21|=0.0927 -> PASS.
- **Gate 1:** `tools/check_via_charge_basis.py` confirms the tree/loop basis
  reduces `cond(Z)` from 2.48e4 to 75 and `|Ze|/|Zm|` from 3.41e4 to 15 while
  preserving the same-layer port inductance 0.292610 nH (delta 2.5e-13).
- **Gate 2:** 2-eps stack 0.4 mm eps 4.4 over 0.4 mm eps 2.2, via radius
  0.1 mm, 1 GHz.  Over `n_z = 10/18/26` and `nseg = 2/4/8`: `L` =
  **0.295007 .. 0.296979 nH** (spread **0.70 %**, worst error **4.71 %** against
  analytic partial via-to-plane **0.2836 nH**) -> PASS.
  `tools/check_multidielectric_via.py --out validation/adr0014/multidielectric_via.json`.
- **Gate 3:** 2-eps two-port job (top microstrip + via to bottom PEC, N=40,
  `n_z=5`): residual 9.66e-10, reciprocity **2.73e-11**, max column power
  **0.999993** -> PASS.
- **Gate 4:** two-material horizontal board unchanged: `check_multilayer.py`
  NEXT -67.65/-67.59 dB, FEXT -68.71/-67.93 dB, reciprocity 2.52e-8;
  `test_two_dielectrics_solve_and_are_reciprocal` PASS.
- **Tests:** `tests/test_plane_range.py` updated from refusal to multi-layer
  range/reciprocity checks; new `tests/test_multidielectric_via.py` (2-eps
  inductance and job reciprocity/passivity); targeted 13 tests passed.
  `validation/adr0014/multidielectric_via.json`, ADR 0014 and
  `docs/notes/multi-eps-via-plan.md` updated; README status updated.
- **Scope:** production simulation uses the tent basis with the full-stack
  tables; the tree/loop basis is the measured gate-1 conditioning basis and is
  not yet wired through the job weld/cross/port transform.

## 2026-12-15 - Full regression 714 passed; ADR 0014 gate-1 groundwork

- **Full suite after Gates 4/6:** **714 passed in 28:15** (`pytest -q`).
  The Gate-4/6 smoke checks were repeated after the suite: `check_loss_band.py`
  PASS, `check_copper_loss_band.py` PASS (0.933-0.986), `check_radiation.py`
  PASS (raised dipoles -5.0 %/+7.7 % vs image theory), `check_gate4_preconditioner.py`
  PASS (600-capped -> 39 iterations, >=15.4x), `check_gate7_waves_table.py`
  PASS (all 8 points, published table matches).
- **ADR 0014 groundwork (not a shipped multi-epsilon via):** added
  `tree_loop_basis()` in `src/mom2d/vertical.py` and
  `tools/check_via_charge_basis.py`.  The vertical chain has one net-current
  tree mode and divergence-free loop modes; normalising the tree charge
  (scale 30) reduces `cond(Z)` from **2.48e4 to 75**, the electric/magnetic
  diagonal ratio from **3.41e4 to 15**, and preserves the physical port
  inductance at **0.292610 nH** (relative change 2.5e-13).  The tool's first
  version used the transformed coordinate alone and read a basis-dependent
  port; the fixed formula is `1/(e^T B (B^T Z B)^-1 B^T e)`.
  `tests/test_via_charge_basis.py` (3 tests) pins the algebra and port
  invariance.  The production via path still refuses a via outside layer 0;
  the full-stack kernel and the consistent weld/cross/port transform are the
  next ADR 0014 steps (`docs/notes/multi-eps-via-plan.md`).
- **Release check:** public EXE `release/mom2d-gui-v0.1.1-windows-x64.exe`
  remains 98.3 MB and its SHA-256 matches the README
  (`1b997d54...fa67ba`); no release binary was changed in this step.

## 2026-12-15 - Gate 4 PASS: mask-aware overlapping Schwarz preconditioner

- **Gate 4 closed on measured numbers.**  New `src/mom2d/schwarz.py`
  (`SchwarzPreconditioner`): overlapping spatial tiles of the actual metal mask
  (48-cell tiles, 10-cell overlap, recursive split above 1200 unknowns), exact
  local principal submatrices assembled vectorised from the single-plane
  offset tables, LU-factored once, additive Schwarz with restricted (RAS)
  weights.  Integrated as `fft_solver(schwarz_precond=True)` /
  `FFTPortSolver` and job option `solver.preconditioner = "schwarz"` with
  `schwarz_tile` (48), `schwarz_overlap` (10), `schwarz_max_patch` (1200).
- **Large irregular-layout benchmark** (`tools/check_gate4_preconditioner.py`,
  raw JSON `validation/gate4/schwarz_benchmark.json`): 40 mm x 0.4 mm
  microstrip with 10 mm open stub at x=15 mm, 0.1 mm cells, 0.8 mm substrate
  eps_r=4.4, 1 GHz, grid 440x201, **N=3496**, deterministic complex RHS seed 3,
  GMRES restart 200, tol 1e-6, maxiter 600.
  - none: 600 iterations (capped, not converged), residual **0.148**, 47.66 s.
  - Schwarz RAS: **39 iterations**, residual **8.02e-7**, 3.23 s; 18 patches
    (122..578), build 1.20 s; tables 19.54 s, matvec 79.1 ms.
  - **>= 15.4x fewer iterations** (lower bound because plain did not converge
    within 600) -> PASS.
- **Acceptance vs performance note resolved.**  Full-plane circulant inverse
  remains a negative result (`validation/mesh_bench/circulant_probe.py`, 1153
  -> 1265 iterations; mask occupies few grid rows, so `R T^-1 R^T` is not the
  masked inverse); the near-field band is also rejected (268 -> 384 on the
  surface transition, divergent 2000 iterations on the stub layout).  The
  acceptance text now records both negatives and closes Gate 4 with Schwarz.
- **Planar port integration:** irregular stub fixture (113 unknowns) reduces
  86 -> 16 GMRES iterations and matches the dense S-matrix to 3e-11.
  `tests/test_schwarz.py` (5 tests) covers exact single-patch inverse,
  multi-plane refusal, planar terminal-strip inverse, port iteration
  reduction/S agreement, and the job option; `tests/test_phase4.py` remains
  6/6.  Scope: single-plane planar blocks; multi-plane/via blocks keep the
  near preconditioner or dense fallback and an unsupported Schwarz request
  raises.
- **Docs:** `validation/acceptance.md` Gate 4 -> PASS; `docs/planning-assumptions.md`
  D6 updated from "untried circulant" to measured result;
  `validation/gate4/README.md` added; README status updated.

## 2026-12-15 - Gate 6 PASS: band/tan_d loss, corrected copper alpha_c, raised-dipole radiation

- **Complex propagation constant from the current profile.** `mode_port.py`
  gains `gamma_from_profile` (`beta_from_profile` wraps it): fits the two-wave
  recurrence `I[k+1]+I[k-1] = S I[k]` and returns `gamma = -ln(q)/cell` with
  `Re gamma >= 0`, so attenuation is measured without a port.
- **Dielectric band / tan_d (`tools/check_loss_band.py`).** Homogeneous
  stripline between analytic PEC planes (`eps_r=3.66`), `tan_d = 0, 0.01,
  0.02, 0.04` at 1/2/5/10 GHz: lossless alpha 0.0000; all 12 lossy points
  ratio **1.000** against exact `alpha_d = (k0/2) sqrt(eps_r) tan_d` (PASS,
  16/16).  `check_stripline_pec.build` now accepts `tan_delta`.
- **Copper + dielectric band (`tools/check_copper_loss_band.py`).** The old
  two-length checks fail at 2-10 GHz on launch normalisation (dielectric ratios
  1.965/3.811/−0.122) and used `alpha_c = R_s/(Z0 w)`, a factor 2 too high:
  `P_loss = 0.5 R_s I^2/w`, `P = 0.5 Z0 I^2` give `alpha_c = R_s/(2 Z0 w)`.
  New port-free series-gap microstrip with `sheet_z` on the dense assembly
  (`ncell=160`, window 24..56, `tan_d=0.02`): ratios **0.984 / 0.986 / 0.980
  / 0.933** at 1/2/5/10 GHz against `alpha_d + alpha_c` (PASS within 10 %).
  Scope: PEC ground, uniform one-row wide-strip `alpha_c`; ground impedance
  boundary stays covered by `tests/test_impedance_ground.py`.
- **Radiation against image theory (`tools/check_radiation.py`).** Extended
  with raised dipoles in air above analytic PEC at `h=lambda/4` and `h=lambda/2`
  at 5 GHz, compared with the upper-hemisphere image integral for a horizontal
  half-wave dipole: `R/R_free = 1.113` vs 1.171 (−5.0 %) and `1.018` vs 0.945
  (+7.7 %) (both PASS within 10 %); free-space 71.589 ohm, slab image
  suppression 0.0177 ohm remain PASS.
- **Tests:** new `tests/test_gate6.py` (5 tests: synthetic lossy gamma profile,
  validation, factor-2 copper formula, dielectric reference, image integral);
  targeted Gate-6 + mode/conductor/line/impedance-ground tests **29 passed**.
  `check_stripline_pec.py` still PASS.
- **Docs:** Gate 6 status in `validation/acceptance.md` is **PASS** with the
  measurement table; old `check_loss_gate.py` / `check_copper_loss.py` remain
  historical.

## 2026-12-15 - Phase 0 after ADR 0016 and Phase 1 Gate 5 (neutral local pads)

- **Full suite:** 702 passed in 26:32 after the ADR 0016 changes.
- **ADR 0016 consequence re-evaluation.**
  Unaffected: `check_two_planes.py` (PASS; reciprocity 8.07e-12),
  `check_aperture.py` (PASS; product 0.2500, resonance 0.470 lambda),
  `check_aperture_layered.py` (PASS), `check_multilayer.py` (NEXT/FEXT unchanged:
  -67.65/-67.59 dB and -68.71/-67.93 dB; reciprocity 2.52e-8), and
  `check_msl_reference.py` (the right-end matched-line weld is already neutral:
  q_terminal=+1, q_chain_top=-1; 1 GHz PASS |S11| 0.0047 vs 0.0299, |S21|
  1.0031 vs 1.0004, dS21 +0.023 dB).
  Re-measured with neutral welds: `check_ground_via.py` gives X = +28.076
  (antipad) / +26.958 (solid) / +30.827 (no pour) ohm at 5 GHz (old
  +31.001/+29.985/+30.827 superseded); antipad effect 1.118 ohm, pour effect
  2.751 ohm, PASS.  `check_pad_fixture.py`: old full-rooftop pad fixture is
  withdrawn (floating ~0.11 pF capacitor); neutral fixture gives at 5 GHz
  sl |S11| 0.1486 / |S21| 0.9885, msl 0.1588 / 0.9861 (Ycheck 9-33 % against
  nominal line constants; port-return fixture, not a calibrated pad C/L).
- **Gate 7 reproducibility:** `tools/check_gate7_waves_table.py` and
  `tests/test_gate7_waves_data.py` rebuild the published Gate 7 table from
  `validation/gate7/waves/*.json` + the openEMS reference: all 8 points PASS;
  |S11| and dS21 match to the published digits, phase to 0.1 deg rounding.
- **Phase 1 — Gate 5 PASS (single-epsilon stack).**  `pad_fixture.py` and
  `transition_ground_plane.py` support charge-neutral local pad ports
  (`neutral_welds=True` with `local_msl_port` / `local_sl_port`): pad vias weld
  to boundary ramps of the middle ground and per-row pad vias tie the pad to
  the plane.  The 4+4-cell 1 GHz transition gives |S11| 0.0232, |S21| 0.9997,
  reciprocity 8.9e-16, power 0.99992.  Gate 5 port-level reciprocity row is
  now `< 1e-9` (the old 2.4 % was the short-open Z0 extraction, withdrawn);
  the local ground aperture port is representable.  Multi-dielectric vias stay
  deferred under ADR 0014.
- **New:** `tools/check_gate7_waves_table.py`,
  `tests/test_gate7_waves_data.py`, `validation/gate7/waves/README.md`,
  neutral pad ports + test in `tests/test_neutral_weld.py`.

## 2026-12-14 - Gate 7 PASS 1-10 GHz: charge-neutral via welds (ADR 0016)

- **Root cause: the welds were not charge-neutral.**  A weld column
  `h + w v` is a bent rooftop only if `q(h) + w q(v) = 0` (full rooftop 0,
  terminal ramp +-1, vertical end ramp +-1).  The default weight +1 gave
  `q = -2` at the microstrip end of the signal via (the "corner charge
  x2.73", ADR 0015's "~42 fF series capacitor"), and every stitching and pad
  via welded to a *full* rooftop (`nearest_rooftop`) had `q = +-1`: a
  source/sink to the reference, not a connection to the bottom PEC.
  Measured: a plate shorted to the PEC at both ends read **1.18 pF** with the
  old welds and **1.40 nH** with neutral boundary welds; the Gate 7 middle
  plane carried **+3 % / +5 %** of the strip current (stripline / microstrip
  region) with the old welds and **-49 % / -81 %** with neutral ones.
- **Fix.**  New `mom2d.weld` (`neutral_weight`, `weld_charge_error`);
  `_merge_transform` accepts signed weights;
  `transition_ground_plane(neutral_welds=True)` welds the signal via
  neutrally and lands every stitching via on a terminal ramp at the middle
  plane's boundary edge.  `Z_SEGMENT_SIGN` stays +1.
- **Gate 7 measured without port references**
  (`tools/check_gate7_waves.py`): series gap in each line, waves fitted to
  the strip-layer currents, two excitations, `S = B A^-1` at the openEMS
  +-5 mm planes, `sqrt(Z_msl/Z_sl)` from reciprocity.  Against
  `ems_strip2msl_5mm.csv` (margin 12, 0.25 mm, nseg 2, order 5):

  | f / GHz | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|
  | MoM `|S11|` | 0.0072 | 0.0062 | 0.0080 | 0.0113 | 0.0152 | 0.0182 | 0.0189 | 0.0325 |
  | ref `|S11|` | 0.0171 | 0.0157 | 0.0157 | 0.0183 | 0.0222 | 0.0263 | 0.0349 | 0.0576 |
  | `dS21` / dB | +0.005 | +0.001 | -0.000 | -0.007 | -0.013 | -0.020 | -0.039 | -0.060 |
  | arg S21 MoM - ref | -0.5 deg | -1.0 | -1.4 | -2.0 | -2.6 | -3.0 | -3.8 | -4.6 |
  | Gate 7 | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

  With the old welds the same measurement gives `|S11|` 0.105 (1 GHz) and
  0.58 (5 GHz): a ~1.8 nH series inductance (CST 0.32 nH).
- **The local pad ports never returned through the pad.**  A free terminal
  ramp is a short to the reference: the pad carried ~1 % of the port current
  (1.2e-4 A against 4.9e-3 A) and was a floating 0.11 pF capacitor.  The
  earlier 1-2 GHz "PASS" (0.0132 / 0.0519) was that capacitor compensating
  the via defect.
- **Test 1 was a measurement bug.**  `current_profile` summed every layer, so
  the meshed ground's return current entered the strip profile (4.61 / 4.83 /
  6.63).  Strip layer only: stripline **3.6619** (exact 3.66), microstrip
  **2.78** (CST 2.85).  `current_profile(..., layer=)` added;
  `tests/test_eps_bounds.py::test_stripline_returns_eps_r` is no longer
  `xfail`.  The "line 22-32 % too dense" finding is withdrawn.
- **Checks.**  Longer lines (`--nside 48`) at 10 GHz: 0.0316 against
  0.0325.  A wider plane at 5 GHz (`--margin 16`): 0.0178 against 0.0152,
  both PASS.  At 10 GHz the wider plane (8.5 mm) is a different structure: the via-fenced channel under the middle plane has its first cutoff
  near 9.2 GHz (12.1 GHz at 6.5 mm), and it fails there (0.169, power
  0.917).  The plane width must match the reference box.
- **New:** `src/mom2d/weld.py`, `tools/check_gate7_waves.py`,
  `tests/test_neutral_weld.py`, `docs/adr/0016-neutral-welds.md`.

## 2026-12-14 - Local CST/HFSS artefacts moved outside the project folder

- **Moved to `PCB_MoM_Triangle_external/`** (sibling directory outside this
  repository): `CST/gate7/` (the ignored CST projects, result CSVs and
  control scripts from `validation/gate7/cst/`), `CST/temp_work/` (CST
  control scripts, prototype projects and logs from the temp folder) and
  `HFSS/` (HFSS control scripts, `.aedt`, `.aedtresults`, logs from the
  temp folder).  The repository keeps only the CST README and the openEMS
  files in `validation/gate7/cst/`.
- **Tools.**  `tools/compare_gate7_deembed.py` and
  `tools/deembed_gate7_port.py` now look for the local CST CSV via
  `MOM2D_CST_DIR` or the sibling folder (with legacy-path fallback);
  nothing tracked in the repository depends on the CST files.
- **Git ignore.**  `.gitignore` also blocks generic CST/HFSS control code
  (`cst_*.py`, `hfss_*.py`, `export_cst*.py`).

## 2026-12-14 - HFSS artefacts: no files in the repository; rules aligned with CST

- **Inventory result.**  No HFSS project, result or script files exist in the
  repository or in its Git history; the only HFSS references are text and
  numbers in the documentation (including `hfss_line2.py`, which is not in
  the repository).
- **Guard.**  `.gitignore` now ignores HFSS artefacts (`*.aedt`, `*.aedtz`,
  `*.aedtresults`, `*.aedtlock`, `*.h3d`, `*.hfss`, `validation/gate7/hfss/`)
  so they stay local only if added later.
- **Status.**  HFSS-derived numbers in the documentation are provisional
  (license clarification pending), like the CST-derived numbers.

## 2026-12-14 - CST artifacts removed from the public repository (local only)

- **License clarification pending.**  The CST project files (`*.cst`), CST
  result CSVs and CST Python scripts (which import `cst.interface` /
  `cst.results`) under `validation/gate7/cst/` were removed from version
  control and from the public GitHub history; they remain on the local
  disk only and are ignored by `.gitignore`.  The openEMS files in that
  directory (`openems_lfl_h1262.csv`, `scripts/lfl_strip2msl_h1262.m`)
  stay in the repository.
- **Unchanged:** no solver or test code reads CST data; `src/mom2d/` and
  `tests/` remain CST-free.  CST-derived numbers in the documentation are
  provisional until the license question is answered.

## 2026-12-14 - Test 1 vs Test 2: the core is sound, the meshed ground is guilty

- **Test 2** (`tools/check_stripline_pec.py`): the same stripline between two
  **analytic PEC planes** (`top="pec"`, `bottom="pec"`), strip inside the
  dielectric, fed by a series gap, propagation constant from the current
  profile: `eps_eff` = **3.6687 / 3.6686 / 3.6685** at 1/2/3 GHz = +0.24 %
  against exactly 3.66, flat in frequency.  **The core (layered Green,
  rooftops, quadrature, FFT operator) is sound.**
- **Test 1** (`tools/check_stripline_mode.py`): the same strip with the
  **meshed** top ground (layer 1 + stitches), long line: 4.61 / 4.83 / 6.63
  (+26 / +32 / +81 %), growing with frequency.
- **Conclusion** (the branch the review predicted): the error is in the
  **meshed ground**, not in the core.  Next are Test 3 (plane-spacing/cell
  ratio, quadrature 6-8) and Test 4 (static C against the 2D cross-section) to
  separate quadrature from the coupling term.
- **Guard adjusted.**  `require_physical_eps_eff` now allows 2 % slack by
  default: a *measurement* of an exact value lands a fraction of a percent
  above it (3.6687 against 3.66), which is discretisation, not physics.  The
  violations that exposed the broken extraction were 7-25 %.
- **New.**  `src/mom2d/eps_bounds.py`, `tools/check_stripline_mode.py` (Test 1),
  `tools/check_stripline_pec.py` (Test 2), `tests/test_eps_bounds.py`
  (5 pass, the stripline exact-answer gate is `xfail(strict=True)`).
- **Definitive two-length run still fails its gate:** stripline 3.9306 against
  3.660, microstrip 3.2637 — both void.

## 2026-12-14 - Withdrawal: the line extraction violates `eps_eff <= eps_r`

- **Hard bound.**  Every dielectric in the Gate 7 stack is `eps_r = 3.66` with
  air above, so a quasi-TEM mode cannot exceed `eps_eff = 3.66`.  The
  two-length fixture returned **3.93-4.33 (stripline)** and **3.55-3.83
  (microstrip)**.  The stripline is fully embedded and must return **exactly
  3.66**, so the method itself is miscalibrated: about **+3.6 % in phase** (a
  third of a degree over 4 mm at 1 GHz), which `eps ~ beta^2` turns into
  **+7.4 %**.
- **Withdrawn.**  Every `eps_eff` from that fixture, and with it: "the line is
  22-28 % too dense", "the meshed ground does not screen" (that mechanism
  would *lower* `eps_eff`, not raise it), and "refinement makes it worse".
  The statements "MoM 52.95 / 3.66 matches the reference" and "next: the
  via-to-strip contact model / charge-neutral corner basis" are withdrawn from
  `SUMMARY.md`, ADR 0015 and README.
- **What the physics says instead.**  From the fixture ratios (+24 %
  `eps_eff`, +6.8 % `Z0`) with `eps ~ L C` and `Z0 ~ sqrt(L/C)`:
  **L/length +18.9 %, C/length +4.3 %** — too much series inductance, pointing
  at the magnetic (vector-potential) coupling between trace and meshed ground.
- **Not affected:** the openEMS reference line (2.896), CST port mode
  (2.8498 / 52.90 ohm), the transition S-parameters, FFT against dense
  (1e-15), and the conditional junction gap (0.68-0.70 nH shared assumption,
  ~0.49 nH per model, i.e. +-0.2 nH).
- **Next, nothing else first:** a direct propagation measurement on a long
  stripline (bottom analytic PEC, top meshed ground) without pads and without
  the two-length method; it must return **exactly 3.66** before any microstrip
  claim.  Source: `docs/Gate7_Befundpruefung_2026-12-14.odt`.
- **The definitive two-length run still fails the gate.**  Patches 13/17 mm,
  lines 12/16 mm, order 5: microstrip 3.2637, **stripline 3.9306** against the
  required 3.660.  A fully embedded stripline cannot be denser than 3.66, so
  the extraction is still miscalibrated and the microstrip number is void too.
  The direct current-profile measurement (Test 1) gives 4.56 at ncell 40 and
  fails the same gate.  `validation/gate7/line_definitive.csv`.
- **Data hygiene.**  `validation/gate7/ground_size.csv` mixes schemas: the
  first three data rows have 7 fields, the rest 9 (the `cell_mm`/`ny` columns
  were added mid-file).  The stripline rows also carry the *microstrip*
  reference 2.896.  Read it per column name, not by position.

## 2026-12-14 - Fixture defects: the `eps_eff` table is provisional

- **`QuadratureConfig.order` defaults to 5, not 2.**  The `order=2` runs were a
  *downgrade* of the kernel tables, not the default; `eps_eff = 1.42` from that
  run is an abort signal, not a result.  Worse, it exposed an undocumented
  inconsistency: the FFT tables ran at order 5 while the dense blocks (cross,
  vertical, terminal strip) ran at order 2.  `fft_solver(..., cfg=...)` now
  threads the rule through to `build_tables`.
- **The two-length fixture varied two things at once.**  `ncell` sets *both*
  the line length and the ground-patch length, so "4 mm against 8 mm line" was
  "5 mm patch + 4 mm line against 9 mm patch + 8 mm line".  The cell
  refinement compared margin 40 at 0.125 mm (5 mm patch) with margin 40 at
  0.25 mm (10 mm patch) — again two variables.
- **Fix.**  `line_with_local_pads(..., total_cells=36)` keeps the patch at
  9 mm for both line lengths.  The re-measurement is running.
- **Consequence.**  With the patch fixed at 9 mm the microstrip gives
  **`eps_eff = 3.714` at 1 GHz — +28 %**, *higher* than the confounded 3.545:
  the confound was biasing it downwards.  The order sweep (2/3/4/5 →
  1.42/3.15/3.44/~3.55) shows the quadrature saturates, so `order = 2` was the
  only bad setting and the default 5 is adequate.  **The error is real, it is
  not quadrature, and it is not the patch size alone.**  Remaining caveat: the
  fixed-patch design moves the pads relative to the patch edge; a definitive
  run needs both patches beyond the saturation range (13 and 17 mm).

## 2026-12-14 - CST port mode: microstrip `eps_eff` 2.8498, the MoM 3.545

- **Cross-section, not box.**  A cross-section has no box length to argue
  about, so it settles the line question on its own.  CST 2021.5 port mode on
  the Gate 7 microstrip (20 mm line, 0.5 mm strip, 0.254 mm substrate, PEC
  bottom and side walls at ±3 mm) gives **`eps_eff = 2.8498`**,
  **`Z0 = 52.90 Ω`**, wave impedance 233.27 Ω at 5.5 GHz
  (`validation/gate7/cst/projects/microstrip_line.cst`,
  `validation/gate7/cst/microstrip_mode.csv`).
- **Three references agree.**  openEMS's own reference line implies 2.896; CST
  gives 2.850.  The MoM gives **3.545** at a converged patch (+24 %) and Z0
  56.44 Ω (+6.8 %).
- **Consequence.**  The line error is a **MoM error, not a geometry question** —
  the box argument does not reach it.  HFSS is therefore not needed for this
  question; its remaining unique role is the *open-boundary* variant
  (radiation boundary instead of PEC walls), which is the reviewer's finding 2.
- **New script.**  `validation/gate7/cst/scripts/build_microstrip_line.py`.

## 2026-12-14 - Step 4: the junction gap is 0.3-0.7 nH, not identifiable yet

- **Three line assumptions, 5 GHz** (`tools/compare_gate7_deembed.py
  --sl-eps ... --msl-eps ...`):

  | assumption | CST junction L | MoM junction L | gap |
  |---|---:|---:|---:|
  | nominal 3.66 / 2.94 | 0.319 nH | 1.000 nH | **0.68 nH** |
  | converged 3.93 / 3.55 | 0.114 | 0.812 | **0.70 nH** |
  | "measured" 4.00 / 4.29 | −0.061 | 0.616 | **0.68 nH** |

- **Shared assumption cancels.**  Applying the same line numbers to both
  solvers leaves the gap at 0.68-0.70 nH, so the MoM-vs-CST difference is not
  an artefact of the chosen de-embedding.
- **Per-model correction changes it.**  With CST on its own (nominal) line and
  the MoM on its measured one, the MoM junction falls from 1.00 to 0.81 nH and
  the gap becomes **~0.49 nH**.  Over defensible assumptions the spread is
  **0.3-0.7 nH**; CST's own junction swings from +0.32 to −0.06 nH.
- **Consequence.**  The absolute junction reactance is not identifiable while
  the line is 22 % wrong.  The line has to be fixed first; the junction
  question is answerable only afterwards.  The MoM-vs-CST gap is real but known
  to ±0.2 nH.
- **Measured line data** (`validation/gate7/ground_size.csv`, margin 40):
  msl 3.545 / 3.560 / 3.575 at 1/2/3 GHz, **4.287 at 5 GHz** — the 5 GHz jump
  is the finite patch resonating, not dispersion.  Stripline 3.929 / 3.968 /
  3.996 at 1/2/3 GHz.

## 2026-12-14 - The Gate 7 line is 22-32 % too dense and does not converge

- **Reference anchor.**  The openEMS reference line itself implies
  `eps_eff = 2.896` (`validation/reference/ems_msl.csv`, phase slope over
  20 mm, `|S21| = 0.99825`), so the target is not a formula estimate.
- **The model line, two-length method at 1 GHz:** ground patch ±3 mm
  **3.834** (+32 %), ±5 mm 3.584 (+24 %), ±7 mm **3.530** (+22 %), ±9 mm
  3.535, ±10 mm 3.545.  The patch explains a third of the error and saturates.
- **Refinement makes it worse.**  At the same 5 mm patch, a 0.125 mm cell with
  4 rows raises `eps_eff` from 3.584 to **3.835**.  A discretisation error
  would fall.  Tight stitching also fails (4 → 2: 3.584 → 3.619 at 1 GHz,
  3.770 → 3.937 at 5 GHz).
- **Conclusion.**  The residual **+22 % is a modelling error of the meshed
  ground**: a rooftop current sheet with edge vias does not screen the
  1.024 mm of dielectric below it like a PEC plane.  The published Gate 7 model
  (margin 12) therefore runs on a line with **+32 %** in `eps_eff`, and part of
  the "-0.68 nH junction" is line leakage carried into the junction by
  construction.
- **Tools.**  `tools/check_ground_size_convergence.py` (appends every row to
  `validation/gate7/ground_size.csv`, so a killed process leaves the finished
  rows) and `tools/check_meshed_ground_effect.py`.

## 2026-12-14 - FFT and dense agree to 1e-15; the 20 % from ADR 0015 is withdrawn

- **Measured, not argued.**  On the pad fixture (a line over a finite meshed
  ground, pad vias) FFT and dense agree to **1.4e-12** at 262 unknowns and
  **8.3e-13** at 1070 (Gate 7 extent).  On the **actual transition** — antipad,
  signal via, stitching vias, both strips — scaled to 4/6/8 cells per side
  (139/231/323 unknowns): **1.5e-15 / 3.1e-15 / 9.9e-15** with full-width
  ports and **1.7e-13 / 4.3e-15 / 1.2e-14** with the local pads.
- **The ADR 0015 sentence is withdrawn.**  "The multi-plane transition differs
  by ~20 % between the two horizontal operators, so the FFT number is the
  production one" does not reproduce in the current code.  Either the
  2026-11-08 multi-plane rework removed it, or the original pair was not
  like-for-like: the dense "probe" used full-width ports with a non-passive
  sigma 1.018 while the FFT job used the local pads.  Dense stays unrunnable at
  full size (O(N³)) — a cost argument, not a correctness one.
- **Code.**  `transition_ground_plane` now accepts `horizontal="dense"` with
  the local-pad ports (the old guard refused it), which is what made the
  like-for-like test possible.
- **New tool.**  `tools/check_fft_dense_transition.py` sweeps the scaled
  transition over both port kinds.
- **Consequence for the external review:** step 1 is closed; steps 2-4 (meshed
  ground, CST with MoM boundaries, de-embedding with measured line data) are
  the live ones.

## 2026-12-13 - Corner charge measured, then excluded: x2.73 charge, worse S11

- **The corner charge is real and quantified.**  `tools/check_corner_charge.py`
  reads the divergences of the merged junction column: the horizontal ramp
  gives −4000/+4000 1/m and the vertical end ramp −2611/+2611 1/m — the **same
  sign**, so the sum is ∓6611 1/m and the corner charge energy is **×2.73** of
  a bare ramp.  The discrete current is not solenoidal at the strip/via
  corner.
- **It is not the Gate 7 cause.**  Flipping the relative sign
  (`vertical.Z_SEGMENT_SIGN = -1`) neutralises the corner (×0.12) and the
  transition gets **worse**: **0.4189 / 0.8981** at 5 GHz against
  0.3414 / 0.9327.  Reverted to `+1`; the switch stays for repeatability.
- **Area contact also negative.**  Welding the via onto the terminal ramp *and*
  the adjacent full rooftop (a Kirchhoff node over the half cell the via
  covers, `--area-contact`) gives **0.3787 / 0.9160**.
- **Net position.**  Side wall, grid, antipad, barrel, vertical segmentation,
  strip overlap, half-ramp split, contact area and corner charge have all been
  measured and none closes the gap.  The baseline 0.3414/0.9327 is a local
  optimum.  The CST full transition (1-6 GHz inside the gate) shows the
  reference is achievable; the junction de-embedding fixes the target at
  **−0.68 nH and −0.81 pF**.

## 2026-12-13 - Junction de-embedding: CST 0.32 nH vs MoM 1.00 nH

- **Junction de-embedding.**  Removing the same 5+5 mm lines from the CST and
  MoM S-matrices (`tools/compare_gate7_deembed.py`) isolates the junction:
  CST `Zs = 0.66 + 31.4j ohm` (**L = 0.32 nH**, shunt **C = −0.25 pF**);
  MoM `L = 1.00 nH`, shunt **C = +0.56 pF**.  The physical junction is
  inductive with *less* shunt capacitance than a straight line (the antipad
  removes ground), so the MoM has +0.68 nH and +0.81 pF at once — a
  slow-wave junction, not a wrong barrel.
- **The pad is excluded.**  The pad fixture on a straight stripline gives
  `|S11| = 0.0045` at 1 GHz and **`0.0246` at 5 GHz** — the whole pad, same
  geometry as the transition, on a matched line.  Against 0.3414 that is at
  most ~7 % of the amplitude.  (The microstrip fixture's 0.1682 is a `Z0`
  mismatch against the 50 ohm reference.)  The +0.68 nH / +0.81 pF therefore
  sits in the **junction model itself**, not in the launch.
- **Pad de-embedding is ill-posed with two lengths.**  A shunt pad makes
  `C_fix` small, so `sqrt(B_fix/C_fix)` returns 63/82 ohm against 52/56 and
  the pad solve has residual 0.84.  Those numbers are void; a
  Thru/Reflect/Line set would be needed if the pad were ever the suspect.
- **New tool.**  `tools/deembed_gate7_port.py` sets up that
  characterisation (two fixture lengths -> pad-free `gamma`, symmetric pad
  ABCD from `T_fix = T_pad T_line T_pad`) as the scaffold for the TRL set.
- **Two-length line audit.**  The pad fixture at 4 and 8 mm gives the model's
  own `eps_eff`: stripline 4.01 / 4.07 / 4.13 / 4.33 and microstrip 3.83 /
  3.86 / 3.88 / 4.33 at 1/2/3/5 GHz, against 3.660 / ~2.94 physical.  The
  lines are 2-10 % slow with a frequency-rising `eps_eff`, which is the finite
  edge-stitched middle-ground patch acting as part of the return path, not
  dielectric dispersion.  At 5 GHz that is ~5 deg of the 44 deg phase gap.
- **New tool.**  `tools/deembed_gate7_port.py` sets up that
  characterisation (two fixture lengths -> pad-free `gamma`, symmetric pad
  ABCD from `T_fix = T_pad T_line T_pad`) as the scaffold for the TRL set.

## 2026-12-13 - CST full transition passes 1-6 GHz; the MoM junction is the blocker

- **CST full transition.**  The CST line tools were extended to the full
  5 mm stripline + via + 5 mm microstrip (discrete ports at ±5 mm, 10 um
  middle ground, PEC side walls at ±3 mm).  Against
  `ems_strip2msl_5mm.csv`: `|S11| = 0.0226 / 0.0411 / 0.0525 / 0.0546 /
  0.1600` and `|S21| = 0.9998 / 0.9992 / 0.9987 / 0.9990 / 0.9889` at
  1/2/3/5/10 GHz.  Ports are 50 ohm; the reference is 52.03 ohm
  line-referenced, so the ~0.02 S11 offset is inside the gate.  The magnitude
  gate passes at **1-6 GHz**; only 8/10 GHz S11 fails.  The 1 um-ground control passes 1-6 too but is worse at 8/10,
  so the 10 GHz point is not converged.
- **The reference is physically achievable.**  The CST 5 GHz `|S11| = 0.0546`
  vs the reference 0.0222 is inside the 0.05 gate; the MoM's 0.3414 is not.
  The 2-10 GHz MoM failure is therefore the **via/junction model**, not the
  reference or the line.
- **MoM return-path experiments at 5 GHz.**  margin 8 / 12 / 16 / 20 gives
  0.4287 / 0.3414 / 0.3239 / 0.3220; surface stitch step 2 gives 0.5523;
  four-filament volume via 0.3248; node weld 0.7485; one-cell strip overlap
  0.7519 (two-rooftop) / 0.7433 (shared-edge interior), and the split-edge
  half-ramp variant also 0.7433.  The half-ramp difference is a charge mode
  the EFIE penalizes, so the rooftop topology still cannot represent the
  two-sided via connection.  Denser stitching is also *worse* (step 2/3 ->
  0.3819/0.3599), a 0.125 mm grid gives only 0.3213, and the **vertical
  discretisation is decisive**: `nseg = 2/3/4/6` gives
  **0.3414/0.3952/0.4105/0.4504**.  `nseg = 2` has no node in the
  middle-ground plane yet is the best value; a resolution error would improve
  with `nseg`, so the model **systematically over-inducts** — the return path
  is too weak.  An **area contact** (via welded onto the terminal ramp *and*
  the adjacent full rooftop) gives **0.3787**, also worse.  With every
  geometric degree of freedom now measured, the corner basis was tested next
  and also excluded (see the entry above): neutralising the corner charge
  (×2.73 -> ×0.12) gives 0.4189/0.8981, worse.  See the junction de-embedding
  and pad measurement in the entry above.
- **Artifacts.**  `validation/gate7/cst/transition_10um.csv`,
  `transition_1um.csv`, `transition_wg_ports.csv`, the projects and the
  build/solve/export scripts.

## 2026-12-13 - CST 2021 resolves the two stripline cross-sections

- **Two cross-sections, two modes.**  CST 2021.5 (20 mm line, waveguide
  ports, 0.5-10 GHz): the symmetric stack (grounds at +-0.512 mm, no air gap)
  is **52.28 ohm / 3.660**; the like-for-like stack with a 0.750 mm air gap
  below the substrate (bottom PEC at -1.262 mm) is **64.66 ohm / 3.346**.
- **The published Gate 7 reference is the symmetric one.**  The tutorial
  `StripLine2MSL.m` has no air gap: its zmin PEC is at -0.512 mm, and the
  port height 512 matches the line.  Its port mode 52.03/3.66 is correct, and
  the MoM line 52.95/3.66 matches it.  The 0.750 mm air gap belongs to the
  separate **like-for-like** model `lfl_strip2msl.m`, whose port height 512
  launches the symmetric mode while its line is the air-gap mode; that is why
  `ems_strip2msl_lfl_coarse_UNUSABLE.csv` is marked unusable.
- **Sonnet 63.56/3.368 and CST 64.66/3.346 are the air-gap line**, not the
  tutorial reference.  They confirm the lfl model's line mode; they do not
  change the Gate 7 comparison.  The HFSS 20 mm line (`hfss_line2.py`) also
  includes the AirGap box; its +100 deg at 10 GHz is the air-gap phase (-439
  deg, wrap -79 deg) after a 180 deg port-polarity flip, not the symmetric
  3.66 mode.  The earlier "HFSS confirms symmetric 3.66" reading is withdrawn.
- **Gate 7 consequence.**  The Gate 7 pair is like-for-like on the line
  (symmetric 52/3.66).  The 0.5-0.9 nH AP 1 series L remains the
  **via/return**, and the 2-10 GHz failure is still the junction/return path.
  The lfl air-gap model should not be mixed into the Gate 7 table.
- **lfl port height control.**  Rerunning the lfl model with
  `AddStripLinePort(height=1262 um)` in openEMS is nearly totally reflecting
  (`|S11| = 0.991`, `|S21| = 0.318` at 1 GHz; 0.992 / 0.322 at 5 GHz):
  `height` alone does not make the port layered, so a layered port or a
  different excitation is needed for the air-gap model.
- **Artifacts.**  S-parameters, `port_modes.csv`, four CST projects and the
  build scripts are under `validation/gate7/cst/`.

## 2026-12-13 - Gate 7 reference audit: the openEMS planes are at 10 mm, not 5 mm

> **Correction (see the CST entry above):** the published tutorial
> `StripLine2MSL.m` has **no air gap** (zmin PEC at -0.512 mm); the 0.750 mm
> air gap belongs to the separate like-for-like model `lfl_strip2msl.m`.
> The 63.56/3.368 result is the lfl air-gap line, not a middle-to-bottom mode;
> the HFSS `hfss_line2.py` line also includes the air gap.

- **`MeasPlaneShift` is measured from the port `start`**, not from the
  transition: `measplanepos = start + direction * MeasPlaneShift`.  The
  published `StripLine2MSL.m` has 15 mm lines and `MeasPlaneShift = 5000` um,
  so the original `validation/reference/ems_strip2msl.csv` has its planes at
  **±10 mm**.  The README's "5 mm from the transition" was a mislabel.
- **New 5 mm reference.**  Re-ran the script with `meas_shift = 10000` um;
  saved as `validation/reference/ems_strip2msl_5mm.csv`.  At 1 GHz it gives
  `|S11| = 0.0171`, `arg S21 = -22.7°`; the 10 mm reference is 0.0162 /
  -45.1°.  The 5 mm model is -28.8°, so the 5 mm reference is the correct
  counterpart (the old 10 mm table was the wrong plane).
- **Gate 7 table with the 5 mm reference:** 1 GHz `dS11 = 0.0112` (PASS),
  `dS21 = 0.002 dB`; 2 GHz 0.0598 / -0.025; 3 GHz 0.1253 / -0.092; 5 GHz
  **0.3192 / -0.609**; 10 GHz 0.8534 / -10.015.  The 1 GHz pass remains; 2-10
  GHz still fail.
- **Phase diagnosis.**  The 5 mm model minus reference phase is -6.1° at
  1 GHz, -12.8° at 2 GHz, -20.3° at 3 GHz and -44.2° at 5 GHz; the error grows
  with frequency, so it is the stripline/port/transition, not a fixed via
  delay.  A **20 mm** plain-microstrip model matches `ems_msl.csv` to 0.2° at
  1 GHz, 0.5° at 2 GHz and 3.5° at 5 GHz; the earlier 15 mm comparison was a
  plane-length artifact, and the microstrip kernel is sound.
- **Stack discrepancy.**  The **like-for-like** model `lfl_strip2msl.m` has a
  **0.750 mm air gap** below the stripline substrate (substrate box
  -0.512..0.766 mm, bottom PEC at -1.262 mm); the published tutorial
  `StripLine2MSL.m` has no air gap (zmin PEC at -0.512 mm).  The MoM model uses
  a homogeneous 1.278 mm layer with the PEC 0.512 mm below the stripline.  Adding the air gap as a second layer raises
  `NotImplementedError: a vertical node must lie in layer 0` for the stitching
  vias; a multi-layer vertical kernel (or an equivalent de-embedding) is
  required.  The 10 mm model at 3/5 GHz is 0.819 / 0.545 and 0.814 / 0.578,
  confirming that the propagation error accumulates.
- **Reference convergence.**  A 125 um mesh (3.18 M cells, 473 s) against the
  250 um reference changes `|S11|` by at most 0.025 (10 GHz), `|S21|` by at
  most 0.013 dB and the phase by at most 5.44°; the reference is converged at
  the 0.05 tolerance.  The fine CSV is
  `validation/reference/ems_strip2msl_5mm_fine.csv` (10 GHz `|S21| = 1.0037`).
- **Sonnet Lite / HFSS line cross-check.**  `em.exe` on the 3-layer stack
  gives 51.95 ohm / eps_eff 3.659 for the symmetric 0.512/0.512 model and
  **63.56 ohm / 3.368** for the 0.512/0.512 + 0.750 air stack.  The symmetric
  result matches the MoM line data (52.96 ohm / 3.66) to 2 %.  The key is the
  **mode identification:** the published tutorial has no air gap (zmin PEC at
  -0.512 mm), its port reports `ZL = 52.03`, and the port and line are both the
  symmetric 3.66 mode.  The 63.56-ohm result is the **lfl air-gap line**, not a
  middle-to-bottom mode and not the mode the published port launches.  The MoM
  line is therefore the right one for Gate 7; the 0.5-0.9 nH AP 1 series L is
  the **via/port**, not a line mismatch.  A 20 mm HFSS driven-modal waveport
  line (`hfss_line2.py`, with the AirGap box) solves to S11 = 0.07 / S21 = 1.00
  at 10 GHz, phase +100 deg; that is the air-gap line phase (-439 deg, wrap
  -79 deg) after a 180 deg port-polarity flip, not the symmetric 3.66 mode.
  The CSV `uf` S11 is line-referenced at 52.03, not 50; the magnitude table
  needs one common reference.  Projects/logs: `validation/gate7/sonnet/`,
  `validation/gate7/cst/`.
- **Port-problem document.**  `docs/openEMS_Port_Problem.odt` explains the
  `AddStripLinePort` height/`ZL`/`ZL_ref` issue, the `MeasPlaneShift` plane
  semantics, the 10-vs-5-mm phase evidence, the Sonnet/HFSS mode
  identification, and the questions for the openEMS community; it includes the
  exact diagnostic patch and the 1 GHz output.
- **Pad fixture.**  A straight line with a local pad at each end
  (`src/mom2d/pad_fixture.py`, `tools/check_pad_fixture.py`) gives a **shunt
  capacitance of 0.105-0.119 pF** from 1 to 5 GHz for both stripline and
  microstrip, with a 1-2 % Y-consistency check.  At 5 GHz that is only
  j3.6 mS.  The AP 1 0.5-0.9 nH is therefore the **via/junction/return path**,
  not the local pad; TRL de-embedding would remove only ~0.11 pF and is not
  the main fix.
- **Via barrel vs return.**  The field-based constant-current via impedance
  `Z_via = 1^T Z_vv 1` gives **L = 0.134 / 0.138 / 0.110 nH** at 1/5/10 GHz.
  The via barrel is only ~0.13 nH; the AP 1 0.5-0.9 nH is 4-7x larger, so the
  excess is the **return/junction loop** (middle ground, antipad,
  stitching/side wall).  openEMS uses continuous PEC side walls (`BC y=PEC`);
  the MoM model approximates them with discrete edge stitching.  This explains
  why the via-body and surface-via variants did not fix 5 GHz.
- **Next.**  The air-gap line is **not** the primary blocker: the openEMS
  port is the 52.03-ohm symmetric 3.66 mode and the MoM line matches it.  The
  next task is the **continuous side-wall/cavity return** (openEMS `BC y=PEC`);
  the via barrel is only 0.13 nH and the pad 0.11 pF, so a barrel or TRL variant
  is not the main fix.  Then a fresh AP 1 and the Gate 7 table.  The air-gap
  kernel remains a separate geometry check, not the main fix.

## 2026-12-13 - Gate 7 closing plan AP 0-AP 5: 1 GHz passes, 2-10 GHz open

- **AP 0.**  Unified 5 mm table (`tools/check_gate7_5mm.py`, local ground pads
  on both ports, 2133 unknowns, FFT matvec + direct LU, residuals 1e-14): 1 GHz
  **0.0283 / 0.9996** (PASS); 2 GHz 0.0755 / 0.9969; 3 GHz 0.1410 / 0.9893;
  5 GHz **0.3414 / 0.9327**; 10 GHz 0.9110 / 0.3164.  The 5 GHz baseline is
  reproduced; the local pads move 2 GHz from the old full-width 0.052 to
  0.076, so only 1 GHz passes.  Control points: 4 GHz 0.2227 / 0.9728,
  6 GHz 0.6610 / 0.7348, 8 GHz 0.7473 / 0.6608 (no narrow dip).  Y matrices
  in `validation/gate7/`.
- **AP 1.**  De-embedding the 5 mm lines against the **5 mm reference** gives
  `dL = +0.51 ... +0.92 nH` and `dC = -0.33 ... +0.16 pF`: the model has **too
  much series inductance**, not too little shunt capacitance.  The old
  10 mm-reference fit (`dC = -0.78 ... -0.91 pF`) was an artifact of the wrong
  plane; the AP 3 surface-charge route was aimed at the wrong element.
  Pi-fit residual 6-18 mU.  The 0.5 nH at 1 GHz is ~3.6° of phase, the 0.9 nH
  at 5 GHz ~32°, consistent with the measured phase error.
- **AP 2.**  0.125 mm cells at 3 GHz give **0.2048 / 0.9783** against
  0.1410 / 0.9893 at 0.25 mm: no fine-grid gain; 0.25 mm stays.
- **AP 3a/3b.**  Surface via `excess="axis"` 5 GHz 0.5717 / 0.8166; variable
  excess 0.2676 / 0.9576; `rho_cut = 0.5 mm` 0.5496 / 0.8315; attached-row
  hybrid (`--surface-hybrid`) **0.2318 / 0.9645** (best 5 GHz S11).  These
  variants were based on the old ΔC diagnosis; the corrected AP 1 fit says
  series inductance dominates, so they are historical probes, not the fix.
  The hybrid is inconsistent across the band: 1 / 2 / 3 / 10 GHz = 0.5481 /
  0.3001 / 0.1854 / 0.8463 (S21 0.8364 / 0.9539 / 0.9822 / 0.4438).  An axis
  surface background (0.5659), the hybrid plus the 1.13 nH junction return
  (0.2822) and denser ground stitching (0.5 mm -> 0.3819 / 0.9130; four local
  vias at ±1 mm -> 0.3584 / 0.9259 against 1 mm -> 0.3414 / 0.9327) are all
  worse; stitch step 1 collides on one rooftop.
- **AP 3c.**  The 6 mm isolated link must exceed 0.9 at 1/3/5 GHz.  Axis
  **0.731 / 0.984 / 0.992**; variable surface 0.092 / 0.302 / 0.558;
  `rho_cut` 0.650 / 0.971 / 0.993; full variable hybrid 0.093 / 0.302 / 0.572.
  The AP 3b one-row junction rule (single attached row -> full axis cross;
  two or more -> variable attached rows) gives **0.731 / 0.984 / 0.993**:
  **3/5 GHz pass, 1 GHz fails** on the series-via charge.  A 0.25 mm /
  two-row link at 1 GHz is 0.549, so the failure is not the 0.5 mm mesh.
  An axis surface background (0.5659 at 5 GHz) and the hybrid plus the 1.13 nH
  junction return (0.2822) are both worse.
- **AP 5.**  `via_link` fixed series `R + jwL` between the two strip junction
  nodes with current continuity (two internal ports, `s_matrix_y`).  At the
  via-line `L = 0.059 nH`: 1 / 2 / 3 / 4 / 5 / 6 / 8 / 10 GHz `|S11|` =
  0.0507 / 0.1012 / 0.1476 / 0.1764 / 0.4443 / 0.5601 / 0.4299 / 0.3022,
  `|S21|` = 0.9987 / 0.9948 / 0.9889 / 0.9831 / 0.8595 / 0.8147 / 0.8957 /
  0.9388.  Only 1 GHz passes; 5 GHz is worse than the thin wire.  Best fit
  `L = 2.0 nH` at 5 GHz is **0.1606 / 0.9518** but power 0.9317 (6.8 % loss);
  `L = 3.0 nH` is 0.2015 / 0.9451.  The lumped link is a **negative
  prototype**, not a Gate 7 model.
- **Junction return sweep.**  A calibrated shunt reactance at both junction
  nodes (negative C = equivalent local ground-return inductance): at 5 GHz,
  `C = -0.9 pF` (1.13 nH) gives **0.1633 / 0.9819** (power 0.9908);
  `-1.2 pF` 0.2011 / 0.9745; `-1.5 pF` 0.2279 / 0.9683; `+0.9 pF` is worse
  (0.4982 / 0.8560).  The ground-via +31.0 ohm at 5 GHz is 0.99 nH, the same
  order, but the best value is still 0.11 above the gate.
- **Tests.**  Full suite 693 tests in 25:40: 691 passed, 2 failed in
  `test_via_surface_job.py` because the attached-row hybrid was implicit.
  The hybrid is now an explicit `surface_hybrid` opt-in; the job file is
  **3/3 green** (279 s) and, with the 23 targeted tests, **26 passed** in
  330 s.  The other 690 tests were already green.
- **Status.**  Gate 7 is **open**.  The corrected AP 1 fit (5 mm reference)
  changes the diagnosis: the model has **0.5-0.9 nH too much series
  inductance**, not too little shunt capacitance; the AP 3 surface-charge
  variants were aimed at the wrong element.  The phase error grows from −6.1°
  at 1 GHz to −44.2° at 5 GHz, and the plain 20 mm microstrip matches the
  reference, so the remaining error is the stripline/via/port series path.
  **AP 3b is partially implemented:** the one-row junction rule passes the
  6 mm link at 3/5 GHz and keeps the 5 mm transition at 0.2318 / 0.9645 at
  5 GHz; the 1 GHz link (0.731) and the 2-10 GHz transition remain open.
  AP 5 is negative.  The next route is to reduce the via/return series
  inductance (solid/short via or a corrected via link) and to complete the
  Phase 2 geometry/port de-embedding; the air gap and the Sonnet/HFSS/CST
  cross-check are Phase 3.  Summary: `validation/gate7/SUMMARY.md`.

## 2026-12-12 - 5 mm reference planes: Gate 7 magnitude passes at 1-2 GHz

- **The openEMS CSV is de-embedded to the 5 mm planes**, so the like-for-like
  geometry is 5 mm of stripline + transition + 5 mm of microstrip, not the full
  15 + 15 mm lines.  The 5 mm model (20 + 20 cells, 0.25 mm, 2139 unknowns,
  146 s per point, FFT matvec + direct LU) gives:

  | f | model `|S11|` | openEMS `|S11|` | `|dS11|` | model `|S21|` | openEMS `|S21|` | `|dS21|` | Gate 7 |
  |---:|---:|---:|---:|---:|---:|---:|---|
  | 1 GHz | 0.0132 | 0.0162 | **0.0030** | 0.9999 | 0.9988 | **0.010 dB** | **PASS** |
  | 2 GHz | 0.0519 | 0.0129 | **0.0390** | 0.9984 | 0.9992 | **0.006 dB** | **PASS** |
  | 3 GHz | 0.1408 | 0.0113 | 0.1295 | 0.9893 | 0.9997 | -0.091 dB | FAIL S11 |
  | 5 GHz | 0.4488 | 0.0202 | 0.4287 | 0.8892 | 1.0000 | -1.020 dB | FAIL |
  | 10 GHz | 0.8464 | 0.0612 | 0.7852 | 0.4547 | 1.0017 | -6.86 dB | FAIL |

  Power is 0.9999 at 1 GHz.  The phase is documented separately (the magnitude
  is the Gate 7 criterion; the model's 1 GHz `arg S21 = -30.1 deg` against
  -45.1 deg includes the transition group delay).
- **The 30 mm full-line model's `|S11| = 0.102` is the line-end port plane, not
  the reference plane.**  Its Y renormalises to 0.087 at 52 ohm; the 5 mm model
  at the actual openEMS planes is 0.0132.  The 30 mm full-line number is a
  port-plane measurement, not a device reflection.
- **The plain line at 5 GHz also passes** with the calibrated modal port:
  `|S11| = 0.0199` vs 0.0299 and `|S21| = 0.9756` vs 0.9978 (-0.195 dB).  The
  port, load scaling and mesh are therefore sound; the 3-10 GHz transition is
  the via/antipad/return-current model, not the port.
- **Via/junction attempts in this turn:** the `via_weld="node"` cell-node
  variant (one-cell pad, via on the upper row) still measures open
  (`|S21| = 0.011` at 1-5 GHz), and the surface via remains a negative
  prototype here (0.795/0.606 at `nseg=2`).  The thin-wire edge via is the
  model used above; the high-frequency via/return is the next item.
- **Modal/matched-port attempts are not usable.**  The 5 mm line is too short
  for the two-plane stripline modal read: 1 GHz `S11 = 0.0654`,
  `S21 = 0.9983`, power 1.0009.  The 10 mm matched model (per-row load vias,
  stripline modal) gives 1 GHz `S11 = 0.0606`, `S21 = 0.9911` (power 0.9860)
  and 5 GHz `S11 = 0.7032`, `S21 = 0.3912` (power 0.6476); the 5 GHz result is
  non-passive.  The 5 mm full-width edge table is the Gate 7 result; the
  3-10 GHz via/return remains open.
- **The high-frequency reflection is mostly the port reference.**  The 5 mm
  **3-layer line without the via** at 5 GHz reads `S11 = 0.281` with the
  bottom-PEC line port, while the single-layer line on the same mesh is 0.072.
  A **local-ground gap port** (0.5 mm pad on the strip layer tied to the middle
  ground, driven differentially against the line) reduces it to **0.101**.
  The 5 mm transition's 0.449 is therefore roughly port (~0.18) + via (~0.17)
  + line Z0; a 0.5 mm edge fence does not move it (0.453 vs 0.449).  The
  library port gained `Port.negative_olds` (differential drive/vector) with a
  unit test.  **Integrating the pad into the transition's microstrip port**
  (`local_msl_port=True`) gives at 5 GHz `|S11| = 0.359`, `|S21| = 0.928`
  (power 0.9896) instead of 0.449 / 0.889.  The 5 mm **stripline alone** with
  the standard line port reads 0.133 at 5 GHz.  Adding the same pad to the
  stripline end (`local_sl_port=True`, via upwards to the middle plane) gives
  **`|S11| = 0.341`, `|S21| = 0.933`** (power 0.9864) with both local ports;
  the stripline pad alone contributes only ~0.018.  The remaining
  via/transition term is ~0.24.
- **The via body is a negative prototype at 5 GHz.**  Eight vertical
  filaments on the 0.25 mm via cylinder, each with its own current column and
  a shared strip node (`allow_shared_h`), give `|S11| = 0.622` (all filaments
  to both junction rows) / **0.806** (each filament to its nearest row)
  against **0.341** for the thin wire.  The assembler still enforces one
  vertical radius for the whole block.  A workaround with **all verticals at
  0.05 mm** and a separate **0.25 mm cylinder radius** (`via_body_radius_m`)
  gives **0.3975 / 0.9144**, still worse than 0.341 / 0.933.  The true
  per-element-radius assembly is now implemented: `assemble_block` groups the
  verticals by radius (0.05 mm filaments, 0.25 mm pads/stitches), builds
  `vv`/`cross` per group at the original indices and leaves the cross-group
  via-via coupling out as a block-diagonal approximation.  The true via body
  gives **0.3928 / 0.9118**, still slightly worse than **0.341 / 0.933** for
  the thin wire.  The via surface-current distribution is therefore **not**
  the 5 GHz bottleneck; the remaining ~0.24 is the ground return /
  antipad / junction.  **Antipad sweep** at 5 GHz: 0.4 / 0.8 / 1.0 mm give
  0.349 / 0.335 / 0.337 against 0.341 at the published 0.625 mm -- no lever.
  The **cell-node weld** with 2 cells of microstrip overlap before the via
  (the a3 geometry) is worse: 0.749 / 0.635.  The **thin-wire edge weld**
  remains the Gate 7 5 GHz model (0.341 / 0.933, openEMS 0.0202 / 1.0000);
  the 3-10 GHz junction/return is still open.

## 2026-12-12 - Calibrated ports: plain-line Gate 7 PASS, 30 mm transition at 1 GHz

- **The multi-row load sweep was mis-scaled.**  `matched_line_two_port` puts one
  resistor on every strip row, so the effective shunt load is `R_row / nrows`.
  `tools/check_msl_reference.py` swept `R_row` around `Z0`, not `nrows * Z0`,
  and a 2- or 4-row line then looked like a 100-170 ohm line whose reflection
  minimum was outside the sweep.  Scaling the sweep by `nrows` changes the
  answer completely.
- **Gate 5 Z0, 3-D line (0.5 mm on 0.254 mm RO4350B):** at 0.125 mm cells /
  4 rows the reflection minimum is `R_row = 215.83` ohm, i.e.
  **`Z0 = 53.96` ohm against Hammerstad 53.62 (+0.6 %)**, with
  `|S11| = 0.0082`, `|S21| = 1.0015`.  At 0.25 mm / 2 rows the line is
  56.44 ohm (+5.3 %), the same under-resolved transverse profile seen before.
- **Plain-line Gate 7 at 1 GHz: PASS.**  Against `ems_msl.csv`:
  `|S11| = 0.0082` vs 0.0299 (`|dS11| = 0.0217 < 0.05`),
  `|S21| = 1.0015` vs 1.0004 (`|dS21| = 0.010 dB < 0.5 dB`).  The calibrated
  port is a full-width drive plus a modal read at two planes and a matched
  per-row load; no Z0 is assumed.
- **30 mm openEMS transition, full-wave, 1 GHz:** the middle ground as an
  ordinary conductor with the antipad, a 6.5 mm ground (margin 12), 60 edge
  stitching vias, full-width gap ports.  6603 unknowns, 1333 s with the FFT
  matvec and one direct LU.
  `S11 = 0.0674 - 0.0770j` (`|S11| = 0.1023`),
  `S21 = 0.1330 - 0.9857j` (`|S21| = 0.9947`), power 0.9998.
  Against openEMS `|S11| = 0.0162`, `|S21| = 0.9988`:
  `|dS21| = 0.036 dB` **PASS**, `|dS11| = 0.086` **FAIL** (threshold 0.05).
  The S11 gap is the 0.25 mm / 2-row line (56.4 ohm, +5.3 %); the fine-mesh
  line is +0.6 %.  The phase is documented separately (`arg S21 = -82.3 deg`
  at the line-end ports vs -45.1 deg at the openEMS 5 mm reference planes).
- **Renormalised Y at 1 GHz:** the same solve gives `|S11| = 0.1023` at 50 ohm,
  **0.0872 at 52 ohm** (the minimum) and 0.1063 at 56.44 ohm;
  `|S21| = 0.9947 / 0.9961 / 0.9943`.  Even at the best reference the
  transition reflects 0.087, so the S11 rest is the via/junction, not only the
  line.  `tools/check_gate7_30mm.py` saves the 2x2 Y so this costs no re-solve.
- **The surface via is a negative prototype in the middle-ground topology.**
  `transition_ground_plane(surface_via=True)` gives `|S11| = 0.795`,
  `|S21| = 0.606` at `nseg=2` and 0.971 / 0.238 at `nseg=6`, against 0.102 /
  0.995 for the thin wire.  The a3 job's cell-node via merge is not the
  two-row node merge used here; the surface cross does not compose with it.
  The option stays off and the thin-wire 30 mm number is the one quoted.
- **Gate 4:** the via-weld transform is now a sparse selection matrix, so the
  FFT matvec at 5929 unknowns drops from **0.67 s to 0.018 s (37x)**.  The
  30 mm FFT-LU oracle runs in 17 min; restarted GMRES still stalls at 1e-4 on
  the same model and the multi-plane near preconditioner is still worse per
  iteration.  Gate 4 stays open; the direct FFT-LU is the accuracy path for
  the 30 mm comparison.
- **Code:** `matched_line_two_port(horizontal="fft")`,
  `transition_ground_plane(horizontal="fft", fft_direct=True)`, sparse
  `_merge_transform`, `tools/check_msl_reference.py --horizontal`,
  `tools/check_gate7_30mm.py`, `tools/check_gate7_transition.py`.

## 2026-12-12 - L1 fence: Gate 7 S21 reaches 0.95 at 1-3 GHz

- **0.25 mm Gate 7 geometry (a3) + static surface via + 0.5 mm L1 fence:**
  1 GHz `|S11| = 0.315`, `|S21| = 0.949`; 3 GHz 0.330 / **0.9435**;
  5 GHz 0.776 / 0.629; all passive (0.9983-1.0000), residuals ~1e-9,
  1669 unknowns, 180-300 s per point.
- The 1 and 3 GHz `|S21|` are -0.45 and -0.50 dB, at the Gate 7
  `|dS21| < 0.5 dB` threshold.  The remaining `|S11| = 0.31-0.33` is the
  line/port/junction mismatch, not the series via.
- **Fence is the lever:** 4 stitches 0.835, 1 mm pitch 0.871, 0.5 mm pitch
  **0.9435**; a closer fence (y = 2.25/3.75) is 0.9365; a 3 mm overlap is
  0.909.  The 5 GHz point (0.629, S11 0.776) is a fence/transition resonance
  and the next diagnostic.
- **30 mm reference geometry, 5 GHz: not usable yet.**  With the 0.5 mm fence
  and the surface via: 2363 unknowns, 1194 s, residual **2.2e-4**
  (unconverged), S11 0.998 / S21 0.037.  The 30 mm 0.25 mm job is beyond the
  current GMRES; the 12 mm a3 geometry is the converged Gate 7 proxy until the
  preconditioner (Gate 4) is in place.  The 12 mm 5 GHz 0.629 is a
  line-length/resonance effect, not a via result.
- **Gate 4 multi-plane near preconditioner:** implemented
  (`near_field_matrix(..., layer_z=...)`, `solver.preconditioner = "near"`,
  full `T^H D [[A_near, cross^T],[cross, vv]] D T`).  It is consistent (same
  S at 9.5e-10 on the 0.5 mm transition) but **worse per iteration**
  (268 -> 384), and the 30 mm 5 GHz residual at the 2000-iteration cap only
  improves 2.2e-4 -> 4.3e-5 in 1298 s.  The option stays off by default;
  Gate 4 remains open.

## 2026-12-11 - Static excess: the series via is solved

- **The high-frequency activity was the dynamic layered excess.**  Keeping the
  surface free-space kernel static but tabulating the via's layered excess at a
  quasi-static frequency (`solver.via_surface = {"excess": "axis",
  "excess_f_hz": 1e6}`) makes the model passive at 1-5 GHz.
- **6 mm link:** 3 GHz `|S11| = 0.179`, `|S21| = 0.984`, passivity 0.99985;
  5 GHz 0.116 / 0.992 / 0.99850.
- **3-level transition (FFT job):** 1 GHz 0.981 / 0.194 (pass 1.0),
  2 GHz 0.939 / 0.345 (0.99995), 3 GHz 0.887 / 0.461 (0.99974),
  5 GHz 0.641 / 0.764 (0.99477); residuals ~1e-9.
- **0.25 mm Gate 7 geometry (a3):** 1577 unknowns, 179 s per point, passive:
  1 GHz `|S11| = 0.626`, `|S21| = 0.780`; 3 GHz 0.550 / **0.835**;
  5 GHz 0.652 / 0.758; residuals ~1e-9.
- **The remaining reflection is the 3-layer junction**, not the via: the lines
  alone are 0.99, the link is 0.98, but the 0.25 mm transition is 0.76-0.84.
  A 0.5 mm overlap sweep confirms the stub is the lever (1 / 2 / 3 / 4 mm ->
  0.461 / 0.631 / 0.711 / 0.768 at 3 GHz).  The next diagnostic is the
  0.25 mm overlap/stub and the line-to-via taper.
- **API:** `apply_surface_via(..., excess_f_hz=...)`; the job report carries
  the option.

## 2026-12-11 - Surface cross: the series via transmits at 1 GHz

- **The via-to-strip charge cross was the lever.**  Averaging `Gq` over the
  via ring instead of evaluating it at the point `rho = a` (free-space
  elliptic `K(k)/(2 pi^2 eps R)` plus the layered excess at `max(rho, a)`)
  lifts the 6 mm link from `|S21| = 0.105` to **0.555** (cross only) and
  **0.591** (surface self + cross, sigma 1.016).
- **Full 3-level transition at 1 GHz:** `|S21| = 0.192-0.201` against 0.029
  for the thin wire, passivity 0.978, reciprocity 1e-16, sigma_max 1.018
  (within the 2 % gate).  This is the first model that turns the series via
  from a blocker into a transmitter.
- **High-frequency activity.**  The static free-space surface kernel paired
  with the dynamic layered excess is active above 2 GHz: 2 GHz `|S21| = 0.348`
  (sigma 1.071), 3 GHz 0.496 (1.160), 5 GHz 0.786 (1.133).  The dynamic ring
  correction `(exp(-j k R)-1)/(4 pi R)` matches the direct integral to 1e-15
  but raises the activity (link 0.662, sigma 1.169), so the next step is the
  consistent surface average of the layered excess.
- **Job integration.**  `solver.via_surface = {"excess": "axis",
  "dynamic": false}` calls `apply_surface_via` on the signal via's self and
  cross blocks, for both the dense and FFT paths.  The 6 mm link reproduces
  the dense answer in the FFT job (`|S21| = 0.5486`, passivity 0.99998,
  residual 3e-14).  The 3-level transition at 1 GHz gives
  `|S21| = 0.158` (passivity 0.999998, residual 1e-9, 27 s) on the production
  FFT path, against 0.0294 for the thin wire.
- **Tests:** 9 in `tests/test_via_surface.py`, including the dynamic
  correction, the general-ring reduction and the cross-kernel free-space
  limit; 2 job-level tests in `tests/test_via_surface_job.py` (surface link
  transmits and is passive; thin wire stays below 0.2).

## 2026-12-11 - Surface-via kernel: the body average is not the fix

- **New module `src/mom2d/via_surface.py`:** static azimuthal average of the
  free-space ring kernel (`K(m)/(4 pi^2 a sqrt(1+q^2))`) and the coaxial
  sleeve matrix with a log-subtracted `z, z'` quadrature.  Six tests in
  `tests/test_via_surface.py` pin the numeric elliptic integral, the
  `1/(4 pi d)` thin-wire limit, the logarithmic ring self-potential, the
  single-sleeve self term and the 3-element chain against the free-space
  thin-wire assembly (< 5 % at `a = 10 um`).
- **It does not fix the series link.**  At `a = 0.25 mm` the surface average
  *increases* the free-space self/mutual terms (self -5333j -> -6449j,
  mutual +1269j -> +2599j on the 0.51 mm chain).  Replacing the free-space
  part of the via block in the 6 mm link gives `|S21| = 0.081` against 0.105
  for the thin wire.  The layered excess is still at `rho = a`; averaging it
  is the next numerical step, but it is smooth and not expected to change
  the sign.
- **Conclusion:** the blocker is the junction/topology (series vs shunt
  charge), not the via body's azimuthal resolution.  ADR 0015 now records
  this and points at a junction/pad surface model or the constrained via link.
  A 3x3 via pad with antipads 0.75 / 1.0 / 1.25 / 1.5 mm gives
  `|S21| = 0.073 / 0.087 / 0.100 / 0.100`, so the pad is not the lever either.
- **0.25 mm openEMS reference geometry** (15 + 15 mm, 2 mm domain, 4 stitch
  vias, 5 GHz): 2127 unknowns, 429 s, `|S11| = 0.633`, `|S21| = 0.770`
  (-2.3 dB), phase -176.2 deg, residual 5.6e-4.  The reference is
  0.020 / 1.000 / +134.6 deg; finer raster helps the magnitude a little but
  not the transition.  Not a Gate 7 result.
- **Junction capacitance reference:** `tools/check_junction_capacitance.py`
  (axisymmetric BEM) gives 162 fF for the no-pad via, 240 / 408 / 651 fF for
  0.5 / 0.75 / 1.0 mm pads.  This confirms the solid via's antipad
  capacitance is a **shunt** (the thin-wire series value is ~42 fF), and
  explains why the 3x3 pad hurt.  The hybrid series-L + 0.16 pF shunt-C is
  the right circuit (0.26 at 1 GHz).
- **Planar contact resolution is not the lever.**  The 6 mm link at 0.1 mm
  (five cells across the 0.5 mm strip, 2652 unknowns, 628 s) gives
  `|S21| = 0.049`, against 0.045 at 0.25 mm.  The remaining gap is the series
  charge topology, not the mesh around the via.

## 2026-12-11 - Gate 5 Z0 re-measured; ADR 0015 for the series via

- **Gate 5 `Z0`.**  `tools/check_microstrip_z0.py` on the current code:
  0.4 mm / 1 cell across reads `Z0 = 98.65` vs Hammerstad 95.41 (+3.4 %),
  0.2 mm / 2 cells +3.3 %, and 0.1 mm / 4 cells **96.53 (+1.2 %)** in 161 s,
  with `C'` at 0.971 of Hammerstad.  The +1.2 % row is reproducible; only the
  coarse-mesh claim is retracted.  The residual is transverse resolution.
- **ADR 0015** records the negative local prototypes for the series via
  (loop column, shared node, series admittance at internal ports, augmented
  voltage constraint) and why the structure's empty loop space means the fix
  has to be a **global charge-neutral / tree-charge** formulation (or a
  constrained via link with an explicit label).  No antipad, stitching, raster
  or `nseg` change moves the 1 GHz transition above 0.15.

## 2026-12-11 - Series via: the 1 GHz blocker is the charge mode

- **Diagnosis of the job-level stripline -> microstrip transition.**  The
  three-copper-level job (L0 microstrip, L1 pour with an antipad, L2 stripline,
  one through-via) is passive and reciprocal but reflects at 1 GHz
  (`|S11| = 0.9996`, `|S21| = 0.0294`).  The same stack without the transition
  is healthy: a 6 mm microstrip gives `|S21| = 0.9971`, a 6 mm stripline
  `0.9989`.  The antipad radius (0.4 / 0.6 / 0.8 mm) and the L1 stitching
  (4 vs 12 vias) do not change the result; a bare two-layer via link and a via
  port driven into the L2 line are equally poor.  Even merging the two strip
  junction rooftops into one current unknown gives only 0.06-0.13, so the
  blocker is the series junction charge, not the hole or the via mesh.
- **Shunt via is fine at the same frequency.**  `check_ground_via.py` at
  1 GHz gives `X = +5.61 / +5.44 / +5.71 ohm` (antipad / solid / no pour) and
  the antipad moves it by 0.169 ohm; at 5 GHz the same gate is
  `+31.0 / +30.0 / +30.8 ohm` with a 1.016 ohm antipad effect.
- **Cause.**  The vertical EFIE charge block is singular on the charge-free
  mode (ADR 0008): a via between two strips looks like a ~0.1-0.2 pF series
  element below its self-resonance (~2.5-4 GHz), while a via to ground keeps
  the same capacitance in parallel with the short.  The transition transmits
  from 5 GHz (`|S21| = 0.75-0.79`).  A charge-coordinate rewrite
  (`I = D^T q`) gives 0.121 against 0.135, so this is the thin-wire model,
  not conditioning; 1-3 GHz needs a solid-conductor surface via or a
  constrained via link (ADR 0015).
- **Tool.**  `tools/check_series_via.py` reproduces the line-only references,
  the 1 and 5 GHz transition, and the antipad/stitching controls.

## 2026-12-11 - Curve fit for S-parameter loci

- **Results curve fit**: the Results tab fits every complex `Sij` over
  frequency instead of connecting the measured points with straight
  segments.  Four methods are selectable: **arc** (Smith-aware circular
  arcs, default), **pchip** (shape-preserving exact interpolation),
  **smooth** (spline with a percent RMS target) and **vector**
  (pole-residue vector fitting).  The arc method applies the Smith rule that
  three points define a circle: for each segment it fits the circle through
  the endpoints and the next point and takes the complementary arc that does
  not contain the third point.  That determines the direction and produces a
  full 360-degree transition where the locus changes direction; a direct
  straight segment is never produced (except as the numerical limit of a
  very large radius).  Dense sweeps (eight or more points) use a five-point
  local circle fit and the short arc, so one noisy sample cannot force a
  spurious full-circle loop; sparse data keeps the exact three-point rule.
  Local circles may have different radii and directions; this is the
  intended model for a locus that is not one global circle.  The
  vector-fit order is configurable through **poles** (`auto` or an integer).
  The fitted grid
  size (`201` default) and an optional extrapolation percentage are
  configurable.  The fit is drawn in the view in which `Fit` was pressed;
  original points stay as markers and marker readouts use fitted values while
  active.  `Save fit...` writes the dense grid as a Touchstone.  A separate
  **SC-fit** switch optionally exports a fit created in the Smith chart to
  the dB/linear plot and table; a dB-origin fit does not leak into the Smith
  chart.  Switching SC-fit off keeps raw magnitude data while Smith still
  shows its fit.
- **Marker values**: the marker table has a value column (`S11 dB` or
  `S11 |S|` depending on the view); the status line and the marker annotation
  show the same value, while the readout below the table lists every visible
  trace with dB, phase and reflection metrics.
- **Passivity**: for measured passive data the fitted matrices are projected
  onto the passive set (largest singular value at most one); the summary
  reports the number of projected grid points.  Active data is left
  unprojected and flagged.  Extrapolation remains a local continuation, not
  a physical prediction.
- **Why complex:** fitting real and imaginary parts together preserves the
  Smith-chart locus.  Smoothing magnitude and phase separately can bend the
  trajectory through the origin or across the chart; the complex fit follows
  the measured curve.
- **Results plot layout**: a **Reset plot** button restores the data
  x-limits and re-applies fixed subplot margins; switching to the Results
  tab, resizing the canvas and releasing an accidental sash drag also
  schedule a re-layout.  `tight_layout` was removed from the Results figure:
  it could collapse the axes when the canvas was hidden or very narrow.
  This prevents the axes from staying squeezed after results were rendered
  while the tab was hidden.
- **Smith-to-dB switch**: the dB/linear drawing now resets the axes aspect
  to `auto`.  The Smith chart's equal aspect previously persisted across
  `Axes.clear()`; with 0.4 GHz on x and 40 dB on y it collapsed the dB plot
  into a vertical strip.
- **Smith chart size**: the Smith view now uses the largest square that fits
  the canvas (396 px in the default window instead of 337 px) and puts the
  legend outside the unit circle, so no trace or grid label is covered.

## 2026-12-11 - Square ring resonator example

- **Example**: `examples/gui/solver_tests/ring_resonator.json` adds a
  two-port 50 ohm line with a 16 x 16 mm **square ring resonator**.  The
  ring is **not galvanically connected**; the only coupling is the 0.25 mm
  gap along one side.  On a 40 x 24 mm board with a 0.25 mm raster it shows
  a strong resonance at 3.0 GHz (`|S11| = 0.861`, `|S21| = 0.416`) while
  `|S21|` stays above 0.98 away from it (2.8-3.2 GHz, 5 points).  It has
  4 318 unknowns and runs in 52.3 s solver time (54.0 s wall including
  process start with 8 workers).  The reference Touchstone/report are
  stored beside the job and embedded as `results`; `make_examples.py`,
  `make_preview.py`, the solver-test README and `overview.png` include the
  new case.
- **Results plot**: sweeps with up to 25 points draw visible markers, and
  the frequency axis uses at most six ticks.  Narrow bands such as the
  2.8-3.2 GHz ring sweep no longer crowd their x labels or collapse into a
  single vertical line.

## 2026-12-10 - Smith chart and result markers

- **Smith chart**: the Results view adds a **Smith** mode next to dB/linear.
  It draws the reflection traces `Sii` in the normalized impedance plane with
  constant-resistance and constant-reactance grids, clipped to the unit
  circle; transmission traces are omitted, with all `Sii` shown when no
  reflection trace is selected.  The view mode is stored in the job's `gui`
  section.
- **Markers**: **Add marker** followed by a click snaps a marker to the
  nearest frequency point (nearest trace point in Smith view); **Peak** and
  **Min** place markers at the extremum of the first visible trace; markers
  can be selected, moved with Left/Right, deleted individually or cleared.
  The readout shows
  frequency, `|S|`, dB, phase and, for reflections, VSWR and input impedance.
  Markers are drawn in both magnitude and Smith views.
- **S-parameter selection and speed**: plotting fewer `Sij` does not save
  solver time because one driven port already yields a full S column.
  Reducing the number of driven ports saves linear solves only; measured
  shares are ~13 % of total runtime for the 0.05 mm two-port line, ~5 % at
  0.1 mm and <1 % for the small four-port example, where assembly dominates.
  This is documented in `docs/gui.md`; no solver option was added.

## 2026-12-10 - Layout editor, decluttered Grid & sweep, saved results

- **Layout switches**: the display switches now follow the active mesh mode.
  In triangle mode only **triangles** is active and it overlays the real mesh
  edges from the last Check; switching it on without a mesh runs Check once.
  In raster mode **solver grid** and, with a Gerber source, **real traces**
  are active; **subgrid view** is active only for `subgrid`/`auto` and now
  shows or hides the aggregate supports and the fine patch overlays together.
  Switches that cannot affect the mode are disabled instead of silently doing
  nothing.
- **Rectangle editor**: **Draw rectangle** adds grid-snapped rectangles by
  dragging in the Layout preview; **Add/Edit rectangle** offers exact
  coordinates.  Clicking selects a rectangle (red outline, synchronized with
  the rectangle table), double-click edits it, and **Delete** / **Delete
  selected** removes it.  Drawing works in raster and triangle mode.  Editing
  geometry, Gerber import/removal, extent changes and via edits invalidate the
  cached triangle preview.
- **Grid & sweep page**: split into **Grid**, **Sweep**, **Meshing** and
  **Solver** sub-tabs instead of one long page.
- **Saved results**: `Project.results` stores frequency, complex S, `Z0`,
  source name and the report, is written into the job JSON and restored into
  the Results tab when the job is opened.

## 2026-12-10 - Solver test projects, GUI fast defaults, report wording

- **Example projects**: `examples/gui/solver_tests/` adds seven GUI jobs with
  precomputed `.s2p`/`.report.json`: 50 ohm lines at 0.5 / 0.1 / 0.05 mm
  (smoke, direct LU, BTTB), a U-bend, a four-port coupled pair, an open-stub
  notch and a 5 GHz patch.  The README lists cells, ports, unknowns, measured
  wall times and the observed S features; `make_examples.py` regenerates the
  jobs.  `examples/gui/README.md` links the set.
- **GUI fast defaults**: `toeplitz=auto`, `toeplitz max=20000` and
  `terminal threads=8` are now the `Project.solver`/UI defaults.  A newly
  created 0.05 mm project therefore uses the BTTB path without touching the
  fields; saved jobs keep their explicit values.
- **Report wording**: the performance report is now titled
  "MoM-Performance: Analyse und Referenzvergleich".  It states explicitly that
  Sonnet/openEMS are external references for comparison, that no Sonnet clone
  is described, and that the improvements are not derived exclusively from
  Sonnet.  The measured comparisons remain.

## 2026-12-09 - Performance phases 0-2: benchmark, batch fill, adaptive sweep

- **Phase 0**: `tools/bench_mom.py` runs the line, notch, straight raster,
  straight triangle and coupled cases in-process with one worker and one BLAS
  thread, records build/assembly/FFT-table/solve/peak-RSS and writes
  `validation/perf_baseline.json`.  The 19-point line takes 64.8 s, the notch
  124.9 s; the per-frequency FFT table (1.66 s / 4.70 s) plus assembly dominates,
  not the LU.
- **Phase 1.1 blocked**: a 0.05 mm raster/FFT line point did not finish within
  30 minutes.  A 0.1 mm profile splits one point into 9.9 s assembly, 21.9 s
  `build_tables` and 99.8 s GMRES (559/574 iterations for the two ports), so
  the iterative solve is the first blocker for fine raster grids and the table
  build is the second.  A preconditioner (Gate 4) and a vectorised table are
  the prerequisites for 0.05 mm, not the matrix.  A tolerance sweep measured
  136.3 s at 1e-9, 105.3 s at 1e-7, 65.9 s at 1e-6 and 60.3 s at 1e-5; the
  1e-6 run differs from 1e-9 by `max |dS| = 1.6e-7`.  The default stays 1e-9
  until the acceptance gates are repeated at 1e-6; `--solver-tol 1e-6` applies
  the measured fast setting without editing the job.  Raw profiles:
  `validation/perf_0p1mm.json`, `validation/perf_tol_sweep.json`.
- **Phase 1.2**: triangle meshes are cached by a hash of copper, ports and
  mesher controls across frequencies (`mesh_cached=True`).  In the measured
  case the mesh costs 5.4 ms of 5.5 s assembly, so the cache is correct but not
  a meaningful speedup; the frequency-dependent Green/FFT table is the cost.
- **Phase 1.3**: `_moments_far_batch` / `_moments_near_cross_batch` return an
  array-backed `_MomentsBatch`, and `_scatter_pair_chunk` groups duplicate
  indices with a stable sort plus `np.add.reduceat` instead of `np.add.at`.
  At N=1480 the triangle fill falls from 20.68 s to 17.66 s (1.17x), with
  `max |dZ| = 1.8e-12`.  The P1 target (N=4002 <= 100 s) is not met; the kernel
  quadrature, not the scatter, dominates the fill.
- **Direct Toeplitz fill**: `fft.toeplitz_matrix` fills the dense single-plane
  horizontal block offset-by-offset from the existing kernel tables;
  `fft_ports.toeplitz_block` adds the terminal/cross/vertical blocks and lets
  `s_matrix` use one dense LU.  At 0.1 mm (N=2255) it matches the FFT matvec to
  2e-18 and takes **7.5 s** wall versus 136.3 s for GMRES at 1e-9 (table 1.6 s,
  fill 1.3 s, assembly 3.8 s, LU 0.8 s), with `max |dS| = 7.8e-11`; peak RSS is
  559 MB with 8 terminal threads.  `build_tables` fills the far offsets
  vectorised: one Green evaluation serves the charge kernel and the self-shift
  parts of both vector kernels, and a chunk cache reuses the neighbouring
  offsets' Green arrays instead of recomputing them.  The result matches
  `pair_bases` to 3.5e-18 (charge) and 4e-34 (vector), so the S gates are
  unchanged.  `assemble_terminal_partial` batches all full rows for one
  terminal and mirrors a left/right symmetric strip (20 -> 10 columns, exact
  to 2.6e-18); `--terminal-workers 8` cuts the 0.05 mm assembly from 70.9 to
  **17.2 s**.  `toeplitz_direct="auto"` is the default
  up to 3000 unknowns (single-plane and no subgrid); `--toeplitz-direct`,
  `--toeplitz-max` and `--terminal-workers` expose the knobs.  A 4-port coupled
  case (N=456) matches the FFT path to `max |dS| = 6.2e-11` and drops from
  10.6 s to 7.5 s.  With `toeplitz_max=20000` and 8 terminal threads, the
  0.05 mm line (N=9510) first ran in the dense-LU reference: 82.0 s wall
  (assembly 32.7, table 8.7, fill 7.0, LU 33.7 with the benchmark's single
  BLAS thread), **1.7 GB peak RSS**, versus >30 min GMRES before.  The
  dense matrix is allocated in Fortran order, `toeplitz_matrix(..., out=...)`
  fills it directly, and `s_matrix(..., copy_z=False)` factorises it in place.
  Port loads and the symmetry check are applied in row blocks, so the former
  full-matrix copy and the 1.45 GB `np.outer` temporary are gone; the peak
  falls from 5.8 GB to 1.7 GB.  `s_matrix` uses `assume_a="sym"`; SciPy links
  its own OpenBLAS 0.3.30 (`MAX_THREADS=24`), separate from NumPy's 2-thread
  build.  Production sets it to the 8 physical cores (best-effort via
  `psutil`) only around the factorisation (21.6 s, against 24.8 s at the
  16-logical-thread default) and
  restores it afterwards; an explicit `OPENBLAS_NUM_THREADS` pin and frequency
  workers still win.  The 1-thread and 8-thread solves produce bit-identical S
  at 0.1 mm (`max |dS| = 0`), so no BLAS rebuild is needed.  An explicit
  `toeplitz_direct="on"` now bypasses the
  free-RAM guard (only `auto` may fall back to GMRES), so a benchmark can no
  longer silently turn into a 30-minute iterative run.
- **Block-Toeplitz direct solve (BTTB)**: `mom2d/bttb.py` recognizes a regular
  single-plane strip (uniform x-columns with a contiguous `ix` run and a small
  border) and solves the horizontal block with Akaike's block-Levinson
  recursion instead of the dense LU.  The 0.05 mm line (499 columns x 19
  unknowns) uses a 29-unknown Schur border (partial end column plus 20
  terminals) and one iterative-refinement step.  The block column and the
  border are built **directly from the offset tables** and the FFT strip; no
  dense matrix is allocated.  Against the LU it gives `max |dS| = 7.3e-12`
  (0.1 mm forced: 2.5e-13).  The single-thread benchmark falls from 82.0 s /
  33.7 s LU to **32.4 s / 10.0 s** (block build 1.8 s, peak 820 MB); the
  production CLI falls from 77.5 s / 21.6 s to **28.9 s / 7.3 s**.  The same
  assembly/table work brings the fair dense-LU reference to 58.2 s (solve
  32.0 s), so the BTTB's incremental win is the solve and the missing 1.45 GB
  matrix.  The LU remains the oracle and the fallback for N < 3000, irregular
  layouts, fixed loads or sheets, a non-identity welded-via transform, or a
  failed residual gate.  `MOM2D_BTTB=1` forces the block solve for validation,
  `=0` forces the LU reference.
- **Table cache and terminal mirror**: the far-offset fill now evaluates each
  distinct Green array once per chunk and looks it up for the five support
  shifts (0.05 mm table 8.9 -> 3.4 s, 0.1 mm 3.7 -> 1.6 s).  A left/right
  symmetric strip computes one terminal column per pair and mirrors the other
  with the X/Y basis signs (X +1, Y -1); the HFT matches the full assembly to
  2.6e-18, assembly 28.1 -> 17.2 s at 0.05 mm and 5.4 -> 3.8 s at 0.1 mm.
- **GUI solver controls**: the Solver panel now exposes `toeplitz`
  (auto/on/off), `toeplitz max` and `terminal threads`; the `Project.solver`
  defaults are `auto` / `20000` / `8`, so a newly created 0.05 mm project
  takes the fast BTTB path without touching the fields, while older jobs keep
  their saved values.  The job round-trip carries the keys.  The runtime hint
  marks the direct path.
- **Phase 2**: `sweep.py` gains barycentric rational interpolation, a
  stagnation stop, `SweepResult.evaluate`, and `job.py` wires a warm start
  (`s_matrix(..., warm=...)`), a full-grid guard and an ABS-style coarse seed.
  A 61-point line sweep uses 33 full solves and 109.9 s against 61 solves and
  204.2 s explicit (1.86x), with `max |dS| = 0.0413`; the 19-point adaptive run
  deliberately solves the full grid (19 solves, 64.9 s) instead of over-
  refining.  The measured S-parameter frequency noise floor is ~0.04, so the
  original 1e-3 P2 gate is revised; rational is opt-in and linear remains the
  default on the noisy line.
- **Preconditioner / warm-start probes**: the existing near-field band
  (`near_field_matrix`, bandwidth 2/4) plus the terminal strip was tested as a
  GMRES preconditioner on the 0.1 mm block; GMRES diverged (info 10, residual
  1.4-1.6) and was slower than no preconditioner, confirming ADR 0012.  A
  full-plane circulant inverse built from the `KernelFFT` symbol was also
  tested (`validation/mesh_bench/circulant_probe.py`): it increased iterations
  from 1153 to 1265 and time from 9.2 s to 12.5 s on the terminal-free
  operator, because the strip occupies only a few rows of a large grid.  A warm
  start on a 0.1 mm two-point run reduced 207.3 s to 185.8 s (~10 %).  A
  threaded FFT-table build was also measured and rejected (`build_tables
  workers=8`: 21.2 s against 11.3 s at 0.1 mm, before the vectorised fill
  reached 3.7 s); the table is dominated by
  small Python/NumPy operations.  The terminal strip, by contrast, benefits:
  `assemble_terminal_partial` with 8 threads cuts the 0.05 mm assembly from
  70.9 to 29.4 s.  The direct Toeplitz fill now covers N <= 3000 (and 0.05 mm
  with a raised `toeplitz_max`); the remaining candidate for larger N is a
  mask-aware circulant/additive-Schwarz preconditioner or a block direct
  solve.
- The performance report `docs/MoM_Performance_Optimierung.odt` gains chapter
  12 with the measurements, the failed gates and the next steps.  Module tests
  (`test_sweep`, `test_tri_assembly`, `test_job`, `test_cli`, `test_multiport`,
  `test_fft_ports_path`, `test_fft_tables`) are green; the full suite ran
  **659 tests in 22:35** (2026-12-09, after the final changes).  After the
  quadrant symmetry in
  `build_tables` and the batched terminal strip, 52 FFT/job/port tests and
  10 CLI tests were repeated: green.  After the vectorised table fill, the
  direct Fortran-order fill, the chunked port-load stamping and the BTTB
  solver, 175 tests
  across the affected modules (`test_job`, `test_fft_tables`,
  `test_fft_ports_path`, `test_multiport`, `test_bttb`, the port/load modules,
  `test_solver_core`, `test_phase4`, the layered-kernel modules,
  `test_workers`, `test_sweep`) plus 10 CLI tests were repeated: green.

## 2026-12-05 - Tooltips on checkboxes and radio buttons

- Tooltip attachment now reads both `textvariable` and the check/radio state
  `variable`.  The explicit-extent, adaptive, solver-grid, real-traces,
  subgrid-view, triangles and dB/linear controls now show their help text.
- `docs/gui.md` names checkboxes explicitly in the tooltip guarantee.

## 2026-12-04 - Fit the cell to the copper from the GUI

- The Grid tab has a **Fit cell** button.  It derives a smaller cell from the
  current rectangles, polygons, Gerber primitives or raster masks: at least
  four cells across the smallest feature and fifteen across the largest.  It
  never makes the cell coarser and applies the change immediately.
- Validation messages for a sub-cell rectangle now name a suggested maximum
  cell (and a patch-oriented value), so the layout can be fixed without
  guessing.  The job builder gives the same hint for CLI/Check runs.
- An explicit extent that spans fewer than two cells in x or one in y is
  refused with a concrete cell/extent suggestion.
- The F1 help and `docs/gui.md` describe the button and the patch refinement
  guidance; they also note that `fft` is usually faster than `dense` for very
  fine cells.

## 2026-12-04 - Start/stop frequency sweep

- The GUI frequency definition can be an explicit list or a **start/stop**
  range with the number of points and `linear` (default) or `log` spacing.
  Both ends are included; adaptive uses the expanded points as seeds.
- The job loader accepts `sweep.start_hz`, `sweep.stop_hz`, `sweep.points`
  and `sweep.spacing` when `sweep.f_hz` is absent.  The GUI saves the range
  compactly and restores it when a job is loaded; the loader expands it
  before the solve.
- `docs/gui.md`, the F1 help and the job docstring describe the new mode.
- Tests cover linear/log expansion, invalid ranges, the GUI round trip and
  the job loader.

## 2026-12-04 - Show the actual triangle mesh in the GUI

- `--check --mesh-json PATH` writes the real triangle meshes (vertices in mm,
  triangle indices, layer) after the Check build.
- The GUI Check passes a temporary mesh path and, on success, switches to the
  Layout tab and overlays the triangle edges.  A **triangles** checkbox
  toggles the overlay without changing the mesh.
- The preview is cleared when settings are applied or another project is
  loaded; the layout status reports the triangle count.
- `docs/gui.md` and the F1 help describe the new overlay.

## 2026-12-04 - Frequency progress, ETA and run summary

- The run log now records every point as
  `frequency start f_ghz=... point=i/N` and
  `frequency done ... elapsed=...`, including parallel workers.
- A `--log-file` now implies `normal` when the caller left the level at
  `off`, so requesting a log file always produces the progress lines.
- After each completed point the parent logs `eta completed=i/N remaining=...
  mean=... eta=... eta_s=... finish=HH:MM:SS`.  The first point logs
  `eta=pending-first-point`; the estimate is recomputed from all completed
  points and becomes more stable as the sweep runs.
- The sweep ends with `sweep summary points=... computed=... cached=...
  workers=... elapsed=... mean=... fastest=... slowest=... finish=...
  eta=0s`.
- Test: a two-point sequential run checks frequency start/done, ETA and the
  summary in the log file.

## 2026-12-04 - Scrollable main GUI

- The notebook content now sits on a vertically scrollable canvas with a
  permanent scrollbar; the build header and status line stay fixed.
- The canvas tracks the window width, resets to the top on tab changes and
  supports the mouse wheel.  Trees, text boxes and plot canvases keep their
  own scrolling.
- `docs/gui.md` and the F1 help mention the new scroll behaviour.

## 2026-12-04 - Adaptive near-order prototype (opt-in)

- `TriQuadratureConfig.adaptive_near_order` (default off) selects Duffy order
  4 for loosely near cross pairs (distance ratio > 0.5) and order 6 for the
  tighter ones.  The per-pair and H-matrix paths use the same rule, so they
  stay consistent.
- The 1 GHz 0.635 mm matrix stays within 0.1 % of the order-6 result; the
  N=1002 line is about 15 % faster in a loaded measurement (65.6 s -> 55.6 s).
- It is not the default yet: the clean filter benchmark was blocked by a
  concurrent 15-worker job, so order 6 remains the safe default until that
  run can be repeated on an idle machine.

## 2026-12-04 - Default near-pair Duffy order 6 after matrix validation

- The complete 1 GHz benchmark matrix (straight/coupled/step/stub,
  1.27/0.8975/0.635 mm) was re-run at Duffy order 6 and order 8.  Every
  `max |dS|` changes by less than 0.7 % relative; the 5 GHz filter changes by
  about `1e-4`.
- `TriQuadratureConfig.duffy_order` and the job default are now 6; a job can
  still request `triangle_duffy_order: 8` for the stricter reference path.
- The 5 GHz filter builds in `56.9 s` (from `65.5 s` at order 8); the matrix
  assembly times are in `validation/mesh_bench/README.md`.
- Full suite: **623 passed in 1357.70 s (22:37)**.

## 2026-12-04 - Batched cross-near assembly

- `tri_assembly._moments_near_cross_batch` evaluates many observer triangles
  for one source triangle in a chunk: vectorized closest-point origins,
  batched Duffy points, one Green call per group (up to 128 pairs) and shared
  moment reductions.  `TriQuadratureConfig.near_batching` defaults to on; the
  per-pair path remains available for reference and the two agree exactly.
- Measured: the N=1002 line falls from `18.8 s` to `15.2 s`; the 5 GHz filter
  is `65.5 s` (from `66.2 s`).  The small 0.635 mm benchmark cases are
  neutral because the Green kernel evaluation, not Python overhead, now
  dominates there.
- Tests: batched-vs-per-pair matrix equality.  Full suite: **623 passed in
  1381.87 s (23:01)**.

## 2026-12-04 - Analytic self-pair 1/R extraction

- `tri_assembly._triangle_static_moments` computes `INT 1/R`, `INT x/R` and
  `INT y/R` over a triangle with a boundary-integral form that is valid for
  points inside, outside, on an edge or at a vertex.
- `FreeSpaceGreen`, `LayeredGreen`, `StaticImageGreen` and `MagneticGreen`
  expose the static `1/(4 pi R)` coefficients.  Self pairs subtract that
  singular part, integrate it analytically and evaluate only the smooth
  remainder with Duffy order 16; neighbour pairs keep the existing order 8.
  `TriQuadratureConfig.static_extraction` (default on) and
  `static_self_duffy_order` allow the old path for reference.
- On the line check, static extraction is closer to a converged self-pair
  quadrature (`max |dS|` 1.4e-5 vs. 8.4e-5 for the old order-24 path).
  The 5 GHz filter builds in `66.2 s` instead of `73.0 s`; the 1 GHz
  benchmark matrix keeps every `max |dS|` within 0.7 % of the documented
  value and is 3.7-5.1x faster than the original per-pair assembly.
- Tests: static potential at a triangle vertex and the converged
  self-quadrature comparison.  Full suite: **622 passed in 1380.48 s
  (23:00)**.

## 2026-12-04 - Dense triangle assembly speedups and H-matrix index permutation

- `tri_assembly.assemble_triangle` now has a symmetric fast path that
  evaluates pairs in chunks: far moments are batched, near pairs share a
  vectorized Duffy batch, and RWG entries are scattered with NumPy index adds.
  The near/far test uses each triangle's own maximum edge instead of the
  mesh-global maximum.
- `LayeredGreen.spatial_assembly` replaces the four `np.interp` calls per
  batch with a direct index into the uniform table; the G_A and G_q lookups
  share one index computation.
- Dense memory: in-place scaling, `transform_is_identity=True`, and one
  symmetric factorisation for all ports (multi-RHS, general LU fallback).
- H path: the dense N×N permutation transform is replaced by an O(N) index
  array (`BlockSystem.permutation`); the preconditioner cache and optional
  full-pattern ILU from the earlier H-matrix work are kept.
- Measured on the reference machine: N=1002 dense assembly `102.9 s → 15.2 s`
  and dense solve `0.51 s → 0.25 s`; N=2002 dense `45.3 s` / `0.72 s`;
  N=4002 dense `142.8 s` / `2.69 s`.  The 2062-unknown 5 GHz filter builds in
  `73.0 s` instead of `385.7 s`, with unchanged S-parameters.  H-matrix at
  N=1002: `59.2 s`, storage `311832` blocks plus an O(N) index, GMRES
  `0.92 s`/163 iterations; at N=4002 the H path still needs `434.9 s` and
  `51.1 s`/1912 iterations, so dense is faster.  The H path remains a memory
  option until a scalable preconditioner or H-LU lands.
- Tests: fast-vs-reference assembly, local near criterion, direct-index
  interpolation, permutation `BlockSystem`, and worker-memory scaling.
- Regression: the four `triangle_bench` circuits (straight, coupled, step,
  stub) at 1.27/0.8975/0.635 mm and 1 GHz reproduce the documented
  `max |dS|` values exactly; assembly is 3.7–5.1× faster (e.g. coupled
  0.635 mm: 79.4 s → 15.6 s).  Full suite: **620 passed in 1406.93 s
  (23:26)**.

## 2026-12-04 - Spatial cluster tree, vectorized H-matrix entries and ILU

- `aca.build_cluster_tree` and `aca.admissible` build a balanced spatial tree
  over compact unknown leaves with strong admissibility
  (`distance > eta * (radius_a + radius_b)`).  `tri_assembly` now fills a
  recursive block tree instead of every flat leaf pair, and always recurses
  through the diagonal square so block-Jacobi keeps full diagonal coverage.
- Dense off-diagonal blocks and the ACA row/column samples are evaluated from
  support-triangle gather tables rather than one Python `entry()` call per
  scalar.  Both follow the dense assembly's canonical `u <= v` triangle-pair
  order.  This fixes a `2e-5` reciprocity mismatch in the on-the-fly
  evaluator; the H-matrix now matches the dense matrix to about `1e-13` on the
  separated two-rectangle test.
- `triangle_aca_preconditioner="ilu"` adds an optional SuperLU incomplete LU
  of the full H-matrix sparsity pattern (low-rank blocks materialised for the
  factorisation only).  CLI `--triangle-aca-preconditioner ilu`, GUI **ACA
  precond**; `block_jacobi` remains the default.  On 440 unknowns ILU cuts
  GMRES from 125/130 to 18/18 iterations and the solve from 0.43 s to 0.37 s.
- Defaults are now `triangle_aca_tol=1e-8` and
  `triangle_aca_max_rank=128`; the old rank-64 setting was too aggressive on
  electrically large blocks.
- New benchmark `validation/mesh_bench/triangle_hmatrix_bench.py` for
  N=1000-4000 (storage, assembly, solve and S difference versus dense).
- Tests: cluster-tree coverage/balance/admissibility, ILU inverse and GMRES
  iteration reduction, tight vectorized-vs-dense matrix agreement, and
  job-level ILU selection plus invalid-value rejection.
- The dense triangle matrix remains the validated default; the ACA path is
  still a storage/architecture step, not a claimed speed win.

## 2026-12-04 - GUI help and non-overlapping tooltips

- F1 help is now a scrollable reference covering the full workflow, stackup,
  raster/subgrid/auto/triangle meshing, dense vs ACA triangle matrices, ports,
  vias/components, workers/cache, results/exports and calibration.
- Every field, combo and action button has a detailed compact tooltip.  A
  single-instance tooltip manager hides the previous tip, prefers placement
  below/above/right/left, clamps to the screen and never covers the hovered
  widget; tooltips cannot overlap each other.
- `docs/gui.md` documents the help and tooltip behaviour.

## 2026-12-04 - Optional ACA H-matrix for the triangle backend

- `tri_assembly.assemble_triangle_hmatrix`: centroid-clustered RWG supports,
  dense near/diagonal leaf blocks and ACA far blocks evaluated on the fly.
- `aca.HMatrixSolver`: block-Jacobi GMRES with port rank-one and diagonal loads;
  `BlockSystem` carries the permutation transform, so `s_matrix` is reused.
- Job/CLI: `solver.triangle_acceleration="aca"`,
  `--triangle-acceleration aca`, plus leaf-size/tolerance/rank controls.
- GUI: triangle Matrix combo and ACA leaf/tolerance/rank fields.
- Correctness: H-matrix S agrees with dense to `1.5e-8` on the 9-unknown line;
  the 432-unknown two-rectangle case compresses storage to 0.58x at leaf 64,
  but assembly is still slower (50.6 s vs 27.3 s).  This is an architecture
  step, not a speed claim; default remains dense.  Full suite: **609 passed in
  2448.25 s (40:48)**.

## 2026-12-03 - Automatic frequency-worker sizing

- `run_job`/`run_adaptive_job` accept `workers="auto"` (now the default).
  Auto caps the process pool by pending frequencies, CPU count (one core is
  left for the OS/GUI) and a conservative free-memory budget.
- `--workers auto` is accepted by the CLI; `--workers N` remains a hard cap.
  `MOM2D_MAX_WORKERS` provides an environment-level cap.
- GUI: the workers field accepts `auto` or a number and is stored in the
  project file.
- Tests: `tests/test_workers.py` covers explicit caps, CPU/memory selection,
  `MOM2D_MAX_WORKERS` and invalid values; the existing parallel-sweep gate now
  also compares the auto pool against the sequential result.  Full suite:
  **604 passed in 2102.74 s (35:02)**.

## 2026-12-03 - Local subgrid refinement and automatic partial cells

Ported from the `PCB_EM_Project_old` working tree (`378a0f8`, `bc89931` and its
uncommitted factor selector):

- `automesh.py`: exact vector-rectangle coverage, partial-cell planning,
  fill/remove snapping, and `factor="auto"` (smallest of 2/4/8 within the
  boundary-area tolerance, factor 8 fallback).
- `job.py`: manual patches and auto mode now make the solver raster
  `base_cell / factor`, expand normal-cell raster masks, snap the vector
  subcells and report base/fine cell counts.  A factor-only `subgrid` job keeps
  the historical aggregated basis.
- CLI: `--mesh auto`, `--subgrid-factor auto` and `--subgrid-factor-tol`.
- GUI: new `auto` meshing mode, factor `auto`, tolerance field, auto plan in
  the mesh estimate and patch/fine-grid preview.  The legacy blank-patch
  heuristic remains in `subgrid` mode.
- Tests: the 16 automesh tests and 11 subgrid tests (full patch against a
  uniform fine reference, factor 4, partial patch, FFT path, CLI, invalid
  factor and via refusal) are green.  Full suite: **600 passed in
  2176.35 s (36:16)** on Python 3.11.5.

## 2026-12-03 — Unified codebase: EM_Project solver core, TRL and calibration

`PCB_EM_Project` and `PCB_MoM_Triangle` are merged into this tree.  The
triangle backend stays the base (it already carried both backends, the newer
Gerber/ports/analysis/export fixes and the SVD passivity/unitarity metrics),
and the pixel-filter engine work is ported on top:

- **Solver core** (from `PCB_EM_Project` `aa1b007`): cached basis arrays and
  position map, `KernelFFT`, warm starts, `PortMatrix.x`, `extra_loads`,
  `SheetOperator`, identity-transform blocks and the mirror-symmetric two-port.
  `FFTPortSolver`/`ReducedFFTSolver` gained the GMRES `restart` length.  The
  triangle-only BiCGStab `omega`/`tt` guards and the SVD passivity/unitarity
  checks are kept; the EM_Project versions would have regressed them.
- **TRL / de-embedding**: `deembed_series_ports`, `deembed_shunt_ports`,
  `cascade_2port` and `deembed_2port_fixture` joined the existing two-line
  extraction.  `shift_reference_planes` stays because the triangle port-delay
  correction uses it.  `tools/trl_4port.py`, `tools/trl_calibrate.py` and the
  `validation/` TRL scripts are included.
- **Job / CLI**: `solver.restart` (default 200) is part of the schema, the
  per-frequency cache key, `run_job`/`run_adaptive_job` and `--restart`.
- **GUI**: the EM_Project Calibration tab applies a measured 2-port TRL set and
  loads the corrected Touchstone into Results.  The Run tab exposes `restart`.
  The triangle backend panel, vector-copper preview and Results tab are
  unchanged.
- **Project files**: `pyproject.toml` (console scripts, `gui`/`mesh`/`gmsh`
  extras), the GitHub Actions test workflow and the EM_Project validation
  scripts are now in the unified tree.

Targeted checks during the merge: 67 solver-core, 11 de-embedding, 16 GUI,
78 job/CLI/sweep/FFT-port and the full 573-test baseline were green before the
merge.  The merged full suite: **577 passed in 1597.93 s (2026-12-03)**,
Python 3.11.5, `PYTHONPATH=src`.

## 2026-11-14 — GUI triangle, Gmsh and graded-mesh support

The GUI no longer refuses triangle or vector-copper jobs.  `Project.load_job`
now preserves `copper_polygons` and vector `copper_gerber` (paths resolved
relative to the job), and `to_job` writes them back; triangle jobs force
`horizontal="dense"`.  `target_extent`, `validate`, `estimate_mesh` and
`mesh_advice` have triangle branches, and rectangle thickness is no longer tied
to the raster cell.

The **Meshing** box has `mode = triangle` and a **Triangle backend** panel:
`mesher` (`auto`/`graded`/`gmsh`), max edge, minimum angle, port delay, x/y edge
fine and width, open-end shortening, and a `x0,y0,x1,y1,edge[,transition]; ...`
Gmsh refine-box field.  The Layout preview draws rectangles plus vector
polygons/Gerber parts; polygons are read-only in the editor.  **Import Gerber**
adds vector copper when the project is in triangle mode.  Check/Run still use
the child CLI process and the standard Touchstone/report path.

Two job features support the validated filter:

- `triangle_mesher="graded"` meshes axis-aligned rectangles with fine x/y edge
  bands (`graded_mesh_polygons`); polygons/Gerber are refused with a pointer to
  Gmsh.
- `triangle_open_end_shorten_mm` shortens rectangle edges at the board x ends
  that carry no line port, before meshing.  It is rectangle-only.

Examples: `examples/gui/triangle_filter_5g` (corrected graded filter, 2062
unknowns, 0.0214 mm open-end shortening) and `examples/gui/triangle_u_gmsh`
(U-shaped vector copper, optional Gmsh).  GUI state tests cover triangle and
vector round trips; the job tests cover graded meshing, open-end shortening, the
U refusal and the Gmsh run.  The GUI itself is smoke-tested by loading both
examples, syncing the panels and drawing the preview.

## 2026-11-14 — Gmsh backend for U-shaped and circular copper

Added an optional Gmsh mesher in `src/mom2d/gmsh_mesh.py` (Gmsh 4.15.2,
`pip install gmsh`):

- `gmsh_polygon_mesh` builds the OCC surface from a Shapely polygon with
  holes, applies a `Box`/`Min` size field, meshes with the Frontal-Delaunay
  algorithm and returns the same `TriMesh` as the other backends;
- `RefineBox` specifies a local target size and a smooth transition;
- `gmsh_mesh_polygons` unions the copper, splits disjoint parts and meshes each
  part;
- the result is checked for area, inverted triangles and the requested minimum
  angle; Gmsh calls are serialised with a lock and every call initialises and
  finalises its own model.

The job selects it with `solver.triangle_mesher: "gmsh"` (default `"auto"`).
`solver.triangle_refine` is a list of boxes
`{"x0_mm", "y0_mm", "x1_mm", "y1_mm", "edge_mm", "transition_mm"}` and requires
the Gmsh backend.  The report carries `mesher`, `refine_boxes` and
`gmsh_version`.  Without the optional package a Gmsh job fails with an install
hint; the default path is unchanged.  CLI: `--triangle-mesher auto|gmsh`.

Measured on the new tests: a uniform 10 x 10 mm U with 2 mm arms meshes to 540
triangles, exact area, 40.96° minimum angle; a `Box` refinement around an inner
corner grows it to 802 triangles at 32.5°; a 64-gon circle of radius 5 mm to
1158 triangles, exact area, 24.33°; a square ring to 806 triangles, exact area,
42.20° and two boundary chains.  The refinement keeps the background edges
above 0.35 mm while the box edges stay below 0.30 mm.
Tests: 7 mesher cases plus 3 job-level cases (U build report, refine-box
report, `run_job` S-matrix) and 2 refusals; all skip cleanly when Gmsh is
absent.

## 2026-11-14 — ACA/H-matrix foundation

Added the solver-independent first stage of the triangle acceleration in
`src/mom2d/aca.py`:

- `aca(row, col, m, n, tol, max_rank)` approximates a matrix block from sampled
  rows and columns as `U @ V.T`.  The factors are balanced after every update,
  which fixed an overflow on the real mixed-potential blocks; sampled rows and
  columns are copied because the caller may return views.
- `HMatrix` stores dense and low-rank blocks, with `matvec`, `to_dense`,
  storage accounting, a coverage-aware `diagonal` and a block-Jacobi GMRES
  `solve` (point-Jacobi when the dense diagonal blocks do not tile the index
  set).
- `cluster_partition` splits RWG edge midpoints into compact spatial leaves by
  recursive median bisection.

`tests/test_aca.py` has 11 cases: exact low-rank recovery, a separated `1/r`
block, a Gaussian block, zero-rank blocks, transpose-not-conjugate matvec,
dense/H-matrix matvec and solve agreement, block shape checks, leaf coverage
and the real RWG cross-block between two separated rectangles (rank 19,
`5.7e-8` relative error).  The triangle assembly still forms the dense matrix;
the next stage is the on-the-fly entry evaluator, the admissible block tree and
a permutation-aware `BlockSystem`.

The first two probes are negative for practical acceleration.  On the
821-unknown 0.635 mm filter, 64-edge leaves with a two-edge pad and `tol=1e-6`
give `0.82x` the dense storage (826751 vs 674041 scalars), ranks 36/40/40,
matrix error `1.6e-7`, and a 6.7 s block-Jacobi GMRES whose residual against
the dense matrix is `2.5e-5`.  On the 3442-unknown 0.3175 mm filter, 128-edge
leaves with a one-edge pad, `tol=1e-4` and `max_rank=80` give `1.19x` storage
(9915223 vs 11847364) and matrix error `4.2e-6`, but GMRES takes 1064 s and the
dense residual is `2.3e-3`; a dense LU is far faster at this size.  The ranks
stay high (median 37, max 80) because the filter is electrically small but
densely meshed.  The post-assembly H-matrix does not beat dense at these sizes;
a practical acceleration needs the on-the-fly entry evaluator, a stronger
admissibility/block structure and an H-LU or a much stronger preconditioner.
No speedup is claimed.

## 2026-11-14 — two-pole three-line coupled filter

Added `validation/mesh_bench/triangle_coupled_multisection.py`: three 2.54 mm
wide, 15.875 mm long traces with two 0.635 mm gaps, port 1 at the left end of
the lower trace, port 2 at the right end of the upper trace, the other four
ends open.  It is a length-tuned two-pole validation geometry, not a Chebyshev
synthesis; the 5 GHz match is `|S11| = 0.398`, `|S21| = 0.5665`.

The 0.3175 mm raster gives `|S21| = 0.0415 / 0.1935 / 0.5665 / 0.0439` at
1/3/5/7 GHz.  The 0.635 mm triangle mesh (821 unknowns, 600 triangles) has raw
`max |dS| = 6.10e-3 / 2.50e-2 / 2.68e-1 / 2.65e-2`; with `0.362 ps` per port
the calibrated errors are `1.06e-2 / 1.22e-2 / 2.57e-1 / 2.90e-3`.  The 5 GHz
peak is not converged: the mesh series is monotone
(`|S21| = 0.476 / 0.521 / 0.537` for 0.635/0.45/0.3175 against `0.5665`), and
the dense 0.3175 mm run (3442 unknowns, 2400 triangles, 1314.8 s assembly)
still has `1.50e-1` raw and `1.38e-1` calibrated.  A 0.635 mm raster control
(`0.5580`) and a 0.2117 mm raster (`0.5693`) show that the reference is stable.
The 0.2117 mm triangle (7863 unknowns, 5400 triangles, 5781.6 s assembly) gives
`|S21| = 0.5521`, raw `1.05e-1` and calibrated `9.36e-2` against the fine
raster (`1.10e-1` / `9.77e-2` against 0.3175).  The extended series
`0.476 / 0.521 / 0.537 / 0.552` improves the error 1.43x for a 1.5x finer edge
(roughly first order), but is still 3.0 % below the `0.5693` peak; the `S21`
phase at 5 GHz is `-6.25°` against `+4.30°`, so the resonance remains shifted
down.  The dense prototype is at its practical limit: another global 1.5x
refinement would need ~18k unknowns and many hours.  The next step is local
refinement around the gaps/open ends or a port/open-end correction, then ACA
for scale.  This is not reported as a pass.

### Graded local refinement and U/circle coverage

Added `graded_axis` and `graded_rectangle_mesh` to `tri_meshgen.py`: fine
`x` bands at both ends, fine `y` bands at both edges, coarse interior, exact
port chains.  `triangle_coupled_multisection_graded.py` uses 0.15 mm bands
(0.4 mm wide in x, 0.3 mm in y) around a 0.635 mm interior: 2062 unknowns,
1440 triangles, 493.9 s assembly, longest edge 0.794 mm, minimum angle 13.4°.
At 5 GHz it gives `|S21| = 0.5638`, `|S11| = 0.3849`, raw `6.15e-2` /
calibrated `5.57e-2` against the 0.2117 mm raster (`6.75e-2` / `5.70e-2`
against 0.3175).  That is 1.7x lower calibrated error than the 7863-unknown
global 0.2117 mm mesh at 3.8x fewer unknowns and 11.7x less assembly time.  The
remaining `5.6e-2` is a ~6-7° phase gap; a finer interior or a port/open-end
correction is the next tuning step, not another global refinement.

A second variant with a 0.45 mm interior (3111 unknowns, 1008.3 s) gives raw
`6.57e-2` / calibrated `5.92e-2`, slightly worse than the 0.635 mm interior.
The residual is therefore not interior resolution.  A smoothstep transition
variant (0.6 mm ramp, 2774 unknowns, 909.6 s) is much worse: raw `1.50e-1` /
calibrated `1.38e-1`; the larger anisotropic transition cells lose accuracy, so
the abrupt fine/coarse jump is retained.  The residual is a port/open-end
effect, not transition smoothing.  The 0.635 mm graded mesh is the better and
cheaper point.

#### Port and open-end correction: the 5 GHz pass

The port is already right.  A straight 2.54 mm line with the same graded mesh
matches the 0.3175 mm raster to `5.65e-3 / 7.03e-3 / 8.70e-3 / 9.77e-3` at
1/3/5/7 GHz; the `0.362 ps` delay makes it worse
(`5.67e-3 / 8.43e-3 / 1.27e-2 / 2.06e-2`).  Fitting a shunt capacitance or a
series inductance gives nonphysical values (`-472 fF` / `-0.472 nH`), poor line
residuals (`0.055-0.76`) and a worse filter (`0.159-0.627` vs `5.57e-2` raw).

The open-ended 2.54 mm line gives raw `1.20e-2 / 6.28e-3 / 2.25e-2 / 2.36e-2`
and `7.53e-3 / 6.86e-3 / 1.52e-3 / 5.66e-3` with `0.362 ps`.  Its `S11` phase
slope gives an effective open-end length of `0.0373` mm raw and `-0.0211` mm
after the port delay.  Shortening every filter open end by `0.0214` mm gives
`|S11| = 0.3985∠-18.12°`, `|S21| = 0.5657∠+4.42°` against the fine raster's
`0.3936∠-17.19°` / `0.5693∠+4.30°`: raw `8.07e-3` vs the fine raster and
`6.31e-3` vs 0.3175, below the `1e-2` target.  The `0.362 ps` calibrated error
is `1.45e-2`, so after the geometry correction the delay is not the right knob.
The shortening is a calibrated geometry correction, checked on this filter only;
validate it on another geometry before making it a solver option.  The raw
uncorrected graded mesh remains `5.57e-2` calibrated / `6.15e-2` raw, as
documented above.

The existing polygon prototype already meshes a U-shaped copper and a 64-gon
circle at uniform size; new tests pin both (U: 526 triangles, exact area,
45° minimum angle; circle: 854 triangles, exact area, 10.5°).  For future
U/circular structures with local refinement, Gmsh is the preferred backend
because its `Box`/`Distance`/`Threshold` fields give a smooth 2D size field;
Shewchuk's `triangle`/`meshpy` remains the lighter constrained-Delaunay
fallback.  The `TriMesh` seam keeps the backends interchangeable.

Diagnostics: `triangle_coupled_multisection_sweep.py` (4.6/4.8/5.2/5.4 GHz
shape), `triangle_coupled_multisection_fine.py` (0.3175 mm at 5 GHz),
`triangle_coupled_multisection_refine.py` (0.2117 mm reference and triangle)
and `triangle_coupled_multisection_raster_check.py` (0.635 mm raster control).
Full table and interpretation in `validation/mesh_bench/README.md`.

## 2026-11-13 — triangle-mesh/RWG backend, vector copper and port calibration

Added an unstructured planar backend as a second geometry option:
`solver.mesh = "triangle"` / `--mesh triangle`.  The raster/rooftop path is
unchanged and remains the default.  The solver stays 2.5D: only the copper is
triangulated, the dielectric stack is still analytic through the existing
layered Green's function.

### New modules

| Module | Contents |
|---|---|
| `src/mom2d/trimesh.py` | `TriMesh` topology, unique edges, manifold/orientation checks, boundary chains, quality, `locate` |
| `src/mom2d/tri_meshgen.py` | exact structured `rectangle_mesh`, SciPy/Shapely `polygon_mesh` prototype, `mesh_polygons` union and rectangle detection |
| `src/mom2d/rwg.py` | one interior RWG per edge, inward half-RWG terminals, divergence/scale metadata |
| `src/mom2d/tri_assembly.py` | dense mixed-potential assembly with ten moments per triangle pair, Dunavant far/near rules and per-observer Duffy quadrature; returns a dense `BlockSystem` |

### Job and CLI

- `job.build()` dispatches on `solver.mesh`; `_build_triangle()` unions the
  rectangles per layer, builds meshes, locates the line-port boundary chains,
  constructs the `RWGSpace`, assembles and fills the triangle report.
- Refusals are explicit: vias, lumped/series components, `copper_masks`,
  subgrid, an explicit FFT horizontal path, non-line ports, ports not at the
  board edge and ports without a vertical copper boundary.
- Triangle ports reuse `multiport.Port` with `horizontal=True` and the rank-one
  `Z0` termination.  Both ends use `sign=+1`: the half-RWG terminal points
  inward at both ends, unlike the raster right-edge ramp.
- `_cache_key()` now keys the *effective* solver settings, so raster and
  triangle runs of the same JSON cannot share a cache entry.
- The GUI project loader refuses a triangle job with a clear `ProjectError`
  instead of silently downgrading it to raster; triangle jobs are CLI-only in
  this version.  Regression: `test_gui_state.test_triangle_job_is_refused_instead_of_downgraded`.
- CLI: `--mesh triangle`, `--triangle-max-edge-mm`, `--triangle-min-angle-deg`.
  The dense triangle path ignores `solver.horizontal` except to refuse `"fft"`.

### Quadrature finding

The first converged-looking default used Duffy order 8 for every near pair.
The matrix diagonal was still ~0.6% off: for a self pair the Duffy origin is an
observer point *inside* the source triangle, often close to an edge, and the
remaining angular integral has a narrow peak.  `TriQuadratureConfig` now has a
separate `self_duffy_order` (default 24) for the one self pair per triangle;
neighbour pairs keep order 8.  The 6 vs 10 convergence test now agrees to
`2.3e-4`, and the default matrix is within `8e-4` of a global order-40
reference.  Job keys: `triangle_far_degree`, `triangle_near_degree`,
`triangle_duffy_order`, `triangle_self_duffy_order`, `triangle_symmetric`.

### Mesher finding

Densified polygon boundaries contain collinear points, so SciPy Delaunay
returns zero-area triangles.  `polygon_mesh` now drops triangles below
`1e-12 * scale^2` and wraps a remaining `TriMesh` topology error in
`MeshError`; the area check still rejects lost coverage.  Rectangle jobs use
the exact structured mesher and are unaffected.

### Measured comparison

15 mm, 0.5 mm wide microstrip on 0.254 mm RO4350B, 1 GHz.  Raster: 0.25 mm
cells, dense horizontal path, order 4, 182 unknowns.  Triangle: 0.25 mm target
edge, 240 triangles, 183 vertices, 302 unknowns (298 interior + 4 terminals),
28,920 triangle pairs, 2,643 near pairs, ~20 s assembly.

| Quantity | Raster | Triangle |
|---|---:|---:|
| `S11` | `0.027819 + 0.047435j` | `0.025373 + 0.042766j` |
| `S21` | `0.861300 - 0.505112j` | `0.858962 - 0.509619j` |
| `abs(S21)` | 0.998486 | 0.998723 |
| phase `S21` | -30.390 deg | -30.678 deg |

Maximum complex difference `5.03e-3`; triangle reciprocity `7.6e-13`,
passivity `1.93e-7`, unitarity `1.27e-6`.  The 6 mm line (13 raster vs 25
triangle unknowns) agrees to `9.9e-4` at 1/3 GHz.

### Mesh-bench validation and cell-count fix

Added `validation/mesh_bench/triangle_bench.py`: it runs the straight, coupled,
step and stub circuits, generates triangle jobs for requested
`triangle_max_edge_mm` values, and compares every frequency point with the fine
raster.  At 1 GHz the h-refinement gives `1.33e-2 -> 4.66e-3 -> 4.31e-3` for
straight and `1.36e-2 -> 4.71e-3 -> 4.34e-3` for coupled.  Step/stub appear to
move away from the 0.635 mm raster, but a 0.3175 mm reference shows the
opposite: the 0.635 mm triangle result agrees with the finer raster to
`1.78e-3` / `1.80e-3`, while the 0.635 mm raster differs by `1.46e-2` /
`1.19e-2`.  The original reference was under-resolved at the re-entrant
corners.

The run also caught a structured-mesher rounding bug.  `8.89 - 6.35` is
`2.5400000000000005`, so `(y1 - y0) / 0.635` became `4.000000000000001` and a
plain `ceil` added a fifth cell row.  `rectangle_mesh` now uses
`_cell_count()`, which rounds a near-integer ratio first and only adds a cell
when the rounded mesh is genuinely shorter.  Regression:
`test_tri_meshgen.test_near_integer_ratio_does_not_add_a_row`.

The 1/3/5/7 GHz matrix at `triangle_max_edge_mm = 0.635` reaches raw
`max |dS| = 2.89e-2` for straight/coupled and `3.36e-2` for stub at 7 GHz
against the 0.635 mm raster.  For straight/coupled this is a port-reference
delay, not a dispersion error: fitting the `S21` phase gives `0.724 ps` /
`0.727 ps` (about 0.12 mm) with less than `0.022 deg` residual.

The new `triangle_port_delay_ps` job/CLI option applies the standard phase-only
de-embedding `S' = D S D` with `D_i = exp(+j*w*delay_i)`; the default is zero.
For the 0.635 mm mesh, `0.362 ps` per port reduces the calibrated maximum
complex error to:

| case | 1 GHz | 3 GHz | 5 GHz | 7 GHz |
|---|---:|---:|---:|---:|
| straight | 3.43e-3 | 1.53e-3 | 9.22e-4 | 4.34e-3 |
| coupled | 3.46e-3 | 1.56e-3 | 1.65e-3 | 4.22e-3 |
| step | 1.55e-2 | 1.44e-2 | 1.61e-2 | 1.07e-2 |
| stub | 1.31e-2 | 8.58e-3 | 6.55e-3 | 1.07e-2 |

All calibrated entries are below `1.7e-2`.  The calibration is mesh-dependent:
recalibrate after changing `triangle_max_edge_mm`.  A 0.3175 mm raster gives
straight `7.25e-3 / 1.38e-2 / 1.62e-2` and step
`5.18e-3 / 8.95e-3 / 1.16e-2` at 3/5/7 GHz.  Stub at 7 GHz is near resonance
and remains the hardest case (`2.55e-2` raw against the finer raster); a
one-off `h = 0.45 mm` run moves the stub by `3.2e-2` against `h = 0.635 mm` and
`5.8e-2` against the 0.3175 mm raster, with the port chain growing from five to
six half-RWG edges.  That resonance is not converged at the available dense
mesh sizes.  An `h = 0.45 mm` straight check changes only `3.6e-3` against
`h = 0.635 mm`, so the far-from-resonance spatial convergence is solid.  See
`validation/mesh_bench/README.md` for the full table.

### 45-degree jog and open-stub filter

Added `validation/mesh_bench/triangle_bend45.py` and `triangle_filter.py` for
the two geometry/filter gates.

The 45-degree jog is a uniform-width 0.5 mm microstrip that shifts 0.5 mm
through a mitered 45-degree segment.  The 0.2/0.15 mm triangle meshes converge
to `5.6e-4 / 1.8e-3` (1/3 GHz), and `S21` agrees with the 0.1 mm raster to
`4.9e-3`.  The raw `max |dS|` is `7.1e-2`, dominated by the reflection of the
tiny `S11` against the raster's staircase; the triangle edge itself is
conformal and self-converged.

The open-stub notch filter uses a 0.635 mm triangle mesh at 1/3/5/7 GHz against
a 0.3175 mm raster.  Raw `max |dS|` is `1.80e-3`, `5.65e-3`, `1.14e-2`,
`2.55e-2`; with `0.362 ps` per port calibration it becomes `2.72e-3`,
`7.65e-3`, `8.53e-3`, `1.51e-2`.  At 7 GHz an 0.45 mm mesh gives `5.77e-2`
raw / `3.84e-2` calibrated, i.e. it moves away from the raster.  That stub
resonance remains not converged at the available dense mesh sizes.

The coupled-line bandpass (`triangle_coupled_filter.py`) uses two 2.54 mm wide,
10.16 mm long traces with a 1.27 mm gap and opposite-end ports.  The 0.3175 mm
raster gives `|S21| = 0.072 / 0.221 / 0.402 / 0.324` at 1/3/5/7 GHz.  The
0.635 mm triangle mesh has raw `max |dS| = 5.17e-3 / 2.82e-3 / 2.25e-2 /
2.45e-2`; at 5 GHz the 0.45 mm mesh improves this to `1.60e-2` raw and
`3.82e-3` with port calibration.  This is the first real coupled-line filter
topology validation; it still is not an optimised filter design.

### Vector copper and Gerber polygonisation

The triangle builder now accepts `copper_polygons` (outer ring plus optional
`holes_mm`) and `copper_gerber` (one file or a list per layer).  Boxes,
polygons and Gerber geometry are unioned per layer before meshing:

- `GerberLayer.polygons()` polygonises circular/rectangular strokes,
  C/R/O/P flashes and `G36` regions in file order;
- dark primitives union, clear primitives difference, so a clear region can cut
  a hole;
- the raster backend refuses both vector keys with a `triangle-only` error
  instead of silently dropping them;
- the GUI refuses vector jobs as CLI-only;
- `_cache_key()` hashes referenced Gerber files.

Tests: two new `tests/test_gerber.py` polygonisation cases (stroke/flash and
clear-polarity hole) and one end-to-end `copper_polygons`/`copper_gerber` job in
`tests/test_tri_job.py`.

### Tests and documentation

New `tests/test_trimesh.py` (7), `tests/test_rwg.py` (7),
`tests/test_tri_meshgen.py` (7), `tests/test_tri_assembly.py` (6) and
`tests/test_tri_job.py` (9): 36 triangle-focused cases, plus two
`tests/test_deembed.py` reference-plane cases and two `tests/test_gerber.py`
polygonisation cases.  `README.md`,
`docs/adaptive-meshing.md`, `docs/triangle-mesh-plan.md` and
`src/mom2d/job.py` document the mode, scope and measured slice.

### Full suite

`526 passed in 1683.07 s (28:03)` on 2026-11-13, Python 3.11.5,
`PYTHONPATH=src`, on the final tree.  The delta is 485 baseline + 36 triangle
tests + 2 deembed tests + 2 Gerber polygonisation tests + 1 GUI refusal test =
526.  `flake8 --select=F,E9 src tools tests` and the new
`validation/mesh_bench/triangle_bench.py` are clean.

## 2026-11-12 — review findings 1–10, test and documentation gaps

Scope: the complete tree `PCB_MoM_Triangle`.  The directory is not a Git
repository, so this file is the change record.  A full backup was taken before
the first edit (`PCB_MoM_Triangle_backup_2026-11-12.zip`, ~13.8 MB).

Every code finding below has at least one new regression test that fails on the
old behaviour; existing tests that already covered the same path are listed
where relevant.  Finding 8 is a documentation correction.  The focused test
counts are from the runs during the change; the full-suite result is at the end.

### Findings

| # | Module | Defect | Fix | Regression test |
|---|---|---|---|---|
| 1 | `job.py` | A copper or `copper_masks` layer outside the dielectric interfaces was silently assembled at `z = 0`, on top of layer 0. | `load_job` resolves every copper key against `zmap` (interfaces `0..n-1` plus `copper_z_mm`); an unknown key is a `JobError` naming `copper_z_mm`. `build` applies the same check to raster mask layers. | `test_job.test_copper_layer_without_a_z_position_is_refused`, `test_copper_z_validation` |
| 2 | `gerber.py` | The FS parser ignored leading/trailing zero omission, absolute/incremental mode and independent X/Y formats.  Trailing-omission and mixed-format files were read with wrong dimensions. | `_State` stores `fmt_int_x/fmt_dec_x`, `fmt_int_y/fmt_dec_y` and `zero_omission`; `number()` pads left (`L`) or right (`T`) and uses the axis format, including I/J offsets.  FS `A`/`I` sets `relative`. | 3 new cases in `test_gerber.py` (trailing omission, incremental, separate X/Y); 8 passed |
| 3 | `export.py` | Copper centred on a dielectric interface was considered "not inside" both layers, so two substrate boxes overlapped the trace. | `board_bodies` carves any copper with `zb < z_hi` and `zt > z_lo` out of both adjacent dielectrics; the split uses clamped copper z values. | `test_export_presets.test_copper_on_a_dielectric_interface_does_not_overlap` |
| 4 | `gui/app.py` | The result listbox parsed label text (`int(label[1])`, `int(label[2])`), transposing S12/S21; labels above 9 ports were ambiguous (`S110`). | New `gui/results.py` generates labels *with* their `(row, column)` indices; the app uses `trace_labels`/`default_labels` and a label→trace map.  10+ ports use `S1_10`. | 4 cases in `test_gui_results.py` |
| 5 | `job.py` | Via and port entries lacked required-field and numeric/domain checks; a via outside the grid produced an opaque failure or a mismatched vertical/cell position. | `load_job` validates `layer`, `x_mm`, `y_mm`, `r_mm`, `to_layer`; `build` clamps the via cell on both axes and uses the same clamped node for the vertical chain and its weld.  Out-of-grid vias are a `JobError`. | `test_via_required_fields_and_layer_are_checked`, `test_via_outside_the_grid_is_refused`, `test_via_at_the_domain_edge_is_clamped_to_the_last_row` |
| 6 | `job.py` | The via-to-plane weld iterated only `job.copper`, so a raster `copper_masks` plane was passed through; a plane between via nodes was silently skipped instead of reporting the modelling gap. | The weld iterates all copper masks; `copper_masks` layers take part in `zmap`; a plane off a via node raises `JobError("… not on a via node …")`. | `test_layout_masks.test_mask_plane_takes_part_in_via_weld`, `test_job.test_plane_off_a_via_node_is_refused`, `test_grv_midplane_weld_matters` |
| 7 | `ports.py` | `direction` flipped the measured current but not the voltage, making the impedance direction-dependent and a reciprocal Z antisymmetric. | `DeltaGapPort.voltage` and `ModalPort.voltage` apply `direction`, like `current`; the excitation stays physical.  `analysis.solve_ports` now builds the diagonal port-voltage matrix from `voltage()`, so Z transforms as `D Z D` and a one-port flip leaves Z unchanged. | 3 cases in `test_ports_direction.py` |
| 8 | `load.py` | The `C = 0` docstring claimed an open circuit; the code omits the `1/(jwC)` term, which is a series short. | Docstring corrected to say C = 0 is a short, not an open. | documentation (no code change) |
| 9 | `export.py` | STEP `DIRECTION` vectors were formatted with the millimetre helper, multiplying every unit normal by 1000. | New `_real()` writes dimensionless reals; `direction()` uses it.  `_mm()` remains for coordinates. | `test_export.test_directions_are_unit_vectors` |
| 10 | `multiport.py` | `PortMatrix.passivity()` measured the deviation of the column power sums from 1, which misses correlated columns; a network with `sigma_max > 1` could read as passive. | `passivity()` returns `max(0, sigma_max(S) - 1)`; new `unitarity()` returns the largest element of `S^H S - I`.  `tools/check_multiport.py` prints both and gates the Thevenin case on them. | 4 cases in `test_multiport.py` |

### Quality fixes

- `fft.py`: removed the unused `mirror` local in `build_tables`.  BiCGStab now
  stops when `omega` is undefined (`<t,t> = 0`) and keeps the alpha update
  instead of dividing by zero in the next `beta`; the existing rho/denominator
  guards remain.  Regression: `test_phase4.test_bicgstab_stops_when_omega_is_undefined`.
- `greens/layered.py`: the PEC-short divide warning at the plane-admittance
  branch is wrapped in `errstate` (the infinity is physical); dead locals
  (`direct`, `g_te`, TE reflections, `thick`, `eps_s`, `mu_s`) were removed.
- `tests/test_line_port.py` and `tests/test_port_load.py` now check
  `unitarity()` where they meant losslessness; the old `passivity()` assertion
  measured something else and became trivially true.
- Unused imports and locals removed across `aperture.py`,
  `aperture_coupling.py`, `basis.py`, `touchstone.py`, `greens/magnetic.py`,
  `gui/state.py`, `job.py`, `tools/` and `tests/`.  `flake8 --select=F,E9 src
  tools tests` is clean.  Six f-strings without placeholders and the remaining
  unused locals in tools were fixed with it.

### Tests added or extended

| File | Cases |
|---|---|
| `tests/test_gerber.py` | 3 (trailing zero omission, incremental, separate X/Y) |
| `tests/test_job.py` | 5 (layer z, via fields/layer, out-of-grid via, edge clamp, off-node plane) |
| `tests/test_layout_masks.py` | 1 (mask plane takes part in the via weld) |
| `tests/test_export.py` | 1 (unit DIRECTION vectors) |
| `tests/test_export_presets.py` | 1 (interface copper does not overlap) |
| `tests/test_gui_results.py` | 4 (new file) |
| `tests/test_multiport.py` | 4 (SVD passivity, lossy, unitary, circulator) |
| `tests/test_ports_direction.py` | 3 (new file; includes a one-port solve with a flipped reference) |
| `tests/test_phase4.py` | 1 (BiCGStab omega breakdown) |

### Documentation

- `README.md`: restored-module statement corrected (`postprocess.py` is still a
  phase-6 stub; `sweep.py` and `cli.py` are present and used), suite count and
  history updated, this file linked.  The quick start now uses `pytest` with
  `PYTHONPATH=src`; the old `unittest discover` command failed on
  `tests/test_export.py`, which does not add `src` to the path itself.
- `docs/testing.md`: suite count and measured runtime updated.
- `docs/gui.md`: `lumped`/`copper_z_mm` limitation stated precisely (no editor;
  a GUI save drops them).
- `docs/changelog.md`: this file.

### Full suite

`485 passed in 1307.88 s (21:47)` on 2026-11-12, Python 3.11.5,
`PYTHONPATH=src`, on the final tree.  All 23 new tests are included.  The
pre-review backup collects 462 tests, so the delta is exactly these 23.  The
earlier 448 count was the last recorded run on 2026-11-10; 14 tests of
intervening work had already been added before this review began.
