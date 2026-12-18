# Far-field export from solved jobs (`run --far-field`)

Date: 2026-12-18. Status: **export implemented, operator validated; job-level
energy balance open** (see "Findings").

## Why the export runs inside the solve

The PCB_EMC-Analyser (Step 64) needs far field and radiated power from `mom2d`
jobs.  `postprocess.far_field()` / `radiated_power()` already existed, but they
need the `RooftopSpace` and the raw rooftop coefficients.  The `--currents` NPZ
holds cell-centred `Jx`/`Jy`, which have lost the piecewise-linear rooftop
shape, so integrating that grid outside the solver would be a new,
unvalidated approximation.  The export therefore runs at solve time, while the
model and port solution are still in memory:

```powershell
$env:PYTHONPATH='src'
python -m mom2d.cli run job.json -o out.sNp --report report.json `
    --far-field out.farfield.npz [--far-field-theta-step 5] [--far-field-phi-step 5]
```

API: `run_job(..., far_field_path=..., far_field_theta_step_deg=...,
far_field_phi_step_deg=...)`.  Implementation: `src/mom2d/far_field_export.py`,
`postprocess.vertical_far_field`.  Like `--currents`, the export is refused
together with `--adaptive` (CLI exit 2) and with a frequency cache.

## Format `mom2d.farfield.v1` (NPZ)

| key | shape / type | meaning |
|---|---|---|
| `meta_json` | JSON string | format, `available`, `reason`, ports, frequencies, `z0`, `eta_ohm`, excitation, convention, `balance_check_kind`, the per-frequency/port summary (`results`) and `balance_validated` |
| `freqs_hz` | `(n_f,)` | solved frequencies |
| `theta_deg`, `phi_deg` | `(n_t,)`, `(n_p,)` | `theta` 0..90 deg from `+z` (upwards), `phi` 0..360 deg (exclusive) from `+x` |
| `e_theta`, `e_phi` | `(n_f, n_port, n_t, n_p)` complex | far field at `r = 1 m`, V/m, peak phasors, `exp(+j omega t)` |
| `p_rad_w` | `(n_f, n_port)` | space-wave power into the open top half-space (Poynting integral, 181 x 91 trapezoid grid) |
| `p_avail_w`, `p_accepted_w` | `(n_f, n_port)` | `1/(8 Z0)` and `p_avail (1 - sum_j |S_jk|^2)` |
| `e_max_v_per_m`, `d_max`, `d_max_theta_deg`, `d_max_phi_deg` | `(n_f, n_port)` | peak field at 1 m, directivity `4 pi U / p_rad` and its direction |

Excitation per column `k`: the solver's Thevenin drive, a 1 V source with
internal `Z0` at port `k`, every other port terminated in `Z0`.  Everything is
linear in the source voltage (`E ~ V`, `P ~ |V|^2`); the far field scales as
`1/r`.  `load_far_field()` reads the file back; the report JSON carries the same
summary under `far_field` (without the angle lists).  An export that cannot be
computed is written with `available = false` and a `reason`, never
approximated.

## Physics

- **Horizontal currents**: `postprocess.far_field` (unchanged), layered top
  interface factors `1 + R_TE`, `1 + R_TM`.
- **Vertical (via) currents**: `postprocess.vertical_far_field`, new.  By
  reciprocity the far field is `-j omega mu e^{-jk}/(4 pi) INT J . E_pw dV`,
  with `E_pw` the total field in the stack of a unit plane wave from the
  observation direction (the identity that also gives the horizontal `1 + R`
  factors).  A vertical current couples only to TM.  For one layer of
  thickness `t` over PEC (`z` downwards, strip at `z = 0`):
  `E_t(z) = C sin(kz1 (t - z))`, `C = cos(theta)(1 + R_TM)/sin(kz1 t)`,
  `E_up(z) = j k_rho C cos(kz1 (t - z))/kz1`.  Multi-layer stacks are refused.
- **Power**: Poynting integral of the total field over the upper half-space on
  the same 181 x 91 grid that `radiated_power` uses.

## Validation (`tools/check_far_field_export.py`, `validation/gate6/far_field_export.json`, `tests/test_far_field_export.py`)

| check | reference | result | gate |
|---|---|---|---|
| far-field power of a solved delta-gap strip dipole vs MoM input power `0.5 Re(V I*)`, free space, 5 GHz, 10/20/28 cells | same reaction (lossless) | ratio **0.9944 / 0.9996 / 0.9999** | 1 %, PASS |
| same, air over PEC, `h = lambda/4` | same reaction | **0.9952 / 0.9997 / 0.9999** | PASS |
| same, `h = lambda/2` | same reaction | **0.9942 / 0.9996 / 1.0000** | PASS |
| vertical tents in air over PEC, `t` = 1.6 / 10 / 25 mm | explicit source + in-phase image | rel. error **4.6e-12** | 1e-9, PASS |
| slab field, `eps_r` = 4.4 / 3.66 | `eps_r E_up(0-) = E_up(0+)` with the stack's `R_TM` | **6.4e-15 / 7.1e-15** | 1e-9, PASS |
| `line`-port job | refused with reason | refused | PASS |

The far-field operators (horizontal and vertical) are therefore validated
against the solver's own reaction and against exact image theory.

## Findings (open, not calibrated away)

The end-to-end check is energy conservation: for a lossless air layer over PEC
(no surface wave) the radiated power of the solved currents must equal the
accepted port power.  `balance = P_rad/P_accepted` and `balance_check`
(`exact`, `upper_bound` for a dielectric, `not_checked` for lossy stacks) are
reported per frequency/port.

1. **`line` ports do not close the balance and are refused.**  Air microstrip
   (h = 2 mm, w = 10 mm, L = 40 mm, cell 1 mm, two line ports): horizontal
   currents alone give `balance = 10.2` at 2 GHz; adding the lumped feed as a
   uniform vertical current through the substrate gives **35**.  At 5 GHz the
   S-matrix itself is not passive on this coarse grid (column power
   **1.0097**, `P_accepted < 0`).  A line port is a lumped strip-to-ground
   source without a modelled feed current (ADR 0002), so the S-parameters do
   not carry the feed radiation and no far field can be checked against them.
   The export refuses line ports; use `via` ports.
2. **`via` ports: MoM input resistance about 1.5x the radiated power.**  Air
   via-fed open stub (h = 2 mm, 30 x 4 mm strip, r = 0.25 mm, cell 0.5 mm):
   `balance` **0.663 / 0.683 / 0.643** at 2 / 4 / 6 GHz (two-port line: 0.66 /
   0.70 / 0.64).  Independent of refinement: nseg 2/4/8 -> 0.683 / 0.694 /
   0.712, `n_z` 21 -> 0.694, cell 0.25 mm -> 0.692 (4 GHz).  The far field is
   right physically: the via (nearly uniform 17 mA over 2 mm) radiates
   `R = 160 pi^2 (h/lambda)^2 = 1.12 ohm` analytically at 4 GHz, the export
   gives 1.20 ohm for the vertical part; the solver's port reads
   `Re Zin = 1.81 ohm`.  The same vertical kernel in the thin-wire monopole
   (`monopole.py`, delta-gap base) gives `Re Zin` 0.884 / 3.80 ohm against the
   short-monopole 0.988 / 3.95 ohm (0.89 / 0.96), so the excess is not the
   vertical kernel.  Flipping the corner-charge convention
   (`Z_SEGMENT_SIGN = -1`) leaves the balance at 0.65-0.68, so it is not the
   corner charge either.  Remaining suspects: the frill via-port excitation /
   current read-out and the strip-via weld.  `Re Zin` scales as `f^2` and the
   ratio is constant, i.e. a factor-like inconsistency in the port reaction,
   not dissipation.
3. **Vertical current sign.**  `VERTICAL_SIGN = +1` (current along `+z`,
   downwards) is the `ZSegment` axis convention; an independent continuity check
   at the welded strip/via junction is still missing.  Flipping it moves the
   stub powers by 3-5 %; it does not explain finding 2.

**Consequence for users (PCB_EMC-Analyser Step 64):** the export is the
solver's own, documented interface and its operators are validated; but no job
class passes the `exact` balance check yet, so `balance_validated` is `false`
for every job today.  A consumer must read `balance_check` and must not present
absolute emission levels from such a run as validated.  The fields scale with
the solved currents, which are reactance-dominated for these structures
(`Zin = 1.8 + 30j ohm`), so the 1.5x in `Re Zin` moves `|I|` and `|E|` by far
less than it moves the power balance; this is an estimate, not a gate.

Next solver work: locate the excess real part of the via-port reaction
(frill port vs. delta gap on the same welded via), then re-run
`tools/check_far_field_export.py` until the via stub passes the `exact` check.
