# mom2d desktop GUI

The GUI is a job editor, a Gerber importer and a Touchstone viewer.  It does
not reimplement the solver: **Run** starts a child
`python -m mom2d.cli run ...` process, so the window stays responsive and a
crash in the solver cannot take the editor down.  A **Help** button and **F1**
open a scrollable reference covering Check/Run, stackup, meshing (including
the triangle dense/ACA matrix), ports/vias, workers, results, calibration and
the current limitations.  Every field, checkbox, combo and action button also
has a delayed tooltip; tooltips are single-instance and placed outside the
hovered widget so they do not overlap each other.

The notebook area has a vertical scrollbar so the setup and triangle panels
fit smaller screens.  The build/status lines stay fixed; the mouse wheel
scrolls the page, except over trees, text boxes and plots, which keep their
own scrolling.

The top status line shows a Git-derived build stamp: commit count, short hash,
commit time and `source modified` when tracked source files are uncommitted.
Without Git it falls back to the package version and source timestamp.  This is
the quickest way to confirm that the running GUI is the latest code.

## Start

```powershell
$env:PYTHONPATH='src'
python -m mom2d.gui
# or:
python -m mom2d.cli gui
python -m mom2d.cli gui path\to\job.json
```

Or double-click `run_gui.bat` in the repository root:

```bat
run_gui.bat
run_gui.bat path\to\job.json
```

The batch file sets `PYTHONPATH=src`, uses the project's Python when present
(otherwise `py -3` or `python`), and pauses on an error so the message stays
visible.  Override the interpreter with
`set MOM2D_PYTHON=C:\path\to\python.exe`.

A ready-to-open 200 mm coupled-line example is in
[`../examples/gui/coupled_200mm/README.md`](../examples/gui/coupled_200mm/README.md):

```bat
run_gui.bat examples\gui\coupled_200mm\coupled_200mm.json
```

Two triangle examples are ready:

```bat
run_gui.bat examples\gui\triangle_filter_5g\triangle_filter_5g.json
run_gui.bat examples\gui\triangle_u_gmsh\triangle_u_gmsh.json
```

The first is the corrected graded three-line 5 GHz filter; the second is a
Gmsh-meshed U-shaped conductor.  Open them, press **Check** to see the mesh
counts, then **Run**.  The U example needs the optional `gmsh` package.

or install the optional extra and use the console script:

```powershell
pip install -e ".[gui]"
mom2d-gui
```

Tkinter is part of the standard library on Windows.  Matplotlib is needed for
the preview and result plots (`.[gui]`).  The Calibration tab needs scikit-rf
(`.[calibration]`); vector Gerber copper needs Shapely, included in `.[gui]` and
available as `.[mesh]`.

## Workflow

1. **Stackup** - add the dielectric layers top to bottom (`h_mm`, `eps_r`,
   `tan_d`), then choose the top and bottom reference (`open` or `pec`).
2. **Grid & sweep** - the page is split into four sub-tabs so the controls fit
   on one screen: **Grid** (`cell_mm`, y margin, explicit extent, **Fit
   cell**, mesh advice), **Sweep** (frequency list or start/stop/points and
   spacing, adaptive), **Meshing** (`uniform`, `subgrid`, `auto`, `triangle`
   and the triangle backend) and **Solver** (`Z0`, workers, `n_z`,
   `direct_max`, `nseg`, `maxiter`, `restart`, `tol`, `toeplitz`,
   `toeplitz max`, `terminal threads`, `preconditioner`, `Fast tol (1e-6)`,
   `via weld` and the **Run outputs** box with *Export far field* and the
   theta/phi step in degrees).
   The controls are grouped by tab;
   the details below explain them in workflow order.  **Fit cell** derives a cell from the
   current copper when a feature is under one cell: at least four cells
   across the smallest rectangle/stroke and fifteen across the largest,
   never coarser than the current cell.  For a patch, use it as a starting
   mesh and refine to 20-30 cells along the resonant length for the final
   run.  The frequency definition is either a
   comma/space-separated list in GHz or **start/stop**: start and stop in GHz,
   the number of points (both ends included) and spacing `linear` (default)
   or `log`.  The job stores the range compactly and the loader expands it
   before the solve.  Adaptive uses the resulting points as seeds; grids up to
   19 points are solved in full rather than over-refined, while the CLI can
   coarsen a larger requested grid with `--coarse-seed`.
   `restart` is the GMRES restart length; lowering it
   trades memory for more restart cycles on large FFT jobs.  The **workers**
   field accepts `auto` (default) or a positive number.  Auto starts only as
   many frequency processes as the pending points, CPU cores and free-memory
   headroom allow; a number is a hard cap.  The **Meshing** box
   selects `uniform`, `subgrid`, `auto` or the unstructured `triangle` backend.
   `subgrid` uses manual `x0,y0,x1,y1` patches and splits each normal cell into
   `factor x factor` subcells; it currently refuses vias and lumped components.
   `auto` refines every base cell partially covered by vector copper and snaps
   the subcell occupancy; its factor may be `2`, `4`, `8` or `auto`, with the
   **auto factor tol** field controlling the boundary-area target.  Auto mode
   needs vector rectangles, not imported raster/Gerber masks.  Both subgrid
   modes keep the global fine raster/FFT table.  For `triangle`, the **Triangle backend** panel
   selects `auto`, `graded` or `gmsh`, and sets the max edge, minimum angle,
   port delay, edge fine/width and open-end shortening.  **matrix** selects the
   dense reference or the experimental `aca` block H-matrix; ACA exposes leaf
   size, tolerance, maximum rank and a `block_jacobi`/`ilu` preconditioner
   choice over a spatial cluster tree.  `auto` keeps structured
   rectangles and the polygon prototype; `graded` adds fine x/y bands at the
   ends and gap edges of Manhattan rectangles; `gmsh` (optional
   `pip install gmsh`) handles U-shaped and circular copper, holes and
   `x0,y0,x1,y1,edge[,transition]` refine boxes.  Open-end shortening is a
   rectangle-only geometry correction; the 0.0214 mm value in the example is
   calibrated, not a general default.  The same box shows a rough full-run time
   hint, derived from the current cell/unknown count and scaled from the
   measured 50/100/200 mm examples.  The hint is a range, not a promise; it
   accounts for frequency points and workers.  For triangle it reports the
   estimated unknowns and makes clear that Check builds the exact mesh; it does
   not predict the runtime.
   In `subgrid` mode, the **fine patches / mm** field is **automatic when
   blank**: the GUI derives patches around ports and longitudinal copper
   transitions.  Enter explicit rectangles as `x0,y0,x1,y1` in mm, separated by
   semicolons, to override the heuristic.  In `auto` mode the field is ignored
   and the exact partial-cell plan is used.  Patches are drawn as dashed orange
   boxes with the fine subcell grid inside; the aggregate supports remain
   visible.  An orange **mesh advice** line checks the narrowest copper run
   against the cell size and flags subgrid/auto use.
   For subgrid it is labelled a **full-run** hint and uses the fine-grid scale
   with a wider 0.5x-4x range: the reduced unknown count is not yet a measured
   full-run speedup, and assembly plus the global FFT table still use the fine
   grid.  Check builds/assembles only; it does not solve and is not bounded by
   the hint.
   Leave *explicit extent* off to derive the grid from the copper bbox.  After
   changing a cell field, press Enter or **Apply settings** to refresh.
3. **Layout** - either add rectangular copper manually, or import a Gerber
   copper layer.  The import asks which copper layer the file belongs to
   (`0` is the top).  Use **Draw rectangle** and drag on the preview to add a
   rectangle on the current layer; the corners snap to the solver grid.
   **Add rectangle** and **Edit rectangle** open exact `x0,y0,x1,y1` fields.
   Click a rectangle (or a row in the rectangle table) to select it; the
   selected rectangle gets a red outline.  Double-click it to edit, and press
   **Delete** or use **Delete selected** to remove it.  **Esc** leaves draw
   mode.  **Remove imported layer** drops the raster mask and any vector
   Gerber copper of the current layer; it does not touch manual rectangles.
   In raster mode the preview is the actual raster the solver
   will use; the status line reports how many cells are copper.  The **solver
   grid** checkbox overlays the cell boundaries, and clicking the preview
   reports the cell column/row under the cursor.  The **real traces** checkbox
   renders the Gerber geometry at a much finer display cell, so the true
   2.54 mm trace width is visible independently of the solver cell; the solver
   grid remains overlaid.  When subgrid mode is active, **subgrid view**
   overlays the aggregate x-support regions in green and y-support regions in
   blue as a light fill, plus the dashed orange fine patches and their subcell
   grid; adjacent two-cell supports are merged for display, and the status
   line reports aggregate/fine counts.  Turning **subgrid view** off hides all
   of these overlays.
   In triangle mode the preview draws the copper rectangles and the vector
   `copper_polygons`/`copper_gerber` geometry; polygons and Gerber parts are
   read-only in the layout editor, but are preserved in the job and solved.
   After a successful **Check**, the actual triangle edges are overlaid and
   the **triangles** checkbox toggles them without changing the mesh.  If no
   mesh preview exists yet, switching **triangles** on runs **Check** once to
   build it.
   **Import Gerber layer** adds vector copper (not a raster mask) when the
   project is in triangle mode.  A switch that cannot affect the current mode
   is disabled: **solver grid** and **real traces** need raster mode,
   **real traces** also needs a Gerber source, **subgrid view** needs
   `subgrid`/`auto`, and **triangles** needs the triangle backend.  Toggling
   the raster display options preserves the current pan/zoom; changing the
   layer, cell or extent resets the view.
   When a Gerber source is present, changing `cell_mm` re-rasterises that
   geometry instead of stretching the previous mask.  When importing several
   layers, set an explicit extent matching the layer that carries the launch
   pads; otherwise the grid is the union of all imported copper and a pad can
   end up inside the board rather than on its edge.
4. **Ports** - use *Pick on layout* and click a launch pad at the left or right
   edge, or use *Auto port from edge runs*.  Ports are drawn as red dots with
   their names in the Layout preview.  A line port must reach the extent edge;
   a port in the middle of a board is not supported by the solver.
   The same tab has a manual via table; a via port references its via index.
   Drill/Gerber via data is not imported automatically.
5. **Run** - choose the job/Touchstone/report paths, press **Check** for a
   mesh-only build, then **Run simulation**.  The runtime hint is written to the
   log as a `runtime hint: ...` line before the solver command is started.  A
   GUI-generated `solver setup:` line always reports the cell count, unknowns,
   ports, frequencies and mesh mode, independently of the child log level.  The
   log then shows the staged `grid/masks`, `space`, `assemble`, `fft tables`,
   `solve` and per-frequency markers when the log level is `verbose` or `full`.
   `normal` already shows `frequency start/done`, a running `eta`/`finish`
   after the first completed point, and the final `sweep summary`.
   The solver also logs `solve port start`,
   `solve iteration` and `solve port done`; the iteration line carries the
   current iteration, relative residual, elapsed time and solved unknown count;
   the port lines add the final iteration count.  The
   **status / s** selector adds a GUI heartbeat every 10, 30 or 60 seconds
   (or `off`) with the elapsed time and last output age; the stage name is
   included only when it changes, so the heartbeat stays compact.  With
   subgrid enabled,
   `space done` and `assemble start` report `fine_unknowns`; the later
   `subgrid done` line reports the reduced count after assembly, for example
   `2875 -> 1809`.  Check has no Krylov solve, so its summary says
   `max residual n/a (check only; no solve)`.  When the child exits, the GUI
   appends the end marker and the measured overall runtime, for example
   `####################### END (total runtime: 05:23) #######################`.
   With *Export far field* ticked (since v0.1.6) the Run adds `--far-field
   <touchstone>.farfield.npz` and the theta/phi steps, and writes the
   far-field summary (radiated and accepted power, `balance` with its check,
   peak field, directivity) to the log and the report; a run whose check
   failed says `WARNING ... NOT validated`.  Unsuitable jobs (adaptive sweep,
   line ports, triangle backend, PEC top) are flagged in the log; see *Via
   welds and far-field export* below.  For a Run the solver setup line also
   names `via weld=<auto|neutral|legacy>` when the project has vias.
6. **Results** - the Touchstone is loaded automatically after a run.  Select
   one or more `Sij` traces, switch between **dB**, **linear** and **Smith**,
   inspect the table, or save the plot as PNG/PDF.  Any `.s1p`-`.s4p` file can
   be loaded with *Load Touchstone*.  The Smith view draws the reflection
   traces `Sii` on a normalized impedance grid; transmission traces are not
   meaningful there and are omitted, with all `Sii` drawn when no reflection
   trace is selected.  It uses the largest square that fits the canvas and
   places the legend outside the unit circle, so the grid and traces remain
   uncovered.  Markers: press **Add marker**, then click the plot; the marker
   snaps to the nearest frequency point (in Smith view to the nearest trace
   point).  **Peak** and **Min** place a marker at the extremum of the first
   visible trace; **Del** removes the selected marker and **Clear** removes all.
   With the marker list focused, Left/Right moves the selected marker by one
   frequency point and Delete removes it.  The marker table shows the first
   visible trace's value in dB (or `|S|` in the linear/Smith view); the same
   value appears in the status line and next to the marker on the plot.  The
   readout below the table lists `|S|`, dB, phase and, for reflections, VSWR
   and input impedance.  Sparse sweeps (up to 25
   points) are drawn with point markers, and the frequency axis is limited
   to at most six ticks so narrow bands stay readable.
   **Curve fit** below the view bar fits every complex `Sij` directly, so the
   Smith chart shows a continuous Ortskurve instead of straight segments
   between points.  **method** selects `arc` (the default Smith-aware
   geometry fit), `pchip` (shape-preserving exact interpolation), `smooth`
   (spline with a percent RMS target; `smooth % = 1` allows about 1 %) or
   `vector` (pole-residue vector fitting).  `arc` uses the Smith rule that
   three points determine a circle: for each segment it fits the circle
   through the two endpoints and the next point, then uses the complementary
   arc that does **not** contain that third point.  This fixes the direction
   and lets a direction change become a full 360-degree turn instead of a
   sharp reversal; every segment is a circle arc, never a straight line.
   Local circles may have different radii and directions; this is the
   intended model for a locus that is not one global circle.  **poles** is
   the vector-fit order: `auto` or a positive integer;
   more poles follow sharp resonances but make extrapolation less
   conservative.  Vector fitting needs a reasonably dense sweep; below about
   eight points it is underdetermined, and the summary recommends arc/PCHIP
   or more frequency points.
   The arc rule follows the Smith mathematics: `Gamma = (Z-Z0)/(Z+Z0)` is a
   Möbius transformation, so generalized circles map to generalized circles.
   A first-order rational input impedance therefore traces a circle; a
   higher-order network is represented by a sequence of circle arcs.  Three
   points define a circle uniquely.  Sparse data (fewer than eight points)
   uses the complementary arc that does not contain the third point; dense
   sweeps instead use a five-point local circle fit and the short arc, so a
   single noisy neighbour cannot trigger a 360-degree loop.  Local circles
   with different radii and directions are joined; one global circle is not
   forced.  An exact straight segment is not produced by the arc method
   (except as the limiting case of a circle with an extremely large radius).
   **points** sets the fitted grid (`201` is a good default), and
   **extend %** adds a local continuation on both sides.  Original
   measurements stay visible as markers; markers and their readout use the
   fitted values while the fit is active.
   A fit belongs to the view in which **Fit** was pressed.  The **SC-fit**
   switch only exports a fit created in the Smith chart to the dB/linear
   plot and table; a fit created in dB/linear does not appear in the Smith
   chart.  **Save fit...** writes the dense fitted grid as a Touchstone.
   For passive measured data the fit is projected back onto the passive set
   (largest singular value at most one); the fit summary reports how many
   grid points were projected.  Active data is left unprojected and flagged.
   Extrapolation is a local continuation, not a physical prediction; the
   table continues to show the measured points.  **Reset plot** restores the
   x-axis from the data and re-applies fixed subplot margins; switching to
   the Results tab and resizing the window also re-layout the plot, so a
   hidden tab or a collapsed pane cannot leave it squeezed.  The Results
   figure does not use `tight_layout`, which could reduce the axes to a few
   pixels after a resize.  Switching from Smith back to dB resets the axes
   aspect to `auto`; the Smith equal aspect would otherwise turn the dB plot
   into a narrow vertical strip.
   Selecting which `Sij` are *plotted* costs no solver time: each driven port
   already yields its whole S column.  Fewer **driven** ports would save
   linear solves, but not assembly, table build or factorization.  Measured
   on the examples: the 0.05 mm line spends 8.5 s of 33.1 s in the solve, so
   driving one of two ports saves at most about 13 %; at 0.1 mm it is about
   5 %, and the four-port coupled pair spends only 0.04 s of 4.5 s in the
   solve, so the saving is negligible there.  The loaded data is also stored
   in the project as `results` (frequency, complex S, `Z0`, source name and
   the last report JSON when present); saving the project writes it into the
   job file and opening the job restores the plot and table, so results
   survive a restart without the original Touchstone.
7. **Currents** - a **Run** with an explicit frequency list writes a compressed
   currents NPZ (path shown in the Run tab's *currents NPZ* row) and loads it
   here automatically; *Load currents...* opens a saved NPZ without solving.
   The controls select the excitation/port, frequency point, copper layer and
   view: **dB** (20 log10 of `|J|` relative to the layer-map maximum, floored at
   -60 dB), **linear** (`|J|` in A/m) or **phase** (degrees of the locally
   dominant `Jx`/`Jy` component).  **vectors** overlays arrows showing the real
   current at the phase of the peak cell.  The map is drawn on the saved copper
   cell mask with its outline, project ports on the selected layer and via
   column positions (via basis currents are stored separately as complex
   amplitudes and reported in the info line as max `|I_v|`).  *Save current
   plot...* writes PNG/PDF; *Export CSV...* writes the selected slice's cell
   centres, complex `Jx`/`Jy`, magnitude and phase, plus a companion
   `_via.csv` when the model has vertical elements.  Current maps are available
   for the raster rooftop backend on uniform/non-aggregate blocks; reduced
   aggregate blocks, series-load solves with internal ports and the triangle
   backend are reported as unavailable with the reason instead of
   approximated.  Adaptive sweeps skip the export (use an explicit frequency
   list).  The job stores the currents path and the last mode/vector settings
   under `gui`.
8. **Calibration** - apply a measured 2-port TRL set (Thru, Reflect, Line, DUT)
   with scikit-rf.  Choose the reflect polarity, write the corrected `.s2p` and
   the GUI loads it into Results.  The standards must come from the same
   fixture.  The 4-port even/odd TRL remains a validation tool
   (`tools/trl_4port.py`); it is not applied automatically.  scikit-rf is
   optional: without it the tab reports the install command and leaves the
   project untouched.

## Job-file GUI settings

When the GUI saves a job it includes a `gui` section:

```json
"gui": {
  "show_grid": true,
  "show_real": true,
  "show_subgrid": true,
  "show_db": true,
  "result_mode": "db",
  "log_level": "verbose",
  "heartbeat_s": "30",
  "touchstone": "out.s2p",
  "report": "report.json",
  "currents": "out.currents.npz",
  "current_mode": "db",
  "current_vectors": true,
  "far_field": {"enabled": false, "theta_step_deg": 5.0,
                "phi_step_deg": 5.0},
  "window": "1100x680+..."
}
```

`touchstone`, `report` and `currents` are stored relative to the job file and
resolved against the job directory on load.  The far-field NPZ path is derived
from the Touchstone path (`<stem>.farfield.npz`).  `far_field` stores the
*Export far field* checkbox and the angle steps; an invalid step is refused by
Run and `Apply settings`, while saving falls back to 5 deg so a half-typed
field does not block saving a project.  `copper_masks[].file` and the optional
Gerber source are also relative to the job file.  A job without a `gui`
section remains valid; the GUI uses its current defaults.
If results have been loaded, the job also carries a top-level `results`
object with `source`, `freq_hz`, `s_real`, `s_imag`, `z0` and an optional
`report`.  The solver ignores it; the GUI uses it to restore the Results tab.

## GUI automation and benchmark

`validation/gui_automation.py` drives the real Tk application, not a mock.  It
loads a temporary copy of the 50 mm example, checks automatic and manual
patches, mesh advice, Help/F1 content and zoom preservation, saves/reloads the
job and GUI settings, and then launches real child-process **Check** and
**Run** jobs.  It verifies the `solver setup:` line, verbose stage output, the
`END` marker, touchstone/report/currents-NPZ output, the Results-tab switch and
that the Currents tab loads the exported map after the run.  It also runs an
air via stub with *Export far field*: the Run must pass `--far-field`, write
the NPZ, log `far field VALIDATED` and the `via weld=auto` setup text, store
the via weld and far-field settings in the job and reload them, warn on
`legacy`, and refuse a theta step that does not divide 90.

```powershell
$env:PYTHONPATH='src'
python validation/gui_automation.py --json validation/gui_automation.json
# optional longer 50 mm full GUI run:
python validation/gui_automation.py --example-run --example-uniform --json validation/gui_automation.json
```

The script needs a desktop display and is therefore not part of the headless
pytest suite.  It exits non-zero on the first failed assertion and writes the
timings, unknown counts, build stamp and pass/fail checks to the JSON report.
For a reproducible `source modified`-free build stamp, run it after committing
the code.

## Gerber subset

`mom2d.gerber` reads the copper subset that KiCad, Altium and most fabs emit:

* RS-274X, metric or inch, absolute or incremental coordinates;
* circular, rectangular, obround and regular-polygon apertures;
* D01 draws, D02 moves, D03 flashes;
* G36/G37 regions;
* G02/G03 arcs (multi-quadrant; single-quadrant arcs are imported with a
  warning and the computed sweep);
* dark/clear polarity (`%LPD*%`/`%LPC*%`).

Aperture macros, step-and-repeat, drill/via data and board outlines are not
interpreted.  Those cases are reported in the import dialog instead of being
silently approximated.  For a real board, import one Gerber per copper layer
and add ports at the launch pads.

The Gerber raster is stored as a compressed `.npz` next to the job and
referenced by `copper_masks` in the JSON.  Row 0 is at the lower y edge; cell
centres are the sampling points.  The solver therefore sees the same cells
that the preview shows.

The GUI edits stackup, grid, rectangles, raster layers, ports, vias, sweep and
solver settings.  Lumped components (`lumped`) and copper placed on an interior
plane (`copper_z_mm`) have no editor: use the job format directly for those, and
keep such jobs outside the GUI, because a GUI save rewrites the job from the
fields it models and would drop those keys.  Manual rectangle edges should also
sit on the cell grid; imported Gerber is rasterised, so it does not have this
constraint.

## STEP

STEP is used for the **outline / bounding box only**.  A full STEP B-rep
importer needs a CAD kernel, and the 2.5D solver needs planar copper, not
solids.  *Import STEP outline* reads the `CARTESIAN_POINT` records and can set
the explicit grid extent; copper still comes from Gerber or rectangles.

## No solver output in the Log?

The Run tab captures the child process's stdout and stderr.  If the log stays
empty:

* **Check** now uses the same staged logger; earlier it only printed the final
  summary.  Both Check and Run pass the selected `log level`.
* `off` suppresses all solver lines, `normal` prints sweep start/done,
  per-frequency start/done and the running ETA, and `verbose` (the default)
  prints the
  `grid/masks`, `space`, `vias`, `ports`, `assemble` and `solve` stages.  Use
  `verbose` or `full` while diagnosing a long build.
* The GUI redirects the solver away from the launching console; the lines are
  in the Run tab, not in the terminal that started `python -m mom2d.gui`.
* If the GUI was launched with `pythonw.exe`, the child is switched to
  `python.exe` when available so it has a usable stderr pipe.

A completed run also appends the `cells`, `unknowns` and `residual` summary
from the report JSON.

## Cell size and accuracy

The cell must be no larger than the narrowest copper feature.  A 0.25 mm trace
at a 0.5 mm cell can disappear or become one cell wide, so start at 0.5 mm for
a quick look and refine to 0.2-0.3 mm for a real comparison.  Halving the cell
roughly quadruples the solve time.  The GUI reports an empty mask immediately;
it does not pretend the layout was imported.

**Fit cell** (next to the cell field) uses the current copper to choose a
smaller cell when a rectangle, polygon or Gerber stroke is under one cell.  It
targets at least four cells across the smallest feature and fifteen across the
largest, and it never makes the cell coarser.  This is a starting mesh; a patch
antenna should normally use 20-30 cells along its resonant length and be
checked against a finer cell before sign-off.  The validation error also names
a suggested maximum cell when a rectangle is too small.  For very fine cells
the `fft` horizontal path is usually faster than `dense`, even when the
unknown count is small; the dense near-pair assembly can be expensive when the
cell is far below the substrate height.  A raster mask without a Gerber
source is only resampled by a cell change; re-import its Gerber at the new
cell for the exact shape.

For a regular strip the defaults already select the fast path: `toeplitz` is
`auto`, `toeplitz max` is `20000` and `terminal threads` is `8`, so a 0.05 mm
line (about 9500 unknowns) runs the block-Toeplitz/BTTB solve in roughly half a
minute instead of falling back to a >30 minute iterative solve.  Lower
`toeplitz max` if a very large board should stay on the FFT/GMRES path.  When
several frequency worker processes run in parallel the solver automatically
caps each worker to 1 terminal thread internally (a single-frequency or
sequential run keeps the configured value, 8 by default), so the GUI default
does not oversubscribe the cores.  The direct path needs a single-plane raster
strip, border-only ports, no fixed loads/sheet and an identity transform;
otherwise the solver falls back to the dense LU or the iterative FFT path.

The **Solver** panel also offers **Fast tol (1e-6)**: it sets `solver.tol` to
the measured fast GMRES tolerance (0.1 mm reference: 136.3 s at 1e-9 -> 65.9 s
at 1e-6, max `|dS| = 1.6e-7`).  It is opt-in; the default remains `1e-9`, and
direct Toeplitz/BTTB/LU solves ignore the tolerance.  **preconditioner** is
`off` by default; selecting `schwarz` enables the validated overlapping RAS
preconditioner for large irregular single-plane planar blocks (no vias or
multi-plane stacks; the job raises a clear error if requested outside that
scope).

### Via welds and far-field export (v0.1.7; solver options since v0.1.6)

**via weld** (`solver.via_weld`) selects how a via is joined to its copper.
ADR 0016 requires the weld column to be charge-neutral:

- `auto` (default): every via is welded neutrally.  A via at a strip end uses
  the end ramp.  An interior via is moved onto the nearest cell edge of its
  row (a cell-centred via takes the edge towards the domain centre; at most
  half a cell) and welded to the two half-ramps of that edge.  The report
  writes the solved positions as `via_positions_mm` and the largest residual
  weld charge as `weld_charge_max` (0 = neutral).
- `neutral`: like `auto`, but a via that cannot be welded neutrally (no copper
  on both sides of an edge) stops with an error instead of falling back.
- `legacy`: reproduces v0.1.5 and earlier, whose via welds were not neutral.
  Those S-parameters were wrong: a 0.2 mm signal via to an inner strip
  reflected 98 % at 1 GHz (now transmits 0.9997) and a grounding via in a line
  did not short it (now `|S21| = 0.054`, analytic ~0.07).  The GUI shows a
  warning when `legacy` is selected or a loaded job contains
  `solver.via_surface`; `via_surface` is deprecated and only runs together
  with `legacy`.

**Export far field** (Run outputs) adds `--far-field` to a Run.  The solver
writes `E_theta`/`E_phi` at 1 m over the upper half-space, the radiated
space-wave power, the accepted port power (Thevenin 1 V source with `Z0`), the
energy balance `P_rad/P_accepted` with its check (`exact` for lossless air
over PEC: must be 1 within 5 %; `upper_bound` for a lossless dielectric;
`not_checked` for lossy stacks), the peak field and the directivity per
frequency and port to `mom2d.farfield.v1` (`<touchstone>.farfield.npz`, loaded
by `mom2d.far_field_export.load_far_field`).  The Run log prints the same
summary and says `VALIDATED` only when the check passed and the welds are
neutral; otherwise it prints a `WARNING` and the levels must not be used as
validated absolute values.  Fields scale with the source voltage and with
`1/r`.  The export needs an explicit frequency list, the raster backend, an
open top and `via` ports; `line` ports are refused because their lumped feed
current is not part of the model.  Theta and phi steps must divide 90 and 360
(radiated power always uses the fine 181 x 91 grid).  A graphical far-field
pattern view is not part of this version.

Raster widths are quantised.  Two identical 2.54 mm traces can display as 2 and
3 cells at a 1.0 mm cell because the cell centres are separated by 7.62 mm,
which is not an integer number of 1 mm cells.  This is a property of the cell
grid, not of the Gerber: a 2.54 mm trace is 5 cells at 0.508 mm and 10 cells at
0.254 mm, and both traces then have the same width.  Changing `cell_mm` in a
job that was opened from a mask resamples the mask; re-import the Gerber (or
regenerate the example) to obtain a fresh raster.

## Job file additions

A normal job can now include raster copper:

```json
{
  "grid": {"cell_mm": 0.5, "extent_mm": [-0.25, -0.25, 10.25, 0.25]},
  "copper_masks": {
    "0": {"file": "job_L0.npz", "cell_mm": 0.5,
          "extent_mm": [-0.25, -0.25, 10.25, 0.25]}
  }
}
```

`extent_mm` must be a whole number of cells.  A raster layer can be combined
with the existing rectangular `copper` entries; they are OR-ed.  The same
edge-port and thin-feature refusals apply.  The GUI writes an optional
`"gerber"` path next to the mask when the layer came from a Gerber import; it
uses that source to re-rasterise when `cell_mm` changes.  Older jobs without
the field fall back to a single obvious `*top*.gbr` in the job directory.
