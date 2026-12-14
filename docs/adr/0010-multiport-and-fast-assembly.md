# ADR 0010: four ports now, board-sized assembly next

Status: accepted, 2026-11-02

## Context

The requested board - two 50 mm traces, 10 mm apart, one on L1 and one on L2,
ground on L3, S-parameters at all four ends - is ~20 000 unknowns at the finest
cell that resolves a 50 ohm trace, and the solver had only a one-drive/two-port
harness.  This ADR records what was built (the 4-port), what it measured, and
the plan for the assembly that is still too slow.

## The 4-port, built

`src/mom2d/multiport.py`: a port is a resistor to ground at a strip end, and the
driven port replaces it with `1 V` behind `Z0`:

    V_port + Z0 I_port = V_source

which is the diagonal `+Z0` plus an RHS of `V_source` on that unknown.  One solve
per port gives the full matrix:

    S_jk = 2 V_j        (j != k)
    S_kk = 2 V_k - 1

with `V_j = Z0 I_j` on a loaded port and `V_k = 1 - Z0 I_k` on the driven one.

**This is not what `two_port` does.**  `two_port` drives an ideal 1 V gap with no
source impedance, so its `S21` is `V2/V1` with `V1` fixed and its source reflects
with `Gamma = -1`; that was acceptable for the matched-line gates already
published and is kept unchanged for them.  The two agree for a matched line
(both give 1.0) and differ for a mismatched one, which is why the crosstalk
comparison in `acceptance.md` had a factor-of-two ambiguity.

Geometry of the check (`tools/check_multiport.py`): L1 at `z = 0`, L2 at
`z = 0.254 mm`, ground at `z = 0.508 mm`, 10 mm long, 2 mm apart, one via per
trace end, 50 ohm at every port.

**Measured, 4 mm smoke geometry, 26 unknowns, 1 GHz:**

| | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| P1 | -21.8 | -50.8 | -0.0 | -52.6 |
| P2 | -50.8 | -45.9 | -52.6 | -0.0 |
| P3 | -0.0 | -52.6 | -21.8 | -50.8 |
| P4 | -52.6 | -0.0 | -50.8 | -45.9 |

reciprocity `3.5e-12`, unitarity `1.4e-4`.  The thru is 0.0 dB, NEXT -50.8 dB,
FEXT -52.6 dB, and the matrix is symmetric to round-off - properties of the
physics, so they fail if the port, the weld or the sign convention is wrong.

**Open, and the same open item as before.**  L2's input reflection is -45.9 dB,
i.e. `Z_in = 50.1 ohm`, while the 2-D reference gives `Z0 = 45.5 ohm` for that
embedded trace.  The 1-cell-wide strip (uniform transverse current) is the
standing suspect; the 4-port is the instrument that will settle it, because a
transverse profile would change `C'` and `Z0` together.

## Why the literal board is still out of reach

Measured assembly cost, dense path (`assemble_block`, one table build per
frequency):

| unknowns | wall time |
|---|---|
| 26 | seconds |
| ~150 | ~400 s |
| ~260 | minutes |
| 20 000 | `(20000/150)^2 * 400 s` ~ 82 days per frequency |

The scaling is `N^2` because every basis pair is integrated.  A 50 mm x 10 mm
board at 0.25 mm cells is 200 x 50 cells per layer, two layers, 20 000
unknowns.  No amount of patience makes that practical, and the matrix must be
rebuilt at every frequency.

## The plan, in the order that pays

1. **Four-port on the reduced geometry (done).**  It is the instrument for every
   later comparison and it already passes reciprocity and unitarity.
2. **Block-Toeplitz + FFT for the horizontal block.**  The layered kernel is
   translation-invariant in `(x, y)`, so for a uniform grid the horizontal
   block is block-Toeplitz and its mat-vec is an FFT convolution plus a
   near-field correction.  This is the classic conjugate-gradient FFT (CG-FFT)
   route, and it is the one that fits this codebase because the kernel is
   already tabulated in `rho` - the table becomes the convolution kernel.
   Expected: `O(N log N)` per mat-vec, memory `O(N)`.
3. **Keep the sparse/direct path for the small blocks.**  The vertical and cross
   blocks are thousands of entries, not millions; they should stay dense.
4. **Iterative solve, not `np.linalg.solve`.**  With a mat-vec the system is
   solved by GMRES/BiCGStab; the condition number work already done
   (`solve_check`, `equilibrate`) applies directly.

Estimated effort: 2-3 weeks for a correct CG-FFT with the near-field correction
and the preconditioner, plus 1 week of validation.  The risk is not the FFT; it
is the near-field split, which is where every published CG-FFT implementation
loses accuracy.

## Gates for the fast path (written before it exists)

* **G1** the 150-unknown stripline and the 262-unknown offset stripline must
  reproduce the dense answers to 0.1 % - same unknowns, same physics, only the
  solver changed;
* **G2** scaling: 4x the unknowns in 4-6x the time, not 16x;
* **G3** a 2 000-unknown board in under 30 minutes on this machine;
* **G4** the 50 mm / 10 mm 4-port against `tools/coupled_line.py`: NEXT and FEXT
  within 3 dB, and reciprocity/unitarity as now;
* **G5** no regression: the full suite stays green and the published gates keep
  their measured values.

## Not in scope here

* the transverse profile (needed for the `Z0` and FEXT questions) - that is a
  basis change, not a solver change;
* an assembly for the 50 mm board before G1-G3 pass;
* any change to `two_port`, so the existing openEMS comparison keeps its
  baseline.
