# ADR 0013 -- a job file as the integration boundary

**Status: accepted.  P0/P1 implemented (`mom2d run`).**

## The problem

The solver is reachable only from Python or a hand-written tool script.  Another
program -- VisualopenEMS is the one in view -- must not import it: a solve is
CPU-bound and minutes long, and pinning a GUI to this project's numpy/scipy
would be a maintenance trap in both directions.

## The decision

One JSON job in, one Touchstone out, plus a JSON report:

    $env:PYTHONPATH='src'
    python -m mom2d.cli run job.json -o out.s2p --report report.json

Exit codes: **0** solved, **2** the job is not representable, **3** a solve did
not converge.  The schema is documented in `src/mom2d/job.py`.

The report is not decoration.  It carries the cell size, the cell count, the
unknowns, the GMRES residual per frequency, reciprocity and the per-column
power, so a caller can refuse a result it cannot vouch for.

## What is representable today, and what is refused

| geometry | |
|---|---|
| rectangular copper on one or more layers, full-span feeds and interior islands | accepted |
| one dielectric layer | accepted |
| lumped strip ("line") and via-fed ("via") ports | accepted |
| a second dielectric material | accepted -- bucketed and symmetrised cross-layer quadrature (ADR 0008); S reciprocity 8.6e-7 from table interpolation |
| interior copper that is not a port (a hairpin arm, a resonator, an open stub) | accepted -- no terminal, so its end is an open circuit rather than an unintended port |
| a **port** whose band does not reach the domain edge | **refused** -- terminals are placed at the edges only |
| a **port** whose `x_mm` is outside the copper's x extent | **refused** -- the grid edge is the copper's actual edge; the port would otherwise move silently |
| a feature under one cell | **refused** -- refine the grid or the geometry is fiction |
| a via with `h/R < 0.5` (`solver.nseg` too fine) | **refused** -- the tent basis has no valid near field there (ADR 0014, `docs/notes/via-port-convergence.md`) |

Every refusal is a `JobError` raised *before* assembly, so a caller never gets a
plausible number for a geometry that was silently changed.  That is the whole
point of the boundary: an interface that quietly snaps a 0.2 mm trace onto a
0.5 mm grid and returns S-parameters is worse than one that says no.

## Why ports live on the edges

A port lives on the domain's left or right edge, because that is where
`RooftopSpace` places terminals.  An interior terminal is basis work, not
interface work; a shape that needs one is refused rather than approximated.
Terminals are now created **from the ports**, not from every copper band: a
band that does not carry a port has no terminal, so an interior strip's far end
is an open circuit.  That is what a hairpin arm or an open stub needs.  The x
extent is still taken from the copper and the margin is applied in y only.

## Gates

`tests/test_job.py`, ten tests: a 2-port line solves with residual < 1e-9, the
Touchstone reads back with 50 ohm and the right port count, the column power
stays at 1, the CLI returns 0 and 2 on the right inputs, interior copper is
accepted, a port without an edge band is refused, a port whose `x_mm` is
outside the copper is refused, and each other refusal path is exercised.  The
*physics* is pinned elsewhere; this pins the contract.
