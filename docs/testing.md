# Running the test suite without waiting 23 minutes

No — the full suite does **not** need to run after every edit.  The suite is
deliberately mixed: fast unit gates plus slow integration/physics gates.  The
current full suite has 623 tests and takes roughly 23 minutes on this machine
(1357.70 s, 2026-12-04; the previous 623-test suite took 1381.87 s on
2026-12-04).
Use a three-level policy:

| level | when | command |
|---|---|---|
| focused | while editing one module | `python -m pytest tests/test_subgrid.py -q` |
| affected | before committing | the test modules touched by the change |
| full | before merging/releasing; CI | `python -m pytest -q` |

## Fast local loop

Examples of focused commands:

```powershell
# local refinement / automatic partial cells
python -m pytest tests/test_automesh.py tests/test_subgrid.py tests/test_geometry.py -q

# frequency worker sizing (CPU/RAM caps)
python -m pytest tests/test_workers.py -q

# triangle mesh / RWG / ACA H-matrix backend (Gmsh cases skip if absent)
python -m pytest tests/test_trimesh.py tests/test_rwg.py tests/test_tri_meshgen.py tests/test_tri_assembly.py tests/test_tri_hmatrix.py tests/test_tri_job.py tests/test_gmsh_mesh.py -q

# ACA / H-matrix algebra
python -m pytest tests/test_aca.py -q

# triangle benchmark matrix (not a unit test; writes ignored results/)
python validation/mesh_bench/triangle_bench.py --freqs 1e9
python validation/mesh_bench/triangle_bend45.py
python validation/mesh_bench/triangle_filter.py
python validation/mesh_bench/triangle_coupled_filter.py
# two-pole three-line filter; the main runner is ~20 min, the 0.3175 mm
# fine point another ~22 min, the 0.2117 mm refine another ~1.7 h, the
# graded local mesh ~8 min
python validation/mesh_bench/triangle_coupled_multisection.py
python validation/mesh_bench/triangle_coupled_multisection_fine.py
python validation/mesh_bench/triangle_coupled_multisection_refine.py
python validation/mesh_bench/triangle_coupled_multisection_graded.py
# corrected open ends (5 GHz pass)
python validation/mesh_bench/triangle_coupled_multisection_graded.py --open-delta-mm 0.0214
# port/open-end calibration (~15 min)
python validation/mesh_bench/triangle_port_calibration.py
python validation/mesh_bench/triangle_open_end_calibration.py
python validation/mesh_bench/triangle_coupled_multisection_sweep.py
python validation/mesh_bench/triangle_coupled_multisection_raster_check.py
# Gmsh mesher shapes (optional gmsh package)
python validation/mesh_bench/triangle_gmsh_shapes.py
# H-matrix probe on the 0.635 mm filter matrix (needs the filter runner output)
python validation/mesh_bench/triangle_hmatrix_probe.py

# import / GUI-state work
python -m pytest tests/test_gerber.py tests/test_layout_masks.py tests/test_gui_state.py -q

# last failed test only
python -m pytest --lf -q

# stop at the first failure, show durations
python -m pytest -q -x --durations=15
```

`pytest --lf` reruns only the tests that failed in the previous run; `-k` can
select a feature:

```powershell
python -m pytest -q -k "subgrid or gerber or logging"
```

## Why the full suite is slow

The expensive gates are real measurements, not duplicate smoke tests:

- `tests/test_job.py` — many dense/FFT solves, ~10 min;
- `tests/test_cli.py` — subprocess, cache, batch and adaptive runs;
- `tests/test_via_port.py`, `tests/test_via_sparams.py` — vertical assembly
  and port convergence;
- `tests/test_frill.py`/kernel gates, coupling and convergence sweeps.

They catch shared-kernel regressions that a unit test cannot.  That is why CI
still runs the full suite on every push, but the local edit loop should not.

## What to run before a commit

At minimum, run the modules that import the code you changed and one cheap
cross-check.  For a solver-core change, add a small dense reference test; for
a CLI/job change, add `tests/test_cli.py`; for geometry, add
`tests/test_geometry.py` and the matching raster/job test.

For local subgrid refinement specifically:

```powershell
python -m pytest tests/test_automesh.py tests/test_subgrid.py -q
```

The full suite remains the merge gate and is also run by the GitHub Actions
workflow.  If you are changing a shared kernel or the job contract, run it
locally once before asking for review.
