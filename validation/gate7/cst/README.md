# CST 2021 independent stripline cross-section check

> **Local only (2026-12-14, license clarification pending).**  The CST project
> files (`projects/*.cst`), the CST result CSVs and the CST Python scripts
> (`scripts/*.py`) of this directory are **not part of this repository**; they
> have been moved outside the project folder to the sibling directory
> `PCB_MoM_Triangle_external/CST/gate7/` and are ignored by git (see
> `.gitignore`).
> The openEMS files `openems_lfl_h1262.csv` and
> `scripts/lfl_strip2msl_h1262.m` remain in the repository.  All CST numbers
> quoted below and in the project documentation are CST-derived and carry the
> same provisional status.

Purpose: resolve which mode the openEMS `AddStripLinePort` launches by solving
the same two cross-sections in a full 3D time-domain solver.  This is the
second independent 3D reference (after HFSS) and the first one that reports a
line impedance and an effective permittivity from the port mode solver.  The
symmetric cross-section is the **published Gate 7 reference**
(`StripLine2MSL.m`); the air-gap cross-section is the **like-for-like model**
`lfl_strip2msl.m`.  They are different structures and must not be mixed.

## Models

All models are a 20 mm long, 0.5 mm wide stripline, `eps_r = 3.66`, with
waveguide ports (`Port`, `Coordinates "Full"`, `Location "xmin"/"xmax"`) on the
full end faces.  The strip is a zero-thickness PEC sheet (`Rectangle` +
`CoverCurve`) except for the two 50 um-thickness control runs.  CST 2021.5,
transient solver, 0.5-10 GHz, 20 lines per wavelength, `SmallestMeshStep`
0.05 mm.

| model | substrate | lower ground | strip |
|---|---|---|---|
| `airgap_zero_thickness` | -0.512 ... +0.512 mm | -1.262 mm (0.750 mm air) | PEC sheet |
| `symmetric_zero_thickness` | -0.512 ... +0.512 mm | -0.512 mm (no air gap) | PEC sheet |
| `airgap_50um_strip` | -0.512 ... +0.512 mm | -1.262 mm (0.750 mm air) | 50 um brick |
| `symmetric_50um_strip` | -0.512 ... +0.512 mm | -0.512 mm (no air gap) | 50 um brick |

The side walls are electric (`Ymin/Ymax = electric`) at `y = +-2 mm`,
matching the 4 mm substrate width of the **lfl** model; the published tutorial
uses 6 mm (`y = +-3 mm`).  A wider `y = +-5 mm` control changed `Z0` from 58.84
to 58.93 ohm, so the side walls are not the cause of the 52 vs 64 ohm
difference.

## Port mode results

`port_modes.csv`, from `1D Results\Port Information\Line Impedance` and
`Effective Dielectric Constant` at the 5.25 GHz mode-solver frequency:

| model | `Z0` / ohm | `eps_eff` | wave impedance / ohm |
|---|---:|---:|---:|
| air gap, zero-thickness strip | **64.66** | **3.3461** | 190.14 |
| symmetric, zero-thickness strip | **52.28** | **3.6600** | 196.92 |
| air gap, 50 um strip | 58.84 | 3.3226 | 200.34 |
| symmetric, 50 um strip | 47.03 | 3.6600 | 196.92 |

The finite strip thickness lowers `Z0` by 6-10 % but leaves `eps_eff`
essentially unchanged.  The zero-thickness results are the ones to compare
with the planar references.

## S-parameters

`<model>.csv` has 1001 points from 0.5 to 10 GHz (columns: `f_GHz`,
`S11_real`, `S11_imag`, `S21_real`, `S21_imag`, `S11_abs`, `S21_abs`,
`S21_dB`, `S21_phase_deg`).  At the gate frequencies:

| model | f/GHz | `|S11|` | `|S21|` | `S21`/dB | `arg S21`/deg |
|---|---:|---:|---:|---:|---:|
| air gap, zero-thickness | 1 | 0.0009 | 0.9988 | -0.01 | -43.8 |
| | 2 | 0.0011 | 0.9983 | -0.02 | -87.3 |
| | 3 | 0.0007 | 0.9990 | -0.01 | -130.8 |
| | 5 | 0.0001 | 0.9988 | -0.01 | +141.3 |
| | 10 | 0.0035 | 0.9978 | -0.02 | -80.5 |
| symmetric, zero-thickness | 1 | 0.0000 | 0.9983 | -0.01 | -46.2 |
| | 2 | 0.0000 | 0.9973 | -0.02 | -92.0 |
| | 3 | 0.0000 | 0.9983 | -0.01 | -137.8 |
| | 5 | 0.0000 | 0.9981 | -0.02 | +129.7 |
| | 10 | 0.0000 | 0.9971 | -0.03 | -102.4 |

The phase slope from 1 to 3 GHz gives `eps_eff = 3.35` (air gap) and `3.66`
(symmetric), confirming the port-mode values.  The small loss is numerical;
the line is PEC and lossless.

## Interpretation

* The **symmetric** cross-section (no air gap) gives **52.28 ohm / 3.660**.
  This is the **published Gate 7 reference** (`StripLine2MSL.m`: zmin PEC at
  -0.512 mm, symmetric 0.512/0.512).  Its port report (`port.ZL = 52.03 ohm`,
  `eps_eff 3.66`) matches its own line, and the MoM line data
  (**52.95 ohm / 3.66**) matches it to 0.5-1.3 %.
* The **air-gap** cross-section (substrate -0.512...+0.512 mm, air
  -1.262...-0.512 mm, bottom PEC at -1.262 mm) is the **like-for-like model**
  `lfl_strip2msl.m`, not the published tutorial.  It gives **64.66 ohm /
  3.346**, matching Sonnet Lite's **63.56 ohm / 3.3677** air-gap result to
  1.7 % / 0.6 %.
* `AddStripLinePort(height = 512 um)` matches the symmetric published
  reference.  In the lfl model it launches the symmetric mode while the line
  is the air-gap mode; the lfl CSV is nearly totally reflecting
  (`|S11| = 0.995`, `|S21| = 0.262` at 1 GHz), which is why
  `ems_strip2msl_lfl_coarse_UNUSABLE.csv` is marked unusable.
* The previous reading of the HFSS 20 mm line (`S21` phase +100 deg at 10 GHz
  "= +460 deg, symmetric 3.66") does not survive the CST comparison:
  `hfss_line2.py` includes the AirGap box, so the line is the air-gap 3.346
  mode.  Its phase over 20 mm is -439 deg, which wraps to -79 deg; the HFSS
  +100 deg is that value after a 180 deg port-polarity flip.  For
  `eps_eff = 3.66` the line phase would be -459 deg (wrap -99 deg), which is
  not a 180 deg flip of +100 deg.  HFSS confirms the air-gap line, not the
  published Gate 7 reference.
* Consequence for Gate 7: the published reference is symmetric, so the MoM
  model's `air_gap_m = 0` (`src/mom2d/ground_transition.py`) is correct for
  Gate 7, and the 0.5-0.9 nH series-L excess remains the **via/return** path,
  not the line.  The lfl air-gap model should not be mixed into the Gate 7
  table.

## openEMS `height = 1262 um` control

The lfl model (`tools/openems/lfl_strip2msl.m`, air gap, 250 um mesh) was
rerun with `AddStripLinePort(..., height = 1262 um)` and otherwise unchanged
(718,144 time steps, 9639 cells, 672 s).  It is nearly totally reflecting:

| f/GHz | `|S11|` | `|S21|` | `S21`/dB |
|---:|---:|---:|---:|
| 1 | 0.9907 | 0.3182 | -9.95 |
| 2 | 0.9938 | 0.3092 | -10.19 |
| 3 | 0.9930 | 0.3069 | -10.26 |
| 5 | 0.9919 | 0.3217 | -9.85 |
| 10 | 0.9657 | 0.4702 | -6.55 |

Setting the port height to the full strip-to-bottom-PEC distance does **not**
make the port mode match the layered substrate+air cross-section; the port
mode remains the wrong one (consistent with `AddStripLinePort` filling the
height with the substrate dielectric).  A layered port (or a different
excitation) is required; `height` alone is not the fix.  CSV:
`openems_lfl_h1262.csv`; script: `scripts/lfl_strip2msl_h1262.m`.

## Full transition: CST 2021 vs the openEMS 5 mm reference

The discrete-port line tools were extended to the full 5 mm stripline + via +
5 mm microstrip geometry (`projects/transition_10um.cst`): 5 mm strips,
0.5 mm wide, 0.254/0.512 mm substrates, 0.25 mm via, 0.625 mm antipad, PEC
side walls at `y = +-3 mm`, 10 um middle ground (1 um control), and discrete
ports at `x = +-4.9 mm`.  The strips end at `x = +-5 mm`, so the ports sit at
the reference planes.

| f/GHz | CST `|S11|` | ref `|S11|` | `dS11` | CST `|S21|` | ref `|S21|` | `dS21`/dB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.0226 | 0.0171 | +0.0055 | 0.9998 | 0.9993 | +0.004 |
| 2 | 0.0411 | 0.0157 | +0.0254 | 0.9992 | 0.9999 | -0.006 |
| 3 | 0.0525 | 0.0157 | +0.0368 | 0.9987 | 0.9998 | -0.010 |
| 4 | 0.0561 | 0.0183 | +0.0378 | 0.9988 | 1.0002 | -0.012 |
| 5 | 0.0546 | 0.0222 | +0.0324 | 0.9990 | 1.0004 | -0.012 |
| 6 | 0.0567 | 0.0263 | +0.0304 | 0.9985 | 1.0009 | -0.021 |
| 8 | 0.0990 | 0.0349 | +0.0641 | 0.9942 | 1.0018 | -0.066 |
| 10 | 0.1600 | 0.0576 | +0.1024 | 0.9889 | 1.0023 | -0.117 |

Ports are 50 ohm; the reference is line-referenced at 52.03 ohm, so a ~0.02
S11 offset is expected and is inside the 0.05 gate.  The CST transition
**passes the Gate 7 magnitude gate at 1-6 GHz** (all `|dS11| < 0.05`, all
`|dS21| < 0.5 dB`) and fails only the 8/10 GHz `S11`.
The 1 um-ground control (`transition_1um.csv`) passes 1-6 GHz too but is worse
at 8/10 GHz (0.1177/0.1803), so the 10 GHz point is not converged with respect
to the ground thickness.  The 10 um result is the primary one.

This is decisive for the Gate 7 diagnosis: the openEMS reference is
physically achievable at 1-6 GHz, and the MoM's 5 GHz `|S11| = 0.3414`
is a **via/junction model error**, not a reference error.  A free sub-face
waveguide-port variant (`transition_wg_ports.csv`) was tried and is a
negative result: it gave `|S11| = 0.938`, `|S21| = 0.228` at 1 GHz, because
the picked sub-face port did not launch the line mode.  Discrete ports are the
right choice for this model.

## Files

* `*.csv` - exported S-parameters and `port_modes.csv`; `transition_10um.csv`,
  `transition_1um.csv` and `transition_wg_ports.csv` are the full-transition
  runs.
* `projects/*.cst` - the line and transition CST projects (model only, no
  results).
* `scripts/build_*.py`, `scripts/build_transition_*.py`,
  `scripts/solve_transition.py`, `scripts/export_transition.py` - the exact
  CST Python build/solve/export scripts.  They use the CST 2021 Python
  (`C:\Program Files (x86)\CST Studio Suite 2021\AMD64\python\python.exe`)
  and write to a temporary folder; adjust `BASE` before rerunning.

## Reproduce

```
& 'C:\Program Files (x86)\CST Studio Suite 2021\AMD64\python\python.exe' `
  validation\gate7\cst\scripts\build_airgap_zero_thickness.py
```

The `With Units` block is mandatory: without it CST interprets the geometry in
metres and the frequency range in Hz, and the transient solver aborts with
"extremely long simulation time".  This was the main practical trap.

For the full transition, run `build_transition_10um.py`, then
`solve_transition.py`, then `export_transition.py` (each has a `BASE`/`P`
path at the top; point them at a writable temp folder).
