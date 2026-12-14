# Phase 2 adaptive-sweep measurement

The 25 mm line with **61 requested points** (1-10 GHz) compares an explicit
sweep with the adaptive coarse-seed path.

```powershell
$env:PYTHONPATH='src'

python tools/bench_mom.py --cases line_61 --mode explicit `
    --save-dir validation/phase2 --out validation/phase2/explicit.json

python tools/bench_mom.py --cases line_61 --mode adaptive --coarse-seed `
    --tol 0.05 --method linear `
    --reference validation/phase2/line_61_explicit.s2p `
    --save-dir validation/phase2 --out validation/phase2/adaptive.json
```

Measured 2026-12-09 (one worker, one BLAS thread):

| variant | full analyses | wall | max abs dS vs explicit |
|---|---:|---:|---:|
| explicit, 61 points | 61 | 204.2 s | 0 |
| adaptive, coarse seed, tol=0.05 | 33 | 109.9 s | 0.0413 |

The residual 0.0413 is the solver's frequency noise floor, not an interpolation
error.  The adaptive run therefore stops at a tolerance above that floor.  A
19-point request is solved in full (19 solves) rather than over-refined; see
`docs/MoM_Performance_Optimierung.odt` chapter 12.
