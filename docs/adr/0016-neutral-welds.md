# ADR 0016 -- charge-neutral via welds, and Gate 7 without port references

**Status: ACCEPTED (2026-12-14).**  Supersedes the open items of ADR 0015
(series-via charge, corner basis, contact model) for the Gate 7 transition.

## Context

From 2026-12-11 to 2026-12-14 more than forty variants of the via, its contact,
the antipad, the stitching and the ports were tried on the Gate 7
stripline -> microstrip transition.  None closed the gate.  Three defects
sat underneath all of them.

## Findings

### 1. A weld column must be charge-neutral

`_merge_transform` welds a vertical element `v` to a horizontal unknown `h`
as one column `h + w v`.  That column is a "bent rooftop" only if its net
charge is zero:

    q(h) + w q(v) = 0 ,

with `q` = integral of the basis divergence in units of the peak current:
full rooftop 0, terminal ramp +-1, vertical end ramp `+-Z_SEGMENT_SIGN`.
A column with `q != 0` is current that starts or ends in nothing; the EFIE
has no counter-charge for it and it acts as a source/sink tied to the
zero-potential reference.

* **Strip end + via, weight +1** (the default): the microstrip end ramp (-1)
  and the chain's top ramp (-1) give `q = -2`.  This is the "corner charge
  x2.73" of 2026-12-13 and the "~42 fF series capacitor" of ADR 0015.
* **Via on a full rooftop** (all stitching and pad vias, `nearest_rooftop`):
  `q = +-1` whatever the weight.  Measured:

  | structure | old weld | neutral weld | physics |
  |---|---|---|---|
  | plate over PEC, one via under its centre | 0.37 nH "short" | -- | open, ~0.3 pF |
  | plate shorted to PEC at both ends | **1.18 pF** | **1.40 nH** | inductive, ~1.6-2 nH |
  | Gate 7 middle plane, net current / strip, stripline region | +0.03 | **-0.49** | -0.5 |
  | same, microstrip region | +0.05 | **-0.81** | ~ -1 |

  With the old welds the middle plane carried no net return current: its
  edge rows (where the stitches land) sourced and sank current, so the
  return of both lines ran in the bottom PEC and the transition saw a
  ~1.8 nH series inductance (CST: 0.32 nH).

The earlier sign test (`Z_SEGMENT_SIGN = -1`, 2026-12-13) neutralised the
strip-end welds but left the stitching and pad vias on full rooftops, and it
was measured with the pad ports of finding 2.  It is superseded.

### 2. A free terminal ramp is a short to the reference

A terminal ramp that is not welded (a line port's end ramp, the pad's ramp, a
strip end left open) carries current to an edge with no counter-charge.  A
stripline left "open" at such a ramp measured `Gamma_V = -1` (a 0.05 nH short).
Consequences:

* the line port's return is not the bottom PEC by choice but by construction;
* the local pad ports carried ~1 % of the port current through the pad and
  its via (1.2e-4 A against 4.9e-3 A): the pad was a floating 0.11 pF
  capacitor, not a ground return.  The 1 GHz "PASS" of the pad model
  (0.0132 / 0.0283) was that capacitor compensating the via, not the via.

### 3. `current_profile` summed every layer

Test 1 of the review (stripline over the meshed ground, `eps_eff` 4.61 /
4.83 / 6.63) added the ground plane's return current to the strip's.  The
strip alone gives **3.6619** (exact 3.66); the microstrip gives **2.78**
(CST 2.85, openEMS 2.90).  The "line is 22-32 % too dense" finding of the
two-length fixture is withdrawn as well: the line was never the problem.

## Decision

1. Every weld is built with `weld.neutral_weight`; `_merge_transform` accepts
   signed weights.  A via that lands on a plane lands on a terminal ramp at
   the plane's boundary edge; a weld to a full rooftop is refused by
   `neutral_weight`.  `transition_ground_plane(neutral_welds=True)` does this
   for the signal via and the stitching.
2. Gate 7 is measured **without port references**
   (`tools/check_gate7_waves.py`): a series gap in each line far from the
   via, waves fitted to the strip-layer currents between gap and via, two
   excitations, `S = B A^-1` at the openEMS 5 mm planes.  `|S11|`/`|S22|`
   need no impedance; `S21` carries `sqrt(Z_msl/Z_sl)`, taken from the
   reciprocity of the MoM's own S-matrix.
3. `current_profile(..., layer=...)` restricts the sum to one conductor.

## Result

See `validation/acceptance.md`, Gate 7, and `validation/gate7/waves/`.

## Consequences

* Every earlier result that welds a via to a full rooftop or uses an
  unwelded terminal as a port return must be re-examined: the ground-via
  reactance (`check_ground_via.py`), the pad fixture, `check_two_planes`,
  `check_multilayer`, the aperture/via-port checks and the matched-load
  models (per-row load vias).
* The line ports themselves (free end ramps) remain referenced to the
  zero-potential reference.  A port with a proper return (or the wave
  extraction) is needed wherever the reference is not the bottom PEC.
* `Z_SEGMENT_SIGN` stays +1; the orientation is carried by the weld weight.

## Follow-up (2026-12-15)

* **Unaffected:** `check_two_planes`, `check_aperture`,
  `check_aperture_layered`, `check_multilayer`, and `check_msl_reference`
  (the right-end matched-line weld is already neutral: `q_terminal = +1` and
  `q_chain_top = -1`; 1 GHz PASS).
* **Re-measured:** `check_ground_via.py` now uses neutral stitching welds on
  the layer-1 boundary ramps: X = +28.076 / +26.958 / +30.827 ohm at 5 GHz
  (antipad / solid / no pour; old +31.001 / +29.985 / +30.827 superseded).
  `check_pad_fixture.py` uses neutral pad/stitch welds by default; the old
  full-rooftop pad fixture is withdrawn (`--legacy-welds` reproduces it).
* **Phase 1:** neutral local pad ports are enabled in
  `transition_ground_plane(neutral_welds=True, local_msl_port=True,
  local_sl_port=True)` and `pad_fixture.line_with_local_pads(neutral_welds=True)`;
  the 4+4-cell 1 GHz transition gives |S11| 0.0232, |S21| 0.9997,
  reciprocity 8.9e-16, power 0.99992.  Gate 5 is PASS for the single-epsilon
  stack; multi-dielectric vias stay deferred (ADR 0014).
