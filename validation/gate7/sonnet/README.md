# Sonnet Lite cross-check of the stripline cross-section (2026-12-13)

Sonnet Lite 17.56 (`C:\Program Files\Sonnet Software\17.56`) was run
headlessly with `em.exe` on the 3-layer air-gap stack.  This is an independent
2.5D check of the line impedance and effective permittivity, not of the via.

## Project

- 4.996541 mm long, 0.5 mm wide strip on metal level 1, 50 ohm ports.
- 256 x 256 cells, box 4.996541 x 11.539117 mm.
- `sym.son`: 0.512 mm RO4350B above + 0.512 mm RO4350B below, no air gap (the
  MoM model's homogeneous stack).
- `airgap.son`: 0.512 mm RO4350B above + 0.512 mm RO4350B below + 0.750 mm air
  (the openEMS stack).
- `FREQ Y AN SWEEP 10.0`; the log is in `sym_response.log` /
  `airgap_response.log`.

Run:

    cd validation/gate7/sonnet
    "C:\Program Files\Sonnet Software\17.56\bin\em.exe" sym.son
    "C:\Program Files\Sonnet Software\17.56\bin\em.exe" airgap.son

## Result at 10 GHz

| cross-section | eps_eff | Z0 / ohm | S11 | S21 |
|---|---:|---:|---:|---:|
| symmetric 0.512 / 0.512 (MoM model) | 3.65891 | **51.95** | 0.0341 | 0.99942 |
| openEMS 0.512 / 0.512 + 0.750 air | 3.36765 | **63.56** | 0.2213 | 0.97520 |

## Interpretation

- The symmetric result (51.95 ohm, eps_eff 3.659) matches the MoM model's
  stripline data (52.96 ohm, eps_eff 3.66) to 2 %; the line kernel itself is
  sound.
- The openEMS stack needs the **0.750 mm air gap**.  It gives **63.56 ohm**
  and **eps_eff 3.368**, i.e. the MoM model's stripline is **~22 % too low
  impedance** and **~8 % too slow**.
- The transition is therefore 63.56 ohm (stripline) to ~50 ohm (microstrip),
  not 52.95 to 50.  The line mismatch is a larger error than the via series
  inductance; it must be fixed before the via is tuned further.
- Sonnet Lite supports the 3-layer project; the 50-ohm benchmark `s50.son`
  from the installation was reproduced first (Z0 = 50.51 ohm, S21 = -89.96 deg
  at 15 GHz), so the run is trustworthy.

The MoM model cannot yet represent the air gap: `vertical_kernel_rho` accepts
only layer-0 nodes, and the stitching vias would cross the air layer.  A
multi-layer vertical kernel (or an equivalent de-embedding) is the Phase 2/3
blocker; Sonnet now supplies the target line data.
