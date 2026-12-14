# Triangle-mesh backend: plan and reuse assessment

Status: **vertical slice and vector-copper slice implemented**, 2026-11-13.
The mesh model, RWG basis, dense assembly, line ports, the
`solver.mesh = "triangle"` job/CLI path, explicit `copper_polygons` and
`copper_gerber` vector input, and the Gerber polygoniser are in the tree and
tested.  Filter validation is documented; the Gmsh backend for arbitrary
polygons/holes and the graded rectangle mesh are implemented.  An optional
on-the-fly ACA H-matrix path is implemented (experimental; correctness-gated,
no speedup claimed yet).  GUI preview, vias/lumped parity and a production
H-matrix/H-LU remain open; the GUI preview is implemented.  The
implementation notes and measured line/benchmark comparisons are in section 14;
the plan below is kept as the original design record.

## 1. Goal

Add an **unstructured triangular surface mesh with RWG basis functions** as a
second discretisation for planar metal, selectable per job
(`solver.mesh = "triangle"`).  The existing uniform raster/rooftop backend stays
the default and is not modified.

The triangle backend targets structures where a raster is a poor fit:

* non-axis-aligned edges (45 degree bends, coupled-line filters, hairpins);
* curved edges (patch resonators, circular stubs);
* locally fine gaps or edges on an otherwise coarse board.

The layered dielectric is **not** meshed.  The solver remains 2.5D: the stackup
is still handled analytically by the existing Green's function, and only the
metal surface is triangulated.  This is a change of basis and quadrature, not a
move to a 3D volume mesh.

## 2. When a triangle mesh helps, and when it does not

Measured baseline from `validation/mesh_bench/README.md` (1 GHz, line ports):

| case | coarse unknowns | fine unknowns | `max |dS|` coarse vs fine | `dS11` |
|---|---:|---:|---:|---:|
| straight | 50 | 228 | 0.0201 | +2.78 dB |
| coupled | 100 | 456 | 0.0204 | +2.92 dB |
| step | 33 | 162 | 0.0136 | +0.51 dB |
| stub | 54 | 252 | 0.0212 | +13.55 dB |

The raster must resolve the finest feature *everywhere*, so a 0.2 mm gap forces
the whole board onto a 0.2 mm lattice, and an angled edge becomes a staircase.
A triangle mesh conforms to the edge exactly and can be graded: small triangles
near the gap or the current singularity, large triangles in smooth regions.

A triangle mesh is **not automatically faster**.  The current FFT operator is a
uniform-grid convolution; it cannot consume an unstructured basis.  The first
triangle backend is therefore dense, and dense assembly is `O(N^2)`.  For a
purely Manhattan board, or a large board whose cost is dominated by the FFT
table, the raster path remains the better choice.  The triangle backend is a
second tool, not a replacement.

## 3. What the existing code already provides

The solver is a mixed-potential MoM.  For two basis functions `f_m`, `f_n`:

```text
Z_mn = j*w * INT INT G_A(r,r') f_m . f_n
     + 1/(j*w) * INT INT G_q(r,r') (div f_m) (div f_n)
```

`src/mom2d/assembly.py` already implements exactly this for rooflines:
`pair_bases()` returns `(ivec, isca)`, and `assemble_partial()` forms
`1j*omega*ivec + 1/(1j*omega)*isca`.  The Green provider interface
(`greens/base.py`) takes arbitrary `rho, z, z'` and returns `(G_A, G_q)`, so the
dielectric stack does not care which surface basis is used.

The important stable seam is `via_assembly.BlockSystem`:

```text
z          physical-current matrix (or None for a matrix-free path)
transform  maps new unknowns to old basis coefficients
scale      old coefficient -> physical current
n_horizontal / n_vertical
```

`multiport.Port`, `s_matrix`, `s_matrix_y`, the rank-one `Z0` termination, the
dense direct solve, GMRES/BiCGStab, `sparams.z_to_s`, `sweep`, `cli`,
`touchstone`, `cache` and `log` all work on `BlockSystem` and are independent of
the geometry.  A triangle backend only has to deliver a `BlockSystem` whose
unknowns are physical currents and whose `Port.olds` indices point at the
port-carrying basis functions.

## 4. Reuse matrix

| Area | Reuse | Work |
|---|---|---|
| `stackup.py`, `units.py` | unchanged | none |
| `greens/*` | unchanged | expose one public helper for the free-space singular split |
| mixed-potential formulation | same equation | new triangle quadrature |
| `solver.py`, GMRES/BiCGStab | unchanged | none |
| `multiport.py` | unchanged: `Port`, `s_matrix` | port indices map to RWG edges |
| `via_assembly.BlockSystem` | unchanged | triangle assembly returns it |
| `sparams.py`, `touchstone.py` | unchanged | none |
| `sweep.py`, `cli.py`, `cache.py`, `log.py` | unchanged | new CLI option only |
| `gui/results.py` | unchanged | none |
| `gerber.py` vector primitives | reused | new polygonisation step |
| `geometry.py` raster path | unchanged | add `TriMesh` beside it |
| `job.py` | validation/dispatch patterns | mesh dispatch, triangle report, refusals |
| `ports.py` / `analysis.py` | port protocol patterns | triangle port class / generic space |
| `gui/state.py`, `gui/app.py` | existing mesh selector | triangle mode + preview |
| `export.py` | material model | optional triangle-prism bodies |
| `fft.py`, `fft_ports.py` | **not reusable** for triangles | stays raster-only |
| `basis.py` `RooftopSpace` | **not reusable** | new `RWGSpace` |
| `subgrid.py` | **not compatible** in v1 | refuse `subgrid` + `triangle` |
| raster port-band logic in `job.py` | **not reusable** | polygon/cut lookup |

## 5. Target architecture

### 5.1 Keep the seam at `BlockSystem`

Do not force both discretisations through a large abstract base class.  The
minimal dispatch is:

```text
build(job)
  mesh == "raster"   -> CellSet + RooftopSpace + assemble_block(...)      (today)
  mesh == "triangle" -> TriMesh + RWGSpace + assemble_triangle_block(...) (new)
both return BlockSystem + ports + report
```

Everything downstream (`_solve_frequency`, `s_matrix`, Touchstone, GUI) stays
unchanged.

### 5.2 Mesh model: `src/mom2d/trimesh.py`

```text
TriMesh
  layer
  vertices    (n_v, 2) float, metres
  triangles   (n_t, 3) int, counter-clockwise
  boundary    (n_b, 2) int, ordered boundary edges
  edges()             unique sorted vertex pairs
  edge_triangles()    (n_e, 2), -1 for a boundary edge
  quality()           min angle, aspect ratio, area, inverted count
  boundary_loops()    outer loops and holes
  locate(x, y)        containing triangle / nearest edge
```

Topology is built vectorised with `np.unique(..., return_inverse=True)`; no
Python loop over triangles is needed.  All lengths are metres internally, like
the rest of the solver.

### 5.3 RWG basis: `src/mom2d/rwg.py`

One unknown per **interior** edge.  For edge `n` with triangles `T+`, `T-`,
opposite vertices `v+`, `v-`, length `l_n`, areas `A+`, `A-`:

```text
f_n(r) =  l_n/(2 A+) * (r - v+)   on T+
        - l_n/(2 A-) * (r - v-)   on T-
```

The normal component is 1 across the shared edge, and
`div f_n = +/- l_n / A+/-` on the two triangles.  This is the triangle analogue
of the rooftop; the existing `RooftopSpace.terminal` ramp has the same role as a
**half-RWG** on a boundary or port edge:

* interior edge: two triangles, divergence `+l/A` and `-l/A`;
* boundary/port edge: one triangle, divergence `-l/A` (or `+l/A`), current can
  enter or leave the conductor.

Basis metadata: edge id, triangles, opposite vertex, length, areas, sign,
terminal flag.  Quadrature: Dunavant symmetric rules of degree 1-5, stored per
triangle.  The RWG coefficient has units A/m; the physical current crossing the
edge is `l_n * coefficient`, which is exactly the `BlockSystem.scale` contract
(`scale = edge length`).

### 5.4 Assembly: `src/mom2d/tri_assembly.py`

Same mixed-potential formula, but the vector dot product is a full 2D dot
product (the axis-aligned rooftop could reduce it to `X.X = 1`, `X.Y = 0`).
For every pair of triangles:

* vector term: `INT INT G_A (f_m . f_n)`;
* scalar term: `INT INT G_q (div f_m)(div f_n)`;
* call `green.spatial_assembly(rho, z, z', f)` after `prepare(..., planes=...)`;
  fall back to `green.spatial` when no table exists.

Near and self pairs need special quadrature:

* split the source triangle with a **Duffy transform** at the observer
  projection (three sub-triangles), or use polar quadrature as the raster path
  does for near cells;
* split the kernel into the free-space singular part and the smooth layered
  excess; integrate the singular part analytically or with the Duffy rule and
  the excess with Gauss quadrature;
* validate the self-term by convergence, not by a single value.

Assembly returns:

```text
BlockSystem(
  z = Z,                    # dense, physical-current units
  transform = identity,
  scale = edge lengths,
  n_horizontal = n_basis,
  n_vertical = 0)
```

The matrix is symmetric; v1 may fill the upper triangle and mirror it, with a
`verify` option that assembles both halves and reports the reciprocity error
(the raster path deliberately does not exploit symmetry so reciprocity remains
a test).

### 5.5 Ports

A line port is a **cut through the copper** at the board edge.  The mesher must
insert the cut as constrained edges; the port is the set of RWG or half-RWG
basis functions whose defining edge lies on the cut.

* voltage: common 1 V on every cut edge (`Port` rank-one semantics, exactly as
  `ModalPort` applies the same voltage to every rooftop);
* current: `I = sum_n l_n c_n`, which is the sum of the physical-current
  unknowns (`scale = l_n`);
* termination: `Z0 * u u^T`, unchanged from `multiport.Port`;
* reference plane and `sign` handling: unchanged.

No new port algebra is needed.  The existing Thevenin/transfer models are
already geometry-agnostic.

For `analysis.solve_ports` (the small dense analysis API), add a triangle port
class and a thin `solve_tri_ports()`; the job path can keep using
`BlockSystem + s_matrix` directly.

### 5.6 Mesh generation: `src/mom2d/tri_meshgen.py`

Input is a set of planar polygons per layer, with optional holes.  Three
sources have to be covered:

1. **rectangles** (`job.copper`) — trivial polygons;
2. **Gerber primitives** (`GerberLayer.primitives`) — strokes, flashes and
   regions; union dark primitives, subtract clear ones;
3. **GUI projects** — the GUI already keeps the `GerberLayer`, so it can
   serialise the same polygons instead of only a raster mask.

Recommended implementation split:

* **Prototype mesher (no new dependency):** densify polygon boundaries at the
  target edge length, triangulate with `scipy.spatial.Delaunay`, drop triangles
  whose centroid is outside the polygon, then improve with a few Laplacian
  smoothing/refinement passes.  Works for simple polygons; holes and narrow
  concavities need care.
* **Production mesher (optional dependency):** Shewchuk's `triangle` package
  (constrained Delaunay, quality angle, maximum area, holes) or `meshpy`.
  This is the robust route and should be the documented production backend.

The mesher must:

* insert constrained edges at **port cuts**;
* respect the target size `max_edge_mm`;
* reject or repair inverted/degenerate triangles;
* report the actual minimum angle and edge-length distribution;
* refuse unsupported input (self-intersecting polygon, hole without a seed,
  raster-only `copper_masks`) with a clear `JobError`.

A first version can be uniform.  A later size field can refine near conductor
edges, gaps and ports; that is where the largest unknown-count saving is, but it
is a second step, not a prerequisite for correctness.

Status 2026-11-14: the prototype `polygon_mesh` already meshes a U-shaped
polygon and a 64-gon circle at a uniform size (U: 526 triangles, exact area,
45 deg minimum angle; circle: 854 triangles, exact area, 10.5 deg), pinned by
regression tests.  The new `graded_rectangle_mesh` adds fine x bands at the open
ends and fine y bands at the gap edges for axis-aligned traces; it is the fast
path for the current filter, not a general mesher.  For U/circular structures
with local refinement, `src/mom2d/gmsh_mesh.py` is now the backend: OCC surfaces
(polygons and holes), a `Box`/`Min` size field, Frontal-Delaunay triangles, and
the same `TriMesh` output.  `RefineBox` sets a local target size and a smooth
transition; the job selects it with `triangle_mesher="gmsh"` and
`triangle_refine`.  The tests cover a U-shape, a 64-gon circle, a ring with a
hole, a local refinement box and disjoint/touching unions.  Shewchuk's
`triangle`/`meshpy` remains the lighter constrained-Delaunay fallback if Gmsh
is too heavy, but its local control is area/region-based rather than a
continuous size field.  All backends produce the same `TriMesh`, so the RWG
space, assembly and ports stay unchanged.

### 5.7 Job, CLI, GUI

Implemented job extension:

```json
"solver": {
  "mesh": "triangle",
  "triangle_mesher": "gmsh",
  "triangle_max_edge_mm": 0.5,
  "triangle_min_angle_deg": 25,
  "triangle_refine": [
    {"x0_mm": 1.5, "y0_mm": 1.5, "x1_mm": 3.5, "y1_mm": 3.5,
     "edge_mm": 0.15, "transition_mm": 0.3}
  ]
}
```

Rules:

* `mesh` defaults to `"raster"`; existing jobs are unchanged.
* `triangle_mesher` is `"auto"` (default; structured rectangles and the
  SciPy/Shapely polygon prototype) or `"gmsh"` (optional package; arbitrary
  polygons, holes and the local size field).
* `triangle_refine` is a list of boxes and requires `"gmsh"`; each box lowers
  the target size inside it and optionally smooths the ramp with
  `transition_mm`.
* `solver.horizontal` must be `"dense"` for `mesh="triangle"`; `"fft"` is a
  `JobError`, because the FFT operator is uniform-grid only.
* `subgrid`, `vias` and `lumped` are refused in v1 with a message that names
  the raster alternative.
* `copper_masks` is refused in triangle mode; use `copper` rectangles or
  `copper_polygons`.  The GUI writes polygons from its `GerberLayer`.
* `grid.extent_mm` still defines the board box and the port planes;
  `grid.cell_mm` is ignored for sizing (or used as the default `max_edge_mm`).
* report: `"mesh": "triangle"`, `mesher`, `refine_boxes`, `gmsh_version`,
  vertices, triangles, edges, unknowns, min angle, max edge, assembly seconds.

CLI: `--mesh triangle`, `--triangle-mesher auto|gmsh`,
`--triangle-max-edge-mm`, `--triangle-min-angle-deg`.  `triangle_refine` is
JSON-only.  The existing `--mesh uniform|subgrid` stays.

Implemented form (2026-11-13): the keys are flat, not nested under
`"triangle"`: `solver.mesh`, `solver.triangle_max_edge_mm`,
`solver.triangle_min_angle_deg`, `solver.triangle_far_degree`,
`solver.triangle_near_degree`, `solver.triangle_duffy_order`,
`solver.triangle_self_duffy_order`, `solver.triangle_symmetric` and
`solver.triangle_port_delay_ps`.  Vector copper is supplied with the top-level
`copper_polygons` (outer ring plus optional holes) and `copper_gerber` (one
file or a list per layer) keys; both are triangle-only.  See section 14.

GUI: add `"triangle"` to the **Grid & sweep -> Meshing** selector.  The layout
preview draws the triangulation (matplotlib `triplot`/`PolyCollection`), marks
port cuts, and shows vertex/triangle/unknown counts.  The result viewer is
unchanged.  Loading a triangle job must not silently downgrade it to raster.

### 5.8 Export (optional, after the solver works)

`export.board_bodies()` consumes a `CellSet` and raster occupancy.  A triangle
mesh can be extruded to triangular prisms for STL directly; STEP can use the
same facets or keep the raster export.  This is not on the critical path.

## 6. Phased work plan

### Phase 0 — decision and guard rails (1-2 days)

* ADR 0015: triangle backend scope, dependency policy, raster default.
* Freeze the raster regression: record current suite and a reference line /
  coupled-line S-matrix.
* Define the `TriMesh`/`RWGSpace`/`BlockSystem` interfaces in tests before code.

Exit: ADR accepted; no source change.

### Phase 1 — mesh model and generation (5-8 days)

* `trimesh.py`: topology, edges, adjacency, quality, boundary loops.
* `tri_meshgen.py`: rectangles, simple polygons, optional holes; constrained
  port cuts; prototype SciPy backend; optional `triangle` backend.
* `tests/test_trimesh.py`: Euler/topology, orientation, quality, holes, port
  cut coverage, degenerate input.

Exit: a rectangle and a coupled-line polygon mesh with no inverted triangles; a
port cut is exactly represented by mesh edges.

### Phase 2 — RWG basis and dense assembly (8-12 days)

* `rwg.py`: basis, half-RWG, quadrature, divergence.
* `tri_assembly.py`: dense mixed-potential matrix, near/self quadrature,
  symmetry, `BlockSystem` adapter.
* `tests/test_rwg.py`: normal continuity, divergence integrals, partition of
  unity, terminal basis.
* `tests/test_tri_assembly.py`: self-term convergence, reciprocity, comparison
  with a raster rectangle on the same geometry.

Exit: a single-layer microstrip line solves; `Z0` and `S11/S21` agree with the
raster reference within a documented tolerance.

### Phase 3 — ports, job and end-to-end line (5-7 days)

* triangle port class, cut lookup, `BlockSystem` port indices;
* `job.py` dispatch, validation, report, CLI/GUI mode;
* `tests/test_tri_job.py`: line job, two ports, Touchstone output, refusal of
  vias/lumped/fft/subgrid.

Exit: `python -m mom2d.cli run line_tri.json` produces the same S-parameters as
the raster reference (within tolerance) on a straight line.

### Phase 4 — planar filter validation and GUI (7-10 days)

* coupled-line / hairpin / stub cases from `validation/mesh_bench` and
  `examples/gui`;
* convergence under uniform h-refinement;
* comparison with the fine raster reference and, where available, the
  independent 2-D coupled-line model;
* GUI triangle preview and mesh statistics.

Exit: passband/stopband and `max |dS|` against the fine raster are documented;
the triangle mesh is not worse than the fine raster on the targeted filter.

### Phase 5 — vias and lumped components (10-15 days, optional)

* via attachment to a triangle mesh: a vertex patch or a small annular pad with
  a Kirchhoff constraint, reusing `ZRooftop` and `BlockSystem.merges`;
* series gaps and shunt components through triangle terminal bases;
* validation against the raster via/frill cases.

Exit: feature parity for the job constructs the raster backend supports today.

### Phase 6 — acceleration (4-8 weeks, optional)

* H-matrix/ACA over a triangle cluster tree, using the existing Green's
  function and a `solver.solve(rhs, loads, lowrank)` implementation;
* alternative: pFFT/NUFFT with triangle deposition, reusing the existing FFT
  kernel tables;
* benchmark assembly, matvec and solve against N = 250, 500, 1000, 2000, 4000.

Exit: a documented speedup at fixed accuracy, or a documented decision that
dense is sufficient for the target filter sizes.

Phase 6a (2026-11-14) added the solver-independent ACA foundation in
`src/mom2d/aca.py`:

* `aca(row, col, m, n)` approximates a block from sampled rows and columns and
  returns `U @ V.T`, with balanced factors so a small pivot cannot overflow the
  update;
* `HMatrix` stores dense and low-rank blocks and provides `matvec`,
  `to_dense`, storage accounting, a coverage-safe `diagonal` and a
  block-Jacobi GMRES `solve` (point-Jacobi fallback);
* `cluster_partition` splits RWG edge midpoints into spatial leaves.

Tests cover low-rank recovery, a separated 1/r block, a Gaussian block, the
real RWG cross-block between two separated rectangles, dense matvec/solve
agreement and leaf coverage.  The triangle assembly still forms the dense
matrix.  The next stage is the on-the-fly entry evaluator, the admissible
block tree and a permutation-aware `BlockSystem`, followed by the N benchmark
above.

The first two probes are negative for practical acceleration.  On the
821-unknown 0.635 mm filter (64-edge leaves, two-edge pad, `tol=1e-6`) the
H-matrix stores `826751` vs `674041` scalars (`0.82x`), ranks 36/40/40, matrix
error `1.6e-7`; block-Jacobi GMRES takes 6.7 s and the residual against the
dense matrix is `2.5e-5`.  On the 3442-unknown 0.3175 mm filter (128-edge
leaves, one-edge pad, `tol=1e-4`, `max_rank=80`) storage is `9915223` vs
`11847364` (`1.19x`) and the matrix error is `4.2e-6`, but GMRES takes 1064 s
and the dense residual is `2.3e-3` — worse than a dense LU, which takes
seconds at this size.  The ranks stay high (median 37, max 80) because the
filter is electrically small but geometrically densely meshed; a
post-assembly H-matrix does not beat dense at these sizes.  A practical
acceleration needs the on-the-fly entry evaluator, a stronger
admissibility/block structure and an H-LU or a much stronger preconditioner.
No speedup is claimed.

Phase 6b (2026-12-04) adds that on-the-fly path as an optional solver mode:

* `assemble_triangle_hmatrix` clusters RWG supports by their centroids, builds
  dense near/diagonal leaf blocks, and evaluates separated leaf blocks through
  `aca()` without forming the full matrix;
* `HMatrixSolver` applies the H-matrix, port rank-one loads and diagonal loads
  inside GMRES with a block-Jacobi preconditioner;
* `BlockSystem` carries a permutation transform, so the existing `s_matrix`
  port machinery is reused unchanged;
* job option `solver.triangle_acceleration="aca"` and CLI
  `--triangle-acceleration aca` select it.  The default remains `"dense"`.

Correctness gates: the H-matrix `to_dense()` agrees with the dense RWG matrix
in the permuted basis to `1.9e-5` relative on the 9-unknown test line, and the
S-matrix agrees to `1.5e-8`.  On a 432-unknown two-rectangle case, leaf 64
stores `108324` scalars versus `186624` dense (0.58x), but assembly is 50.6 s
versus 27.3 s dense.  The prototype is therefore a memory/architecture step,
not yet a speed win.  The next step is a lower-overhead entry evaluator and an
H-LU or stronger preconditioner; the benchmark targets are still N = 250, 500,
1000, 2000 and 4000.

Phase 6c (2026-12-04) replaces the flat leaf-pair assembly with a recursive
spatial cluster tree and adds a stronger optional preconditioner:

* `build_cluster_tree` orders compact `cluster_partition` leaves into a
  balanced tree whose nodes own contiguous unknown ranges.  `admissible`
  implements the standard strong criterion
  `dist(c_a, c_b) > eta * (r_a + r_b)`; `eta` is
  `triangle_aca_near_factor` (default 1.0).  The block recursion splits the
  larger side when a pair is not admissible and always walks the diagonal
  square so the dense diagonal blocks required by block Jacobi are complete.
* Dense off-diagonal blocks and the ACA row/column samples are evaluated from
  support-triangle gather tables instead of one Python `entry()` call per
  scalar.  Both follow the dense assembly's canonical `u <= v` triangle-pair
  order.  This also removes a `2e-5` reciprocity mismatch in the previous
  on-the-fly evaluator: on the separated two-rectangle case `to_dense()` now
  matches the dense matrix to about `1e-13` relative.
* `triangle_aca_preconditioner="ilu"` (CLI
  `--triangle-aca-preconditioner ilu`, GUI **ACA precond**) factorises the
  full H-matrix sparsity pattern with SuperLU ILU; low-rank blocks are
  materialised for the factorisation only.  `block_jacobi` remains the
  default because ILU costs setup time and memory.
* ACA defaults are now `tol=1e-8` and `max_rank=128`; rank 64 was too
  aggressive on electrically large blocks (the earlier 2502-unknown probe
  with rank 64/default settings was invalid and is superseded).

`validation/mesh_bench/triangle_hmatrix_bench.py` measures the path on a
0.5 mm microstrip line with a 0.25 mm target edge (about 20 unknowns per mm of
length).  On 440 unknowns, full-pattern ILU cuts GMRES from 125/130
iterations to 18/18 and the solve from 0.43 s to 0.37 s; block Jacobi remains
cheaper per iteration.  On the larger line: N=1002 assembles in 59.2 s,
stores 311832 block scalars plus an O(N) permutation index, and GMRES takes
0.92 s / 163 iterations; N=2002 takes 187.1 s / 727597 scalars / 3.24 s /
276 iterations; N=4002 takes 434.9 s / 1638520 scalars / 51.1 s / 1912
iterations.  The optimized dense path now assembles the N=1002 line in
15.2 s, so the H-matrix is a memory/architecture option at these sizes, not a
speed option.  A scalable preconditioner or H-LU remains the open step for
large N.

Phase 6d (2026-12-04) makes the dense path the fast default:

* A symmetric fast path assembles triangle pairs in chunks.  Far moments are
  batched over observers, near pairs share a vectorized Duffy batch, and the
  RWG entries are scattered with NumPy index adds.
* The near/far test uses each triangle's own maximum edge instead of the
  mesh-global maximum, so graded meshes do not over-integrate fine regions.
* `LayeredGreen.spatial_assembly` uses a direct index into its uniform table
  instead of four `np.interp` calls per batch.
* Self pairs subtract the analytic static `1/R` potential with a
  boundary-integral form over the triangle and integrate only the smooth
  remainder; the self Duffy order drops from 24 to 16.
* Cross-near pairs are evaluated in batches: one source triangle against up
  to 128 observer triangles, with vectorized Duffy points and one Green call
  per group.  The near-pair Duffy order defaults to 6 after the 1 GHz matrix
  validation; order 8 remains selectable.
* An opt-in adaptive near order (4 for loose pairs, 6 for tight ones) is
  available; it stays within 0.1 % of order 6 on the 1 GHz matrix and is
  about 15 % faster on the N=1002 line.  It is not the default until the
  filter benchmark can be repeated on an idle machine.
* The dense block uses `transform_is_identity=True`, in-place scaling and one
  symmetric factorisation for all ports (general LU fallback).
* The H path uses an O(N) permutation index instead of a dense N×N transform,
  so the storage ratios now include the actual permutation cost.

Measured on the reference machine: N=1002 dense assembly falls from 102.9 s
to 15.2 s and the direct solve from 0.51 s to 0.25 s; N=2002 dense assembly is
45.3 s / 0.72 s solve; N=4002 is 142.8 s / 2.69 s.  The 2062-unknown 5 GHz
filter builds in 56.9 s instead of 385.7 s; the 1 GHz benchmark matrix keeps
every `max |dS|` within 0.7 % of the documented value.  The H path at N=4002
is still 434.9 s / 51.1 s GMRES, so dense is faster at all measured sizes;
the H path remains a memory option until a scalable preconditioner or H-LU
lands.  Dense remains the default; the remaining near-field cost is now the
Green kernel evaluation itself, the target for an adaptive/lower-cost near
rule or hardware acceleration.

## 7. Validation matrix

| Level | Check | Pass criterion |
|---|---|---|
| mesh | no inverted/degenerate triangles | 0 |
| mesh | minimum angle | >= 20-25 deg (configurable) |
| mesh | area sum vs polygon area | < 1e-9 relative |
| mesh | port cut coverage | every cut edge is a basis edge |
| RWG | normal continuity across an interior edge | < 1e-12 |
| RWG | `INT div f` on the two triangles | `+/- l` |
| assembly | self-term quadrature convergence | stable under rule order +2 |
| assembly | reciprocity | `max |Z - Z^T| / max |Z|` < 1e-9 |
| physics | microstrip `Z0` vs raster/Hammerstad | within the documented raster tolerance |
| physics | straight-line S-parameters vs fine raster | `max |dS|` < 0.02, then improve |
| physics | coupled-line filter passband/stopband | documented comparison to fine raster |
| physics | passivity/unitarity | existing thresholds |
| convergence | h-refinement | S changes monotonically towards the fine reference |
| regression | full suite | 623 tests green, raster unchanged |

The raster path is the primary oracle because it is already validated; the
independent 2-D coupled-line model and openEMS references are secondary oracles.

## 8. Performance expectations

The triangle backend is dense:

* assembly is `O(N^2)`; the pair loop is chunk-vectorized, with the near-pair
  kernel evaluation and Green table lookup as the remaining cost;
* a few thousand unknowns are practical: `N=1002` about 15 s and `N=4002`
  about 143 s on the reference machine; measure before setting a hard limit;
* a frequency sweep multiplies the assembly cost unless the matrix is cached
  or the geometry is frequency-independent (it is not, because the Green's
  function depends on frequency).

The deliverable remains **accuracy and geometric fidelity** on filters that
the raster resolves poorly.  Acceleration is Phase 6.

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Dense `O(N^2)` is too slow for real filters | a few thousand unknowns are practical; measure; ACA is a memory option; keep raster for large boards |
| Singular/near-singular triangle integrals | Duffy/polar quadrature, free-space split, convergence tests |
| Mesh generator dependency and robustness | prototype SciPy backend; optional `triangle`/`meshpy` for holes and quality; strict validation |
| Gerber polygonisation (strokes, polarity, holes) | use the existing vector primitives; shapely buffer/union/difference; defer aperture macros |
| Port basis at the conductor edge | half-RWG, tested against the raster terminal-ramp behaviour |
| Vias/lumped not supported in v1 | explicit `JobError`; Phase 5 |
| Duplicated assembly code | keep raster and triangle assemblies separate; share only the Green/quadrature helpers |
| User expects triangle = faster | document the trade-off; keep raster default; benchmark both on the same filter |
| FFT path accidentally used | `mesh="triangle"` forces `horizontal="dense"`; test the refusal |

## 10. Effort

Rough order of magnitude for one developer who knows the codebase:

| Milestone | Effort |
|---|---|
| Phase 0-1 (mesh model + generator) | 1-2 weeks |
| Phase 2 (RWG + dense assembly) | 2-3 weeks |
| Phase 3 (ports + job + line) | 1-2 weeks |
| Phase 4 (filter validation + GUI) | 1.5-2 weeks |
| **Usable planar-filter prototype** | **5-7 weeks** |
| Phase 5 (vias/lumped parity) | 2-3 weeks |
| Phase 6 (ACA/H-matrix) | 4-8 weeks |

The estimates assume the prototype SciPy mesher.  A production `triangle`
backend adds a few days but removes a class of robustness risks.

## 11. Recommendation: first vertical slice

Do **one narrow slice end to end** before building the full mesher:

1. one rectangle (single-layer microstrip line);
2. uniform triangle mesh, `max_edge_mm` equal to the raster cell;
3. two edge ports, half-RWG basis;
4. dense assembly, `BlockSystem`, existing `s_matrix`;
5. compare `Z0`, `S11`, `S21` and reciprocity against the existing raster run.

This proves the basis, the singular quadrature, the port cut and the job
dispatch with the smallest possible surface area.  Only then add:

* a polygon with a 45 degree edge (the actual reason for the triangle mesh);
* mesh grading near the gap/edge;
* the coupled-line filter and the hairpin cases;
* Gerber polygonisation and the GUI preview.

Do not start with vias, lumped components, ACA or a new FFT.  Those are
independent later phases, and starting them before the basis is validated
would make the failure modes hard to separate.

## 12. Open decisions

All five were resolved on 2026-11-13:

1. **Mesher dependency:** SciPy/Shapely prototype first; add
   `triangle`/`meshpy` only when holes or quality become blocking.
2. **Scope of v1:** planar copper with line ports only.
3. **Performance target:** dense prototype accepted up to a few thousand
   unknowns (`N=1002` ~15 s, `N=4002` ~143 s); ACA/H-matrix remains a memory
   option.
4. **Gerber input:** polygonise vector primitives (not yet wired).
5. **Default size:** `triangle_max_edge_mm` defaults to `grid.cell_mm`.

## 13. References

* `src/mom2d/assembly.py` — mixed-potential assembly and quadrature.
* `src/mom2d/basis.py` — rooftop basis and terminal ramps.
* `src/mom2d/trimesh.py` — triangle topology, boundary chains, quality.
* `src/mom2d/rwg.py` — RWG and half-RWG basis.
* `src/mom2d/tri_meshgen.py` — rectangle and prototype polygon mesher.
* `src/mom2d/tri_assembly.py` — dense triangle mixed-potential assembly.
* `src/mom2d/via_assembly.py` — `BlockSystem`, welding, `scale` contract.
* `src/mom2d/multiport.py` — port algebra and rank-one termination.
* `src/mom2d/greens/base.py`, `greens/layered.py` — Green provider and tables.
* `src/mom2d/job.py` — job schema, validation, build/solve dispatch.
* `docs/adaptive-meshing.md` — existing meshing roadmap and measurements.
* `validation/mesh_bench/README.md` — coarse/fine/subgrid measurements.
* `docs/adr/0012-cg-fft.md` — why the FFT is uniform-grid only.

## 14. Implementation status and measured slice

Implemented on 2026-11-13:

| Area | Result |
|---|---|
| mesh | `TriMesh` topology, boundary chains, quality; exact structured rectangle mesh; SciPy/Shapely polygon prototype with sliver filtering |
| basis | one interior RWG per edge, inward half-RWG terminals; terminal current = edge length x coefficient |
| assembly | dense mixed-potential matrix, ten moments per triangle pair, Dunavant far/near rules, per-observer Duffy for near/self pairs, reciprocity check |
| ports | line ports are half-RWG chains on the vertical copper boundary; both ends use `sign = +1` because both terminals point inward; optional `triangle_port_delay_ps` reference-plane de-embedding |
| job | `solver.mesh = "triangle"` dispatch, explicit refusals, triangle report, cache key includes effective solver settings |
| CLI | `--mesh triangle`, `--triangle-max-edge-mm`, `--triangle-min-angle-deg`, `--triangle-port-delay-ps` |

The 15 mm, 0.5 mm wide microstrip line on 0.254 mm RO4350B at 1 GHz is the
reference slice.  Raster: 0.25 mm cells, dense horizontal path, order 4, 182
unknowns.  Triangle: `triangle_max_edge_mm = 0.25`, 240 triangles, 183
vertices, 302 unknowns (298 interior + 4 terminals), 28,920 triangle pairs,
2,643 near pairs, ~20 s dense assembly.

| Quantity | Raster | Triangle |
|---|---:|---:|
| `S11` | `0.027819 + 0.047435j` | `0.025373 + 0.042766j` |
| `S21` | `0.861300 - 0.505112j` | `0.858962 - 0.509619j` |
| `abs(S21)` | 0.998486 | 0.998723 |
| phase `S21` | -30.390 deg | -30.678 deg |

Maximum complex difference `5.03e-3`; triangle reciprocity `7.6e-13`,
passivity `1.93e-7`, unitarity `1.27e-6`.  The small 6 mm line agrees to
`9.9e-4` at 1/3 GHz.  These are prototype numbers, not a claim of raster
parity for every geometry.

Quadrature note: near pairs default to Duffy order 6 (order 8 is selectable).
Self pairs subtract the static `1/R` part analytically and use order 16 for
the smooth remainder; the old order-24 path remains available for reference.
The higher self order was originally needed because observer points inside
the source triangle sit close to an edge and leave a sharp angular peak;
analytic extraction removes that need.

`triangle_max_edge_mm` is a target spacing, not a strict bound: the structured
rectangle split's diagonal reaches `sqrt(2)` times it.  The report carries both
the target (`max_edge_mm`) and the actual longest edge (`longest_edge_mm`).

Not implemented in this slice: vias, lumped/series components, `copper_masks`,
subgrid, FFT horizontal path, Gerber polygonisation and GUI preview.  ACA/H-
matrix is now an optional experimental path (Phase 6b).

Phase 4a (2026-11-13) adds `validation/mesh_bench/triangle_bench.py`, which
runs the straight, coupled, step and stub circuits at several target edge
lengths and compares them with the fine raster.  At 1 GHz, straight/coupled
converge from `1.3e-2` to `4.3e-3` max complex `|dS|`; step/stub agree with a
2x finer 0.3175 mm raster to `1.8e-3`, while the 0.635 mm raster is the
under-resolved side of that comparison.  The run also exposed a structured
mesher bug: a near-integer `(y1 - y0) / max_edge` could add an extra cell row.
`rectangle_mesh` now rounds the ratio first and only adds a row when the
rounded mesh is genuinely shorter; `test_tri_meshgen` pins the 2.54 mm /
0.635 mm case.

The 1/3/5/7 GHz matrix at 0.635 mm gives raw worst-case `max |dS|` of
`2.89e-2` (straight/coupled) and `3.36e-2` (stub) at 7 GHz.  For
straight/coupled the frequency-dependent part is a **port-reference delay**:
the `S21` phase error fits `0.724 ps` / `0.727 ps` with `<0.022 deg` residual.
`triangle_port_delay_ps` now provides the standard phase-only de-embedding
`S' = D S D`; with `0.362 ps` per port the calibrated maximum complex error is
below `4.4e-3` for straight/coupled and below `1.7e-2` for step/stub across
1/3/5/7 GHz.  This is a mesh-dependent calibration, not a change to the
physical port plane; recalibrate after changing `triangle_max_edge_mm`.

A 0.3175 mm raster gives straight `7.25e-3 / 1.38e-2 / 1.62e-2` and step
`5.18e-3 / 8.95e-3 / 1.16e-2` at 3/5/7 GHz.  Stub at 7 GHz is near resonance
and remains the hardest case (`2.55e-2` against the finer raster).  A one-off
`h = 0.45 mm` run moves the stub by `3.2e-2` against `h = 0.635 mm` and
`5.8e-2` against the 0.3175 mm raster, with the port chain growing from five to
six half-RWG edges.  That resonance is not converged at the available dense
mesh sizes.  An `h = 0.45 mm` straight check changes only `3.6e-3` against
`h = 0.635 mm`, so the far-from-resonance spatial convergence is solid.  The
remaining work is an absolute, mesh-independent port calibration and a
finer/ACA-backed stub resonance.

Phase 4b (2026-11-13) adds vector copper input.  `copper_polygons` accepts an
outer ring and optional holes in millimetres; `copper_gerber` accepts one file
or a list per layer.  `GerberLayer.polygons()` polygonises strokes (round and
rectangular apertures), flashes (C/R/O/P), and `G36` regions with dark/clear
polarity in file order.  The triangle builder unions boxes, polygons and Gerber
geometry per layer before meshing.  The raster backend refuses both vector
keys rather than silently dropping them; the GUI refuses vector jobs as
CLI-only.  Tests cover stroke/flash polygonisation, clear-polarity holes and an
end-to-end polygon/Gerber job.

The 45-degree jog validation (`triangle_bend45.py`) uses a uniform-width 0.5 mm
line with a mitered 45-degree offset.  Triangle meshes at 0.2/0.15 mm converge
to `5.6e-4 / 1.8e-3` at 1/3 GHz; `S21` agrees with the 0.1 mm raster to
`4.9e-3`.  The raw `max |dS|` is dominated by the small `S11` against the
raster staircase, not by the conformal triangle edge.  The open-stub notch
filter (`triangle_filter.py`) gives raw `1.80e-3 / 5.65e-3 / 1.14e-2 / 2.55e-2`
at 1/3/5/7 GHz against a 0.3175 mm raster, and `2.72e-3 / 7.65e-3 / 8.53e-3 /
1.51e-2` with the port calibration.  At 7 GHz the 0.45 mm mesh moves away from
the raster (`5.77e-2` raw), so that stub resonance is still not converged.
The coupled-line bandpass (`triangle_coupled_filter.py`) uses two 2.54 mm wide,
10.16 mm long traces with a 1.27 mm gap and opposite-end ports.  The raster
shows `|S21| = 0.072 / 0.221 / 0.402 / 0.324` at 1/3/5/7 GHz.  The 0.635 mm
triangle mesh gives raw `5.17e-3 / 2.82e-3 / 2.25e-2 / 2.45e-2`; at 5 GHz the
0.45 mm mesh improves the raw error to `1.60e-2` and the calibrated error to
`3.82e-3`.  This is the first real coupled-line filter topology validation,
but not an optimised filter design.

The two-pole follow-up (`triangle_coupled_multisection.py`) uses three 2.54 mm
wide, 15.875 mm long traces with two 0.635 mm gaps.  The 0.3175 mm raster gives
`|S21| = 0.0415 / 0.1935 / 0.5665 / 0.0439` at 1/3/5/7 GHz.  The 0.635 mm
triangle mesh stays within `6.10e-3 / 2.50e-2 / 2.65e-2` raw at 1/3/7 GHz, but
the 5 GHz passband peak is not converged: `|S21| = 0.476 / 0.521 / 0.537 /
0.552` for 0.635/0.45/0.3175/0.2117 mm against the fine raster's `0.5693`.
The 0.3175 mm run (3442 unknowns) has `max |dS| = 1.50e-1` raw / `1.38e-1`
calibrated; the 0.2117 mm run (7863 unknowns, 5781.6 s assembly) improves this
to `1.05e-1` / `9.36e-2`, but remains 3.0 % below the peak.  The raster controls
(`0.635` mm: `0.5580`; `0.2117` mm: `0.5693`) are stable; the residual is a
triangle-side downward resonance shift (the `S21` phase zero moves from about
5.01 GHz raster to 4.96 GHz at 0.635 mm, 4.98 GHz at 0.3175 mm and 4.99 GHz at
0.2117 mm).  This is the same sharp-resonance limit as the 7 GHz open stub.
The graded local mesh (0.15 mm bands at the open ends and gap edges, 0.635 mm
interior) uses 2062 unknowns and assembles in 493.9 s; it gives
`|S21| = 0.5638`, raw `6.15e-2` / calibrated `5.57e-2` against the fine raster,
1.7x lower error than the global 0.2117 mm mesh at 3.8x fewer unknowns.  A
0.45 mm interior variant (3111 unknowns, 1008.3 s) is slightly worse
(`5.92e-2` calibrated), so the residual is not interior resolution.  A
smoothstep transition (0.6 mm ramp) is much worse (`1.38e-1` calibrated), so it
is not transition smoothing either.  The straight-line port calibration is
negative (the port already matches the raster to `<1e-2`); a one-port
open-ended line gives an effective open-end length of `0.0211` mm after the
`0.362 ps` port delay.  Shortening every filter open end by `0.0214` mm gives
raw `8.07e-3` against the fine raster and `6.31e-3` against 0.3175, below the
`1e-2` target, with `|S21| = 0.5657∠+4.42°` against `0.5693∠+4.30°`.  The
`0.362 ps` calibrated error is `1.45e-2`, so the geometry correction, not the
delay, is the right knob.  The shortening is calibrated on a separate line and
checked on this filter only; validate it on another geometry before making it a
general solver option.  The uncorrected dense global prototype remains at its
practical limit.  An absolute, mesh-independent port calibration remains open.
