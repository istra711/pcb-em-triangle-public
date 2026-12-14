# GUI examples

| example | what it shows |
|---|---|
| [`coupled_200mm`](coupled_200mm/README.md) | IEEE-EMC 5.3.4.4 200 mm coupled traces at a 1 mm cell, imported from Gerber, with four launch-pad ports |
| [`coupled_100mm`](coupled_100mm/README.md) | the same cross-section with 100 mm traces, 106 x 16 cells |
| [`coupled_50mm`](coupled_50mm/README.md) | the same cross-section with 50 mm traces, 56 x 16 cells |
| [`triangle_filter_5g`](triangle_filter_5g/README.md) | corrected graded three-line coupled filter at 5 GHz; 2062 unknowns |
| [`triangle_u_gmsh`](triangle_u_gmsh/README.md) | U-shaped vector copper meshed by the optional Gmsh backend |
| [`solver_tests`](solver_tests/README.md) | curated solver test set: 50 ohm lines at 0.5/0.1/0.05 mm, U-bend, 4-port coupled pair, stub notch, patch antenna and a square 3.0 GHz ring resonator without galvanic contact; each job embeds its reference results |

Open an example from the repository root:

```bat
run_gui.bat examples\gui\coupled_200mm\coupled_200mm.json
run_gui.bat examples\gui\coupled_100mm\coupled_100mm.json
run_gui.bat examples\gui\coupled_50mm\coupled_50mm.json
run_gui.bat examples\gui\triangle_filter_5g\triangle_filter_5g.json
run_gui.bat examples\gui\triangle_u_gmsh\triangle_u_gmsh.json
run_gui.bat examples\gui\solver_tests\line_50ohm_0100um.json
run_gui.bat examples\gui\solver_tests\ring_resonator.json
run_gui.bat examples\gui\solver_tests\ring_resonator_V2log21.json
```

The 100 mm and 50 mm projects are regenerated with
`make_coupled_project.py`; the 200 mm project has its own `make_example.py`
because it is the original benchmark import.

The 1 mm examples are quick, coarse views.  Both traces are 2.54 mm wide in the
Gerber, but at 1 mm one rasterises to 2 cells and the other to 3.  Use a cell
that divides the 2.54 mm width and the 7.62 mm centre spacing exactly — for
example 0.508 mm (5 cells) or 0.254 mm (10 cells) — if the preview must show
equal widths.  Changing the cell on an already-opened mask only resamples it;
re-import the Gerber or regenerate the project.
