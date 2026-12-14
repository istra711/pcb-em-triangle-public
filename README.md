# PCB EM Simulation Project

2.5D planar method-of-moments EM simulator for multilayer PCBs, plus the
documents that specify it.

**Status: gates 0-3 closed.  Gate 4 partial (FFT path exact, preconditioner open).
Gate 5: `Z0` is +0.6 % high against Hammerstad at 0.125 mm / 4 rows (the +3.3 %
line was the 0.25 mm / 2-row mesh), and the S-parameters reproduce the openEMS
reference on a plain matched line at 1/2/5 GHz.  Gate 6: dielectric and copper
loss are gated (0.951 and 0.993).  Gate 7 open: the 5 mm reference-plane
transition passes at 1 GHz (0.0283 / 0.9996) but 2-10 GHz fail on the
junction/local-ground-return path (5 GHz 0.3414 / 0.9327).  AP 3b is partially
implemented: the one-row junction rule passes the 6 mm link at 3/5 GHz
(0.984 / 0.993) and keeps the 5 mm hybrid at 0.2318 / 0.9645 at 5 GHz; the
1 GHz link (0.731) and the 2-10 GHz transition remain open.  AP 5 is negative;
next is the full AP 3b system matrix or the solid-conductor via.  **Reference
audit (2026-12-13):** the original openEMS CSV has its planes at **±10 mm**,
not ±5 mm (`MeasPlaneShift` is from the port start); the 5 mm reference is
`validation/reference/ems_strip2msl_5mm.csv`.  The 1 GHz pass remains, but the
phase error grows to −44° at 5 GHz (stripline/port/transition).  Sonnet
Lite/HFSS/CST resolve the two cross-sections: the **published Gate 7
reference** (tutorial `StripLine2MSL.m`, no air gap) is the symmetric
52.03/3.66 line, and the MoM 52.95/3.66 matches it.  The **like-for-like
model** (`lfl_strip2msl.m`, 0.750 mm air gap) is 63.56-64.66/3.35-3.37, but
its height=512 port launches the symmetric mode, so that CSV is unusable.
The Gate 7 pair is like-for-like; the 0.5-0.9 nH AP 1 series L is the
**via/return**; the pad fixture shows only ~0.11 pF shunt and the via barrel
only 0.13 nH, so the remaining error is in the **junction model itself**: the
same pad on a straight stripline reflects only 0.0246 at 5 GHz, and the
junction de-embedding gives MoM 1.00 nH against CST 0.32 nH.  Denser stitching
(0.3819/0.3599), a finer grid (0.3213) and **finer via segmentation**
(`nseg` 2/3/4/6 -> 0.3414/0.3952/0.4105/0.4504) all fail or make it worse: the
model **systematically over-inducts**, so the return path is too weak rather
than the via too coarse.  An area contact (via on the terminal ramp *plus* the
adjacent full rooftop) gives 0.3787, also worse.  The corner charge was measured
next (`tools/check_corner_charge.py`): the horizontal and vertical divergences
carry the **same sign** (−4000 and −2611 1/m), so the corner charge energy is
×2.73; neutralising it (`vertical.Z_SEGMENT_SIGN = -1`, ×0.12) gives
0.4189/0.8981, also worse.  Every geometric and basis degree of freedom has now
been measured, and the baseline is a local optimum.  What remains is the
**return path being too weak**, quantified by the CST junction de-embedding as
−0.68 nH and −0.81 pF, with both growing under refinement.
**CST full transition (2026-12-13):** the full 5 mm stripline +
via + 5 mm microstrip passes the Gate 7 magnitude gate at 1-6 GHz
(5 GHz 0.0546 / 0.9990 vs 0.0222 / 1.0004) and fails only 8/10 GHz S11.
The reference is achievable; the MoM 0.3414 is the via/junction model.
**Line audit withdrawn (2026-12-14):** the MoM's two-length `eps_eff` values
(3.55-4.33) **exceed the material value 3.66**, which a quasi-TEM mode cannot —
the stripline is fully embedded and must return exactly 3.66.  The extraction is
therefore miscalibrated (about +3.6 % in phase, i.e. a third of a degree over
4 mm at 1 GHz) and every `eps_eff` from it is void, together with the "line is
22-28 % too dense" conclusion and the "meshed ground does not screen"
explanation.  What the physics says instead: the model has too much L per
length (+18.9 %) and slightly too much C (+4.3 %), which points at the magnetic
coupling between trace and meshed ground.  Next is a **direct propagation
measurement on a long stripline**, without pads and without the two-length
method; it must return 3.66 before any microstrip claim.  **Test 1 and Test 2 (2026-12-14): the core is sound, the meshed ground is guilty.**  Both read the propagation constant directly from the current distribution of a long stripline (estimator self-tested to 1e-13): Test 2, two analytic PEC planes (`top="pec"`), gives `eps_eff` = **3.6687 / 3.6686 / 3.6685** at 1/2/3 GHz (+0.24 %, flat); Test 1, meshed top ground plus stitches, gives **4.613 / 4.831 / 6.634** (+26 / +32 / +81 %, rising with frequency).  `tools/check_stripline_mode.py`, `tools/check_stripline_pec.py`, gate in `tests/test_eps_bounds.py` (stripline exact-answer test `xfail(strict=True)` until fixed).  Next: Test 3 (plane-spacing/cell ratio, quadrature 6-8) and Test 4 (static C against the 2D cross-section).  Details:
`validation/gate7/SUMMARY.md`, `docs/Gate7_Befundpruefung_2026-12-14.odt`.
Details: `validation/gate7/cst/` (CST project/data files are local only, not in the repository; see `docs/changelog.md`).  The CSV is
line-referenced at 52.03, not 50; renormalising to 52.03 gives 0.349 vs
0.341 at 5 GHz.  The AP 3
surface-charge route was aimed at the old ΔC diagnosis.  The suite is green:
693 tests (2026-12-13, 25:40; the first run had 691 passed and 2 job-level
surface-via failures, fixed by making the hybrid coupling an explicit
`surface_hybrid` opt-in -- `test_via_surface_job.py` is now 3/3, 279 s).  The
23 targeted `test_merge_split` / `test_ground_transition` / `test_via_surface`
tests plus the 3 job tests are green (26 passed, 330 s), and the full suite's
other 690 tests were already green.  The gates are recorded in
`validation/acceptance.md`, the review and the current suite run in
`docs/changelog.md`.**

Landed 2026-11-02: a 50 ohm **4-port** (`src/mom2d/multiport.py`), **STL/STEP
export** with named parts (`src/mom2d/export.py`), and a **5x assembly
speed-up** (the interior kernel table was 94.5 % of the cost).  The literal
50 mm x 10 mm board still needs a CG-FFT assembly - see ADR 0010/0011.

Landed 2026-12-09: performance phases 0-2 - a reproducible benchmark harness
(`tools/bench_mom.py`, `validation/perf_baseline.json`), array-backed triangle
moments with sorted duplicate scatter (1.17x at N=1480), a triangle mesh cache,
and an adaptive sweep with rational interpolation, warm start, a full-grid
guard and an ABS-style coarse seed (61-point line: 33 solves / 109.9 s against
61 / 204.2 s, `max |dS| = 0.0413`).  A 0.05 mm raster point did not finish in
30 min; a 0.1 mm profile splits 131.5 s into 9.9 s assembly, 21.9 s FFT table
and 99.8 s GMRES (559/574 iterations), so the iterative solve is the first
blocker for fine raster grids, the table second.  A GMRES tolerance sweep on
the same point measures 136.3 s / 105.3 s / 65.9 s / 60.3 s at 1e-9 / 1e-7 /
1e-6 / 1e-5; the 1e-6 run differs from 1e-9 by `max |dS| = 1.6e-7`, so 1e-6 is
the recommended fast setting until the gates are repeated.  `--solver-tol 1e-6`
applies it; the default remains 1e-9.  A **direct Toeplitz fill**
(`toeplitz_direct="auto"`, up to 3000 unknowns, single-plane) now builds the
dense horizontal block offset-by-offset from the kernel tables and solves with
one LU: the 0.1 mm point takes **7.5 s** instead of 136.3 s at 1e-9,
`max |dS| = 7.8e-11`; the FFT table drops from 21.9 to **1.6 s** (a chunk
cache reuses the neighbouring offsets' Green arrays) and the terminal strip
halves on a symmetric layout (assembly 3.8 s).  With
`--toeplitz-max 20000 --terminal-workers 8`, the **0.05 mm** line (N=9510)
first ran in 82.0 s with a dense LU (assembly 32.7, table 8.7, fill 7.0, LU
33.7; 1.7 GB peak) instead of >30 min.  A regular strip now uses a
**block-Toeplitz direct solve** instead: 499 columns x 19 unknowns, an Akaike
block-Levinson recursion with a 29-unknown Schur border (partial end column
plus 20 terminals) and one refinement.  The block column and border are built
directly from the offset tables, so there is **no dense matrix at all**.  It
runs in **32.4 s** in the single-thread benchmark and **28.9 s** in
production, with the solve at 10.0 / 7.3 s, the block build at 1.8 / 1.9 s and
`max |dS| = 7.3e-12` against the LU; peak RSS is 820 MB.  The same
assembly/table work brings the fair dense-LU reference to 58.2 s (solve
32.0 s, peak 1.7 GB).  The dense LU remains
the oracle and fallback (size below 3000, irregular layouts, fixed loads or a
welded-via transform).  It is complex symmetric, built in Fortran order,
factorised in place, with the port loads stamped in row blocks; the benchmark
pins one BLAS thread (LU solve 32 s), production uses SciPy's own
24-thread OpenBLAS on the 8 physical cores (LU reference 21.6 s; 16 logical
threads were 24.8 s).  The thread count is set only around the factorization
and restored; 1-thread and 8-thread runs give bit-identical S.  No BLAS
rebuild is needed.  A full-plane circulant
preconditioner from the FFT symbol was tested and rejected (1153 -> 1265
iterations, 9.2 -> 12.5 s); the strip is too narrow for a full-plane inverse.
The measured S noise floor (~0.04) revises the 1e-3 gate.  Details, failed
gates and next steps are in `docs/MoM_Performance_Optimierung.odt` chapter 12.

The tree is the **unified** `PCB_EM_Project`/`PCB_MoM_Triangle` codebase: both
the raster/FFT and the unstructured triangle/RWG backends, the pixel-filter
solver-core speedups, TRL/de-embedding and the GUI calibration tab live here.
`pyproject.toml` provides the `mom2d` and `mom2d-gui` console scripts; optional
extras are `gui` (Matplotlib), `mesh` (Shapely vector Gerber) and `gmsh`.

The measured behaviour, the open gates and the plan to close them are written up
in `docs/PCB_EM_Implementation_Report.odt` (English) and
`docs/PCB_EM_Implementierungsbericht.odt` (German).

## Contents

| Artefact | Path |
|---|---|
| Solver selection guide - which EM solver class to use for a PCB | `docs/PCB_EM_Solver_Selection.docx` / `.odt` |
| Build plan and specification | `docs/MoM_Simulator_Build_Plan.docx` / `.odt` |
| Working simulator | `src/mom2d/` |
| Desktop GUI (job setup, Gerber import, S-plots) | `src/mom2d/gui/`, `docs/gui.md` |
| GUI solver test projects (lines, U-bend, 4-port, stub, patch) | `examples/gui/solver_tests/` |
| STL/STEP export | `src/mom2d/export.py`, `tools/export_board.py` |
| 4-port S-matrix | `src/mom2d/multiport.py`, `tools/check_multiport.py` |
| LinkedIn examples: line, notch filter, dipole vs Sonnet/openEMS | `examples/linkedin/` |
| LinkedIn publication guide (German) | `docs/LinkedIn_Publikationsleitfaden.odt` (current PDF: `docs/LinkedIn_Publikationsleitfaden_2026-12-09.pdf`) |
| LinkedIn English post and long-read | `docs/LinkedIn_MoM_Solver_Post_EN.txt`, `docs/LinkedIn_MoM_Solver_Article_EN.odt` / `.pdf` |
| Tests | `tests/` |
| Performance benchmark harness | `tools/bench_mom.py` |
| Acceptance gates 0-7 | `validation/acceptance.md` |
| Performance analysis, optimisations and reference comparison (German) | `docs/MoM_Performance_Optimierung.odt` |
| **Gate 7 findings and next steps (German)** | `docs/Gate7_Befund_und_Plan.odt` / `.pdf` |
| **Gate 7 findings and next steps (English)** | `docs/Gate7_Findings_and_Plan_EN.odt` / `.pdf` |
| Gate 7 closing plan / reference audit plan | `docs/Gate7_Abschlussplan.odt`, `docs/Gate7_Annahmen_Pruefplan.odt` |
| openEMS port problem, community document | `docs/openEMS_Port_Problem.odt` |
| Planning assumptions and which were falsified | `docs/planning-assumptions.md` |
| Review fixes of 2026-11-12 and their test evidence | `docs/changelog.md` |

## Quick start

```powershell
$env:PYTHONPATH='src'
python -m pytest -q
```

`PYTHONPATH` is required: `tests/test_export.py` does not insert `src` itself,
so a bare `unittest discover` fails on it.

Frequency points are independent.  `run_job(..., workers="auto")` (the default)
or `--workers auto` starts only as many worker processes as there are pending
points, CPU cores and free-memory headroom allow.  An explicit number, e.g.
`--workers 4`, is still available as a hard cap; `MOM2D_MAX_WORKERS` can cap
the automatic choice globally.

Verified on this machine with
`C:\Python\WPy64-31150\python-3.11.5.amd64\python.exe` (Python 3.11.5,
numpy 1.26.4, scipy 1.17.1).

For a fast local loop versus the full CI gate, see
[`docs/testing.md`](docs/testing.md).  The full suite does not need to run
after every edit; affected modules plus the full suite before merge is enough.

## Desktop GUI

```powershell
$env:PYTHONPATH='src'
python -m mom2d.gui
```

or double-click `run_gui.bat` in the repository root (optionally
`run_gui.bat path\to\job.json`).  The batch file finds the project Python,
sets `PYTHONPATH`, and keeps the window open on an error.

The GUI edits a stackup and sweep, imports Gerber copper layers into
solver-ready raster masks, places edge ports on a layout preview, runs the
solver as a child process, and plots the resulting Touchstone S-parameters.
The setup tab also shows a rough full-run time range and writes it to the log
before the solver starts.  F1 opens a scrollable help reference covering the
workflow, meshing (including the optional triangle ACA matrix), ports, workers
and limits; every field and action has a delayed tooltip.
STEP import is supported for the outline/bounding box; copper comes from
Gerber or rectangles.  Details, the supported Gerber subset and the cell-size
limits are in [`docs/gui.md`](docs/gui.md).

Ready-to-open coupled-line examples are in
[`examples/gui/`](examples/gui/README.md): 200 mm, 100 mm and 50 mm traces with
the same 2.54 mm trace / 5.08 mm gap cross-section.

```bat
run_gui.bat examples\gui\coupled_200mm\coupled_200mm.json
run_gui.bat examples\gui\coupled_100mm\coupled_100mm.json
run_gui.bat examples\gui\coupled_50mm\coupled_50mm.json
```

## Local subgrid refinement

An optional local refinement step is available on both the dense block and the
reduced-basis FFT path:

```powershell
# manual patches: split every normal cell inside the rectangles
python -m mom2d.cli run job.json --mesh subgrid --subgrid-factor 2

# automatic: refine cells partially covered by vector copper
python -m mom2d.cli run job.json --mesh auto --subgrid-factor auto \
    --subgrid-factor-tol 0.10
```

`subgrid` patches split each normal cell into `factor x factor` real subcells
and aggregate smooth interior rooftops back to about one normal cell.  `auto`
finds partially covered base cells, snaps the subcell occupancy with
`fill_threshold`/`remove_threshold`, and with `factor="auto"` chooses the
smallest of 2/4/8 that meets the boundary-area tolerance.  A factor-only
`subgrid` setting keeps the historical aggregated basis.  Local refinement
supports line ports and planar models without vias or lumped components; the
fine raster/FFT table remains global.  Design, limits and measured checks are
in [`docs/adaptive-meshing.md`](docs/adaptive-meshing.md).

## Triangle prototype

An unstructured RWG backend is available as a second geometry option for
planar copper:

```powershell
python -m mom2d.cli run job.json --mesh triangle --triangle-max-edge-mm 0.25
```

For the calibrated 0.635 mm benchmark, add
`--triangle-port-delay-ps 0.362` (one-way delay per port).  This is an optional
phase-only reference-plane de-embedding; the default is zero.

It unions the rectangles per copper layer, triangulates the metal only, and
keeps the dielectric stack analytic through the same layered Green's function.
Line ports are half-RWG chains on the vertical copper boundary at the board
edge.  In v1 the triangle path **refuses** vias, lumped/series components,
`copper_masks`, subgrid and the FFT horizontal path; those need a different
basis or a uniform lattice.

The default triangle matrix is dense.  An optional block H-matrix with ACA far
fields is available for larger meshes:

```powershell
python -m mom2d.cli run job.json --mesh triangle --triangle-acceleration aca
```

It builds a spatial cluster tree over the RWG supports, keeps near/diagonal
blocks dense, and applies strongly admissible separated blocks matrix-free
through GMRES.  Controls are `triangle_aca_leaf_size`, `triangle_aca_tol`
(default `1e-8`), `triangle_aca_max_rank` (default `128`),
`triangle_aca_near_factor` (strong admissibility factor, default `1.0`) and
`triangle_aca_preconditioner` (`block_jacobi` or `ilu`).  ILU factorises the
full H-matrix sparsity pattern; low-rank blocks are materialised for the
factorisation only, so it cuts iterations at the cost of setup time and
memory.  At N=1002 the H-matrix stores `0.31x` of the dense matrix (blocks
plus an O(N) index permutation), but the optimized dense path assembles in
`15.2 s` versus `59.2 s` for ACA; at N=4002 dense needs `142.8 s` versus
`434.9 s` for ACA, and the dense direct solve is faster too.  The H-matrix is
therefore a memory/architecture path, not the speed default.  See
`validation/mesh_bench/triangle_hmatrix_bench.py` for the N=1000-4000
benchmark.

For non-rectangular copper use `copper_polygons` (outer ring plus optional
holes) or point `copper_gerber` at RS-274X files:

```json
"copper_polygons": {"0": [{"points_mm": [[0, 0.25], [5, 0.25],
                                          [6, 0.75], [6, 1.25], [0, 0.75]]}]},
"copper_gerber": {"0": ["top.gbr"]}
```

Gerber strokes, circular/rectangular/obround/polygon flashes and `G36`
regions are polygonised; dark/clear polarity is applied in file order.  Both
keys are triangle-only and are refused by the raster backend.  A line port
still needs a **vertical copper boundary at the board edge**; a round stroke
end or a slanted edge at the port plane will not provide one.  Aperture macros
and step-repeat blocks remain unsupported and are reported as parser warnings.

For U-shaped and circular copper, or a local size field, install the optional
Gmsh package (`python -m pip install gmsh`) and select
`--triangle-mesher gmsh` / `"triangle_mesher": "gmsh"`:

```json
"solver": {"mesh": "triangle", "triangle_mesher": "gmsh",
           "triangle_max_edge_mm": 0.5,
           "triangle_refine": [{"x0_mm": 1.5, "y0_mm": 1.5,
                                "x1_mm": 3.5, "y1_mm": 3.5,
                                "edge_mm": 0.15, "transition_mm": 0.3}]}
```

Gmsh builds the OCC surface (holes included), applies a `Box`/`Min` size field
and returns the same `TriMesh`; `triangle_refine` boxes lower the target size
locally.  The default `"auto"` path is unchanged, and a missing package is a
clear `JobError`.  The mesher tests cover a U-shape, a 64-gon circle, a ring
with a hole and a local refinement box.

The GUI now supports `mode = triangle`: the **Triangle backend** panel selects
`auto`/`graded`/`gmsh`, sets the edge/angle/port-delay/open-end fields and the
Gmsh refine boxes, and the Layout preview draws vector copper.  Two ready
examples are `examples/gui/triangle_filter_5g` (the corrected graded filter) and
`examples/gui/triangle_u_gmsh` (a Gmsh U-shape); open them with
`run_gui.bat`.  The raster path and its CLI/GUI behaviour are unchanged.

The assembly is dense and intended for a few thousand unknowns (`N=1002`
about `15 s`, `N=4002` about `143 s` on this machine).
`triangle_max_edge_mm` is a target
spacing, not a hard bound: the structured rectangle split's diagonal reaches
`sqrt(2)` times it, and the report's `longest_edge_mm` gives the actual value.
On the 15 mm microstrip line at
1 GHz it agrees with a 0.25 mm dense raster reference to a maximum complex
`|dS|` of `5.0e-3`; the 6 mm line agrees to `9.9e-4`.  On the four
`validation/mesh_bench` circuits, h-refinement brings straight/coupled from
`1.3e-2` to `4.3e-3` against the fine raster; step/stub agree with a 2x finer
(0.3175 mm) raster to `1.8e-3`.  Over 1/3/5/7 GHz the remaining straight/coupled
difference is dominated by a `0.72 ps` port-reference delay (about 0.12 mm);
after removing it with `--triangle-port-delay-ps 0.362` the complex error is
`<0.005` for straight/coupled and `<0.017` for step/stub.  The 45-degree jog
converges to `1.8e-3` between 0.2/0.15 mm meshes, the open-stub notch filter
stays within `1.14e-2` at 1/3/5 GHz (its 7 GHz resonance remains the known
dense-mesh limitation), and the coupled-line bandpass reaches `3.82e-3`
calibrated at 5 GHz with the 0.45 mm mesh.  The two-pole three-line filter
agrees at 1/3/7 GHz (`<=2.6e-2` raw) but its sharp 5 GHz passband is not
converged: `1.50e-1` raw at 0.3175 mm and still `1.05e-1` at 0.2117 mm
(7863 unknowns, 1.6 h assembly), 3.0 % below the fine raster peak.  A graded
local mesh (2062 unknowns, 493.9 s) with 0.15 mm bands at the open ends and gap
edges cuts the calibrated error to `5.57e-2`, 1.7x better than the global
0.2117 mm mesh at 3.8x fewer unknowns; the remaining `5.6e-2` is a ~6-7° phase
gap.  A 0.45 mm interior and a smoothstep transition are both worse.  The port
calibration is negative (the straight line already matches to `<1e-2`); a
one-port open-ended line gives an effective open-end length of `0.0211` mm.
Shortening every filter open end by `0.0214` mm brings the raw error to
`8.07e-3` against the fine raster (`6.31e-3` against 0.3175), below the `1e-2`
target; the `0.362 ps` calibrated error is `1.45e-2`, so the geometry
correction is the right knob.  It is calibrated on a separate line and checked
on this filter only; validate it on another geometry before treating it as a
general rule.  The 0.635/0.2117 mm
raster controls are stable, so the residual is a
small triangle-side resonance shift; the dense global prototype is at its
practical limit.  The dense triangle path now uses a chunked, vectorized
assembly with a local near criterion, a direct-index Green table, analytic
self-pair 1/R extraction and batched cross-near pairs: the 2062-unknown 5 GHz
filter builds in about `56.9 s` instead of `386 s` on the reference machine;
near-pair Duffy order 6 is the default after the 1 GHz matrix stayed within
0.7 % of the documented `max |dS|` values.  The optional ACA/H-matrix
path uses a spatial cluster tree, an O(N) permutation index and a
block-Jacobi or ILU preconditioner; at N=1002 it stores `0.31x` of the dense
matrix but is slower than the optimized dense path.  For large Manhattan
boards the raster/FFT path remains the better choice.  The design and the
open phases (absolute port calibration, production H-LU and sharper
resonance validation) are in
[`docs/triangle-mesh-plan.md`](docs/triangle-mesh-plan.md).

## Conventions (frozen)

| Item | Convention |
|---|---|
| Units | SI: m, Hz, V, A |
| Time dependence | `e^{+jwt}`; a wave in +z is `e^{-jkz}` |
| z axis | points down, `z = 0` at the top of layer 0 |
| Layer order | `layers[0]` is the topmost dielectric |
| Loss | `eps = eps0*eps_r*(1 - j*tan_delta)` |
| Metal | zero thickness; surface impedance is phase 6 |
| Array layout | `(y, x)`, flat index `iy*nx + ix` |

## Capability today

- Rasteriser with thin-feature rejection and exact rooftop enumeration
- Free-space, PEC-image and N-layer (TM/TE cascade) Green's functions
- Dense Galerkin fill with polar quadrature for near/singular cell pairs
- Vertical tents, terminal ramps, strip/via weld, block system
- Unstructured triangle/RWG prototype for planar line ports (dense, CLI-only)
- Delta-gap, finite-gap and magnetic-frill ports; multiport solve, Y -> S
- Line parameters without a port: `L'`, `C'`, `Z0`, `eps_eff` as interior slopes
- FFT matvec (matrix-free, 12 ms at ~20k unknowns) and BiCGStab

Validated physics: dipole resonance at **0.469 lambda** with **~73 ohm**
radiation resistance; layered recursion exact against free space and against
image theory; TM0 surface-wave pole matching the transcendental root; microstrip
`Z0` = **96.5 ohm** against Hammerstad's 95.4 (+1.2 %) at eight cells per
substrate height, with the variational transverse profile on; a thin-wire
monopole within 2.7 % of the closed form.

## Known gaps

- **Gate 4 preconditioner**: at 104 unknowns a 7x7 near-field band cuts
  BiCGStab iterations 8.3x (563 -> 68), but at 3910 unknowns every band tested
  fails to converge within 2000 iterations while plain GMRES takes 2.4 s.  The
  open question is a preconditioner that pays off at scale; circulant is the
  candidate.  Details and timings are in ADR 0012.
- **Gate 5, the impedance**: `Z0` passes at +1.2 %, but the number depends on
  two things the gate does not name: the transverse profile (uniform reads 98.6,
  variational 96.5) and the length pair (2/4 mm reads +0.5 points less than the
  converged 4/8 and 8/16 pairs). `tools/check_microstrip_z0.py` now defaults to
  the variational profile; `--uniform` reproduces the old, biased number.
- **Gate 5, the port**: the frill converges under refinement (4 % over a 4x
  mesh change) but adds 2.4 nH of reactance the structure does not have -- the
  input impedance reads 99.9 + 18.7j instead of 98.6 + 3.6j. Until that is
  explained, `|S11|` and `|S21|` are measurements, not specifications.
- **No external reference**: every gate compares the code with a formula or with
  itself. Gate 7 is the test that would catch a shared systematic error.
- **Loss and copper thickness** are carried or missing by construction, not
  gated (Gate 6).
- `postprocess.py` is still a phase-6 stub (loss and far-field functions raise
  `NotImplementedError`).  `sweep.py` and `cli.py` are restored: the job driver
  imports the adaptive sweep and `python -m mom2d.cli` is the supported entry
  point.

## History

This tree was rebuilt after I deleted the workspace with a mistyped
`Remove-Item -Recurse -Force`. The documents regenerate from scripts; the source
was reconstructed from the session record and re-verified against the same test
count that existed before the loss (65, then 71 with the Phase 4 tests, 172
after the vertical structures and the frill).  The suite has grown since; the
current count and the 2026-11-12 review record are in
[`docs/changelog.md`](docs/changelog.md).
