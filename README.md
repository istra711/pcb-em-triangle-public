# mom2d — 2.5D Planar MoM EM Simulator for Multilayer PCBs

`mom2d` is a 2.5D planar method-of-moments (MoM) electromagnetic simulator for
multilayer PCBs: stackup editor, rectilinear / triangle copper meshing, layered
Green's functions, via and port models, sparse/FFT/Toeplitz solvers, Touchstone
I/O and a Tk desktop GUI with layout preview, S-parameter viewer and 2-port TRL
calibration.

> **Public export.** This repository contains the documentation, validation
> data, tests, tools and examples of the project — **everything except the
> solver source folder `src/`**. The ready-to-run Windows GUI is provided as a
> prebuilt executable in the `release/` folder; the results and reports in
> `validation/` can be inspected directly. CST and HFSS project files and
> solver-control code are intentionally not part of this repository.

## Windows GUI executable

The prebuilt EXE is located in the **`release/` folder** of this repository:
[`release/mom2d-gui-v0.1.7-windows-x64.exe`](release/mom2d-gui-v0.1.7-windows-x64.exe)
(98.4 MB single-file PyInstaller build, no Python installation required;
unsigned binary, Windows SmartScreen may ask for confirmation;
SHA-256 `9ecf6233561d4238904bbb46c29ab801a0c770e471088fd1480ea2d0c7c39a5f`).
**Version 0.1.7 exposes the v0.1.6 solver changes in the GUI:** the Solver
tab has a **via weld** selector (`auto` default = charge-neutral welds,
interior vias snap to a cell edge; `legacy` = v0.1.5), and a **Run outputs**
box with *Export far field* (theta/phi steps): a Run writes
`<touchstone>.farfield.npz`, logs radiated/accepted power and the energy
balance per frequency and port, and says `VALIDATED` only when the balance
passed with neutral welds (otherwise `WARNING`).  Warnings appear for
adaptive/line-port/triangle/PEC-top jobs and for the deprecated
`solver.via_surface`.  Tooltips, F1 help and the formats dialogue are updated.
**Version 0.1.6 corrected via S-parameters:** vias are welded
charge-neutrally (ADR 0016) in every job, so results of jobs with vias differ
from v0.1.5 (a signal via to an inner strip transmits 0.9997 instead of 0.19
at 1 GHz; a grounding via now shorts its line); `solver.via_weld = "legacy"`
reproduces v0.1.5.
Earlier features: the Gate 4 Schwarz preconditioner, the Gate 6 loss and
radiation checks, the ADR 0014 multi-dielectric via support, the opt-in
Tree/Loop vertical basis in the job solver, layered top-interface far-field /
radiated-power validation, surface-current maps with NPZ/CSV/PNG export and
the GUI **Currents** tab, plus the GUI speed presets: automatic single-thread
cap per parallel frequency worker, opt-in **Fast tol (1e-6)** for iterative
GMRES, and the `preconditioner` selector (`off` default, `schwarz` opt-in for
single-plane planar irregular blocks).
Open an example job from
[`examples/gui/solver_tests/`](examples/gui/solver_tests/) via *File → Open*,
then press **Check** or **Run**. The executable contains the GUI and the full
solver backend.

---

## Background: an AI feasibility study

This project started as a **feasibility study: can an AI independently develop
a non-trivial electromagnetic solver?** The target was a complete, testable
2.5D MoM simulator — from the discretisation and layered Green's functions
through ports, vias, solvers, Touchstone output, a GUI, automated tests,
external validation against openEMS, and full documentation.

The work was carried out by AI coding agents in a long-running repository loop.
Humans set the requirements and acceptance gates, reviewed results, made
architectural decisions, and challenged claims that looked wrong. The AI wrote
code, tests, experiments, analysis scripts and documentation, and iterated on
failures. A strict evidence discipline was part of the experiment:

- every phase is closed by an **acceptance gate** with measured numbers
  (`validation/acceptance.md`), not by "the code runs";
- claims are checked against analytical exact answers and the openEMS reference
  before they are used;
- wrong hypotheses are withdrawn explicitly and kept in the record
  (`docs/changelog.md`, ADRs) instead of being edited away.

The experiment also shows the limits honestly: the Gate 7 transition took many
iterations and more than forty via/ground variants before the missing piece —
**charge-neutral via welds** (ADR 0016) — was found, and several intermediate
line-extraction results had to be retracted. The result is both a working
solver and a documented case study of what long-horizon AI-assisted numerical
engineering can and cannot do on its own. It is a research prototype, not a
commercial EDA product.

---

## Status at a glance

| Gate | Subject | Status |
|---|---|---|
| 0 | Contracts and units | **PASS** |
| 1 | Discretisation and rooftop geometry | **PASS** |
| 2 | Free-space full wave (Sommerfeld, dipole) | **PASS** |
| 3 | Layered Green's function kernel | **PASS** (complex images dropped) |
| 4 | FFT acceleration | **PASS** (2026-12-15) — FFT matvec matches dense to **8e-16**; mask-aware overlapping Schwarz RAS preconditioner: irregular 3496-unknown benchmark, plain GMRES not converged in 600 iterations → **39 iterations** (residual 8.0e-7), **≥15.4× fewer** |
| 5 | Ports and S-parameters | **PASS** (2026-12-15) — `Z0` **+0.6 %** vs. Hammerstad; plain-line/open-stub checks pass; neutral local-ground pad ports; multi-dielectric vias implemented per ADR 0014 (2-eps via L **0.295–0.297 nH** vs 0.2836 analytic; 2-eps S reciprocity **2.7e-11**, column power **0.999993**; robustness matrix PASS) |
| 6 | Loss and radiation | **PASS** (2026-12-15) — dielectric band/`tan_d` ratios **1.000**; dielectric + copper **0.933–0.986** over 1–10 GHz; raised dipoles above PEC within 10 % of image theory (−5.0 % / +7.7 %) |
| 7 | End-to-end stripline → via → microstrip | **PASS at 1–10 GHz** against the openEMS reference (ADR 0016, 2026-12-14) |

The current Gate 7 table, raw JSON results and all previous findings are in
[`validation/acceptance.md`](validation/acceptance.md) and
[`validation/gate7/SUMMARY.md`](validation/gate7/SUMMARY.md).

Current release: **v0.1.7** (2026-12-19), the GUI for the v0.1.6 solver
changes: **via weld** selector (`auto`/`neutral`/`legacy`), *Export far field*
with an energy-balance check printed as `VALIDATED`/`WARNING` in the Run log,
warnings for `legacy` welds and deprecated `via_surface`, updated tooltips
and F1 help.  v0.1.6 added charge-neutral via welds in every job (corrected
via S-parameters), the far-field / radiated-power export, tree/loop node
welds and the `via_surface` deprecation; v0.1.5 (2026-12-15) added the GUI
speed presets, surface-current maps and the **Currents** tab.
See [`docs/changelog.md`](docs/changelog.md) for the release notes.

---

## What the solver can do

- **Geometry and stackup:** multilayer dielectric stacks (`h`, `eps_r`,
  `tan_d`), top/bottom `open` or `pec`; rectangular copper, raster/Gerber
  masks, and an optional triangle/Gmsh mesh backend.
- **Numerics:** mixed-potential EFIE with rooftop basis functions and terminal
  ramps; layered Green's functions with surface-wave pole handling; Galerkin
  quadrature; dense LU oracle, FFT-accelerated operator, block-Toeplitz direct
  solve for regular strips, GMRES and opt-in overlapping Schwarz RAS
  preconditioning (single-plane planar blocks); opt-in charge-normalised
  Tree/Loop vertical basis in the job solver (default: tents).
- **Solver speed controls:** parallel frequency pools automatically cap each
  worker to one terminal thread (sequential and single-frequency runs keep the
  configured value, 8 by default); the GUI offers an opt-in **Fast tol (1e-6)**
  preset for iterative GMRES (default remains `1e-9`; direct Toeplitz/BTTB/LU
  paths ignore tolerance) and a `preconditioner` selector (`off` default,
  `schwarz` opt-in for large irregular single-plane planar blocks; vias and
  multi-plane blocks are refused).
- **Components and ports:** line / gap / frill / coaxial and via ports, local
  pad ports, thin-wire and surface vias, stitching vias, series and shunt
  lumped RLC components.
- **Outputs:** Touchstone `.sNp`, JSON reports, CSV data, STL/STEP export of
  board geometry, built-in S-parameter/Smith-chart plotting, and raster
  surface-current maps (complex `Jx`/`Jy` plus via currents) exported to
  compressed NPZ/CSV and rendered in the GUI **Currents** tab or with
  `tools/plot_current_map.py` (magnitude dB/linear/phase, arrows, copper/port/
  via overlay; PNG/PDF).  Since v0.1.6: `run --far-field out.farfield.npz`
  exports `E_theta`/`E_phi` at 1 m,
  radiated power, accepted port power and an energy-balance check per
  frequency/port (`mom2d.farfield.v1`), computed at solve time from the
  rooftop and via currents; `line` ports are refused (see
  `docs/notes/far-field-export.md`).
- **GUI:** Stackup, Grid & sweep (grid, meshing, solver), Layout editor with
  Gerber/STEP-outline import, Ports, Run log, Results viewer with markers and
  curve fit, a Currents tab (surface-current maps with arrows, copper/port/via
  overlay, dB/linear/phase, PNG/PDF and CSV export), a 2-port TRL calibration
  tab, and the Solver panel's **Fast tol (1e-6)** preset, `preconditioner`
  selector, Toeplitz/terminal-thread controls, **via weld** selector and
  **Run outputs** box (*Export far field* with theta/phi steps; the Run log
  shows the per-frequency/port balance check and marks a result `VALIDATED`
  or `WARNING`).

![Solver slice: strip, via and layered ground with the frill port](docs/figures/report/fig02-geometry.png)
*Solver model: a multilayer PCB is reduced to planar metal layers separated by
layered Green's functions; ports, vias and lumped gaps are included in the EFIE.*

---

## GUI gallery

The Tkinter desktop GUI is a job editor and a front-end to the CLI solver (the
solver runs in a child process, so the window stays responsive). These
screenshots show the ring-resonator example from
[`examples/gui/solver_tests/`](examples/gui/solver_tests/) (a 40 × 24 mm
4.4-permittivity board with a 3 GHz square ring resonator, port P1/P2).

See the dedicated GUI solver-test page
[`examples/gui/solver_tests/README.md`](examples/gui/solver_tests/README.md)
for the complete set of example projects: 50 Ω lines at 0.5/0.1/0.05 mm,
coupled pair, U-bend, stub notch, patch antenna and the ring resonators
(including the 21-point vector-fit sweep).

| Layout editor | Results viewer |
|---|---|
| ![Layout tab](docs/figures/gui/gui_layout.png) | ![Results tab](docs/figures/gui/gui_results_ring21.png) |
| Copper rectangles and ports on the solver grid. Gerber and STEP outlines can be imported; rectangles can be drawn, edited and deleted. | Saved S-parameters (`ring_resonator_V2log21.s2p`, 21 points) with curve fit enabled: dB/linear/Smith views, markers, peak/min search and curve fitting. |

| Grid & sweep → Meshing | Calibration |
|---|---|
| ![Meshing tab](docs/figures/gui/gui_meshing.png) | ![Calibration tab](docs/figures/gui/gui_calibration.png) |
| Mesh mode (uniform, subgrid, auto, triangle), run-time estimate, mesh advice and triangle backend options (dense or ACA matrix). | 2-port TRL calibration (Thru/Reflect/Line + DUT) and multi-port de-embedding workflow. |

More details of every control and workflow are in [`docs/gui.md`](docs/gui.md).

---

## Simulation results

### Gate 7: stripline → via → microstrip against openEMS

The headline validation is the published openEMS stripline-to-microstrip
transition (5 mm lines with the via in the middle, `ems_strip2msl_5mm.csv`).
The MoM result is obtained **without port references**: each line is fed by a
series gap, the waves are fitted on the strip layer between gap and via, and
the two excitations give the S-matrix at the ±5 mm reference planes. Every via
is connected with a **charge-neutral weld** (`q(h) + w q(v) = 0`, ADR 0016),
so the middle ground carries the proper return current.

![Gate 7 validation](docs/figures/gate7_validation.png)

| f / GHz | MoM `|S11|` | openEMS `|S11|` | `ΔS21` / dB | `Δarg S21` / ° | Gate |
|---:|---:|---:|---:|---:|---|
| 1 | 0.0072 | 0.0171 | +0.005 | −0.5 | PASS |
| 2 | 0.0062 | 0.0157 | +0.001 | −1.0 | PASS |
| 3 | 0.0080 | 0.0157 | −0.000 | −1.4 | PASS |
| 4 | 0.0113 | 0.0183 | −0.007 | −2.0 | PASS |
| 5 | 0.0152 | 0.0222 | −0.013 | −2.6 | PASS |
| 6 | 0.0182 | 0.0263 | −0.020 | −3.0 | PASS |
| 8 | 0.0189 | 0.0349 | −0.039 | −3.8 | PASS |
| 10 | 0.0325 | 0.0576 | −0.060 | −4.6 | PASS |

Model: 0.25 mm cells, 6.5 mm middle plane (margin 12), `nseg = 2`, quadrature
order 5, 40 cells per line. Gate criterion: `|ΔS11| < 0.05`,
`|ΔS21| < 0.5 dB`. Maximum deviations are **0.025** in `|S11|` and
**0.060 dB** in `|S21|`, both at 10 GHz. The phase difference (−0.5° to −4.6°)
is inside the openEMS reference's own mesh convergence (5.44° between the
250 µm and 125 µm reference meshes at 10 GHz).

Checks and history: the same measurement with the old welds gives
`|S11| = 0.105` at 1 GHz and `0.582` at 5 GHz; a longer line (`--nside 48`) at
10 GHz gives 0.0316 against 0.0325; a wider middle plane (`--margin 16`) at
5 GHz gives 0.0178 against 0.0152 (both PASS). Raw per-frequency results are in
[`validation/gate7/waves/`](validation/gate7/waves/), the full derivation and
consequences in [`docs/adr/0016-neutral-welds.md`](docs/adr/0016-neutral-welds.md).

### Test PCB with lumped components

![Test PCB S-parameters](docs/figures/test_pcb_lumped_s.png)

A 5.5 × 3.5 mm test board on 0.5 mm FR4-like substrate (`eps_r = 3.66`) with a
0.5 pF series capacitor across an x-gap and a 1 nH series inductor across a
y-gap. The through path shows the expected low-pass behaviour: `|S21| =
−9.99 dB` at 1 GHz, a match at 5 GHz (`|S11| = −17.15 dB`, `|S21| = −0.09 dB`)
and `|S21| = −0.98 dB` at 10 GHz. Geometry, data and Touchstone files:
[`docs/notes/lumped.md`](docs/notes/lumped.md),
[`docs/figures/test_pcb_lumped_3d.png`](docs/figures/test_pcb_lumped_3d.png).

### Other validation highlights

- **Stripline exact-answer check:** with two analytic PEC planes the current-
  profile estimator returns `eps_eff = 3.6687 / 3.6686 / 3.6685` at 1/2/3 GHz
  (+0.24 % against exactly 3.66, flat in frequency).
- **Meshed-ground stripline:** after restricting the profile to the strip layer
  (the ground return current is no longer added), the stripline returns
  `eps_eff = 3.6619`; the microstrip line gives about 2.78.
- **FFT vs. dense:** the FFT operator agrees with the dense reference to
  `1e-15` on the transition and `1e-12` on the finite-ground fixture.
- **Gate 4 preconditioner:** mask-aware overlapping Schwarz RAS reduces the
  irregular stub-notch benchmark (40 mm line + 10 mm open stub, 3496 unknowns,
  1 GHz) from not converged in 600 GMRES iterations (residual 0.148 on a
  deterministic complex RHS) to **39 iterations** (residual 8.0e-7, 3.23 s plus
  1.20 s patch build for 18 patches), i.e. **≥15.4× fewer iterations**; full-plane
  circulant and near-field band remain measured negative results.
- **Gate 5/6 numbers:** microstrip `Z0` is +0.6 % against Hammerstad at
  0.125 mm / 4 rows; dielectric attenuation matches exact `alpha_d` at
  1/2/5/10 GHz for `tan_d` = 0.01/0.02/0.04 (ratio 1.000, 16/16 PASS);
  dielectric + copper attenuation is 0.984 / 0.986 / 0.980 / 0.933 of
  `alpha_d + R_s/(2 Z0 w)` at 1/2/5/10 GHz; raised dipole resistance above
  PEC matches image theory within 10 % at `h = lambda/4` and `lambda/2`;
  free-space far-field/radiated-power matches the analytic short dipole to
  **0.999933** and hemisphere/full **0.500014**; layered far-field
  (`green=LayeredGreen`/`stackup`, top interface): PEC image pattern rel diff
  **1.5e-15/3.0e-15** and power-ratio error **1.5e-6/4.2e-6**, grounded
  RO4350B slab broadside analytic `1+R` diff **2.8e-17**, open homogeneous air
  **3.6e-16**; buried sources refused and guided surface-wave power not
  included.  Job far-field export (2026-12-18): solved-dipole far-field power
  vs MoM `0.5 Re(V I*)` **0.994-1.000**, vertical via currents vs image theory
  **4.6e-12**.  The energy balance exposed that the job path did not weld
  vias charge-neutrally (ADR 0016); fixed in v0.1.6 (2026-12-18/19):
  via-fed air stubs close the balance to
  **0.995-0.9997** (strip-end and interior vias, mirror pairs 3e-13 /
  2e-14), a signal via to an inner strip transmits **0.9997** at 1 GHz
  (legacy weld 0.19), a grounding via shorts its line (`|S21|` 0.054 vs
  analytic ~0.07, legacy 0.999), and a 6 mm signal-via link matches an
  independent transmission-line model to 0.005 / 3.9 deg at 1-5 GHz
  (`tools/check_via_link_tl.py`).  `solver.via_surface`, which compensated
  the old weld, is deprecated; the tree/loop vertical basis now takes the
  neutral node welds (tent vs tree/loop agree to 4e-12).
- **ADR 0014 multi-dielectric via:** per-layer full-stack vertical tables with
  reciprocal `-r_tm` cross-layer continuation and scalar `u/v` charge kernel;
  2-eps via inductance **0.295007–0.296979 nH** across `n_z=10/18/26`,
  `nseg=2/4/8` (4.71 % worst error vs 0.2836 nH analytic, 0.70 % spread);
  2-eps two-port reciprocity **2.73e-11**, max column power **0.999993**;
  tree/loop basis reduces vertical condition ratio 3.41e4 -> 15 with same-layer
  L unchanged; robustness matrix (unequal/3-layer/inner signal via) PASS.
  The tree/loop basis is opt-in in the job solver (`solver.vertical_basis =
  "tree_loop"`, default tent): dense/FFT S-parameters are invariant to
  **6.1e-15 / 1.5e-11**, the vertical block condition drops **7.78e3 -> 8.48**,
  and one-to-many node merges are refused; the default tent path is unchanged.

---

## Repository layout

| Path | Contents |
|---|---|
| [`docs/`](docs/) | Architecture Decision Records ([`docs/adr/`](docs/adr/)), Gate 7 reports (ODT/PDF, DE/EN), implementation reports, design notes, GUI manual, figures |
| [`validation/`](validation/) | Acceptance gates (`acceptance.md`), openEMS reference data, Gate 7 raw JSON results, benchmark JSON, historical reports |
| [`tests/`](tests/) | test suite sources (85 test modules): geometry, Green's functions, assembly, FFT, ports, vias, GUI, jobs, exports |
| [`tools/`](tools/) | validation and check scripts, benchmarks, report builders, solver-test project generators |
| [`examples/`](examples/) | GUI projects (ring resonator, coupled lines, filters, patch, stub, U-bend), Gerber/STEP examples, report figure scripts; solver-test projects in [`examples/gui/solver_tests/`](examples/gui/solver_tests/README.md) |
| [`release/`](release/) | prebuilt Windows GUI executable (`mom2d-gui-v0.1.7-windows-x64.exe`) |

**What is not here:** `src/` (the solver source), CST/HFSS project files,
solver-control scripts for commercial tools. The public repository is the
documentation, validation, tooling and prebuilt-executable part of the project.

---

## Documentation map

- [`validation/acceptance.md`](validation/acceptance.md) — measured gates 0–7
  and the complete evidence trail.
- [`docs/adr/`](docs/adr/) — architecture decision records (ADR 0001–0016);
  ADR 0016 describes the charge-neutral welds and the Gate 7 solution.
- [`docs/changelog.md`](docs/changelog.md) — chronological findings,
  corrections and withdrawn claims.
- [`docs/gui.md`](docs/gui.md) — GUI reference and automation.
- [`docs/Gate7_Findings_and_Plan_EN.pdf`](docs/Gate7_Findings_and_Plan_EN.pdf)
  and [`docs/Gate7_Befund_und_Plan.pdf`](docs/Gate7_Befund_und_Plan.pdf) —
  Gate 7 findings and plan (English / German).
- [`validation/gate7/waves/`](validation/gate7/waves/) — raw Gate 7 results.
