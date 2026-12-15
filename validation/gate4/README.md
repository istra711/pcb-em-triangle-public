# Gate 4 preconditioner benchmark

Raw result of `tools/check_gate4_preconditioner.py` (2026-12-15), stored in
`schwarz_benchmark.json`.

Geometry: 40 mm x 0.4 mm microstrip with a 10 mm open stub attached at
x = 15 mm (irregular mask), 0.1 mm cells, 0.8 mm substrate, `eps_r = 4.4`,
1 GHz, grid 440 x 201, **3496 unknowns**.  Deterministic complex RHS, seed 3;
restarted GMRES (restart 200), tolerance 1e-6, iteration cap 600.

| variant | iterations | time / s | residual | converged |
|---|---:|---:|---:|---|
| none | 600 (cap) | 47.66 | 1.48e-1 | no |
| Schwarz RAS (48-cell tiles, 10-cell overlap) | **39** | 3.23 | 8.02e-7 | yes |

18 patches (sizes 122..578), patch build 1.20 s; table build 19.54 s, FFT
matvec 79.1 ms.  Iteration reduction **>= 15.4x** (lower bound because the
plain solve did not converge within the cap) -> Gate 4 criterion (>= 2x fewer
iterations) PASS.

Reproduce:

    $env:PYTHONPATH='src'
    python tools/check_gate4_preconditioner.py --out validation/gate4/schwarz_benchmark.json

Negative results kept for the record:

* full-plane circulant inverse from the FFT symbol:
  `validation/mesh_bench/circulant_probe.py`, 1153 -> 1265 iterations
  (25 mm line, 0.1 mm cells), because the metal mask fills only a few rows of
  the padded grid;
* near-field band: 268 -> 384 iterations on the 0.5 mm surface transition and
  2000 divergent iterations on this irregular stub layout.
