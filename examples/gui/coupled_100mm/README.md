# GUI example: 100 mm coupled traces

This is the 100 mm version of the 200 mm example, with the same cross-section
and launch geometry:

- two 2.54 mm traces, 5.08 mm edge gap, 6 mm launch pads
- 1.651 mm FR-4, `eps_r = 4.7`, lossless
- 10 mm pad/launch length at each end; board length 120 mm

Open it from the repository root:

```bat
run_gui.bat examples\gui\coupled_100mm\coupled_100mm.json
```

or use **File -> Open job...**.

## Settings and measured result

| item | value |
|---|---|
| cell | **1.0 mm** |
| grid extent | `x = 7.0 .. 113.0 mm`, `y = 2.19 .. 18.19 mm` |
| raster | `coupled_100mm_L0.npz`, 106 x 16 cells, 614 copper cells |
| unknowns | **1,021** |
| ports | P1 top-left, P2 top-right, P3 bottom-left, P4 bottom-right |
| Check build | **58.2 s** |
| full 1 GHz solve | **126.3 s**, residual 8.7e-10 |

The measured 1 GHz S-parameters at this coarse cell are:

| S | dB |
|---|---:|
| S11 | −16.05 |
| S21 | −0.15 |
| S31 | −25.13 |
| S41 | −22.59 |

The 1 mm cell is a quick pass (2.5 cells across a 2.54 mm trace); refine it
before drawing crosstalk conclusions.

## Files

| file | purpose |
|---|---|
| `coupled_100mm.json` | ready-to-open GUI job |
| `coupled_100mm_L0.npz` | 1 mm raster mask |
| `coupled_lines_top.gbr` | top copper |
| `coupled_lines_bottom.gbr` | ground reference Gerber |
| `coupled_lines_outline.gbr` | board outline |
| `coupled_lines.drl` | mounting holes |

Regenerate from the repository root:

```powershell
$env:PYTHONPATH='src'
python examples\gui\make_coupled_project.py --length 100 --out examples\gui\coupled_100mm
```

Use `--cell 0.5` to rebuild at half the cell size.  The bottom PEC is the
solver boundary; the bottom/outline/drill Gerbers are reference files.
