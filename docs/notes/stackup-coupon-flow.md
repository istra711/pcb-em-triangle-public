# Stackup / coupon flow -- design note (2026-11-07)

**Status: phases 1-4 implemented (`tools/stackup.py`, `tools/coupon.py`,
`tools/deembed_line.py`, `tools/check_coupon_reference.py`); the open end is
measured (`tools/check_open_stub.py`, -0.21 % at 1 GHz); the hairpin/bend
envelope is in progress (ADR 0013 now accepts interior copper).**

## Why

The 2.5D solver is a coupon simulator: ports are on the x edges, interior
copper is allowed (a hairpin arm, a resonator, an open stub), but a port band
must still reach an edge, so a full board with interior ports is not
representable yet.  The route to real PCB use is therefore a stackup calculator
plus a coupon front-end, with the job JSON as the contract (ADR 0013);
VisualopenEMS only writes a coupon JSON.

## Phase 1 -- stackup calculator (this slice)

Input (JSON or flags):

    {"layers": [{"h_mm": 0.8, "eps_r": 4.4, "tan_d": 0.02}],
     "trace": {"w_mm": 0.4},
     "freqs_hz": [1e9]}

Output: `Z0`, `eps_eff`, `C_sub`, `C_air` (quasi-static).

Method: the validated 2-D FD `tools/coupled_line.capacitance_matrix(...,
eps_layers=...)`, with a far second trace; for a single line

    Z0 = 1 / (c0 sqrt(C_sub C_air)),   eps_eff = C_sub / C_air

Measured, 0.4 mm on 0.8 mm FR-4, `n = 40`, `sep = 2 mm`:

| quantity | FD | Hammerstad | error |
|---|---|---|---|
| `Z0` | 94.18 ohm | 95.41 ohm | -1.3 % |
| `eps_eff` | 3.029 | 3.05 | -0.7 % |

Runtime ~49 s per solve at `n = 40`.

Refusals: stripline (the 2-D FD has no top ground), a trace not on the top
surface, layer thicknesses that do not sum, and `w/h` outside the validated
range.

### Phase 1b -- loss (implemented)

`alpha_d` uses the gated Hammerstad dielectric form (`check_loss_gate.py`:
0.303 vs 0.319 Np/m) and is emitted only for a **single** dielectric layer; the
energy-weighted multilayer form is not gated and is refused rather than
invented.  `alpha_c = R_s / (Z0 w)` is the wide-strip form of
`check_copper_loss.py`, with `R_s` from the gated surface impedance.  At 1 GHz,
w = 0.4 mm, `tan_d` = 0.02: `alpha_d = 0.3172`, `alpha_c = 0.2185` Np/m.

## Phase 2 -- coupon front-end (implemented)

`tools/coupon.py` converts a coupon JSON (stackup + parallel traces with width,
row, length) to the job JSON.  The envelope is enforced before the job is
written: the length must be a whole number of cells, every trace and gap at
least one cell, every trace full length, the top signal layer only, and no
vias.  Refusals are `ValueError` in the tool; the job path then applies its own
`JobError` checks.  Measured: a two-trace, 6 mm coupon at 0.2 mm cells builds to
30 x 17 cells, 184 unknowns and four ports.

## Phase 3 -- de-embedding and renormalisation (implemented, line-line)

`src/mom2d/deembed.py` provides S<->ABCD, the power-wave renormalisation
`S' = (S - G)(I - G S)^-1` (per-port G), and the two-line extraction: `gamma`
from the eigenvalues of `A2 A1^-1` (launch-free), `Zc = sqrt(B/C)` of the longer
line, `eps_eff` from `beta`, and the delay.  `tools/deembed_line.py` applies it
to two Touchstones and writes the renormalised ideal line.

Synthetic gate: `gamma` 2.8e-14, `Zc` 3.3e-15 (`--selftest`; `test_deembed.py`,
5 tests).

Real coupon, 0.4 mm on 0.508 mm/3.66, 1 GHz, lengths 10/20 mm:

| quantity | de-embedded | 2-D calculator | error |
|---|---|---|---|
| `eps_eff` | 2.6575 | 2.6578 | **-0.01 %** |
| delay | 108.75 ps | 108.76 ps | **-0.01 %** |
| `Zc` | 88.62 ohm | 84.93 ohm | **+4.3 %** |

The propagation is launch-free and exact; the 4.3 % on `Zc` is the launch,
which the `sqrt(B/C)` read assumes negligible (the old `deembed_port` fitted
L = 0, but a 4 % impedance bias remains).  Gate: `eps_eff` and delay within
1 %; `Zc` within 5 % with the launch stated, or tighter once the TRL error
boxes (X != Y) are solved.

Limitation: this is line-line, not full TRL.  If the launch is not negligible,
the thru/reflect/line error boxes are the next piece.  The v1.1 Touchstone
carries one `R`; per-port renormalisation is in the library, mixed per-port
files defer v2.0.

## Phase 4 -- correlation coupon (implemented, magnitude and phase)

`tools/check_coupon_reference.py` builds the same coupon at 15/25 mm through
the front-end (0.5 mm line on 0.254 mm/3.66), de-embeds the launch, synthesizes
the 19.9 mm reference structure, and compares `|S11|`/`|S21|` and the phase to
`validation/reference/ems_msl.csv`.

The first run exposed a **multi-frequency job bug**: `run_job` reused the
terminal strip and cross blocks assembled at `freqs[0]`, so the 2/5 GHz points
read `|S11| ~ 1` (the single-frequency 2 GHz solve is sane: `|S11| = 0.086`).
`build(job, freq_hz=...)` now reassembles per frequency;
`test_job.test_sweep_matches_a_single_frequency` pins the 2 GHz point against a
single 2 GHz solve.

The openEMS S21 phase is the full **19.9 mm** structure: the reference README
reads its 40.8 deg/GHz slope as 113.6 ps, i.e. the 15 mm line plus ~2.4 mm of
feed at each end, not the 5 mm port plane.  With the ideal line at 19.9 mm:

| f/GHz | `Zc`/ohm | `eps_eff` | `dS11` | `dS21`/dB | `dphase`/deg |
|---|---|---|---|---|---|
| 1 | 56.12 | 2.8324 | 0.0299 | -0.003 | 0.62 |
| 2 | 56.64 | 2.8324 | 0.0277 | 0.002 | 1.23 |
| 5 | 55.68 | 2.8314 | 0.0298 | 0.019 | 3.17 |

Pass at 1/2/5 GHz: `|dS11| <= 0.030`, `|dS21| <= 0.019 dB`,
`|dphase| <= 3.17 deg` (5 deg gate).  The residual phase is the reference's
`eps_eff` (about 2.94) against the coupon's 2.83, a 3.9 % difference; the
magnitude and phase both pass.  The 5 mm "reference planes" in the README are
the port's de-embedding plane, not the phase length of the export.

## Open ends and interior copper (implemented, 2026-11-07)

The job used to create a terminal at every copper band on both x edges, so
every trace end was a port; an interior strip was refused. `build()` now
creates terminals only from the ports (ADR 0013): a band without a port has no
terminal, so its far end is an open circuit. Interior copper away from the
ports is accepted; a port whose band does not reach an edge is refused.

`tools/check_open_stub.py` drives a one-port stub with the same lumped line
port used by the coupon, 0.5 mm on 0.254 mm/3.66, cell 0.25 mm, at 1 GHz. With
the coupon's line parameters (`Zc` 56.124 ohm, `eps_eff` 2.8324):

| L | measured `Zin` | ideal `-jZc cot(beta L)` | effective length |
|---|---|---|---|
| 15 mm | -95.6655j | -95.9890j | 15.0417 mm (+0.042 mm, +0.28 %) |
| 44.5 mm | +0.1189j | -0.0656j | 44.5932 mm (+0.093 mm, +0.21 %) |

The quarter-wave resonance is 0.99864 GHz against 1.00073 GHz, **-0.21 %**
(1 % gate). The open-end extension is 0.04-0.09 mm, the expected fringing
scale; the 44.5 mm point is the gate, the 15 mm point checks the reactance
follows the line. The earlier 2026-10-31 11.24 GHz point was a `|Gamma|` scan
on the modal decomposition plane, not a matched S-parameter port; it is not
the same evidence. Bends and strong coupling are still open, so the full
hairpin is not claimed.

## Gates

1. Single-layer 0.4/0.8/4.4 against Hammerstad: `Z0` within 3 %, `eps_eff`
   within 2 %.  (`tools/stackup.py --selftest`.)
2. Two-layer stack against the same 2-D FD at a second `n`; the answer moves by
   less than the Hammerstad band.
3. The existing two-material board gate (NEXT 0.07 dB, FEXT 0.78 dB) is
   untouched -- the calculator shares no solver code.
4. Loss: `alpha_d` is emitted only for a single layer; a multilayer stack
   reports `None` with the "not gated" note (pinned by `test_stackup.py`).
5. Coupon: the two-trace coupon builds and carries P1-P4; each envelope refusal
   is pinned by `test_coupon.py`.
6. De-embedding: synthetic `gamma`/`Zc` to 1e-9 (`test_deembed.py`); real coupon
   `eps_eff`/delay within 1 %, `Zc` within 5 % with the launch stated.
7. Correlation: `|dS11|` < 0.05, `|dS21|` < 0.5 dB, `|dphase|` < 5 deg at
   1/2/5 GHz (reference length 19.9 mm; the residual is the reference's
   `eps_eff`).
8. Open end: 44.5 mm stub quarter-wave resonance within 1 % of
   `c/(4L sqrt(eps_eff))`, 15 mm reactance within 1 %. Measured -0.21 % and
   -0.34 %; `tools/check_open_stub.py`.
