# Top-layer R/L/C components: shunt and series (2026-11-08)

**Status: implemented and gated for a top-layer shunt component and a
top-layer series component across a deliberate x- or y-oriented copper gap. A
component on an inner layer and a package/footprint parasitic model are not
represented.**

## Impedance

Both kinds use the same series R/L/C form at frequency f:

    Z(f) = R + j 2 pi f L + 1 / (j 2 pi f C)

with R in ohm, L in nH and C in pF.  A zero L or C omits that term; at least
one of R, L or C must be non-zero.

## Shunt component

    {"type": "shunt", "name": "C1", "layer": 0,
     "x_mm": 3.0, "y_mm": 1.5,
     "r_ohm": 0.0, "l_nh": 0.0, "c_pf": 1.0, "via_r_mm": 0.05}

One terminal is the top-layer copper at `x_mm`/`y_mm`; the other is the
reference ground through an internal via of radius `via_r_mm`.  The build adds
the via to the vertical chain, welds its top to the top copper and its bottom
to the bottom PEC, and stamps `Z(f) u u^T` at the via's top branch current.
The component is not a port and adds no S column.  The dense and multi-plane
FFT paths use the same fixed load.

## Series component

    {"type": "series", "name": "L1", "layer": 0,
     "x0_mm": 3.0, "y0_mm": 1.5, "x1_mm": 3.5, "y1_mm": 1.5,
     "r_ohm": 0.0, "l_nh": 1.0, "c_pf": 0.0}

The top copper must already contain a gap between the two nodes.  The gap may
be x-oriented (`x0 != x1`, shared y) or y-oriented (`y0 != y1`, shared x).
The two gap edges become **interior terminal ramps** (the `RooftopSpace`
terminal basis at an edge with exactly one occupied side), then two
**internal ports** in a port-admittance solve.  The component is the 2x2
admittance

    Y_c = (1/Z) [[1, -1], [-1, 1]]

between the two internal ports.  The external line ports keep their 50 ohm
loads; the internal ports are terminated by `Y_c` and eliminated by the Schur
complement of the port-admittance matrix.  Only the external ports appear in
the returned S-matrix and Touchstone file.

`src/mom2d/multiport.s_matrix_y` derives the N-port admittance from the
ordinary Z0-terminated S of all ports,

    Y = (1/Z0) (I - S) (I + S)^-1,

then solves `(Y + Y_load) V = I_s` and returns `S = 2 V_E - 1` for the
external ports.  The far internal port carries the same -1 wave sign as a
right-edge line port.  Dense and multi-plane FFT paths use the same path.

`src/mom2d/basis.py` was corrected for the Y terminal ramp: the edge argument
is the y grid line and the other index is x; the previous X-shaped indexing
had never been exercised.

## Touchstone-file components

A third `lumped` form, `"type": "sparam"`, uses a Touchstone file in place of
R/L/C:

    {"type": "sparam", "kind": "series", "name": "F1", "layer": 0,
     "x0_mm": 3.0, "y0_mm": 1.5, "x1_mm": 3.5, "y1_mm": 1.5,
     "file": "f1.s2p"}

- `kind: "shunt"` needs a **1-port** file: S11 is converted to the input
  admittance `Y_in`, its impedance `1/Y_in` replaces the R/L/C shunt on the
  via branch.  The placement is `x_mm`/`y_mm`/`via_r_mm`.
- `kind: "series"` needs a **2-port** file: the S matrix becomes the 2x2
  admittance `Y = Z0^-1/2 (I-S)(I+S)^-1 Z0^-1/2`, connected between the two
  internal ports at the copper gap.  The placement is the same x- or
  y-oriented `x0`/`y0`/`x1`/`y1` gap as the R/L/C series.
- The path is relative to the job file.  The file is hashed into the
  per-frequency cache key, so editing the file invalidates the cache.
- The reader handles Touchstone 1.x/2.0 `[Version]`, `[Number of Ports]`,
  `[Two-Port Data Order]` (12/21), `[Reference]`, the units Hz/kHz/MHz/GHz,
  the S/Y/Z parameter and the RI/MA/DB data format.
- The file must cover the entire sweep; interpolation is component-wise in S
  and **extrapolation is refused**.  A non-passive file, a wrong port count,
  a missing file and a 1-port/2-port mismatch are refused at load time.

**Limits:** single-ended, common-reference-ground 1/2-port data is assumed.
A differential or mixed-mode file needs a port mapping, and a 3+ port file is
read but not wired into the job.  The file is a black box: no geometry,
package or coupling beyond the data.

## Test PCB with one x and one y component

`tools/test_pcb_lumped.py` builds a 5.5 x 3.5 mm board on 0.5 mm FR4-like
substrate (eps_r 3.66):

- P1 at (0, 3) and P2 at (5.5, 1), both line ports;
- a 0.5 mm corner trace: horizontal input, x gap at x = 3.0..3.5, corner,
  vertical trace, y gap at y = 1.75..2.25, output to the right edge;
- **Cx = 0.5 pF** across the x gap;
- **Ly = 1 nH** across the y gap;
- 0.25 mm cell, 22 x 18 cells, 80 unknowns, multi-plane FFT, 1/2/5/10 GHz.

The run reads:

| f/GHz | S11/dB | S21/dB | S22/dB |
|---|---|---|---|
| 1 | -0.46 | -9.99 | -0.46 |
| 2 | -2.12 | -4.13 | -2.12 |
| 5 | -17.15 | -0.09 | -17.17 |
| 10 | -6.95 | -0.98 | -6.98 |

The low-frequency series capacitor is a large reactance (0.5 pF at 1 GHz is
about -318 ohm), so the 1 GHz through is -10 dB; the 5 GHz point is the
capacitor/inductor match, S11 -17 dB and S21 -0.09 dB.  The 3D geometry is
`docs/figures/test_pcb_lumped_3d.png`; the S plot is
`docs/figures/test_pcb_lumped_s.png`; the Touchstone and CSV are
`docs/figures/test_pcb_lumped.s2p` and `test_pcb_lumped.csv`.

## Gates

`test_load.TestComponentImpedance`:
- the R + jwL + 1/(jwC) formula, pure L/C, and the zero/negative/f = 0
  refusals.

`test_job.test_lumped_shunt_rlc_changes_s_and_is_passive`:
- a 6 mm top-layer microstrip with a shunt R = 50 ohm, L = 1 nH and C = 1 pF
  at 1 GHz; each loads the line, S21 = S12 to 1e-9, the L/C column sums are 1
  within 1e-3, and the R run is passive.

`test_job.test_lumped_shunt_dense_and_fft_agree`:
- the same shunt C with dense and multi-plane FFT, agreeing to 1e-7.

`test_job.test_series_short_matches_no_gap`:
- a continuous 6 mm line versus the same line split by one 0.5 mm gap and
  bridged by a 1e-6 ohm series resistor; the through and reflection agree to
  0.03, the L/C column sum is 1 within 1e-3, S21 = S12 to 1e-9, and dense and
  FFT agree to 1e-7.

`test_job.test_series_y_oriented_short_matches_no_gap`:
- the same short test on a vertical trace with via ports and a y-oriented
  gap; through and reflection match the continuous line to 0.05, the report
  records `axis: "y"`, dense and FFT agree to 1e-7.

`test_job.test_series_rlc_changes_s_and_is_passive`:
- the split line is open (`|S21| < 0.1`) without a component; series R = 50
  ohm, L = 1 nH and C = 1 pF each change S21 by more than 1e-3, are
  reciprocal, and the L/C column sums are 1 within 1e-3.

`test_job.test_series_validation`:
- layer 1, a y-oriented gap on a shared-x violation, non-shared perpendicular
  coordinate, x1 <= x0, all-zero R/L/C, and continuous copper are refused.

`test_touchstone`:
- 1-port RI/reference, 2-port order 12/21, units/MA/DB/Y-parameter,
  per-port reference, interpolation and range, passivity and the direct S-to-Y
  form (including the singular-Z series case).

`test_job.test_sparam_shunt_matches_resistor`:
- a 1-port S11 = 0 file at 50 ohm reproduces the 50 ohm R/L/C shunt, dense and
  FFT.

`test_job.test_sparam_series_matches_resistor`:
- a 2-port series-50 ohm file reproduces the 50 ohm R/L/C series component,
  dense and FFT.

`test_job.test_sparam_interpolation_and_validation`:
- a 1.5 GHz solve between file points; a 3 GHz point outside the range, a wrong
  port count, a non-passive file and a missing file are refused.

## Limits

- **Deliberate gap required.**  The series component does not cut copper for
  you.  A series component on continuous copper is refused because the two
  terminal ramps do not exist.
- **x or y, not diagonal.**  The gap must lie along x or y and the two nodes
  must share the perpendicular coordinate.  A diagonal gap is refused.
- **Top layer only.**  `layer` must be 0; inner-layer components are refused.
- **No package model.**  There is no pad geometry, package capacitance,
  ESL/ESR, mounting inductance or component-to-component coupling beyond what
  the planar solve and the via produce.
- **S matrix only.**  The internal ports are eliminated from the S-matrix;
  their voltages/currents are not exported.

## Reproduce

    $env:PYTHONPATH='src'
    python tests/test_load.py TestComponentImpedance
    python tests/test_job.py JobRun.test_lumped_shunt_rlc_changes_s_and_is_passive
    python tests/test_job.py JobRun.test_lumped_shunt_dense_and_fft_agree
    python tests/test_job.py JobRun.test_series_short_matches_no_gap
    python tests/test_job.py JobRun.test_series_y_oriented_short_matches_no_gap
    python tests/test_job.py JobRun.test_series_rlc_changes_s_and_is_passive
    python tests/test_job.py JobRun.test_series_validation
    python tests/test_touchstone.py
    python tests/test_job.py JobRun.test_sparam_shunt_matches_resistor
    python tests/test_job.py JobRun.test_sparam_series_matches_resistor
    python tests/test_job.py JobRun.test_sparam_interpolation_and_validation
    python tools/test_pcb_lumped.py
