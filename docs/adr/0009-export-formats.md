# ADR 0009: STL and STEP export without a CAD kernel

Status: accepted, 2026-11-02

## Context

A solved geometry currently exists only as the numbers the solver consumed:
a `Stackup`, a `CellSet` of occupied cells per layer, a plane `z` per layer, and
vertical segments for vias.  Nothing can leave the project for a mechanical
tool.  The question was whether to add a CAD kernel or write the formats.

The project's Python has no binding for OpenCASCADE (`cadquery`, `OCP`,
`pythonocc` all absent), and adding one would put a conda-only binary dependency
under a solver that has otherwise needed only numpy/scipy/matplotlib.  FreeCAD
1.1.4 is installed on this machine, but as an external program.

## Decision

Write both formats in `src/mom2d/export.py`, with numpy only:

* **STL** - fan-triangulated polygons, binary or ASCII, millimetres;
* **STEP** - AP214 **B-rep**: one `MANIFOLD_SOLID_BREP` per solid, over a
  `CLOSED_SHELL` of `ADVANCED_FACE`s with `PLANE` surfaces, shared
  `EDGE_CURVE`s and `LINE` geometry.

FreeCAD is used as an **external validator**, not a dependency:
`tools/check_export_step.py` runs it headless and asserts the shape is a valid,
closed solid with the analytic volume.  It skips cleanly where FreeCAD is
absent.

Geometry is only boxes and z-axis cylinders, because that is what a planar
stackup is: dielectric slabs, copper on a plane, vias between planes.

## The faceted route was tried first and rejected

The obvious minimal STEP is a faceted B-rep: `FACE` bounded by `POLY_LOOP`s,
one triangle per face.  FreeCAD imported it as **0 faces, `isValid() == False`**,
with two empty shells - OpenCASCADE does not build faces from `POLY_LOOP`
without a surface.  Measured 2026-11-02 on a two-solid file:

    SOLIDS 0   SHELLS 2   FACES 0   VALID False   CLOSED False

So the writer emits real planes and real edges instead: 6 faces/12 edges for a
box, `n` side quads plus two `n`-gon caps for a cylinder (2n+2 faces,
4n edges).  The same two-solid file then reads:

    SOLIDS 2   SHELLS 2   FACES 32   VALID True   CLOSED True
    VOLUME_MM3 0.249233142   analytic 0.249233142   (+1.41e-07 %)

and the first board (33 solids: slab, 30 copper cells, ground plane, via):

    SOLIDS 33  FACES 226  VALID True  CLOSED True  VOLUME_MM3 18.760482118

equal to the exporter's own mesh volume (18.7605 mm^3) to every digit printed.

## Conventions, and one that is easy to get wrong

* **z runs into the stack**, as in the solver: the top interface is `z = 0` and
  the stack occupies `[0, total]`.  Copper therefore grows *out* of the stack:
  `[-t, 0]` on the top surface, `[total, total+t]` on the bottom one, and
  `[z - t/2, z + t/2]` for an embedded plane (a stripline).  The first version
  grew the dielectric upwards from the strip, which buried the strip inside the
  slab and left the ground outside it; the box of the exported board
  (`-0.5 .. 15.5`, `-2 .. 2`, `-0.035 .. 0.289` mm) is the check.
* one **contiguous copper region** becomes one box (a trace is one part, not
  one box per solved cell).  The cover is greedy: runs are extended downwards
  while identical, so an L-shaped region becomes two boxes, not a minimal
  decomposition;
* each body is its own `PRODUCT` with a name (`substrate`, `L0_copper_0`,
  `via_0`, `ground_L3`, ...), so importers that read product names show
  logical parts.  FreeCAD labels objects after the *file* and numbers them
  (`crosstalk_3layer001`, ...) even though the product names are present;
  SpaceClaim/SolidWorks use the product names.
* solids do not share topology - copper touching a dielectric stays two bodies,
  which is what lets each shell be closed on its own.

## Caveats recorded

* a cylinder wall is faceted (32 planar quads by default), not written as a
  `CYLINDRICAL_SURFACE`; the volume quoted is the polygonal prism's;
* there are no component models, no solder mask, no pad stacks: the export
  contains exactly the metal the solver had;
* the 3-D illustration shown in the report draws the substrate *below* the
  strip, i.e. mirrored in `z` relative to the file.  The file follows the
  solver; the picture is a schematic.

Tests: `tests/test_export.py` (13 tests) pins watertightness, the analytic
volume, the binary-STL round trip, the STEP entity graph (no dangling
references, one B-rep per solid, shared edges), and the copper-side rule.

## Parts, not one compound (2026-11-02)

The first version put every `MANIFOLD_SOLID_BREP` inside one
`ADVANCED_BREP_SHAPE_REPRESENTATION` under a single `PRODUCT`.  FreeCAD read it
as 45 objects all labelled `crosstalk_3layer001...`, and SpaceClaim split it
into unnamed bodies; either way there were no logical parts.

Two changes:

* copper is merged into rectangles (`_rectangles`), so a 20-cell trace is one
  body rather than twenty;
* every body gets its own `PRODUCT`/`PRODUCT_DEFINITION`/`SHAPE_DEFINITION_REPRESENTATION`
  with a name.

The 3-layer crosstalk board now exports as 7 bodies:

    substrate, L0_copper_0, L1_copper_0, via_0, via_1, via_2, ground_L3

and FreeCAD reports 7 objects, 7 solids, 126 faces, valid, closed,
21.263428471 mm^3 - the same volume as before, with 45 bodies collapsed to 7
and the file down from 369 kB to 158 kB.

    OBJECTS 7   SOLIDS 7   FACES 126   VALID True   CLOSED True

FreeCAD's own labels come from the file name, not the product name, so it still
shows `crosstalk_3layer`, `crosstalk_3layer001`, ...; the product names are in
the file (`#159=PRODUCT('substrate',...)` and so on) and are what SpaceClaim and
SolidWorks display.
