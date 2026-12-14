# Hairpin: the open-ended pair, the U-bend and the coupled feed (2026-11-07)

**Status: the open-ended pair, the square U-bend and the coupled feed line at
1/2 GHz pass. A rounded bend, broadband agreement, a smaller-gap
strong-coupling geometry and the high-frequency resonance remain open and are
not claimed.**

![Hairpin first step: coupled pair with open ends](../figures/report/fig12-hairpin.png)

*Figure 1. The first step: geometry (left) and gate margins at 1 GHz (right).*

![Hairpin U-bend](../figures/report/fig13-ubend.png)

*Figure 2. The square U-bend and its 1 GHz gate margins.*

![Hairpin coupled feed](../figures/report/fig14-feed.png)

*Figure 3. The three-trace coupled-feed geometry and its 1 GHz gate margins.*

## Why this is the first step

The hairpin is a U-shaped resonator fed by a coupled line. Two things had to be
true before the U itself was worth building:

1. an interior strip's far end is a real open circuit, not an accidental port
   (the job now creates terminals only where a port needs one; ADR 0013), and
2. two coupled lines with open ends reproduce the coupled-line coupling.

The one-port open end is gated separately: `tools/check_open_stub.py` reads
0.99864 GHz against the ideal 1.00073 GHz, -0.21 %. This note is the second
gate: the coupling between two such lines.

## Geometry and reference

- 0.5 mm traces, 0.5 mm gap (centre-to-centre 1.0 mm), 15 mm long;
- 0.254 mm RO4350B, `eps_r` 3.66, lossless, top open, bottom PEC;
- uniform cell 0.25 mm; both ports at `x = 0`; both far ends at `x = 15 mm`
  open (no terminal);
- job: 360 unknowns, 2-port, residual 6.37e-10.

The independent reference is `tools/coupled_line.py`, which shares no code with
the solver: a finite-difference cross-section gives the 2x2 capacitance matrix
(C11 105.053 pF/m, C12 -3.563 pF/m, Cm/C11 3.39e-2), and the multiconductor
line is integrated over the length. This slice adds `s_open_2port`: the far
ends are `I(L) = 0`, the near ends are the same 1 V-behind-`Z0` ports as the
job. A unit test pins the decoupled limit against a single open stub.

## Result at 1 GHz

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.539707 - 0.841520j | +0.570378 - 0.821159j | 0.0368 |
| `S21` | +0.019928 + 0.012781j | +0.015738 + 0.010931j | 0.0046 |
| `S11` phase | -57.34 deg | -55.23 deg | 2.11 deg |
| even `S11+S21` | 1.000000, -55.97 deg | 1.000000, -54.12 deg | phase 1.85 deg |
| odd `S11-S21` | 1.000000, -58.68 deg | 1.000000, -56.31 deg | phase 2.37 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS** (0.0368, 0.0046,
2.11 deg).

The 2-D model has an ideal open (no fringing) and no port launch; the job has
both. The 0.037 and 2.1 deg are therefore the expected reference/launch
difference, not a number fitted away. The even/odd split is 2.71 deg in the
2-D and 2.20 deg in the job: the coupling survives with the common phase
carrying most of the discrepancy.

## U-bend at 1 GHz

The first-step pair is joined at `x = L` by a vertical copper strip of width
`w = 0.5 mm` centred on the end; the two arms and the strip are one U-shaped
conductor. Both near ends are driven. The job has 374 unknowns and residual
5.48e-10.

The reference is `s_connected_2port` in `tools/coupled_line.py`: the same 2-D
capacitance matrix and multiconductor line, but the far ends are a **floating
joint** (`V1 = V2`, `I1 + I2 = 0`), the zero-length limit of the bend. It
shares no code with the solver.

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.022151 + 0.014143j | +0.054244 + 0.032255j | 0.0369 |
| `S21` | +0.537472 - 0.842872j | +0.510084 - 0.857806j | 0.0312 |
| `S11` phase | +32.56 deg | +30.74 deg | 1.82 deg |
| `S21` phase | -57.47 deg | -59.26 deg | 1.79 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS** (0.0369, 0.0312,
1.82 deg). Unitarity `|S^H S - I|` = 4.6e-7, reciprocity 1.4e-13, column power
1.000000. The square bend has a finite width the zero-length reference does not
model; that is the measured difference.

The gate is 1 GHz. At 2 GHz the job reads `|dS21|` 0.0549 and `dphase` 3.15 deg;
at 5 GHz `|dS11|` 0.0971, `|dS21|` 0.1102, `dphase` 6.36 deg, outside the
1 GHz gate. The square bend is not claimed broadband; a rounded bend or a
bend-length reference is the next model step.

## Coupled feed line at 1 GHz

Three coplanar 0.5 mm traces, 0.5 mm apart, 15 mm long: a feed line at the
bottom, two hairpin arms above it. The arms are open at `x = 0` and joined by a
flush square bend at `x = L`; the feed has 50 ohm ports at both ends and never
touches the arms. The job has 546 unknowns and residual 9.34e-10.

The reference is the 3-conductor extension of `tools/coupled_line.py`
(`capacitance_matrix(..., positions=[...])` and `s_feed_hairpin`): FD
capacitance matrix `C11` 105.049, `C12` -3.552, `C13` -0.440 pF/m (feed-arm1
coupling 3.38e-2), near feed port, near arms open, far feed port, far arms
joined by a floating node.

| quantity | 2-D reference | job | difference |
|---|---|---|---|
| `S11` | +0.016833 + 0.029030j | +0.027577 + 0.047225j | 0.0211 |
| `S21` | +0.862503 - 0.504939j | +0.861340 - 0.505076j | 0.0012 |
| `S11` phase | +59.88 deg | +59.70 deg | 0.18 deg |
| `S21` phase | -30.35 deg | -30.39 deg | 0.04 deg |

Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 deg`: **PASS** (0.0211, 0.0012,
0.18 deg). Unitarity 1.26e-6, reciprocity 1.41e-13, column power 0.999999.
At 2 GHz the same gate passes (0.0400, 0.0032, 0.35 deg). At 3 GHz S21
(0.0067) and both phases (2.02 deg max) pass, but `|dS11|` = 0.0556 is just
outside 0.05; the 3 GHz point is recorded, not claimed.

This slice also fixed a **far-port polarity defect**: a right-edge line port
returned `S21 = -exp(-j beta L)`; a straight 15 mm line read +149.6 deg instead
of -30.4 deg. The coupon de-embedding hid it because the line parameters are
invariant under the sign. `Port.sign` now applies `diag(1,-1)` to right-edge
line ports (the same polarity the via S already used), and
`test_job.test_far_line_port_uses_standard_s21_sign` pins it. The coupon
correlation is unchanged after the fix (0.68/1.48/2.88 deg).

## What is not claimed

- A smaller-gap strong-coupling geometry; the measured feed gap is 0.5 mm.
- The 3 GHz `|dS11|` point (0.0556, just outside 0.05); 1/2 GHz are gated.
- Broadband U-bend agreement (only 1 GHz is gated; 2/5 GHz are recorded above).
- A rounded/semicircular bend; the job uses a square strip.
- A measured or external hairpin reference; the openEMS file in
  `validation/reference/` is a straight microstrip, not a hairpin.

The next hairpin step is a rounded/broadband bend and a smaller-gap
strong-coupling geometry, with its own reference or an energy/reciprocity gate.

## Reproduce

    $env:PYTHONPATH='src'
    python tools/check_open_coupled.py
    python tools/check_u_bend.py
    python tools/check_u_bend.py --freqs 1e9 2e9 5e9
    python tools/check_hairpin_feed.py
    python tools/check_hairpin_feed.py --freqs 1e9 2e9 3e9

The tools print the capacitance matrix, both S-matrices and the gate; they exit
1 if the gate fails.
