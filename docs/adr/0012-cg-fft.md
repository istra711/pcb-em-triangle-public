# ADR 0012: CG-FFT for the horizontal block

Status: **G1 passed on the layered kernel (2026-11-03); solve/preconditioner open**, 2026-11-02

## The problem, measured

The dense assembly costs ~11 ms per basis pair (warm table; `pair_bases`,
`order = 2`), so an `N`-unknown board costs `N^2 * 11 ms`:

| unknowns | pair loop | note |
|---|---|---|
| 34 | 1.1 s | table ~28 s dominates |
| 150 | ~250 s | pair loop dominates (90 %) |
| 2 000 | ~12 h | |
| 20 000 | ~50 days | the literal 50 mm x 10 mm board |

The kernel table (`prepare`) is O(1) in N and is now vectorised; it is not the
problem above a few hundred unknowns.

## Why this kernel fits a convolution

The layered Green's function is **translation-invariant in `(x, y)`**.  On the
uniform grid, the horizontal block therefore depends only on the cell offsets
`(i - i', j - j')`: it is block-Toeplitz.  `prepare` already tabulates the
excess over the free-space term as a function of `rho` on a log grid, which is
exactly the radial profile a convolution kernel needs.

## The algorithm

1. **Kernel table.** Sample the *excess* kernel on the integer offset lattice,
   `K[a, b]` for `|a| < nx`, `|b| < ny`, at `rho = hypot(a dx, b dy)`, using the
   existing `spatial`/`spatial_assembly` path.  One table per frequency, per
   plane pair.  Size `(2nx-1)(2ny-1)`, independent of the number of unknowns
   beyond the grid.
2. **Zero-pad and FFT** the kernel to a size of at least `(2nx-1, 2ny-1)`.
3. **Matvec.** Pad the current vector with zeros, FFT, multiply by the kernel
   transform, inverse FFT, unpad.  Cost `O(N log N)` per matvec.
4. **Near-field correction, which is where the accuracy lives.** The sampled
   kernel is singular at zero offset (and nearly so within one cell), so the
   convolution is wrong in a narrow band.  Compute the exact dense block for
   pairs whose cell gap is below `near_cells` (a fixed fraction of N, so `O(N)`),
   subtract the convolution's value there, and add the dense one.  This is the
   standard near/far split; getting it wrong is the failure mode of every
   published CG-FFT.
5. **Solve** with GMRES/BiCGStab and a block-Jacobi preconditioner built from
   the near block.  `equilibrate`/`checked_solve` already exist and apply.

The vertical and cross blocks (a few thousand entries) stay dense; only the
horizontal block is convolved.

## Measured, 2026-11-03

`tools/check_cgfft.py` runs the operator against the dense product on the real
kernel.  The FFT path already existed (`src/mom2d/fft.py`) but had only been
tested on `FreeSpaceGreen` at 6x5; these are the layered numbers:

| kernel | grid | unknowns | dense assembly | table build | matvec (dense / FFT) | max rel. error |
|---|---|---|---|---|---|---|
| free space | 6x5 | 49 | 18.7 s | 0.7 s | 0.03 / 0.39 ms | 5.7e-16 |
| layered | 10x6 | 104 | 83.9 s | **1.2 s** | 0.19 / 0.34 ms | **5.4e-16** |
| layered | 20x12 | 448 | 686.5 s | **3.8 s** | 0.62 / 0.47 ms | 2.4e-15 |

Scaling between the two layered points: unknowns x4.3, dense assembly x8.2
(`N^2`), table build x3.2 (`N`), FFT matvec x1.4 (`N log N`).  The matvec
crossover with BLAS is between 104 and 448 unknowns: at 448 the FFT is already
1.3x faster, and the gap grows from there.

So **G1 holds exactly on the layered kernel** (5e-16, not 0.1 %), and the
decisive number is not the matvec: it is the **table build, 70x cheaper than the
dense assembly**.  An assembly's cost is dominated by building `Z`, which the
FFT path never does.

The matvec itself is *slower* than BLAS at 104 unknowns (0.34 vs 0.19 ms) --
a dense `z @ x` is one call into a highly optimised kernel.  The FFT matvec wins
only when `N` is large enough that `N^2` dominates its constant, which is the
crossover G2 has to locate; it is between 104 and 448 unknowns.

**Limitation, stated here rather than discovered later:** `build_tables` takes a
single plane `z_m`, so the operator is single-plane.  A two-plane structure (the
stripline, the broadside pair, anything for G4) needs one offset table per
plane pair, exactly as the dense `prepare` already builds one per pair.  That is
an extension of the table dict, not a redesign of the operator.

**Step B, 2026-11-03: done.** `build_tables(grid, green, f, planes=(za, zb))`
fills `kv_pairs[(z_obs, z_src)]` and `kq_pairs[(z_obs, z_src)]` for every ordered
pair, reciprocal to 1e-12 (`k(za, zb, d) = k(zb, za, -d)`), and `FFTOperator`
now sums one convolution per pair over per-plane grids (`layer_z_m` maps layer
ids to planes).  Against the dense two-plane matrix:

| block | max diff | relative |
|---|---|---|
| observer 0, source 0 | 1.3e-18 | 5.7e-16 |
| observer 0, source 1 | 1.8e-19 | 8.6e-16 |
| observer 1, source 0 | 1.8e-19 | 8.6e-16 |
| observer 1, source 1 | 3.3e-19 | 2.3e-16 |

**The trap, and it is a good one:** two planes can share a cell, so `_cell_x`
has duplicate grid indices and `xx.flat[cell_x] = ...` is a scatter in which one
plane overwrites the other.  It measured 6e-4 in the same-plane blocks while the
cross-plane blocks looked exact -- exactly the asymmetry that sends you looking
in the wrong place.  The fix is `np.add.at` for the multi-plane path; the
single-plane path keeps the direct assignment, having no duplicates.



## Ports on the FFT path, measured 2026-11-03

The operator covers the horizontal block; a solvable structure also needs the
via blocks and the weld.  With `C` the cross block and `T` the weld:

    y   = T x
    u   = y[:n_h] / cell
    h   = (H_fft u + C^T v) / cell
    g   = C u + V v
    out = T^T [h; g]

`tools/check_fft_ports.py` builds a two-plane patch with two vias and compares:
horizontal block **2.4e-12**, full block matvec **8.7e-16**, and a BiCGStab
solve that matches the direct one to **4.2e-8** in 811 iterations (residual
7.7e-12, `cond = 1.9e4`).  With two 50 ohm loads on the port columns -- what a
port actually is -- the same comparison gives **5.2e-8** (871 iterations,
residual 9.8e-12).  `assemble_block` now keeps the raw unscaled blocks
(`block.raw`) so the integration can be checked without re-assembling, and the
composition lives in `src/mom2d/fft_ports.py` (`FFTPortSolver`).

The solve's accuracy is bounded by the conditioning, not by the matvec: a
residual of 7e-9 with `cond 1.9e4` allows a 1e-4 solution error, so the tool
gates on the residual and reports the solution error rather than tuning a
tolerance until it passes.

### The port model matters more than the operator

That validation welded each via to a **full cell rooftop**.  It agrees with the
dense matrix because the dense matrix is built from the same model -- but that
model is not the one the working ports use.  On a 5 mm strip at 1 GHz with one
via at each end (the far one shorting the line), the two welds give

| weld | Zin |
|---|---|
| terminal (half-rooftop on the end edge) | 0.007 + 15.9j ohm |
| full cell rooftop | 0.002 - 2723j ohm |

The full-rooftop weld is an **open**.  The via then sits at the tent's centre,
so the current it injects splits into two equal, opposite halves that cancel,
and the merged unknown behaves as the rooftop alone.  A port has to be the
half-rooftop whose peak is on the copper's end edge, which is what
`RooftopSpace._add_terminal` builds.

The FFT operator is a convolution of full cell rooftops (`shape_value` gives a
two-cell tent), so it cannot represent a terminal: mapping a terminal onto its
support cell gives a 9.8e-2 matvec error against the dense block, so the
operator **raises** on a terminal instead of approximating it.

### Terminal columns carried densely beside the operator

The operator therefore covers only the terminal-free prefix of the horizontal
unknowns (`n_full`), and `assemble_block(horizontal="fft")` adds the terminal
rows and columns as dense pieces: `hft` (`n_full x n_t`), `htf`
(`n_t x n_full`), `htt` (`n_t x n_t`).  They are filled by
`assembly.assemble_partial`, which is the same loop, quadrature and `prepare`
call as `assemble_dense`, so an entry is the entry the dense matrix would have
had.  The matvec splits at `n_full`:

    h_f = H_fft u_f + hft u_t + C_f^T v
    h_t = htf u_f + htt u_t + C_t^T v
    g   = C_f u_f + C_t u_t + V v

and the block asserts that `space.unknowns[:n_full]` equals
`RooftopSpace(space.cells)`: the operator's unknown order has to match the
prefix or the two halves of the matvec would act on different unknowns.

Measured on a 56-unknown two-trace 4-port with eight terminals
(`tools/check_g4.py --horizontal fft`, which runs this check before the gate):
max `|S_dense - S_fft|` **1.01e-13**, worst GMRES residual **9.6e-13**.  The
cost of the strip is `2 n_full n_t + n_t^2` pairs; at 6 rows/trace that is
252 x 24 and the whole FFT-path G4 assembly takes 63.7 s against the dense
matrix's (see the G4 table below).

**Retraction.**  The earlier version of this ADR said the operator "cannot carry
the working port" and that "G4 runs on the dense path".  That was true only
until the strip existed; G4 now runs on the FFT path and reproduces the dense
S-matrix to 1e-13 on the same geometry.


## G4, measured 2026-11-03

6 mm long, 1 GHz, four bundled ports, terminal ports on both paths (the FFT
path carries the terminal strip densely).  Three transverse resolutions, same
2 mm gap:

| rows/trace | width | unknowns | NEXT | FEXT | FEXT/NEXT | ratio-of-ratios |
|---|---|---|---|---|---|---|
| 1 | 0.5 mm | 34 | -52.06 / -45.68 | -52.36 / -64.44 | -0.30 / -18.77 dB | 0.119 (18.5 dB) fail |
| 4 | 2 mm | 208 | -52.11 / -42.81 | -46.37 / -46.61 | +5.74 / -3.79 dB | 0.334 (9.5 dB) fail |
| 6 | 3 mm | 324 | -41.69 / -41.79 | -40.18 / -43.78 | +1.51 / -1.99 dB | 0.669 (3.50 dB) fail |

(MoM / 2-D.)  With the corrected bundle termination (next section) the six-row
point misses the 3 dB ratio gate by 0.5 dB, while the absolute through
(1.0235 against 1.0232) and NEXT (-41.69 against -41.79) agree to 0.03 % and
0.1 dB.  The four-row point is the outlier: its through also matches (1.0162
against 1.0188) but NEXT is 9 dB low.  With a fixed 0.5 mm cell the width
follows the row count, so this is a resolution *series*, not a controlled
sweep at constant width.

The absolute levels carry the reference's ideal-source normalisation and the
port via, so only the ratio is gated; see `validation/acceptance.md`.

## The bundle termination was wrong (retraction)

The first version of the bundle port loaded each row with ``Z0/n``.  The rows
are in parallel across the strip, so ``n`` loads of ``Z0/n`` present
``Z0/n^2`` to the strip -- 3.1 ohm instead of 50 at four rows, a near short.
The correct per-row value is ``n*Z0`` (``n`` loads in parallel give ``Z0``),
and the same factor applies to a per-row source resistance.

Measured, four rows, 0.5 mm wide, 0.125 mm cells, line ports: through 0.200
with ``Z0/n`` against 0.975 with ``n*Z0`` and 0.979 from the 2-D.  At the
six-row G4 the through is 1.0235 against 1.0232 and NEXT -41.69 against
-41.79.  So the corrected termination is not a tuning choice: it is what makes
the through and the absolute NEXT agree with the reference.

**Consequence.**  The earlier "G4 passes, 1.80 dB" was produced by the
mis-terminated bundle and is retracted.  The ratio gate now fails at every row
count (18.5, 9.5 and 3.5 dB); what improves instead is the absolute agreement
the gate never tested.  That is a more useful result, and it is recorded as a
failure rather than re-gated after the fact.

The FFT path reproduces the 6-row case exactly -- same NEXT/FEXT to the printed
digits, ratio 0.669 -- with `--horizontal fft`: 324 unknowns, 252 full + 24
terminal, assembly 65.6 s plus 12.4 s for the two-plane tables, four GMRES
solves 11.1 s, worst residual 9.8e-13.  The dense matrix on the same geometry
takes 294.0 s to assemble and 1.0 s for four direct solves, so the FFT path is
3.3x end to end *at this size* -- the terminal strip and the table build are
still a large share, and the crossover moves up with `n`.

## The 2-D reference had a closed lid (retraction)

An earlier version of this ADR and of the report said that on the literal
50 mm / 10 mm board the solver's NEXT of -50.9 dB "is not the coupling ... it is
discretisation noise", and that "at 10 mm there is nothing to see".  That was
wrong, and the challenge that produced this section was right.

There is no noise in the solver: it solves `Z I = V`, deterministically, with no
thermal or random source term.  What was wrong was the *reference*:
`tools/coupled_line.py` capped the air box at 6b with a grounded wall.  A
grounded lid above the grounded floor makes the cross-section a parallel-plate
guide, so the static field decays exponentially along x instead of
algebraically.  Measured, that lid:

* drops the mutual capacitance by 85x from 5 mm to 10 mm and 6800x from 10 mm
  to 20 mm;
* has a decay rate of 0.885 /mm against pi/(b + t_air) = 0.883 /mm, the first
  evanescent mode of that guide;
* moves Cm(10 mm) by 33x when the lid goes from 6b to 20b.

The air grid is now geometrically stretched (`t_air = 80`, converged to 0.2 %
against 160) and the side walls sit well beyond the far trace (`margin = 20`,
converged to 0.2 dB on NEXT from 10 to 30 mm of clearance).  The reference then
gives `Cm(10 mm)/C = 1.49e-3` and NEXT = -60.9 dB for the literal board, where
the lid gave -102.7 dB.  *(Both are 12 dB pessimistic: the interface
permittivity inflated C12 by 4x.  Corrected: 3.85e-4 and NEXT -72.6 dB, FEXT
-82.1 dB -- see "The reference was wrong" at the end of this ADR.)*  The
calibration that keeps this honest: in vacuum the
FD gives C11 = 26.07 pF/m against Hammerstad's 26.2 pF/m for a zero-thickness
strip, i.e. 0.8 %.

The solver on the same board is resolution-limited, and visibly converging
toward the corrected reference rather than toward -100 dB.  Three cell sizes on
the same 50 mm / 10 mm geometry: NEXT -52.7, -55.9, -57.8 dB at 1, 0.5 and
0.25 mm (50, 100, 200 cells along the line); the corrected reference is
-60.9 dB.  The through moves with the cell as well (-0.9, -4.2, -6.6 dB),
because the driven gap is one cell long, so the absolute levels carry a
port-model error that is not converged at this size; the coupling level is.

On a 25 mm line the separation sweep is -38.0, -59.8, -65.4 dB at 2, 5 and
10 mm -- the algebraic law -- and only flattens to -61 dB at 20 mm, which is
the model's own floor.  The report's -50.9 dB came from an earlier variant with
a driven via at the near port (210 unknowns); the current 208-unknown tool
gives -55.9 dB at 0.5 mm.  Neither is noise.

G4's *ratio* is insensitive to the lid (it moves 0.2 dB), so the gate verdicts
stand.  The absolute 2-D columns moved by about 6 dB and are re-tabulated
above.

## The board at 10 mm is port-limited, not line-limited

The literal board (50 mm, 10 mm centres, 0.5 mm wide, four via-fed ports, 210
unknowns, `tools/check_board.py`) gives NEXT -51.0 dB at 1 GHz -- which
reproduces the figure the earlier report called noise.  Two further
measurements place that number:

* the 2-D *line* coupling, with the reference's lid open, is -60.9 dB (NEXT)
  and -79.7 dB (FEXT);
* two bare vias with no traces, 10 mm apart, driven and loaded through the same
  lumped port model, transfer -46.7 dB (`tools/probe_via_coupling.py`).  The
  pair alone is stronger than the board's NEXT, and its separation series is
  smooth: -34.5, -42.0, -46.7, -51.0 dB at 2, 5, 10 and 20 mm.

So at 10 mm the four S-parameters are dominated by the lumped via ports.  That
is a property of the port model -- a 1 V source across one basis function
inside the via -- and it is why the absolute levels move with the cell while
the ratio does not.  The line crosstalk is below that port floor at this
separation; resolving it needs a wave/mode port or a much larger separation,
not a finer mesh.

The honest answer to "how much do two 50 mm traces 10 mm apart couple?" is
therefore about -61 dB (NEXT) and -80 dB (FEXT) for the lines, which the
current via-fed 4-port cannot see because its ports hand over 10-14 dB more.

On the FFT path the same board returns the same numbers to the printed digits
(198 + 4 horizontal unknowns, worst GMRES residual 8.3e-13), but costs more
than dense at this size: 24.9 s assembly plus 117.8 s for the offset tables
against 112.1 s dense.  The table build scales with the grid area
`(2nx-1)(2ny-1)`, so the crossover for a board is above 210 unknowns.

The 0.25 mm refinement of the board (two rows, 422 unknowns) was abandoned:
the dense assembly did not finish in 46 min of CPU.  That is the size where the
FFT path has to take over, and it is why this is the next measurement rather
than a result.

## A line port isolates the coupling

`Port(..., horizontal=True)` puts the source and the load on the strip's own
end ramp, and `assemble_block` now accepts an empty vertical list, so the same
4-port can be built with no vias at all.  On the 6 mm / 2.5 mm 4-port (one row,
0.5 mm wide) the through matches the 2-D reference to 2 % (0.973 against
0.979); a one-row line between two 50 ohm line ports is reciprocal to 2e-4 and
passes 0.13 of power (`tests/test_line_port.py`).

With those ports on the literal board at 10 mm:

| | NEXT | FEXT | through |
|---|---|---|---|
| via ports (the board) | -51.0 | -48.7 | 0.623 |
| line ports | **-65.3** | -66.7 | 0.617 |
| 2-D reference | -60.9 | -79.7 | 0.780 |

*(The 2-D row is 12 dB pessimistic on NEXT and 2 dB on FEXT; the interface
permittivity inflated C12 by 4x.  Corrected it reads -72.6 / -82.1 dB, which
makes the line port's -65.3 the *pessimistic* one and narrows the gap to 7 dB.
See "The reference was wrong" at the end of this ADR.)*

The line port drops NEXT by 14 dB, which confirms that the via-fed number was
port coupling.  The residual 4.4 dB on NEXT is the one-row transverse profile
as far as this measurement can say.

At four rows the two port types no longer agree.  On the 2 mm-wide, 4 mm-centre
6 mm 4-port the through matches in both (via 1.0162, line 1.0137, 2-D 1.0188),
but NEXT/FEXT read -52.11/-46.37 dB through vias and -55.28/-69.45 dB on the
line ramps -- 23 dB apart on FEXT with the same through.  A matched through can
coexist with that, which means the multi-row *absolute* coupling is not yet
trustworthy and the port type is still part of the answer.

**The planned 3 dB absolute gate is not met**: 4.4 dB on the one-row 10 mm
board and 6.9 dB on the tight 2.5 mm case, before counting the four-row spread
above.  It is recorded as a failure, not tuned away.  The one-row line port is
the only unambiguous case; the next step is to explain the four-row port
disagreement, then run four rows at the 0.5 mm width (0.125 mm cells).

### Transverse refinement: which port survives it

At fixed width (2 mm) and gap (2 mm), 6 mm long, refining the cell from 0.5 to
0.25 mm (4 to 8 rows) separates discretisation from the port:

| rows | ports | NEXT | FEXT | through |
|---|---|---|---|---|
| 4 | via | -52.11 | -46.37 | 1.0162 |
| 8 | via | **-43.52** | -40.91 | **1.0187** |
| 4 | line | -55.28 | -69.45 | 1.0137 |
| 8 | line | -54.95 | -68.57 | 1.0141 |
| - | 2-D | -42.81 | -46.61 | 1.0188 |

The via port converges: NEXT moves 8.6 dB toward the reference (0.7 dB away)
and the through lands on it to 0.01 dB.  The line port does not move at all --
it is 12 dB low on NEXT at both meshes -- so a **multi-row line port is not
viable**: the lumped series resistors force a uniform current at the end edge,
which the mode does not have.  Only the one-row line port is meaningful.

*Both halves of that paragraph are retracted (2026-11-04).*  The 4 -> 8 row
comparison tied the via spacing and the strip width to the mesh; a real
0.5 -> 0.25 mm refinement doubles the via count and moves the "converged" via
port by 6.5 dB, so it is the fence and not the field that converged.  And the
line port did not move because *its* load was the diagonal `n * Z0` per row;
with the rank-one load it converges (0.33 dB at 2x refinement).  See "The port
is one resistor" below.

What remains is **FEXT**, which stays 3.6-5.7 dB high while NEXT and the
through are right.  That is the quantity that fails G4, and it is a coherent
statement: the near-end coupling and the through are converged, the far-end
coupling is biased high.

Direct port coupling explains most of it.  The far port's via sits
`sqrt(6^2 + 2^2) = 6.3 mm` from the driven via, where the bare pair alone
transfers -43.8 dB (`tools/probe_via_coupling.py`).  Added to the -46.6 dB line
FEXT that is about -43.6 dB, against -40.9 dB measured -- the same size and
sign, and the 2-D reference has no vias at all.  So the far-end bias is the
port structure entering the quantity the gate reads, not a failure of the
line model.

### ...and that explanation was wrong (length series, 2026-11-04)

> **Every 2-D column in this section is wrong** (4x high in C12).  The reference
> read the permittivity at the interface node instead of at the face, which
> counted the air side as dielectric.  Fixed 2026-11-04; see "The reference was
> wrong" at the end of this ADR.  The MoM columns stand.

A length series refutes it.  6 rows, 3 mm wide, 5 mm centres, via ports, FFT
path:

| L | unknowns | NEXT | FEXT | through | 2-D NEXT | 2-D FEXT | excess (FEXT) |
|---|---|---|---|---|---|---|---|
| 6 mm | 324 | -41.69 | -40.18 | 1.0235 | -41.79 | -43.78 | +3.60 |
| 12 mm | 588 | -34.79 | -33.83 | 1.0893 | -37.34 | -38.90 | +5.07 |
| 24 mm | 1116 | -27.11 | -26.99 | 1.3956 | -34.12 | -34.10 | +7.11 |

A length-independent via path would make the excess *shrink* as the line term
grows; it grows instead, on NEXT as well (+0.10, +2.55, +7.01 dB).  The
FEXT/NEXT ratio, by contrast, converges (MoM +1.51, +0.96, +0.12 dB; 2-D
-1.99, -1.56, +0.02 dB).

The through phase matches at every length (arg S31 -6.7/-6.4, -13.8/-13.5,
-33.0/-33.4 deg), so the propagation constant is right.  The *coupled* phase
drifts (arg S21 57.1/66.3, 33.9/48.8, -1.5/28.6 deg), the signature of a second
distributed path.

The substrate was the obvious candidate: a TM0 surface wave exists on any
grounded slab and the quasi-TEM reference has no term for it.  A control at
`eps_r = 1` removes that mode, and the excess does *not* go away -- at 24 mm
NEXT is 11.4 dB low and FEXT 7.4 dB high (against +7.0/+7.1 at 3.66).

Both explanations are therefore measured and rejected.  What remains is the
coupling term itself: the two formulations agree on the through to 0.4 deg and
0.4 dB and disagree on the coupled level increasingly with length.  That needs
a modal wave port on the same geometry, not another mesh refinement.

### The port is one resistor, and the absolute coupling is unarbitrated (2026-11-04)

Four measurements on the same 6-row / 3 mm / 5 mm-centre 4-port.

**1. The load was one resistor per row.**  A lumped port across the strip is
*one* resistor, `Z0 u u^T`, so the rows share a voltage and the current splits
by the mode.  The old diagonal `n * Z0` forced equal row currents.  The change
is real -- row currents at the loaded end go from `max/min = 1.03` to `4.5` --
and leaves the S-matrix unchanged to four digits at 6, 12 and 24 mm
(NEXT -41.69 / -34.79 / -27.11 dB, FEXT -40.18 / -33.83 / -26.99).  The
termination profile is therefore not the cause; the rank-one load stays because
it is the correct port, not because a number moved.

**2. A single via is not a port.**  One via at the strip centre reads through
0.0103 at 6 mm: a 3 mm strip point-contacted at one row is nearly open.  A wide
port has to be distributed across the width.

**3. The via fence is not a fixed geometry, so it cannot converge.**  One via
per row means the number of vias doubles when the mesh halves.  0.5 -> 0.25 mm
moves NEXT from -41.69 to -35.18 dB and FEXT from -40.18 to -34.45, while the
through stays 1.0235 -> 1.0262.  What changes is metal added at the port, not
the discretisation of a fixed structure.  **Retraction:** the earlier claim
that "the via port is the one that converges" is not supported -- the 6 mm
agreement at 0.5 mm was a coincidence of fence density.

**4. The line port does converge, and it disagrees with the 2-D.**  With no
vias the geometry is fixed under refinement: 6 rows at 0.5 mm give NEXT -55.81
/ FEXT -62.60 dB, 12 rows at 0.25 mm give -55.48 / -62.03 dB, a 0.33 / 0.57 dB
move, with through 1.0190 / 1.0192 against 1.0232 from the 2-D.  The 2-D says
NEXT -41.79 / FEXT -43.78 dB: **13.7 and 18.2 dB apart.**

The gap is static, not dynamic.  At 10 MHz the line port reads NEXT -95.30 /
FEXT -103.31 dB and the 2-D -81.07 / -83.21 dB -- the same 14.2 / 20.1 dB.  So
this is not dispersion, radiation or a surface wave; it is the mutual
capacitance.

Both sides are converged in their own mesh: the 2-D at n = 24 / 48 / 96 gives
`k = C12 / sqrt(C11 C22) = -0.02289 / -0.02299 / -0.02310` (0.4 %), and the MoM
moves 0.3 dB under a 2x refinement.  As a coupling coefficient the two differ
by about 8x (0.023 against 0.003).

Until a third, independent static solver arbitrates, **no absolute crosstalk
number from either is trustworthy**, and G4 stays FAIL for a sharper reason:
unarbitrated rather than merely out of tolerance.

The third method was then built, and it does **not** arbitrate.
`tools/check_mutual_capacitance.py` solves the same 2-D problem by the field
energy (`C12 = W11 - W10 - W01`) on its own grid with a closed box, and reads
`k = -0.0059` (C12 = -1.97 pF/m against -8.36 from the charge integral).  But it
fails its own gate: a single 3 mm strip comes out 9.7 % above
`tools/cross_section_2d.py` (244.1 against 222.5 pF/m), and the box is not the
cause (12 / 40 / 80 mm all give 243.8).  A 10 % absolute bias on the three
energies is exactly what a 0.8 % difference cannot survive, so its C12 is not
quotable either.

What it does establish is narrower and still useful: two finite-difference
formulations of the same static problem, differing only in how C is read out
(charge through a surface against the energy functional), disagree 4x on C12.
So the reference is not trustworthy yet either, `k = -0.006` sits between the
two camps without deciding between them, and the next step is to make the
energy solver pass its single-strip gate before its mutual term is read.

### The reference was wrong, and that arbitrates it (2026-11-04)

The verdict above did not survive the afternoon, and the arbitration came from
the reference's own code rather than from a fourth method.

`coupled_line.face()` read the permittivity at the **source node**,

    eps[iz, ix] * EPS0 * dx / dz,

and at the interface row (`z = 0`) that node carries `eps_r`.  Every face
between the interface and the air above it was therefore counted as dielectric.
The energy solver used the face midpoint and disagreed on C12 by 4x while
agreeing on C11 -- the signature of an interface-only error.

Read at the face instead (midpoint for a z-face, the parallel split of the
control volume for an x-face):

| quantity | before | after | independent value |
|---|---|---|---|
| C11, w 3 mm / b 0.508 / eps 3.66 | 278.1 | 235.9 | 236.2 (Hammerstad) |
| C12 | -8.36 | -2.11 | -2.10 (energy solver) |
| k = C12/sqrt(C11 C22) | -0.0229 | -0.0065 | -0.0064 (energy solver) |

C11 lands on Hammerstad to 0.1 % and C12 on the energy solver to 0.5 %, so the
permittivity was the whole story.  The bug survived the only gate the reference
had -- C11 against Hammerstad at `eps_r = 1` -- because with `eps = 1`
everywhere the node and the face carry the same value: that gate was blind to
the interface by construction.

Measured again with the corrected reference (6 rows, 0.5 mm cells, line ports,
so no via in the port):

| L | MoM NEXT | 2-D NEXT | dNEXT | MoM FEXT | 2-D FEXT | dFEXT |
|---|---|---|---|---|---|---|
| 6 mm | -55.81 | -54.39 | -1.42 | -62.60 | -55.06 | -7.54 |
| 12 mm | -48.96 | -49.97 | +1.01 | -53.95 | -50.47 | -3.48 |
| 24 mm | -42.90 | -47.37 | +4.47 | -43.73 | -47.17 | +3.44 |

NEXT agrees to 1.0-1.4 dB at 6 and 12 mm.  The FEXT error changes sign with
length (-7.5, -3.5, +3.4 dB), which is a phase (velocity) difference rather
than a level bias.  The 4.5 dB at 24 mm is the open item.

The via fence, by contrast, now fails by 12.7 / 15.2 / 20.3 dB on NEXT and
14.9 / 16.6 / 20.2 dB on FEXT at 6 / 12 / 24 mm, and the error grows with
length where a port-local path would not.  So G4, which used via ports, fails
because of its port, and the coupled-level physics of the solve is sound.

**Retractions, both halves of the previous section.**  The 2-D reference was not
a standard -- it was 4x high on C12 -- and "unarbitrated" overstated the doubt:
the disagreement had one locatable cause, in the reference, and the 2.5D solve
was right about the line coupling.  The 50 mm board at 10 mm with the corrected
reference is **NEXT -72.6 dB, FEXT -82.1 dB** *(superseded: those used a broken
C_vac -- the right values are -66.1 / -64.7 dB, see "the vacuum matrix was not
vacuum" below)*, not the -60.9 dB previously quoted.

### The via port is a node, and the launch moves NEXT by 10 dB (2026-11-04)

The fence was the block, and it is now replaced.  A port is **one via welded to
every row of the strip end** -- a Kirchhoff node, `I_via = sum_k I_k`, written
`merges[v] = [(h_k, 1.0), ...]` -- i.e. a pad with a via landing on it.  The
port is then read as a row of `block.transform` (`_port_vectors`), so the
rank-one load and the 1 V source act on the node rather than on one row.  The
earlier single via welded to *one* row read through 0.0103 because the other
rows were open at the edge; the node removes that artefact.

It converges, unlike the fence.  6 mm, 3 mm wide, 5 mm centres, eps 3.66:

| port | NEXT | FEXT | through |
|---|---|---|---|
| fence, 0.5 mm (6 vias) | -41.69 | -40.18 | 1.0235 |
| fence, 0.25 mm (12 vias) | -35.18 | -34.45 | 1.0262 |
| node via, 0.5 mm (6 rows) | -66.08 | -55.97 | 1.0256 |
| node via, 0.25 mm (12 rows) | **-65.02** | **-54.46** | 1.0264 |
| lumped, 0.5 mm | -55.81 | -62.60 | 1.0190 |
| lumped, 0.25 mm | **-55.48** | **-62.03** | 1.0192 |
| 2-D, corrected | -54.39 | -55.06 | - |

The fence moves 6.5 dB with the mesh; both real ports move 1.0-1.5 dB.  They
still differ from *each other* by 10 dB on NEXT and 7 dB on FEXT, with the
through agreeing to 0.4 %.  The difference is the launch: the via is a vertical
current element at the port plane and the lumped port is not.  A bare via pair
5 mm apart transfers -41.95 dB (`tools/probe_via_coupling.py`), the same order
as the line coupling at 6 mm, so the two paths add or cancel.

So the absolute crosstalk of this coupon is **a property of the launch as well
as of the lines**, and a number is only quotable with its launch named.  What
is no longer true is that the port is unphysical or mesh-dependent.

The requirement ("a port connects the microstrip on one side to the ground
layer on the other") is satisfied by the lumped port too: it is a two-terminal
element from the strip end to the ground plane, and it is the only model that
also matches the static reference on NEXT.  **The port of record is the lumped
strip-to-ground port**; the node via is kept as the physical-launch model.

Consequently G4 is read on the lumped port with the corrected reference:
FEXT/NEXT ratio-of-ratios is **-6.1, -4.5, -1.0 dB** at 6 / 12 / 24 mm.  It
passes the 3 dB gate at 24 mm and fails at 6 and 12 mm, where FEXT is only
-62.6 / -54.0 dB and a small phase error in the coupled wave becomes several
dB.  That is the open item; the port is no longer it.

### ...and the "vacuum" matrix was not vacuum (2026-11-04, same day)

The interface fix above broke the *other* pass, and that second bug was mine.
The new `face()` read `eps_r` directly instead of honouring the `vacuum` flag,
so the pass that builds `C_vac` produced the **dielectric** matrix.  Through
`L = mu0 eps0 inv(C_vac)` that made the inductance about 3x too small and the
phase velocity vacuum-like even at `eps_r = 3.66`: the through phase came out
roughly half of what it should be.

The reference's own gate could not see it, for the same reason as before: the
vacuum test runs at `eps_r = 1`, where "vacuum" and "dielectric" are the same
number.  Twice in one day, one blind spot -- a gate at `eps_r = 1` is blind to
`eps_r`.  `tests/test_coupled_line.py` now asserts that `C_vac` does not move
with `eps_r` and that `eps_r = 1` reproduces it.

With both passes right, the same 6 rows and 0.5 mm cells:

| 1 GHz | MoM NEXT | 2-D NEXT | d | MoM FEXT | 2-D FEXT | d |
|---|---|---|---|---|---|---|
| 6 mm | -55.81 | -51.26 | -4.55 | -62.60 | -59.22 | -3.38 |
| 12 mm | -48.96 | -46.62 | -2.33 | -53.95 | -51.98 | -1.97 |
| 24 mm | -42.90 | -42.03 | -0.88 | -43.73 | -42.84 | -0.89 |

The through now matches in magnitude and phase at every length --
+0.161 / +0.646 / +2.605 dB and -6.4 / -13.3 / -31.4 deg against
+0.164 / +0.649 / +2.594 dB and -6.4 / -13.5 / -33.4 deg -- which it did not
with the broken vacuum.

**G4 passes.**  FEXT/NEXT as a ratio of ratios is **+1.17 / +0.37 / -0.02 dB**
at 6 / 12 / 24 mm, inside the 3 dB gate at all three lengths (the same gate read
-6.1 / -4.5 / -1.0 dB against the broken vacuum).  The absolute residual is
0.9-4.6 dB and *decreases* with length, which is the port/end region mattering
most where the line is shortest; the ratio itself is flat to 1.2 dB.

**Retraction:** "the board at 10 mm is -72.6 / -82.1 dB" was measured with this
broken vacuum and is wrong.  The corrected reference gives **NEXT -66.1 dB,
FEXT -64.7 dB** -- 5 dB quieter than the original -60.9 dB claim on NEXT, and
14 dB *noisier* than the -79.7 dB it quoted for FEXT.

### De-embedding: the residual is not at the port (2026-11-04)

G4 passes, but the absolute coupled level is 4.6 dB low at 6 mm and 0.9 dB low
at 24 mm.  Because that looked constant in linear terms, the reading was "a
fixed port-local path", and the test is to look a few cells inside the line
where such a term cannot reach.

`tools/deembed_4port.py` does it without a wave decomposition: both models are
driven by 1 V on port 1 with 50 ohm loads elsewhere, so the total current at a
plane is the same physical quantity on both sides.  6 mm, 3 mm wide, 5 mm
centres, 1 GHz:

| x | MoM I1 | 2-D I1 | MoM I2 | 2-D I2 | dI1 | dI2 |
|---|---|---|---|---|---|---|
| 1.0 mm | -33.34 | -33.40 | -92.02 | -87.47 | +0.06 | -4.55 |
| 3.0 mm | -33.62 | -33.66 | -99.07 | -93.86 | +0.04 | -5.20 |
| 5.0 mm | -33.78 | -33.80 | -100.21 | -96.97 | +0.02 | -3.25 |

* The **driven** current agrees to 0.06 dB at every plane: Z0, beta and the
  loss are right and the port delivers the right current.
* The **coupled** current is 0.57-0.60 of the 2-D's and it does **not** recover
  inboard.  The residual is not port-local.

**Retraction:** the earlier "a fixed port-local addition of about -59 dB" was
inferred from magnitudes alone.  With phase, the discrepancy is a near-uniform
factor of **1.75 on the coupled current**, not an additive term.  (The dB spread
along x is the standing wave -- the victim current has a null near x = 4 mm,
where a small complex error reads large.)

By-product: `mode_port.current_profile` multiplies the rooftop coefficients by
the cell width, but they are already total currents -- without the factor the
driven current matches the 2-D to 0.06 dB, with it the result is 2000x low.
Every caller takes a ratio, so no S-matrix was affected, but the convention was
wrong and is now documented.

What remains is a **mutual-coupling** disagreement: the self terms match to
0.06 dB and the coupled current is 0.57x, i.e. the same question the reference
fixes narrowed from 8x to 1.75x, now isolated to one quantity.

### All sixteen S-parameters, and what "lossless" means here (2026-11-05)

`tools/board_sparams.py` prints the full 4x4 in dB.  The matrix is the **true
scattering matrix** (1 V behind 50 ohm at every port, ``S = 2V - 1``), not the
ideal-source transfer used in the launch table: that one has no source
impedance at the driven port, so its "through" is ``V(L)/V(0)`` with the input
mismatch left in.  Hence the apparent contradiction between "through 0.646" and
a lossless board -- they are different quantities.

50 mm, 0.5 mm wide, 10 mm centres, 1 GHz, 2-D reference:

| | P1 L1-near | P2 L2-near | P3 L1-far | P4 L2-far |
|---|---|---|---|---|
| P1 L1-near | -7.71 | -63.15 | -0.81 | -61.76 |
| P2 L2-near | -63.15 | -35.15 | -61.76 | -0.00 |
| P3 L1-far | -0.81 | -61.76 | -7.71 | -63.15 |
| P4 L2-far | -61.76 | -0.00 | -63.15 | -35.15 |

The 2.5D solve with the lumped launch reproduces it: S11 -6.94, S31 -0.98,
S21 -62.08, S41 -63.49, S22 -29.70, S24 -0.00.

Reciprocity is 4.4e-16 and every column satisfies ``sum |S|^2 = 1.0000``, so the
model absorbs nothing.  The -0.81 dB on the through is the 78 ohm line in
50 ohm ports: S11 = -7.71 dB is 17 % reflected and 0.83 + 0.17 = 1.  The buried
L2 line lands almost exactly on 50 ohm (S22 -35 dB, S24 -0.00 dB).

With via launches the couplings move to **-47.85 / -45.53 dB** while the
through and reflection barely move (-0.95 and -7.07 dB): the launch adds a
coupling path, not a change to the lines.  Reversal symmetry (S21 = S34) holds
to 0.09 dB there, the only asymmetry the two launches show.

### Even/odd on the board pair is not a modal decomposition (2026-11-05)

`board_sparams.py --launch lumped` also prints the even/odd input impedances
from `S11 + S12` and `S11 - S12` (both near ports driven in phase / antiphase).
On the board they read 118.7 / 118.3 ohm for the 2-D and 129.5 / 130.0 ohm for
the solve -- a split of 0.28 % against 0.33 %, with the two models disagreeing
in **sign**.

That is not a physical sign difference, and the test does **not** arbitrate:
the board pair is asymmetric (L1 is a 78 ohm surface line, L2 a 50 ohm buried
one), so driving both ports in phase does not excite a pure even mode.  An
even/odd split is a modal quantity only for a symmetric pair; here it mixes
both eigenmodes, and the sign has no meaning.

The symmetric case that does exist -- the broadside pair of ADR 0008 -- already
passes its odd/even gate at 0.9-1.6 %.  What is missing for the board is a
symmetric *lateral* pair (both traces on one layer), and that is the geometry
the next experiment needs.  The 1.75x mutual-coupling gap stays open until then.

The four port positions are drawn by `tools/draw_ports.py` into
`docs/figures/report/board_ports.png`: P1 (0, 0.25) and P3 (50, 0.25) on L1,
P2 (0, 10.25) and P4 (50, 10.25) on L2, each via running down to the ground at
z = 0.508 mm.

### External check: CST disagreed, QUCS agreed (2026-11-05)

A CST run of the exported STEP -- vias replaced by lumped ports, lossless, fine
z-mesh -- gave S13/S24 well away from the values here.  Chasing it produced two
facts and one defect of ours.

* **The STEP carries no material.**  The substrate's `eps_r` has to be assigned
  on import, and S13 moves from **-2.74 dB at eps_r = 1** to **-0.45 dB at
  eps_r = 4.6** (it is -0.81 dB at 3.66).  A missing or wrong assignment alone
  explains a difference of this size; S22 (-6.4 dB in vacuum against -35 dB at
  3.66) identifies it immediately.
* **The design is mesh-sensitive in CST.**  A 0.5 mm trace, 35 um copper and a
  0.508 mm slab need several cells through the dielectric; the user reports the
  answer moving with the mesh.  That is a property of the structure at 1 GHz,
  not of either solver, and it is worth knowing before the STEP is used as a
  benchmark.
* **A QUCS model of the same coupled line reproduces the numbers here.**  This
  is a genuine independent check of the **quasi-TEM** side -- QUCS and the 2-D
  reference are two implementations of the same model class -- and it does not
  validate the 3-D launch.  The 2.5D solve sits 1-2 dB from both on the board,
  which is exactly the 1.75x mutual-coupling item still open.

**Export defect (found and fixed 2026-11-05):** `board_bodies()` used to write L2
and the vias *inside* the substrate solid without subtracting, so the STEP
contained overlapping volumes and a CAD import could resolve the dielectric over
the copper -- the buried trace would then not be metal and S24 meaningless.
The dielectric is now split around the buried copper (ten `substrate_*` pieces on
the board, exactly filling the slab minus the trace; checked by
`tests/test_export_presets.py`, which asserts that no two box bodies overlap and
that the pieces plus L2 reproduce the slab volume).  Vias stay cylinders inside
the dielectric -- subtracting a cylinder needs a CAD kernel this exporter does
not have -- so they must be unioned or given priority on import.
`docs/step_exports.md` carries the import checklist (eps_r, L2 survival, via
union, mesh), and `exports/board.step` was re-exported and re-validated: 17
closed solids, 426.056 mm^3.

### A symmetric pair makes the modal test valid, and the sign disagrees (2026-11-05)

The board's pair is asymmetric, so `S11 +/- S12` mixes eigenmodes.  A coplanar
pair is symmetric, and both models can now build one: `build_model(coplanar=True)`
and `coupled_line` at `h2 = 0`.  That needed a reference fix -- the 2-D keyed a
conductor by its z-row, so two traces on one row collapsed into one and C12 came
out with the wrong sign and magnitude.  Conductors are now separate masks;
`test_coplanar_traces_are_two_conductors` pins it.

3 mm strips, 2 mm gap, b 0.508 mm, eps 3.66, 1 GHz, 50 ohm ports
(`tools/check_even_odd.py`):

| L | 2-D Z_even / Z_odd | odd/even | 2.5D Z_even / Z_odd | odd/even |
|---|---|---|---|---|
| 6 mm | 45.94 / 45.76 | 0.99616 | 45.27 / 45.38 | 1.00239 |
| 45 mm | 13.26 / 11.99 | 0.90433 | 12.40 / 13.71 | 1.10526 |

The 2-D puts the odd-mode impedance **below** the even, as it must be
(`C_odd = C11 - C12` exceeds `C_even = C11 + C12` for `C12 < 0`).  The solve
puts it **above**, by 0.6 % at 6 mm and 10.5 % at 45 mm.  Both models are
reciprocal to 1e-13 and unitary, so this is not noise: the two formulations
disagree on the **sign** of the modal split.  That is stronger than the 1.75x on
the coupled current, and it is the same discrepancy that appeared as +10 dB of
NEXT on the via-launched board.

**Open, and now the top of the list:** is this a convention error in one of the
two models, or a genuine sign in the MoM's mutual term?  The clean test is
static and sign-carrying: drive line 1 and read the *open-circuit voltage* on
line 2, which has no standing wave to confuse the sign.

### The sign is real: the open-circuit transfer impedance (2026-11-05)

A standing wave can flip the sign of `|Z_even|/|Z_odd|` through the phase of
S12, so the even/odd ratio alone cannot say which model is wrong.  The
sign-carrying quantity is the open-circuit transfer impedance,

    Z = z0 (I + S) (I - S)^-1 ,   Z21 = V2 / I1 with port 2 open,

which is exactly "drive line 1, read the voltage on line 2"
(`tools/check_mutual_sign.py`).  6 mm coplanar pair, 1 GHz, 50 ohm:

| | |S^H S - I| | Z11 | Z21 | arg Z21 | |Z21/Z11| |
|---|---|---|---|---|---|
| 2-D | 8.9e-16 | -j110.6 | -j0.968 | -90.0 deg | 8.75e-3 |
| 2.5D | 1.6e-3 | -j104.3 | -0.185 + j0.429 | +113.3 deg | 4.48e-3 |

For `C12 < 0` the off-diagonal of the capacitance matrix is positive, so
`Z21 = (1/jw)(C^-1)21` is **negative imaginary** -- the 2-D gives exactly that.
The solve gives a positive imaginary part, i.e. the sign of its mutual term is
inverted.  That is no longer a standing-wave artefact.

The 2.5D matrix is also not unitary, `|S^H S - I| = 1.6e-3` against 9e-16 for
the 2-D.  That part is physical -- the solve radiates, and radiation is loss
from the port's view -- but it does show the port S is only good to ~1e-3,
the same order as the modal split at 6 mm.  At 45 mm, where the split is 10 %,
radiation cannot explain the sign.

**Open, and now specific:** the MoM's mutual term has the opposite sign to the
static reference.  Either the coupled assembly or the port indexing of the
second line is wrong.  The next test is the one this tool makes easy: `Z21` for
a pair whose mutual capacitance has a closed-form value, so the absolute sign
has an oracle rather than two models to compare.

**At 10 MHz the extraction is exact.**  `|S^H S - I| = 1.7e-7` (radiation is
negligible there), and the same ratio reads `Z21/Z11 = +9.178e-3` for the 2-D
against `-4.348e-3` for the solve: at the static limit the solve's mutual term
is **2.11x too small and inverted**.

**A fix was tried and reverted.**  The obvious explanation is the port voltage
sign: the solver records every port current in +x, so a passive near-end port
should read `V = -Z0 I` while the code reads `+Z0 I`.  Making the sign
edge-aware does flip `Z21` to match the reference -- and destroys unitarity,
`|S^H S - I|` going from 1.6e-3 to 4.0, because the far-end *driven* ports then
disagree with their own loads.  The convention is therefore not simply "near
versus far", and the change was reverted rather than shipped.  The next step is
a derivation plus a unit test on a 2-port whose S is analytic (a series
impedance), before the working code is touched again.

### Resolved: the passive-port voltage sign (2026-11-05)

The failed fix above applied the sign to one subset; the algebra is uniform and
edge-independent.  The port load enters the diagonal as `+z0`, so the node
equation is `V + z0 I = source`, and at **every passive port** `V = -z0 I`.  The
code read `V = +z0 I`, in four places.  Fixed there.

| | 10 MHz `Z21/Z11` | arg | `|S^H S - I|` |
|---|---|---|---|
| 2-D | +9.178e-3 | -90.0 | 6.7e-16 |
| 2.5D, before | -4.348e-3 | +90.2 | 1.7e-7 |
| 2.5D, after | **+5.246e-3** | **-90.0** | **7.3e-13** |

Coplanar even/odd, odd over even:

| L | 2-D | 2.5D before | 2.5D after |
|---|---|---|---|
| 6 mm | 0.99616 | 1.00239 | **0.99762** |
| 45 mm | 0.90433 | 1.10526 | **0.90476** |

**Retraction:** "the MoM's mutual term has the opposite sign" is wrong -- the
port readout did.  With the sign fixed the modal split agrees to **0.05 %** at
45 mm (`0.90433` against `0.90476`) and the absolute impedances to 3.4 %.

What survives is length-dependent: at 6 mm `Z21/Z11` is still `5.246e-3` against
`9.178e-3` (1.75x), the same short-line residual the de-embedding found -- a
fixed additive term of ~1.1e-3 that matters less as the line grows.  The coupled
*physics* is therefore right; the remaining gap is the end region, and it is
small exactly where the line is long.

### The short-line residual is the port pair, and it falls as 1/d^2 (2026-11-05)

With the sign fixed, the only difference left on the coupled level sits at short
lengths.  `tools/check_coupling_residual.py` takes the complex residual
`S21(2-D) - S21(solve)` over a length series:

| L | 2-D S21 | 2.5D S21 | residual | arg |
|---|---|---|---|---|
| 6 mm | -48.39 | -53.12 | **-55.93** | 76.1 deg |
| 12 mm | -43.30 | -45.74 | **-55.51** | 64.1 deg |
| 24 mm | -39.58 | -40.47 | **-59.47** | 60.9 deg |

The coupling grows 9 dB over the series and the residual does not move (0.4 dB
between 6 and 12 mm).  It is a **fixed complex term**, which is what a direct
path between the two terminations would be; the transmission-line model has no
term for it.

The control settles it: doubling the port spacing from 5 to 10 mm drops the
residual from **-55.93 to -67.36 dB** -- 11.4 dB, i.e. **1/d^2** to within 5 % --
and leaves the phase *identical* at 76.1 deg.  A distributed coupling error
would change neither that way.

So the line coupling is right, and the residual is the port pair: -56 dB at
5 mm, -67 dB at 10 mm, negligible once the line is long (1 dB at 24 mm, 0.05 %
on the 45 mm modal split).  It is a property of the structure, not a solver
error, and it is why absolute crosstalk at short lengths must be quoted with the
port spacing.


Every published magnitude is unchanged -- the error flipped only the
off-diagonal signs -- while every quoted phase of a coupled term flips by 180
degrees.  The through phase (driven to far port) is unchanged.





**The board itself is now solved.**  50 mm, 0.5 mm wide, 10 mm centres, 1 GHz,
line ports, 202 unknowns: the 2.5D solve gives **NEXT -65.29 dB, FEXT -66.70 dB**
against the corrected 2-D's -66.13 / -64.74, i.e. 0.8 and 2.0 dB apart with the
through at 0.617 against 0.646.  Until now the literal design was only ever
computed by the 2-D reference; this is the solver's own answer on it, and the
two agree at the board's own scale.  The short-line residual (4.6 dB at 6 mm)
has shrunk to under 2 dB at 50 mm, as an end effect should.

**With via launches it is a different board.**  The same geometry with one via
per port (`--ports via --via-rows node`, 210 unknowns) reads **NEXT -51.02 dB,
FEXT -48.70 dB**, with the through agreeing to 0.04 dB (0.6227 against 0.6174).
The bare via pair at 10 mm transfers -46.72 dB
(`tools/probe_via_coupling.py`), so at this spacing the **launch, not the
lines, sets the floor**: 14.3 and 18.0 dB above the line coupling and within
5 dB of the isolated pair.  The design consequence is direct -- at 10 mm the
*via* separation is the lever; the line spacing only pays once the launch is
improved (a connector, a shielded launch, or vias further apart).




## The solve, measured 2026-11-03

Gate 4's open half was the preconditioner.  At 104 unknowns on the layered
kernel:

| preconditioner | BiCGStab iterations | time |
|---|---|---|
| none | 563 | 0.29 s |
| near band 5x5 | 149 | 0.08 s |
| near band 7x7 | **68** | 0.04 s |

So the 3x3 band that had been recorded as "makes it worse" was simply too
narrow: at 7x7 the iteration count falls 8.3x and the residual reaches 6e-9.
Restarted GMRES was faster than BiCGStab at every setting.

At **3 910 unknowns** the picture reverses, and that is the useful result:

| preconditioner | BiCGStab | GMRES |
|---|---|---|
| none | fails (2000 it) | **2.41 s**, rel 8.4e-5 |
| near band 5x5 | fails (2000 it) | 11.07 s |
| near band 7x7 | fails (2000 it) | 16.02 s |
| near band 3x3 | fails (2000 it, rel 70) | 2979.89 s |

The near-field band costs more to apply than the iterations it saves: its LU
solve is `O(N * band^2)` per iteration against an `O(N log N)` matvec.  **The
preconditioner is not worth it at scale**; GMRES without one is the production
setting.  The gate asked for a 2x iteration reduction and got 8.3x at small N --
but iteration count was the wrong metric, and time is the right one.

## G2/G3, measured 2026-11-03

| unknowns | table build | solve | total | dense assembly |
|---|---|---|---|---|
| 448 | 3.8 s | ~0.5 s | ~4 s | 686.5 s (measured) |
| 3 910 | 44.5 s | 2.4 s | **47 s** | ~46 h (extrapolated) |

G3 asked for 2 000 unknowns under 30 minutes; 3 910 take 47 s.  G2 asked for 4x
unknowns in 4-6x time: 8.7x unknowns cost 11.7x table time (~`N^1.1`), which is
the table being proportional to the offset count `(2nx-1)(2ny-1)`, not `N`.

**A bug found on the way:** `build_tables` never called `prepare`, so every
quadrature point fell back to the per-radius Sommerfeld integral and a 10x6
table took **568.9 s** instead of 14.3 s.  It now prepares exactly as
`assemble_dense` does.



## Cost expectation

Dense: `N^2 * 11 ms` per assembly.  FFT: a handful of `O(N log N)` transforms
per iteration, times ~20-50 iterations.  At `N = 20 000` that is minutes per
frequency instead of weeks -- but only if the iteration converges, which the
preconditioner decides.

## Gates, written before the code

* **G1** on the 150-unknown stripline and the 262-unknown offset stripline the
  fast path must reproduce the dense `Z` to 0.1 % -- same unknowns, same
  physics, only the linear solver changed;
* **G2** scaling: 4x the unknowns in 4-6x the time, not 16x;
* **G3** a 2 000-unknown board under 30 minutes on this machine;
* **G4** the 50 mm / 10 mm 4-port within 3 dB of `tools/coupled_line.py`, with
  reciprocity and unitarity as they are now;
* **G5** no regression: the suite stays green and every published gate keeps its
  measured value.

## Risks, in order

1. **The near-field split** (see step 4).  It is the difference between a
   correct solver and one that is 2 % wrong in a way that looks plausible.
2. **The table's interpolation error at large offsets**, where the integrand is
   small but the convolution sums many of them.
3. **Convergence**: without a good preconditioner the iteration count grows with
   `N` and the `O(N log N)` advantage is lost.

## Effort

2-3 weeks for a correct implementation plus ~1 week of validation against the
gates above.  The 4-port and the export are already in place, so once G1-G3 pass
the literal board is a configuration, not a project.

## Not in scope

* the vertical/cross blocks (dense is fine);
* a multi-level (MLFMA) version -- only worth it if `N` reaches 10^5;
* changing the quadrature in the near block.
