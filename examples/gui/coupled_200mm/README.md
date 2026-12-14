# GUI example: 200 mm coupled lines (IEEE-EMC 5.3.4.4)

This is the 200 mm coupled section of benchmark 5.3.4.4, prepared for the
desktop GUI.  It is the same copper geometry used for the 200 mm MoM runs in
the implementation report: two 2.54 mm traces, a 5.08 mm edge gap, 1.651 mm
FR-4 (`eps_r = 4.7`) and four 6 mm launch pads.

Open it from the repository root:

```bat
run_gui.bat examples\gui\coupled_200mm\coupled_200mm.json
```

or use **File -> Open job...** in the GUI.

## Project settings

| item | value |
|---|---|
| stackup | one 1.651 mm FR-4 layer, `eps_r = 4.7`, `tan_d = 0` |
| reference | top open, bottom PEC |
| cell | **1.0 mm** |
| grid extent | `x = 7.0 .. 213.0 mm`, `y = 2.19 .. 18.19 mm` |
| raster | `coupled_200mm_L0.npz`, 206 x 16 cells, 1,114 copper cells |
| ports | P1 top-left, P2 top-right, P3 bottom-left, P4 bottom-right |
| sweep | 1 GHz |

The 1 mm cell is a quick first pass (2.5 cells across each 2.54 mm trace).
The **Check** build is:

- 206 x 16 cells
- 1,821 unknowns
- 4 ports
- 95.4 s build/assemble on this machine

A full 1 GHz solve is the same 200 mm, 1 mm-cell run reported in Section 16.3:
about **1,022.8 s** wall time, with S11/S21/S31/S41 in dB of
`-24.65 / -0.13 / -22.35 / -16.88`.  The OpenEMS reference at 1 GHz is
`-27.66 / -0.15 / -28.71 / -15.10` dB.  The through S21 agrees; the crosstalk
terms show the coarse-cell bias, so do not treat this example as a converged
crosstalk result.

## Files

| file | purpose |
|---|---|
| `coupled_200mm.json` | the ready-to-open GUI job |
| `coupled_200mm_L0.npz` | 1 mm raster mask referenced by the job |
| `coupled_lines_top.gbr` | top-copper Gerber used to make the mask |
| `coupled_lines_bottom.gbr` | full ground Gerber; reference only (solver uses bottom PEC) |
| `coupled_lines_outline.gbr` | board outline; reference only |
| `coupled_lines.drl` | mounting-hole drill; not imported by the solver |
| `make_example.py` | regenerates the JSON and mask from the top Gerber |

## Rebuilding or refining

From the repository root:

```powershell
$env:PYTHONPATH='src'
python examples\gui\coupled_200mm\make_example.py
python examples\gui\coupled_200mm\make_example.py --cell 0.5
```

`--cell 0.5` regenerates the job and mask at a finer cell.  Opening an
existing job only loads the stored raster; to change the cell interactively,
re-import `coupled_lines_top.gbr` in **Layout**, or rerun the script.

The bottom Gerber is deliberately not mapped into the job: the benchmark
uses a bottom reference plane, and the solver's `bottom: "pec"` is the
equivalent boundary.  Importing the bottom Gerber as a second copper layer
would be a different stackup.

See [`docs/gui.md`](../../../docs/gui.md) for the GUI workflow and the
Gerber subset.
