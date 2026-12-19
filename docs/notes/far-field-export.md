# Far-field export from solved jobs (`run --far-field`)

Date: 2026-12-18. Status: **export implemented and validated end to end for
charge-neutral via welds**, now the default for strip-end and interior vias
(energy balance 0.995-0.9997, mirror pairs 3e-13 / 1.6e-13); **line ports
refused**; jobs that fall back to the legacy weld (explicit
`via_weld = "legacy"`, or a via without copper on both sides of an edge)
report `weld_neutral = false` (see "Findings").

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
2. **`via` ports: the job path did not use ADR 0016 neutral welds (fixed for
   strip-end vias).**  First measurement, air via-fed open stub (h = 2 mm,
   30 x 4 mm strip, r = 0.25 mm, cell 0.5 mm, via at x = 1.25 mm): `balance`
   **0.663 / 0.683 / 0.643** at 2 / 4 / 6 GHz, independent of refinement
   (nseg 2/4/8 -> 0.683 / 0.694 / 0.712, `n_z` 21 -> 0.694, cell 0.25 mm ->
   0.692 at 4 GHz).  The far field itself matched the analytic monopole (the
   via radiates `160 pi^2 (h/lambda)^2 = 1.12 ohm` at 4 GHz, export 1.20 ohm)
   while the port read `Re Zin = 1.81 ohm`.  Ruled out on the way: the
   vertical kernel (thin-wire monopole `Re Zin` 0.884 / 3.80 ohm vs
   short-monopole 0.988 / 3.95 ohm) and the global `Z_SEGMENT_SIGN`
   (-1: 0.65-0.68).

   **Cause.**  `job.build` welded every via with a fixed weight `+1`
   (`merges[base] = terminal(...)`) or to full rooftops (`cell_node`).  ADR
   0016 requires every weld column `h + w v` to be charge-neutral,
   `q(h) + w q(v) = 0`, and `weld.neutral_weight` implements it, but only the
   special builders (`ground_transition`, `ground_via`, `pad_fixture`) used it.
   A non-neutral column is current that ends in nothing: an uncompensated
   junction charge which, with its PEC image, adds a radiating dipole to the
   MoM reaction (`Re Zin`) that no current carries, so the far field of the
   currents cannot reproduce it.  This is also why flipping `Z_SEGMENT_SIGN`
   did not help: `|q|` stays 1 on a full rooftop.

   | via position (same stub) | weld `|q|` | balance 2 / 4 GHz | `Zin` at 4 GHz / ohm |
   |---|---|---|---|
   | right end (old and new weight +1) | 0 | **0.9951 / 0.9991** | 13.9535 + 243.1565j |
   | left end, old weight +1 | 2 | 0.869 / 0.848 | 12.0506 + 227.5484j |
   | left end, `neutral_weight` (-1) | 0 | **0.9951 / 0.9991** | **13.9535 + 243.1565j** |
   | interior (`cell_node`, full rooftops) | 1 | 0.663 / 0.683 | 1.8129 + 29.9321j |

   The left- and right-end stubs are mirror images; with the old weight they
   disagreed by 7 % in `Zin`, i.e. the **S-parameters of every job with a via
   at the left domain edge (`x = x0`, edge-welded) were wrong**, independently of any far field.
   **Fix (2026-12-18):** `job.build` welds strip-end vias with
   `weld.neutral_weight`; the left end now equals the right end to the last
   printed digit and passes the `exact` balance at 2 / 4 / 6 GHz
   (0.9951 / 0.9991 / 0.9979).  The model report carries `weld_charge_max`
   (0 = all welds neutral), the far-field summary `weld_neutral`.

   **Interior vias (fixed, `solver.via_weld`, default `auto`).**  A full
   rooftop can never be welded neutrally (ADR 0016), so the via moves onto
   the nearest cell edge of its row (a cell-centred via takes the edge towards
   the domain centre), that edge is split into two half-ramps
   (`RooftopSpace(split_edges=...)`, `q = +1 / -1`) and each is welded with
   `neutral_weight`: two neutral node columns, `I_v = I_L - I_R`.  On the way
   an assembly bug surfaced: `assembly.shape_cells` took a ramp's support
   from the copper mask only, so an interior half-ramp was assembled as the
   full rooftop; `assembly.unknown_mask` now takes it from the `terminal`
   sign (identical at domain edges).  Air stub, same geometry:

   | via (requested -> placed) | weld | balance 2 / 4 / 6 GHz | `Zin` 4 GHz / ohm |
   |---|---|---|---|
   | 1.25 -> 1.5 mm | neutral | **0.9951 / 0.9993 / 0.9997** | 15.09 + 238.33j |
   | 28.75 -> 28.5 mm (mirror) | neutral | 0.9951 / 0.9993 / 0.9997 | same, rel. diff **1.6e-13** |
   | 0.5 mm | neutral | 0.9952 / 0.9991 / 0.9987 | 15.78 + 253.07j |
   | 2.0 mm | neutral | 0.9951 / 0.9992 / 0.9997 | 14.34 + 227.46j |
   | 1.25 mm, cell 0.25 mm | neutral | - / 0.9993 / - | 15.82 + 245.45j |
   | 1.25 mm | legacy | 0.663 / 0.683 / 0.643 | 1.81 + 29.93j |

   The neutral result is smooth in via position, converges with the cell
   (0.25 mm at 1.25 mm lies between the 0.5 mm results at 1.0/1.5 mm) and
   joins the strip-end result; a via one cell from the end vs the strip-end
   via on the shortened strip differs by an admittance of 0.67 mS at 4 GHz,
   the susceptance of the 0.5 mm overhang (~27 fF).  The legacy weld was 8x
   off for a via 1.25 mm from the end.  It also broke S-parameters well
   beyond radiation (ADR 0016 follow-up): a 0.2 mm signal via to an inner
   strip reflected 98 % at 1 GHz (`|S21|` 0.19, neutral 0.9997) and a
   grounding via in a line did not short it (`|S21|` 0.999, neutral 0.054,
   analytic ~0.07).  `auto` keeps the legacy weld only for a via without
   copper on both sides of an edge and reports it (`via_weld_legacy`).
3. **Vertical current sign (pinned).**  `VERTICAL_SIGN = +1` (current along
   `+z`, downwards): with neutral welds the edge stubs give 0.9951 / 0.9991 /
   0.9979 at 2 / 4 / 6 GHz; `-1` gives 0.89 / 0.81 / 1.65 on both ends.

**Consequence for users (PCB_EMC-Analyser Step 64):** the export is validated
end to end for `via` ports with neutral welds, strip-end and interior
(`weld_neutral = true`, `balance_validated = true` on lossless air;
`upper_bound` on dielectrics).  Line ports are refused; jobs on the legacy
weld report `weld_neutral = false`.  A consumer must check `weld_neutral` and
`balance_check` and must not present absolute emission levels from other jobs
as validated.  Interior via positions can move by up to half a cell onto a
cell edge; `via_positions_mm` in the report gives the solved position.

`solver.via_surface` was re-evaluated on 2026-12-19 and deprecated (legacy
weld only): the neutral thin-wire via matches an independent
transmission-line model of the signal-via link (`tools/check_via_link_tl.py`,
`|d S21|` <= 0.005, <= 3.9 deg at 1-5 GHz); `via_surface` does not.

Since 2026-12-19 the tree/loop basis takes node welds (exact pivot of each
node to one coordinate; tent vs tree/loop agree to <= 3.7e-12), and the
subgrid exception was dropped (subgrid refuses vias; the blanket fallback had
put `subgrid.auto` jobs that refine nothing on the legacy weld).  `auto`
falls back to the legacy weld only per via without copper on both sides of
an edge, listed in `via_weld_legacy`.
