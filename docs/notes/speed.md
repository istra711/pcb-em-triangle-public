# Speed: the direct small-N solve and process-parallel sweeps (2026-11-07)

**Status: both are implemented and gated. The direct path is for small
systems; 534 unknowns and the 360-unknown hairpin pair stay on GMRES.**

## Direct solve

`FFTPortSolver` can now form the loaded operator once and LU-factor it:

- `n` matvecs build the explicit matrix, `scipy.linalg.lu_factor` factors it,
  and the factorisation is reused across the port drives (the key includes the
  loads and rank-one terms).
- `solver.direct_max` (job field, default **256**) selects it. Above the
  threshold the restarted GMRES is kept.
- Gate: `test_job.test_direct_solve_matches_gmres`; the 138-unknown base line
  gives the same S as the iterative path to **< 1e-9**.

The threshold is measured, not guessed. The 534-unknown 44.5 mm open stub is
a near-null case; forming its matrix needs 534 matvecs and took longer than
restarted GMRES, so it stays iterative, as does the 360-unknown coupled pair.
The direct path is for the small problems where the matrix is cheap and exact;
it is not a universal replacement for the Krylov path.

## Process-parallel sweeps

`run_job(..., workers=N)` sends the independent frequencies to a process pool:

    run_job(job, out=..., workers=4)
    python -m mom2d.cli run job.json --workers 4

The result order is the job order; each worker sets one BLAS thread so the
8-core/16-thread i9 is not oversubscribed by this build's two-thread OpenBLAS.
The CLI default is 1 and CI stays sequential. Gate:
`test_job.test_parallel_sweep_matches_sequential`; the two-frequency S-matrix
is identical to the sequential run to **1e-12**.

For the coupon tools the useful shape is the two-line/two-frequency de-embedding:
independent (length, frequency) jobs can now be run in parallel instead of one
after another. A 6-point coupon run is the natural first user.

## Adaptive frequency sampling (optional, 2026-11-07)

The classic `run` path is unchanged: it solves the explicit `sweep.f_hz` list.
The adaptive path is an **opt-in**, selected by the CLI:

    python -m mom2d.cli run job.json --adaptive --tol 1e-3 --workers 4
    python -m mom2d.cli sweep job.json --tol 1e-3 --workers 4

The job's `sweep.f_hz` is the **seed grid**.  For each seed interval the
midpoint is solved and compared with the linear interpolation of the endpoint
S-matrices (complex, so phase is included).  Intervals whose error is above
`tol` are bisected; a resonance guard bisects intervals whose endpoint phase
change implies `Q > q_max`; `max_points` and `min_step_hz` stop the loop.  The
result carries `converged` and `max_error` in the report.

- The seed, tolerance, Q guard, max points and minimum step are checked by
  `tests/test_sweep.py` (6 tests: smooth vs dense, Lorentzian, Q guard, max
  points, validation, batch solver).
- The job/CLI path is checked by `test_job.test_adaptive_job_is_opt_in` and
  `test_job.test_cli_adaptive_flag_and_sweep`; the default `run` path keeps the
  existing explicit frequencies.
- The adaptive batches use the same process pool as `run_job(workers=N)`; the
  CLI default is 1 and CI stays sequential.

The synthetic smooth case converges below `max_points`; the narrow-pole and
max-point cases prove the guard and the non-converged flag rather than hiding
them.  The default is still the explicit list, so a user who does not ask for
adaptive sampling gets exactly the old behaviour.

## CLI switches (2026-11-07)

All optional; the default `run` still solves the explicit list and writes the
report JSON.

| switch | behaviour |
|---|---|
| `--check` / `--dry-run` | build/validate the job; print the report; no Touchstone; exit 2 on refusal |
| `--quiet` / `--summary` | suppress the report JSON / print one line (ports, frequencies, max residual, adaptive status) |
| `--f-min/--f-max/--n-points` | geometric frequency override for a quick run |
| `--freqs f ...` | explicit frequency override / Hz |
| `--direct-max N` | override `solver.direct_max` |
| `--z0 Z` | override the port reference impedance |
| `run --adaptive` | opt in to the adaptive sweep seeded from `sweep.f_hz` (default `run` stays explicit) |
| `--tol T`, `--q-max Q`, `--max-points N`, `--min-step HZ` | adaptive tuning on `run --adaptive` and on `sweep` (which is always adaptive) |
| `--cache DIR` / `--resume DIR` | per-(job, frequency) S cache; the key excludes `sweep` and includes the effective `z0`/`direct_max` |
| `--plot out.png` | write an S-parameter PNG after the run |
| `--batch jobs...` | run several job files; `--out-dir`, `--plot-dir` |
| `--progress` / `--verbose` | per-frequency lines on stderr |
| `--version` | version |

The job-level `sweep.adaptive` block stores the adaptive defaults
(`tol`, `q_max`, `max_points`, `min_step_hz`) so a job written by another
program is reproducible; the CLI flags override it. The CLI tests are in
`tests/test_cli.py`.

## Nested kernel table (2026-11-07)

The profile of the 15/25 mm coupon at 1 GHz changed the target.  The table was
not being rebuilt by a cacheable radial table; `prepare` spent **44.9 s of a
49.3 s assembly** in `_spatial_interface_loop`, and **34.9 s** of that in
`plane_reflections` called once per radius.  The loop made three reflection
passes per radius, one of them an unused non-scalar TM pass.

`_spatial_interface_nested` fixes the evanescent step at `_FAST_DS` and builds
one global k-grid.  Every radius's grid is then a prefix, so TE and scalar TM
are evaluated once and sliced; only `J0(k r)` remains per radius.  `spatial`
and `_spatial_interface_loop` stay in place as the per-radius reference.

| quantity (1 GHz, 0.25 mm cell) | per-radius | nested | factor |
|---|---|---|---|
| table build, 25 mm domain | 34.6 s | 2.4 s | 14.6x |
| 15 mm coupon run (build + solve) | 51.2 s | 18.8 s | 2.7x |
| GA error vs reference | - | 8e-12 of scale | |
| Gq error vs reference | - | 1.3e-4 of scale | |
| 15 mm coupon max abs dS | - | 2.17e-5 | |
| 15 mm coupon dphase | - | 0.00124 deg | |

The charge-kernel change is real: the fixed step replaces `s_max/n_s` by
`_FAST_DS`, so the quadrature nodes move.  The gates are
`test_phase6_kernel.TestNestedInterfaceTable` (GA 1e-9, Gq 5e-4 of the kernel
scale) and `test_coupon.test_nested_table_changes_s_within_gate` (6 mm
four-port coupon, max abs dS < 5e-5).  The full correlation was rerun after the
change: `|dS11|` 0.0299/0.0277/0.0298, `|dS21|` -0.003/0.002/0.019 dB,
`|dphase|` **0.68/1.48/2.88 deg** at 1/2/5 GHz, all inside 0.05 / 0.5 dB /
5 deg.  The phase moved from 0.62/1.23/3.17 deg; the de-embedding amplifies the
kernel change, so the new values are recorded rather than carried over.

This retracts the earlier judgment on `_spatial_interface_binned`: 4.2x was
not worth a 2e-4 kernel change, but 14.6x is worth 1.3e-4 with an end-to-end
S gate of 2.2e-5.  The exact 15/25 shared-table cache was the weaker option by
construction: their radial grids differ, and a fixed-step prefix table needs
6667 radii for 25 mm instead of 8000 for the pair (about 1.2x by count; not
run).  The nested table supersedes it.

## GPU

Not in this slice. The GTX 1060 6 GB is fp64-limited (1/32 of fp32; ADR 0011),
the solver is complex128, and the Sommerfeld sum cancels. The CPU parallel
sweeps and the small-N direct solve are the useful gains here; a GPU path is
worth revisiting only with a high-fp64 card and after the FFT mixed block.

## What is next

- the interface-plane representation and the FFT mixed block/preconditioner;
- the full hairpin U-bend and feed line, which this slice does not claim;
- the nested table for interior/any-layer pairs, if their share grows in
  multilayer boards (the interface pair is the one measured here).

## Reproduce

    $env:PYTHONPATH='src'
    python -m unittest discover -s tests -p "test_job.py"
    python tools/check_coupon_reference.py

The direct/parallel gates are in `JobRun.test_direct_solve_matches_gmres` and
`JobRun.test_parallel_sweep_matches_sequential`; the nested-table gates are in
`TestNestedInterfaceTable.test_nested_matches_per_radius_loop` and
`CouponFrontEnd.test_nested_table_changes_s_within_gate`.
