# PIFA feasibility: patch, shorting wall, feed via (2026-11-08)

**Status: a PIFA-like structure now builds and radiates in the infinite-ground
model. The input is not matched; the finite ground, radiation pattern, gain and
efficiency are not modelled.**

![PIFA S11 and input impedance](../figures/pifa_s11.png)

*Figure 1. `|S11|` and `Zin` for a 28 × 10 mm patch, 5 mm air, a shorting wall
of vias at `x = 0`, and an interior feed via at `x = 14.5 mm`; 1 mm demo mesh,
2.0–2.6 GHz. The plot is the honest first result, not a matched antenna.*

## What had to change

The job contract created terminals only where a **port** needed one. A PIFA
needs two connections it did not cover:

1. an **interior feed via** welded to the patch at its own cell, not to a port
   terminal at the domain edge;
2. a **non-port shorting via** (or a wall of them) welded to the patch without
   creating a port.

`job.build` now treats an edge via (within half a cell of `x0`/`x1`) as an edge
half-rooftop terminal, whether or not a port names it. An interior via is welded
to the **X and Y rooftops at its own cell** as a Kirchhoff node
(`v -> [(hX, 1), (hY, 1)]`); the split is solved, not imposed. This is the same
node rule `_merge_transform` already used for a via in the middle of a wide
strip.

Gates: `test_job.test_grounded_via_on_patch_builds` (feed via + three non-port
shorting vias, no edge port) and the existing via-port suite.

## Geometry and result

- patch 28 × 10 mm on the top surface, 5 mm air (`eps_r = 1`), bottom PEC;
- shorting wall: 20 vias at `x = 0`, 1 mm spacing, radius 0.25 mm, `h/R = 20`;
- one feed via at `(14.5, 5.5)` mm, 50 ohm via port; demo cell 1 mm;
- job: 554 unknowns, residual 8.2e-10 to 9.9e-10.

| f/GHz | `\|S11\|`/dB | phase/deg | Re `Zin`/Ω | Im `Zin`/Ω |
|---|---|---|---|---|
| 2.0 | -1.819 | 93.22 | 9.782 | 46.298 |
| 2.2 | -0.058 | 92.58 | 0.319 | 47.793 |
| 2.4 | -0.269 | 83.68 | 1.739 | 55.811 |
| 2.6 | -0.409 | 77.95 | 2.973 | 61.715 |

Passivity `max |S11|` = 0.993. The missing power is radiated (lossless
dielectric, PEC copper), but the load is far from 50 ohm: the input resistance
is 0.3–10 ohm and the reactance is +46 to +62 ohm. The 5 mm via probe alone is
about 44 ohm inductive at 2.6 GHz. A matching network, a different feed
position, or a taller/larger patch is the next design step.

A 0.5 mm run (2226 unknowns) at 2.4 GHz with the feed at 5.25 mm reads
`S11 = -0.025 dB`, `Re Zin = 0.131`, `Im Zin = 45.531`; it is a convergence
check, not a matched design. The 1 mm demo mesh is coarse; the values above are
not claimed as converged.

## What is not claimed

- A finite PCB ground. The bottom PEC is **infinite**; the real ground-edge
  diffraction and the ground-size resonance are absent.
- Radiation pattern, gain, efficiency, or a near-to-far transform.
- A coax connector/launch; the via port is a lumped/TEM probe model.
- Copper loss; the metal is PEC. Dielectric loss is supported.
- A matched or product-ready PIFA; the input is unmatched (above).
- A multi-layer or finite-ground PIFA; the via basis still needs `h/R >= 0.5`.

## Reproduce

    $env:PYTHONPATH='src'
    python tools/pifa.py --freqs 2.0e9 2.2e9 2.4e9 2.6e9 --plot docs/figures/pifa_s11.png

The tool prints the S11/Zin table and writes the PNG. The 0.5 mm run uses
`--cell 0.5`; it is much slower.
