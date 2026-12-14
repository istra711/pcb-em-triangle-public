# STEP exports: what is in them, and how to import them

`tools/export_board.py` writes one `.step` (and one `.stl`) per preset into
`exports/`, which is **gitignored**.  Regenerate with

    $env:PYTHONPATH='src'
    python tools/export_board.py --preset board --out exports/board
    python tools/export_board.py --preset g4    --out exports/g4
    python tools/check_export_step.py            # FreeCAD reads it back

## The presets

| preset | geometry | solved in |
|---|---|---|
| `board` | 50 mm, two 0.5 mm traces, 10 mm centres, 0.508 mm core, L1 top / L2 at 0.254 / L3 ground, 4 vias | the 4-port board runs |
| `g4` | 6 mm, two 3 mm traces, 2 mm gap (5 mm centres), same stack, 6 vias per port | the G4 coupon |
| `stripline` | 4 mm x 0.5 mm strip at z = 0.512 mm between two planes | the stripline gate |
| `crosstalk` | 20 mm, two traces 2 mm apart on L1/L2 | the early crosstalk topology |
| `first_board` | 15 mm x 0.5 mm microstrip on 0.254 mm | phase 1 |

## What a STEP does *not* carry

- **No material.**  The dielectric has to be assigned on import.  For every
  preset here it is **εr = 3.66, tan δ = 0** (lossless), copper PEC, background
  vacuum.  Getting this wrong is not a small error: on `board`, S13 runs from
  −2.74 dB at εr = 1 to −0.45 dB at εr = 4.6, against −0.81 dB at 3.66.
- **No ports.**  The solver's ports are at the trace ends: `board` has P1/P3 on
  L1 at y = 0.25 mm and P2/P4 on L2 at y = 10.25 mm, at x = 0 and x = 50 mm;
  the vias in the file run to the ground at z = 0.508 mm.  A lumped or wave
  port replaces them at those coordinates.

## Import checklist

1. Assign **εr = 3.66, tan δ = 0** to every `substrate_*` body.
2. **Check that `L2_trace` survived.**  A buried trace used to be written as a
   solid *inside* the substrate, which is an overlap: a CAD import resolves that
   by material priority, and if the dielectric wins the trace is not metal.
   Since 2026-11-05 the dielectric is split around it (`substrate_0` …
   `substrate_9` on `board`) and the bodies are disjoint, so the trace volume is
   its own.  `tests/test_export_presets.py` checks that no two box bodies
   overlap.
3. **Vias are inserts.**  They are cylinders inside the dielectric and are still
   overlapping volumes — subtracting a cylinder needs a CAD kernel this exporter
   does not have.  Union them, or give the metal priority, before meshing.
4. **Mesh the dielectric through its thickness.**  The structure is thin
   (0.5 mm trace, 35 µm copper, 0.508 mm slab); a coarse mesh moves S13/S24 by
   dB.  This was measured against CST (ADR 0012, "External check").

## Reading the numbers

All quoted S-parameters are true scattering parameters with **50 Ω** at every
port (`S = 2V − 1`), not voltage ratios.  On `board` the L1 trace is a **78 Ω**
line, so S11 = −7.71 dB and S31 = −0.81 dB are mismatch, not loss; the buried
L2 trace lands on 50 Ω, so S24 = −0.00 dB.  The 4x4 is in
`docs/adr/0012-cg-fft.md`.
