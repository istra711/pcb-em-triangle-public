# GUI example: 50 mm coupled traces

This is the 50 mm version of the 200 mm example, with the same cross-section
and launch geometry:

- two 2.54 mm traces, 5.08 mm edge gap, 6 mm launch pads
- 1.651 mm FR-4, `eps_r = 4.7`, lossless
- 10 mm pad/launch length at each end; board length 70 mm

Open it from the repository root:

```bat
run_gui.bat examples\gui\coupled_50mm\coupled_50mm.json
```

or use **File -> Open job...**.

## Settings and measured result

| item | value |
|---|---|
| cell | **1.0 mm** |
| grid extent | `x = 7.0 .. 63.0 mm`, `y = 2.19 .. 18.19 mm` |
| raster | `coupled_50mm_L0.npz`, 56 x 16 cells, 364 copper cells |
| unknowns | **621** |
| ports | P1 top-left, P2 top-right, P3 bottom-left, P4 bottom-right |
| Check build | **38.5 s** |
| full 1 GHz solve | **61.3 s**, residual 9.9e-10 |

The measured 1 GHz S-parameters at this coarse cell are:

| S | dB |
|---|---:|
| S11 | −15.39 |
| S21 | −0.14 |
| S31 | −31.04 |
| S41 | −30.82 |

The 1 mm cell is a quick pass (2.5 cells across a 2.54 mm trace); refine it
before drawing crosstalk conclusions.

## Files

| file | purpose |
|---|---|
| `coupled_50mm.json` | ready-to-open GUI job |
| `coupled_50mm_L0.npz` | 1 mm raster mask |
| `coupled_lines_top.gbr` | top copper |
| `coupled_lines_bottom.gbr` | ground reference Gerber |
| `coupled_lines_outline.gbr` | board outline |
| `coupled_lines.drl` | mounting holes |

Regenerate from the repository root:

```powershell
$env:PYTHONPATH='src'
python examples\gui\make_coupled_project.py --length 50 --out examples\gui\coupled_50mm
```

Use `--cell 0.5` to rebuild at half the cell size.  The bottom PEC is the
solver boundary; the bottom/outline/drill Gerbers are reference files.
