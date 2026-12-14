# LinkedIn examples: line, notch filter, dipole

Three small cases used in `docs/LinkedIn_MoM_Solver_Artikel.odt` (and the short
post `docs/LinkedIn_MoM_Solver_Beitrag.txt`).  They are deliberately simple:
a 25 mm microstrip line, the same line with an 8.9 mm open stub (notch filter),
and a half-wave dipole at 5 GHz.

## Layout

| Path | What it is |
|---|---|
| `msl_25mm.json` / `stub_notch.json` | MoM job files (raster backend, 0.5 mm cells) |
| `data/mom_line.s2p`, `data/mom_notch.s2p` | MoM Touchstone output |
| `data/openems_line.csv`, `data/openems_notch.csv` | openEMS FDTD output (f, Re/Im S11, Re/Im S21) |
| `data/sonnet_line.log`, `data/sonnet_notch.log` | Sonnet `log_response.log` (Touchstone text) |
| `openems/line_headless.m`, `openems/notch_headless.m` | Octave scripts for the openEMS runs |
| `sonnet/line25.son`, `sonnet/notch.son` | Sonnet 17.56 project files |
| `compare.py` | reads the data, writes `results.json`, `fig_line.png`, `fig_notch.png` |
| `dipole.py` | dipole sweep, writes `dipole.json` and `fig_dipole.png` |
| `make_geometry.py` | top view / cross-section, writes `fig_geometry.png` |
| `fig_*.png` | German figures used by the German article |
| `fig_*_en.png` | English figures used by the English article |

## What was compared

Same copper geometry in all three tools:

- 25 mm line, 0.5 mm wide, on 0.254 mm RO4350B (`eps_r = 3.66`), air above,
  PEC ground below.
- Notch: an 8.9 mm open stub at 10 mm from port 1.
- Frequencies: 1-10 GHz, 0.5 GHz steps (19 points).

The **MoM** job uses a 0.5 mm raster, 31 unknowns, FFT path.  **openEMS**
0.0.36 uses 241,110 FDTD cells with PML/MUR boundaries and MSL ports with a
5 mm measurement-plane shift.  **Sonnet** 17.56 uses 0.05 mm cells and box-wall
ports.  The port reference planes therefore differ; the article compares the
magnitude of `S21` and states that a phase comparison would need aligned
reference planes.

## How to reproduce

```powershell
$env:PYTHONPATH='src'

# MoM
python -m mom2d.cli run examples/linkedin/msl_25mm.json   -o examples/linkedin/data/mom_line.s2p
python -m mom2d.cli run examples/linkedin/stub_notch.json  -o examples/linkedin/data/mom_notch.s2p

# openEMS (Octave 4.2.2, openEMS 0.0.36)
octave-cli --no-gui --eval "run('examples/linkedin/openems/line_headless.m')"
octave-cli --no-gui --eval "run('examples/linkedin/openems/notch_headless.m')"

# Sonnet (17.56)
em.exe examples/linkedin/sonnet/line25.son
em.exe examples/linkedin/sonnet/notch.son

# figures and tables
python examples/linkedin/compare.py
python examples/linkedin/dipole.py
python examples/linkedin/make_geometry.py
```

For English-labelled figures, set `LINKEDIN_LANG=en` before the last three
commands; the scripts then write `fig_*_en.png`.

The Sonnet `log_response.log` files are parsed by `compare.py`; the Sonnet
project files write their output to `sondata/<project>/log_response.log`.

## Results in one line

- Line `|S21|`: the three tools agree to better than 0.08 dB over 1-10 GHz.
- Notch minimum: 4.956 GHz (MoM), 4.900 GHz (openEMS), 4.9998 GHz (Sonnet);
  the depths differ (-35 / -53 / -80 dB) because the null is mesh-sensitive.
- Dipole: 0.469 lambda and 71.6 ohm in free space; on the 0.254 mm slab the
  resonance shortens to 0.285 lambda and R falls to 0.018 ohm.

## Licences and attribution

- The openEMS scripts are adapted from the openEMS *Microstrip Notch Filter*
  tutorial (wiki.openems.de, CC-BY-SA).  They are derived data/scripts for this
  comparison, not an official openEMS example.
- The Sonnet project files were written for this comparison with a licensed
  Sonnet 17.56 installation.  Sonnet is a trademark of Sonnet Software, Inc.;
  the mention is a reference, not an endorsement.
- Everything else in this directory is part of the PCB MoM project.
