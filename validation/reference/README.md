# Gate 7 reference: openEMS stripline-to-MSL transition

`ems_strip2msl.csv` — 1601 points, 0–10 GHz, columns

    f / Hz , Re S11 , Im S11 , Re S21 , Im S21

produced by running the openEMS tutorial *Stripline to MSL Transition*
(wiki.openems.de, CC-BY-SA) headlessly with `octave-cli`, 70 s on this machine
(529,935 FDTD cells).

## The model, as published

| quantity | value |
|---|---|
| stripline length (port 1 side) | 15 mm |
| microstrip length (port 2 side) | 15 mm |
| microstrip width / substrate | 0.5 mm / 0.254 mm |
| stripline width / substrate | 0.5 mm / 0.512 mm |
| `eps_r` (RO4350B) | 3.66 |
| `tan delta` | 1e-3 at 2.45 GHz |
| via radius / antipad radius | 0.25 mm / 0.625 mm |
| frequency span | 0–10 GHz |
| reference plane | ±10 mm from the transition in `ems_strip2msl.csv`; ±5 mm in `ems_strip2msl_5mm.csv` |
| mesh resolution / edge | 250 µm / 25 µm |

## Reference values

| f / GHz | `\|S11\|` dB | `\|S21\|` dB | arg S21 / deg |
|---|---|---|---|
| 0.5 | −35.28 | −0.00 | −22.6 |
| 1.0 | −35.83 | −0.01 | −45.1 |
| 2.0 | −37.77 | −0.01 | −90.1 |
| 3.0 | −38.96 | −0.00 | −135.1 |
| 5.0 | −33.91 | +0.00 | +134.6 |
| 8.0 | −27.31 | +0.01 | −1.3 |
| 10.0 | −24.27 | +0.01 | −92.9 |

The phase slope is −45°/GHz, i.e. 0.125 ns across the 29 mm structure — the
right order for `eps_eff ≈ 2.8`, which is a second, independent sanity check on
the reference itself.

**Reference-plane correction (2026-12-13).**  `MeasPlaneShift` in
`AddStripLinePort`/`AddMSLPort` is measured from the port `start`, not from the
transition:

    measplanepos = start(idx_prop) + direction * MeasPlaneShift

The published script has `line_length = 15000` um and `MeasPlaneShift = 5000`
um, so the measurement planes sit at ±10 mm from the transition, not ±5 mm.
The 1 GHz phase confirms it: −45.1° for ±10 mm, −22.7° for ±5 mm.

`ems_strip2msl.csv` is therefore the **10 mm** reference.  A second run with
`meas_shift = 10000` um (planes at ±5 mm) is saved as
`ems_strip2msl_5mm.csv`:

| f / GHz | 10 mm `|S11|` | 10 mm arg S21 | 5 mm `|S11|` | 5 mm arg S21 |
|---:|---:|---:|---:|---:|
| 1 | 0.0162 | −45.1° | 0.0171 | −22.7° |
| 2 | 0.0129 | −90.1° | 0.0157 | −45.4° |
| 3 | 0.0113 | −135.1° | 0.0157 | −68.2° |
| 5 | 0.0202 | +134.6° | 0.0222 | −113.7° |
| 10 | 0.0612 | −92.9° | 0.0576 | +130.6° |

The 5 mm reference is the correct counterpart for the 5 mm model.  The 10 mm
reference is still useful for the 10 mm model and for the plane-distance check.
The reference is slightly active at 10 GHz (`|S21| = 1.0023`), so passivity
must be read with that in mind.

**Convergence (2026-12-13).**  A 125 um mesh (3.18 M cells, 473 s) versus the
250 um reference (530 k cells):

| f / GHz | d`|S11|` | d`|S21|` / dB | d arg S21 |
|---:|---:|---:|---:|
| 1 | −0.0029 | 0.001 | −0.57° |
| 2 | −0.0020 | −0.003 | −1.10° |
| 3 | +0.0011 | 0.001 | −1.66° |
| 5 | −0.0042 | 0.000 | −2.75° |
| 10 | −0.0252 | 0.012 | −5.44° |

The largest S11 change is 0.025 at 10 GHz, inside the 0.05 tolerance; the
reference is converged at the Gate 7 tolerance.  The fine reference is
`ems_strip2msl_5mm_fine.csv` (10 GHz `|S21| = 1.0037`, still slightly active).

The plain microstrip reference `ems_msl.csv` has the same semantics: a 15 mm
line each side of the center with `MeasPlaneShift = 5 mm` from the port end,
i.e. planes at ±10 mm from the center (20 mm apart).  A 15 mm model was
compared to it earlier and looked 25 % too fast; a 20 mm model matches the
phase to 0.2° at 1 GHz and 0.5° at 2 GHz, so the microstrip propagation is
correct and the earlier phase claim was a plane-length artifact.

## How to regenerate

`make_headless.py` takes the published Octave script (in
`C:\openEMS\matlab\Tutorials\StripLine2MSL.m`), removes the GUI and plot calls,
and appends a CSV export. Then:

    C:\openEMS\octave-4.2.2\bin\octave-cli.exe --no-gui --eval ^
      "addpath('C:/openEMS/matlab'); cd('<workdir>'); run('StripLine2MSL_headless.m');"

The 5 mm reference is the same procedure with `meas_shift = 10000;` (planes at
±5 mm); the fine one additionally sets `resolution = 125;` and
`edge_res = 12.5;`.  The export block writes `sparams_5mm.csv`.

## Why this reference and not a measurement

Both sides of the comparison then have idealised ports, so a disagreement points
at the kernel and the geometry rather than at a connector. A measured coupon is
still the better final answer, but it needs Gate 6 (loss) first, because this
solver is lossless.

## What it cannot do

The published structure has a **buried stripline and a top microstrip**, so it
needs two horizontal metal planes. This solver's multi-plane path is not usable
(see `validation/acceptance.md`, 2026-10-30: the `z != 0` kernel fallback
re-evaluates the Sommerfeld integral per radius and a 80-unknown two-plane
structure did not finish in 30 minutes). The first comparison against this
reference must therefore be a **single-plane** case — the microstrip half of the
structure — until the `(rho, z, z')` table exists.

License: the tutorial is CC-BY-SA; the CSV is derived data generated here.

## Second reference: a plain microstrip line (`ems_msl.csv`)

Same idea, simpler structure, no via and no second plane: 0.5 mm on 0.254 mm
RO4350B (`eps_r` 3.66), 15 mm long, lossless, two MSL ports, reference planes
5 mm in from each end, 1 MHz - 10 GHz, 1601 points, same five columns. Built by
`make_msl_headless.py` from the *Microstrip Notch Filter* tutorial with the stub
removed, so the port construction is the one openEMS ships.

| f / GHz | `\|S11\|` dB | `\|S21\|` dB | arg S21 / deg |
|---|---|---|---|---|
| 1.0 | -30.48 | 0.00 | -40.84 |
| 2.0 | -31.14 | -0.00 | -81.67 |
| 5.0 | -30.49 | -0.02 | +155.78 |
| 8.0 | -29.59 | -0.03 | +33.01 |
| 10.0 | -30.59 | -0.04 | -49.05 |

Self-checks: the line is about 52 ohm at `w/h = 1.97`, so `|S11|` against 50 ohm
should be near -32 dB, and it is -30 dB (the difference is the feed). The phase
slope is 40.8 deg/GHz, i.e. 113.6 ps; with this project's `eps_eff` of 2.942
that is an electrical length of 19.9 mm, which is the 15 mm line plus about
2.4 mm of feed at each end. Both numbers are consistent with the model, which is
what makes it usable as a reference.

A like-for-like S-parameter comparison needs this solver's own two-port on the
same line, and that is a *horizontal* (end) port -- not the frill. It is the next
step, and it tests the other port model, not the 2.3 nH question.
