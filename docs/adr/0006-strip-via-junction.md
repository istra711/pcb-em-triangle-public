# ADR 0006 -- the strip/via junction

**Status: CLOSED for the junction; `Z0` inside 2 % at 8 cells/height.** The
junction conducts, its sign and length scaling are gated, the horizontal vector
block is validated to a few percent against Hammerstad once the end effect of a
finite strip is removed, and `Z0` from the model alone is 96.5 ohm vs 95.4
(+1.2 %) at `w/h = 0.5`, 8 cells per substrate height (bottom of this document).

## What has to be true

The port (route A, ADR 0002) is a via that leaves the microstrip and stops short
of the dedicated ground layer; the gap at its foot is the port. Before any
impedance can be quoted, the *junction* -- microstrip on one side, via on the
other -- has to behave as a node: current arriving along the strip must leave down
the post, with no charge left behind at the corner.

Three pieces are needed, and all three were missing:

1. **A vertical basis that carries current at both ends.** A tent vanishes at its
   two ends, so a via that is fed at one terminal and soldered to a strip at the
   other would carry no current at either. `ZSegment` (in `vertical.py`) is a tent
   with the peak anywhere, so a chain of `n` nodes uses two terminal ramps plus
   `n - 2` interior tents.
2. **A horizontal basis whose peak can sit on the strip's end edge.** A rooftop
   always tapers to zero one cell past its peak; the current at a strip's *end
   edge* is simply not in the basis. That is correct for an open end.
3. **A weld.** ``Z_new = T^H Z T`` with one column holding two ones: the strip's
   end ramp and the via's top ramp become *one* unknown. This is a restricted
   trial space (the physical current is continuous at a junction), not a Lagrange
   constraint -- a multiplier would add a constraint to a space that still
   contains the unphysical discontinuity and would return a different answer.

The blocks cannot be added as they stand: horizontal unknowns are surface
currents in A/m and vertical ones are line currents in A. The similarity
rescaling ``S = diag(cell, ..., 1, ...)``, ``Z <- S^-1 Z S^-1``, turns both into
*total currents*, and only then does ``T^H Z T`` mean anything. In that basis a
horizontal rooftop normalised as ``f/cell`` carries one amp across its edge,
exactly like a vertical ramp.

## The failure, measured

A 1-cell loop that must read as a short -- feed post at one end of the strip,
shorting post at the other -- read as an **open**:

| f | `Z_in` measured | physics |
|---|---|---|
| 10 MHz | -j46 129 ohm | +j0.04 ohm |
| 1 GHz | -j463 ohm | ~= +j4 ohm |

Diagnosis, in the order it was established:

- Each half worked alone. A grounded post reproduces its analytic inductance
  from 1 MHz to 10 GHz (`+j1.82 ohm` vs `j1.78 ohm` at 1 GHz), independent of which
  end is driven. The weld was exact by construction. So neither half was broken.
- The matrix had no low-impedance *magnetic* mode at all: every eigenvalue of the
  block was capacitive, the smallest `-j134 ohm`. A closed loop must contribute one
  mode whose energy is purely magnetic.
- Feeding that mode in directly settled it. For a current uniform along the strip
  the quadratic form was

  ```
  u_h^T Z_hh u_h = -j7033     (should be ~0: a continuous current has no charge)
  u_v^T Z_vv u_v = +j3.9      (correct: 2 * j*omega*L_via)
  ```

  The vertical block was right and the horizontal block was charging a dipole.
- Refining the mesh made it **worse** -- `-425 -> -466 -> -526 -> -577 ohm` for cell
  `0.4 -> 0.2 -> 0.1 -> 0.05 mm`. A real stub capacitance would shrink with the
  cell. This is the signature of a *prescribed* charge: the rooftop welded to the
  via still has its falling half-cell, so a unit junction current deposits
  `1/cell` of divergence there whether or not the voltage wants it. That charge
  sits in series with the loop and grows as the cell shrinks.

With a ramp whose peak sits on the strip's end edge (no falling half) the same
loop reads

```
Z_in = 0.016 + j17.2 ohm         (cell 0.4 mm, 4 mm strip)
```

and the open-ended version of the same strip stays capacitive, which is the
contrast that makes the sign mean something.

## Two retracted hypotheses

Both were plausible, both were wrong, and both were checked against a prediction
before being discarded:

1. **"The one-cell stub converges away."** It does not: refinement made the
   reactance grow. The stub was a symptom; the prescribed half-cell was the cause.
2. **"The quadrature is not accurate enough to resolve the line mode."** The
   charge term is reproducible to `1.6e-4` between quadrature orders 3 and 13,
   and the series signal at 1 GHz is `1e-3` of it, so quadrature was not the
   limiting error here. (It probably *is* the limiting error for the magnitude --
   see the open gate -- but it was not what made the loop read open.)

A third candidate -- the Sommerfeld table's treatment of the PEC contact -- was
killed by using the closed-form static kernel, which cancels the contact charge
exactly: the post was a clean short there too, so the table was not at fault.

## Gates

`tests/test_via_port.py` (21 tests, ~190 s):

| Check | Threshold | Measured |
|---|---|---|
| `ZSegment` reproduces `ZRooftop` on the midpoint | 1e-9 rel | < 1e-9 |
| `INT q dz` = terminal current (ramp), 0 (tent) | 1e-12 | 1e-12 |
| A terminal edge needs exactly one occupied side | raises | raises |
| Terminal support is one cell, one divergence sample | exact | exact |
| Open end carries no current without a terminal | 1e-12 | 0.0 |
| Grounded post with the static kernel | `+jX`, within 50 % of `j*omega*L` | `+j`, ratio 1.43 |
| Grounded post with the layered kernel | within 25 % at 1 GHz | +4.5 % |
| Block reciprocity | 1e-7 | 1.3e-9 |
| Weld carries the same current on both sides | 1e-12 rel | pass |
| Shorted line is inductive | `Im > 0`, `Re < 0.2 Im` | `+j17.2`, `Re = 0.016` |
| Open line is capacitive | `Im < 0` | pass |
| Reactance grows with length | 1.3 .. 2.2 for 2x length | 1.74 |
| Port reactance = `omega*(2 L_via + L_strip)` from independent parts | 15 % | 5 % |
| Uniform mode carries no charge (layered kernel) | `abs(Re/Im) < 1e-3` | 1.7e-6 |
| `L'` independent of the cell (same width) | 1e-3 rel | < 1e-3 |
| Interior `L'` vs Hammerstad, `w/h = 0.5, 1` | 0.95 .. 1.10 | 1.014, 1.015 |
| Short strip reads low (the end-effect trap, pinned) | 0.70 .. 0.90 of the slope | 0.82 |
| Wide strip below the parallel-plate `mu0*h/w` | `<` | pass |

## The magnitude: three retractions, and the vector block is right

The first write-up said the line inductance was "about a fifth of `mu0*h/w`" and
blamed the MPIE's low-frequency conditioning. The second said it was "a 15-25 %
bias in the horizontal vector block". **All three claims are retracted.**

1. **The reference was wrong.** `mu0*h/w` is the *wide-strip* limit; at
   `w/h = 0.5` it overstates `L'` by 5x. Hammerstad's quasi-TEM
   `L' = Z0*sqrt(eps_eff)/c` is the quantity to compare with.

2. **There is no conditioning problem.** Feeding the *uniform* current mode
   directly (terminal ramps at both ends) makes the divergence zero everywhere,
   so the scalar term vanishes identically and `u^T Z u` is purely magnetic:
   charge residue `1.7e-6` at 1 GHz, and `L'` is stable to 0.1 % across cells
   (0.4 -> 0.1 mm) and to 2 % across 0.1 -> 10 GHz. The closed-form image kernel
   and the Sommerfeld table agree to 4 digits on the same quantity.

3. **There is no bias either -- the test strip was too short.** Against
   Hammerstad, the 2 mm strip read 0.83. But Hammerstad's `L'` is an
   *infinite-line* quantity, and a strip 2.5 substrate heights long has no
   mutual inductance from segments further apart than `~h`. Lengthen it and the
   deficit goes away by itself:

   | strip length | total `L` / length, vs Hammerstad |
   |---|---|
   | 2 mm | 0.828 |
   | 4 mm | 0.921 |
   | 8 mm | 0.976 |
   | 16 mm | 1.007 |

   The interior slope `(L(2l) - L(l)) / l`, which cancels both ends to first
   order, gives **1.011 / 1.014 / 1.015 / 1.008** for `w/h = 0.25 / 0.5 / 1 / 2`
   (2 -> 4 mm; 1.03-1.04 for 4 -> 8 mm). Above one, by a few percent, is exactly
   where it should be: the current is held uniform across the width, a
   constrained current reads *high* by the variational principle, and Hammerstad
   is itself good to a few percent. The "wrong sign" that looked alarming in the
   second write-up was the fingerprint of the end effect, not of a bias.

   The shorted-line reactance of the port then adds up from independently
   measured parts: `X = 9.89 ohm` measured, `omega*(2*L_via + L_strip) = 9.35`
   with the analytic post inductance and the uniform-mode strip inductance of
   the same 2 mm strip -- a 5 % residual that is the junction and the fringing
   at the posts.

This was the tenth hand-written reference that was wrong while the code was
right, and the third of this ADR alone. The rule that comes out of it: *before
comparing a finite structure with a per-unit-length formula, show that the
quantity has converged in length.*

**Consequence for Gate 5:** the horizontal vector block is validated to the few
percent the reference allows, and `Z0 = sqrt(L'/C')` has been measured from the
model's own `L'` and `C'`, each by the interior slope, with no external oracle in
the loop: **96.5 ohm vs Hammerstad's 95.4 (+1.2 %)** at `w/h = 0.5` and 8 cells per
substrate height, `eps_eff` 2.95 vs 3.06 (`tools/check_microstrip_z0.py`,
`tests/test_line.py`). At 2 and 4 cells/height the same measurement gives +3.4 %,
so the residual is mesh discretisation and it refines away -- the one-off
prediction that a uniform-across-width profile caused it was **wrong** and is
retracted: the variational transverse refinement changes nothing on a symmetric
strip, whose energy minimiser the uniform profile already is.
`tools/check_line_inductance.py` prints all three `L'` reference columns so the
two traps stay visible; `src/mom2d/line.py` holds the reference, the modes and
the slopes.
