# Local mesh refinement

## Summary

The solver now supports **genuine local refinement**: a rectangular *patch*
splits every normal base cell inside the patch into `factor x factor` equal
subcells.  The fine subcells are real rooftop unknowns, not an aggregate made
from a coarser cell.  Outside the patches the existing aggregation reduces the
fine unknowns back to supports of roughly one normal cell.

This is deliberately a **conforming** discretisation.  The reduced basis is a
Galerkin projection of the fine raster, so it contains no hanging nodes and
can be used by the dense solver and by the reduced FFT solver without changing
the kernel.

A manual patch or the automatic mode is required for physical refinement.  A
factor-only setting keeps the historical aggregated basis, so existing
projects with `"subgrid": {"factor": ...}` keep their previous behaviour.  In
automatic mode, a board with no partially covered cells stays on the ordinary
uniform mesh.

An automatic mode can place the patches for you.  Set
`"subgrid": {"auto": true, "factor": 2}`; the builder scans the **normal**
grid for cells that vector copper covers only partially (coverage strictly
between 0 and 1), splits exactly those cells into subcells, and snaps each
subcell according to its coverage.  No manual patch list is needed.  With
`"factor": "auto"` the builder additionally chooses `2`, `4` or `8` from the
area error of the snapped boundary.

## Factor and subcell count

| `solver.subgrid.factor` | subcells per normal cell | fine cell |
|---|---|---|
| `2` | `2 x 2 = 4` | `cell_mm / 2` |
| `4` | `4 x 4 = 16` | `cell_mm / 4` |
| `8` | `8 x 8 = 64` | `cell_mm / 8` |
| `"auto"` (auto mode) | smallest of the three within tolerance | chosen above |

Explicit `2`, `4` and `8` are accepted everywhere.  `"auto"` is accepted only
together with `"auto": true`, because factor selection uses the automatic
partial-cell boundary.  All subcells in a patch have the same size.  Several
manual patches may be given; their union is refined.

## How it works

1. `job.cell` remains the **normal** base cell.
2. If patches are present, `job.py` creates a globally uniform *solver
   raster* with `cell = base_cell / factor`.
3. Copper is rasterised on that fine raster.  Imported raster masks that were
   authored at the normal cell are expanded by repeating each source pixel
   `factor x factor` times.
4. Ports, terminal ramps and the rooftop basis are built on the fine raster,
   and the block is assembled there.
5. `subgrid.build_aggregation` marks all fine unknowns inside a patch as fine.
   Outside, only unknowns that touch a metal edge, gap, terminal or port stay
   fine; smooth interior groups are represented by one aggregate unknown.
6. The dense path projects the assembled block with
   `A_r = P^T A P`.  The FFT path wraps the fine-grid `FFTSolver` in
   `ReducedFFTSolver`, which applies `P` and `P^T` around the fine operator.

The fine raster is global, even though only the patches need it.  This is the
price of keeping the kernel conforming and reusing the validated dense/FFT
assembly.  The basis outside the patches is reduced, but assembly, port
preparation and the FFT table are still computed at the fine cell.

## Automatic partial-cell patches

The automatic mode is a boundary-cell rule, not a general field adaptivity
rule:

1. Build the normal base grid and compute, per layer, the exact union area of
   the vector copper rectangles in every candidate cell.
2. Mark a base cell for refinement when any vector layer covers it with an
   area fraction strictly between 0 and 1.
3. Merge the marked cells into exact row-run patch rectangles and split each
   marked cell into `factor x factor` equal subcells.
4. For each fine subcell, compute its exact copper coverage.
   * coverage `> 0.75` (default) becomes PEC;
   * coverage `< 1/3` (default) becomes vacuum;
   * coverage in the middle band keeps the ordinary fine-raster centre sample.
5. Use those subcell masks for assembly, port checks and the reduced basis.

The middle band is intentional.  The solver only knows full PEC or no PEC, so
the thresholds are confidence limits around the centre sample; they are not a
fourth conductivity state.  A value exactly at `3/4` or exactly at `1/3` stays
in the middle band because the rule is "more than" and "less than".  Changing
the limits is possible in the job file:

```json
{
  "solver": {
    "subgrid": {
      "factor": "auto",
      "auto": true,
      "auto_factor_tolerance": 0.10,
      "fill_threshold": 0.75,
      "remove_threshold": 0.3333333333333333
    }
  }
}
```

`auto` and a manual `patches` list are mutually exclusive.

### Automatic factor selection

For each candidate factor `f = 2, 4, 8`, only the partial cells are evaluated.
Per layer and partial cell, `A_exact` is the exact union area of the vector
copper and `A_snap` is the area of the subcells that the fill/remove rule keeps
as PEC:

* `E(f) = sum(abs(A_snap - A_exact))` over all partial cells and layers;
* `R(f) = E(f) / sum(A_exact)` over the same cells.

The denominator is the **boundary copper area**, not the board area.  A large
fully covered plane therefore does not hide a badly resolved narrow edge.  The
builder chooses the smallest factor with `R(f) <= auto_factor_tolerance`
(default `0.10`, i.e. 10 %).  If none meets the target, factor 8 is returned
with `"fallback": true` in the report.  The search is capped by the allowed
factor range; there is no separate cost budget.  This is a geometric
boundary-area criterion, not a solver error estimator, and it does not model
field or current crowding.

The middle-band sample in the selector uses the same rounded vector raster as
`job.py`, so the measured snapped area matches the mask the solver actually
receives.  The selected factor, the tested factors, the relative and absolute
area error and the fallback flag are written to `report["subgrid"]
["factor_auto"]`.

The fine raster stays global, and a board with many boundary cells may end up
refining most of its copper area.

"Removing" a subcell means setting its occupancy to vacuum.  It does **not**
delete a cell from the grid: the solver raster and the FFT table remain
rectangular.  A genuine cell removal would require a non-uniform mesh with
hanging nodes or a different fast operator.

Automatic detection uses **vector rectangles only**, because exact coverage is
available there.  Boolean `copper_masks` (including imported Gerber rasters)
store one bit per normal cell and do not retain sub-cell coverage.  A job that
sets `auto` with only raster copper is refused with a clear error.  A layer
that has both vector rectangles and a raster mask keeps its raster mask and is
not coverage-snapped, although the vector layer can still place patches for
other layers.

## Configuration

In a job file:

```json
{
  "grid": {"cell_mm": 0.5, "margin_mm": 1.0},
  "solver": {
    "horizontal": "fft",
    "subgrid": {
      "factor": 2,
      "patches": [[2.0, 0.75, 4.0, 2.25]]
    }
  }
}
```

`patches` entries are `[x0_mm, y0_mm, x1_mm, y1_mm]` and must lie inside the
grid extent.  `horizontal` may be `dense` or `fft`.  Replace the `patches`
entry by `"auto": true` to let the builder find partial cells; the optional
`fill_threshold` and `remove_threshold` default to `0.75` and `1/3`.  Use
`"factor": "auto"` (with `"auto": true`) to select the factor from the area
criterion.  An explicit factor remains available when the cost matters more
than the boundary-area target.

In the GUI, open **Grid & sweep** and choose the meshing mode:

* `subgrid`: enter the refine factor (`2`, `4` or `8`) and one or more patches
  in the **fine patches / mm** field, separated by semicolons.  A blank field
  keeps the legacy geometry heuristic.
* `auto`: refine partially covered vector-copper cells.  The factor may be
  `2`, `4`, `8` or `auto`; the **auto factor tol** field sets the relative
  boundary-area tolerance (`0.10` means 10 %).  The patch field is ignored.

Press **Apply**.  The preview uses the same partial-cell plan, selected factor
and snapped masks as the solver.  The Layout tab draws each patch, the fine
subcell grid inside it and the remaining coarse supports.  The runtime hint is
intentionally based on the global fine raster, not on the reduced unknown
count, because the fine raster is what costs memory and assembly time.

From the CLI, `--mesh subgrid --subgrid-factor N` selects manual patches from
the job file; `--mesh auto --subgrid-factor N` switches to automatic
partial-cell patches.  Add `--subgrid-factor auto` and optionally
`--subgrid-factor-tol 0.10` to enable automatic factor selection.
`--mesh uniform` removes the setting.  Auto settings, the tolerance and their
thresholds are stored in the project file; no path or machine-specific data is
added.

## Validation and measured behaviour

The focused gates are:

```powershell
python -m pytest tests/test_automesh.py tests/test_subgrid.py -q
```

The important checks are:

* **Auto partial cells.**  An offset 6 mm line on a 0.5 mm base raster has
  partial top/bottom rows.  Auto mode with factor 2 creates a 0.25 mm raster
  (24 x 8 cells), marks 24 partial base cells, fills 24 subcells, removes 24
  and keeps 48 in the middle band.  Its S-matrix matches the corresponding
  uniform 0.25 mm centre-sampled solve to `0.0` (maximum difference), and the
  GUI mesh estimate reports the same cell and unknown counts as the builder.
* **Auto factor selection.**  A unit test uses a 0.4-cell-wide strip: its
  relative boundary-area error is exactly 25 % at factors 2 and 4 and 6.25 %
  at factor 8.  The selector therefore picks 2 at a 30 % tolerance, 8 at 10 %
  and reports the 8 fallback at 5 %.  On a 2 mm version of the same offset
  strip, the default 10 % tolerance selects factor 4, producing a 0.125 mm raster
  (16 x 12), 116 fine unknowns and 8 partial base cells; the build and GUI
  estimate agree.  The selected factor, tested errors and fallback flag are in
  the build report.
* **Auto with interior full cells.**  A 6 x 4 mm plate whose copper spans
  0.6-3.15 mm leaves the two boundary strips partial but keeps full base rows
  in the middle.  Auto factor 2 creates two patch rectangles, reduces 515
  fine unknowns to 363 (152 aggregate groups), and its FFT S-matrix differs
  from the uniform 0.25 mm solve by at most `2.4e-3`; reciprocity is
  `3e-11` and the largest singular value is `1.0000006`.  This is the expected
  reduced-basis approximation, not a mask inconsistency.
* **Auto no-partial fallback.**  If every copper edge is aligned with the base
  grid, auto mode reports `"refined": false`, no patches, and exactly the
  uniform mesh and unknown count.
* **Coverage thresholds.**  Unit tests exercise exact union area (overlaps are
  not double-counted), the `> 3/4` fill and `< 1/3` removal limits, and the
  middle band keeping the ordinary fine centre sample.
* **Refusal.**  Auto mode refuses via jobs when patches would exist, raster
  copper without exact coverage, and thresholds outside
  `0 < remove < fill <= 1`.
* **Full patch equals a uniform fine solve.**  A 6 mm line on a 0.5 mm base
  raster, refined with factor 2 over the whole extent, produces a 0.25 mm
  raster and 270 fine unknowns.  Its S-matrix matches a separate uniform
  0.25 mm solve exactly (maximum difference `0.0`).
* **Factor 4 means 16 subcells.**  A small line refined with factor 4 produces
  a 0.125 mm raster and exactly matches the corresponding uniform 0.125 mm
  solve.
* **Partial patch.**  The patch `[2.0, 0.75, 4.0, 2.25]` on the 6 mm line
  creates 270 fine unknowns and reduces them to 218 unknowns with 52 aggregate
  groups.  The result is reciprocal to about `3e-16` and passive to about
  `5e-7`.
* **FFT path.**  The same partial patch on the reduced FFT path matches the
  dense result to about `2.6e-13` and uses the same 218 reduced unknowns.
* **No partial cells in auto mode is uniform.**  An automatic job whose vector
  copper aligns with the base grid reports `"refined": false`, no patches and
  the same mesh and S-matrix as the uniform job.
* **Factor-only keeps the legacy basis.**  A `subgrid` job without patches or
  auto keeps the historical aggregated-basis behaviour; it is not silently
  reinterpreted as physical refinement.

A partial patch is *not* expected to reproduce a globally fine reference.
Refinement changes the discretisation outside the patch as well: the fine
raster keeps edge unknowns fine, so the reduced basis is not the old coarse
basis.  The exact full-patch equality is the correctness check; for partial
patches use reciprocity, passivity, unknown counts and the intended local
resolution.

## Cost and limitations

* The global fine raster costs roughly `factor^2` in assembly work and FFT
  table size.  Factor 8 on a large board is expensive.  Local refinement is not
  a speedup by itself; it buys resolution in a chosen region.  Auto mode can
  mark many boundary cells, so it may refine most of the copper area.  Factor
  `auto` can also fall back to 8 when the area target is strict; use an
  explicit factor when the cost matters more than boundary-area accuracy.
* Automatic partial-cell detection is vector-only.  It improves the geometric
  boundary at the chosen factor; it does not add field refinement in smooth
  full cells, near corners, or around current crowding.  It is a boundary rule,
  not a general adaptive error estimator.  A Gerber layer imported as a raster
  mask must first be converted with **Gerber to PADs/traces** (or rebuilt as
  manual rectangles); the conversion supports rectangular pads and
  axis-aligned traces and reports any approximation.
* Patches are axis-aligned rectangles.  Overlapping patches are allowed.  Auto
  mode decomposes the partial cells into exact row-run rectangles, so a
  diagonal boundary can produce many patches.
* A job with patches or auto mode currently supports planar models with line
  ports only.  Vias, lumped components and series components are rejected with
  a clear error.  A factor-only job keeps the previous aggregated-basis path.
* The refinement is planar.  Vertical via currents and component loads need a
  separate fine/coarse coupling and are not part of this implementation.
* The reduced basis is not a quadtree or an arbitrary hanging-node mesh.  It is
  a fine raster plus a conforming coarse projection.  This is why it can reuse
  the dense and FFT kernels today.  Auto mode also cannot "delete" a grid cell;
  a subcell that falls below the coverage limit is marked vacuum.

## Relation to the earlier aggregated prototype

The first prototype treated the job cell as a fine raster and used the factor
to *coarsen* interior unknowns.  That reduced the solve size but did not refine
anything: the geometry was still limited by the job cell.  The patched and
automatic modes reverse the meaning: the job cell is the normal cell, the
factor creates smaller cells, and aggregation only removes the fine unknowns
that the user did not ask to resolve.  The factor-only form is retained as the
legacy aggregated basis for existing jobs.

## Possible next steps

A true nonuniform mesh still needs a different fast operator: a quadtree with
hanging-node constraints, a nonuniform FFT/NUFFT, or an H-matrix.  Those would
avoid the global fine raster and allow refinement without paying `factor^2`
over the whole board.  Until then, keep patches small and prefer factor 2 or 4
on large layouts.

Automatic factor selection uses only the boundary-area target described
above.  It is not a full adaptive error estimator, and it has no separate cost
budget: the allowed factors `2`, `4`, `8` are the cap.  If a future cost limit
is needed, it should be an explicit additional stop criterion rather than an
implicit change to the area tolerance.
