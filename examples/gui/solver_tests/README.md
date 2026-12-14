# Solver test projects

![Overview of the layouts](overview.png)

These projects are regular GUI jobs. Open them in the GUI via *File → Open*,
for example `examples/gui/solver_tests/line_50ohm_0100um.json`.

The jobs use the fast GUI defaults `toeplitz=auto`, `toeplitz max=20000`,
`terminal threads=8`.  With these settings the 0.05 mm line automatically takes
the BTTB path and the 0.1 mm line takes the direct Toeplitz/LU path.

## Overview

Measured on the reference machine (i9-9900K, 8 cores, 32 GB), single run; the
timings vary by about ±10 %.  The `.s2p` and `.report.json` files sit next to
each job; the same data is embedded under `results` in the job, so the GUI
shows the curves immediately when the project is opened.

| Project | Cell | Ports | N | Wall | What it shows |
|---|---:|---:|---:|---:|---|
| `line_50ohm_coarse.json` | 0.5 mm | 2 | 51 | 2.2 s | Quick smoke test; the line is one cell wide, S11 0.085 / S21 0.996 at 1 GHz |
| `line_50ohm_0100um.json` | 0.1 mm | 2 | 2 255 | 7.7 s | Direct Toeplitz fill + LU; S11 0.063 / S21 0.998 at 1 GHz |
| `line_50ohm_0050um.json` | 0.05 mm | 2 | 9 510 | 33.1 s | BTTB direct solver, no dense matrix; S11 0.053 / S21 0.999 at 1 GHz |
| `coupled_pair_4port.json` | 0.5 mm | 4 | 568 | 4.5 s | Four-port multiport, two 2 mm lines with 1 mm spacing; \|S21\| 0.992, unitarity 2.3e-5 |
| `u_bend_delay.json` | 0.25 mm | 2 | 404 | 4.5 s | Sharp U-bend, both ports on the same edge; S11 0.49 / S21 0.87 at 1 GHz (intentionally reflective) |
| `stub_notch.json` | 0.25 mm | 2 | 410 | 10.2 s | Open stub as notch filter; \|S21\| minimum 0.033 at 5 GHz |
| `patch_5ghz.json` | 0.25 mm | 1 | 5 556 | 35.1 s | Edge-fed patch antenna, S11; dip \|S11\| 0.862 at 5.25 GHz (shallow, see below) |
| `ring_resonator.json` | 0.25 mm | 2 | 4 318 | 54.0 s | Square 16 × 16 mm ring resonator, 0.25 mm gap, no galvanic contact; S11 0.861 / S21 0.416 at 3.0 GHz |
| `ring_resonator_V2log21.json` | 0.25 mm | 2 | 4 318 | 111 s | Ring resonator with 21 logarithmically spaced frequency points from 2.8–3.2 GHz for vector curve fitting (21-point sweep) |

Further examples in the same GUI folder:

- `examples/gui/coupled_50mm/` – 50 mm coupler from Gerber data, 4 ports
- `examples/gui/triangle_filter_5g/` – triangle/RWG filter at 5 GHz
- `examples/gui/triangle_u_gmsh/` – U-shaped copper with Gmsh meshing

## What the projects cover

- **Raster/FFT, different cells:** 0.5 / 0.25 / 0.1 / 0.05 mm.
- **Direct path:** small N via LU, large N via BTTB; `toeplitz_direct` is
  recorded in every report.
- **Multiport:** 4-port coupler; 1-port patch.
- **Discontinuities:** U-bend and open stub.
- **Resonance:** stub notch, patch S11 and the square ring resonator without
  galvanic contact at 3.0 GHz.
- **Lossless:** all examples use `tan_d=0` so the S-parameters are cleanly
  comparable.

## Results and limits

The precomputed `.s2p` files are Touchstone 1.0 (RI, 50 Ω).  The
`.report.json` contains `unknowns`, `elapsed_s`, `solve_seconds`,
`fft_table_seconds`, `toeplitz_fill_seconds` and `toeplitz_direct`.
When saving a project, the GUI writes loaded S-parameters into the job JSON as
`results`; the examples already use this.

- The **0.5 mm line** is only one cell wide and serves as a quick visual/smoke
  test, not as a quantitative 50 Ω result.
- The **patch** is fed directly at the edge; as a result the S11 dip is shallow.
  A better-matched patch would need inset feeding or a λ/4 transformer (not
  included).
- The **U-bend** is intentionally sharp (0.5 mm line, small radius) and
  reflective; it tests 2D current flow, not impedance matching.
- The **stub** is 0.5 mm wide and lies on a 0.25 mm grid (2 cells).
- The **ring resonator** is a closed 16 × 16 mm frame and does not touch the
  through line; the 0.25 mm wide gap along one side is the only coupling.  At
  3.0 GHz S11 shows a strong maximum (0.861) and S21 a minimum (0.416); away
  from resonance |S21| stays above 0.98.  The 54.0 s is wall time including
  process start; the report lists 52.3 s solver time.

## Regenerating

`make_examples.py` writes the job JSONs and embeds existing `.s2p`/`.report.json`
files as `results`.  New result files are produced when solving; the stored
`.s2p`/`.report.json` files here are a reference run.  `make_preview.py` redraws
the layout overview `overview.png`.  These helper scripts are kept for
reference; the solver source (`src/`) is not part of this public export.
