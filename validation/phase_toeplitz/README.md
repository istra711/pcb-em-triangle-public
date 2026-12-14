# Direct Toeplitz fill, 0.1 mm line

The 25 mm microstrip line at **0.1 mm** cells (N=2255, one frequency) compares
the GMRES path with the direct Toeplitz fill.  The horizontal block is built
offset-by-offset from the existing kernel tables (`fft.toeplitz_matrix`); the
terminal strip is added and the system is solved with one dense LU
(`fft_ports.toeplitz_block`).

```powershell
$env:PYTHONPATH='src'

python tools/bench_mom.py --cases line_01_toeplitz `
    --save-dir validation/phase_toeplitz `
    --out validation/perf_0p1mm_toeplitz.json
```

Measured 2026-12-09 (one worker, one BLAS thread):

| variant | wall | solve | max abs dS vs GMRES 1e-9 |
|---|---:|---:|---:|
| GMRES, tol=1e-9 | 136.3 s | 103.5 s | 0 |
| GMRES, tol=1e-6 | 65.9 s | 34.0 s | 1.6e-7 |
| direct Toeplitz + LU | 7.5 s | 0.8 s | 7.8e-11 |

The fill itself takes ~1.3 s and the FFT table 1.6 s; assembly is 3.8 s with 8
terminal threads.  Peak RSS is 559 MB.  `build_tables` fills the far offsets
vectorised: one Green evaluation serves the charge kernel and the self-shift
parts of both vector kernels, and a chunk cache reuses the neighbouring
offsets' Green arrays.  The tables match `pair_bases` to 3.5e-18 (charge)
and 4e-34 (vector), so the S gates are unchanged.

With `toeplitz_max_unknowns=20000` and `terminal_workers=8`, the **0.05 mm**
line (N=9510) also runs.  The first version used the dense LU (reference,
`validation/perf_0p05mm_lu.json`); the table below is the fair reference with
the same assembly/table improvements as the BTTB (the original LU run was
82.0 s):

| wall | assembly | FFT table | fill | LU | peak RSS |
|---:|---:|---:|---:|---:|---:|
| 58.2 s | 16.2 s | 3.4 s | 6.6 s | 32.0 s | 1.72 GB |

A regular strip now takes the **block-Toeplitz direct solve** in
`mom2d/bttb.py`: 499 columns x 19 unknowns, Akaike block-Levinson (plain
transpose, complex symmetric), a 29-unknown Schur border (partial end column
plus 20 terminals) and one refinement.  The block column and border are built
**directly from the offset tables**, so no dense matrix is allocated:

| variant | wall | solve | max abs dS vs LU |
|---|---:|---:|---:|
| benchmark, 1 BLAS thread | 32.4 s | 10.0 s | 7.3e-12 |
| production, CLI | 28.9 s | 7.3 s | 7.3e-12 |

Benchmark breakdown: assembly 17.2 s, table 3.4 s, block build 1.8 s, peak
820 MB.  Raw reports: `validation/perf_0p05mm_toeplitz.json` and
`validation/perf_0p05mm_bttb_cli.json`; the LU S-parameters are kept in
`validation/phase_toeplitz/line_005_toeplitz_lu.s2p`.  The 0.1 mm gate with the
LU is 2.5e-13; forced BTTB (`MOM2D_BTTB=1`) runs in 6.1 s, solve 0.62 s,
block build 0.25 s.  The block solve is the default for N >= 3000 with a
regular layout, border-only ports, no fixed loads/sheet and an identity
transform; otherwise the LU remains the oracle and fallback.

The dense LU reference is complex symmetric, so `s_matrix` uses
`assume_a="sym"`, is allocated in Fortran order, filled directly from the
offset tables and factorised in place (no full-matrix copy).  Port loads are
stamped in row blocks, avoiding the former 1.45 GB `np.outer` temporary.  The
batched terminal strip evaluates all full rows per terminal, with only the
near rows on the exact polar path; a left/right symmetric strip computes one
column per pair and mirrors the other (X +1, Y -1, exact to 2.6e-18).

The 32.0 s LU in the fair reference table is the benchmark's deliberate
single-BLAS-thread number.  SciPy links its own OpenBLAS 0.3.30
(`MAX_THREADS=24`, separate from NumPy's 2-thread build); production sets it
to the 8 physical cores only around the factorisation and restores it
afterwards:

| threads | wall | LU |
|---|---:|---:|
| 16 logical (old default) | 84.7 s | 24.8 s |
| 8 physical (auto) | 77.5 s | 21.6 s |

Raw reports: `validation/perf_0p05mm_cli_t16.json` and
`validation/perf_0p05mm_cli.json`.  The 0.1 mm S is bit-identical between the
1-thread benchmark and the 8-thread run (`max |dS| = 0`).  A BLAS rebuild is
therefore not needed.

Before, the same point did not finish in 30 minutes of GMRES.

`toeplitz_direct="auto"` is the default up to 3000 unknowns for a single-plane
stack without subgrid; multi-plane or reduced models fall back to the FFT
matvec.  CLI: `--toeplitz-direct auto|off|on` and `--toeplitz-max N`.

The test `tests/test_fft_tables.py::SinglePlaneToeplitzTest` pins the fill
against `FFTOperator.matvec`; `docs/MoM_Performance_Optimierung.odt` §12.7 has
the context and the failed circulant-preconditioner probe.
