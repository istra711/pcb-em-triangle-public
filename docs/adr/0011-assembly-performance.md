# ADR 0011: assembly performance - the kernel table, not the matrix

Status: accepted, 2026-11-02

## What was measured

`cProfile` on a two-plane assembly, 34 unknowns, 1 GHz:

| stage | time | share |
|---|---|---|
| `LayeredGreen.prepare` | 125.8 s | 94.5 % |
| `pair_bases` (676 pairs) | 5.4 s | 4.1 % |
| `assemble_cross` + `assemble_vertical` | 0.6 s | 0.5 % |

So at this size the cost is **not** the N^2 matrix fill and **not** the solve.
It is the kernel table, which is built once per frequency and is independent of
the number of unknowns.  C++ or a GPU applied to the pair loop would have
optimised the 4 %.

## The defect

`_spatial_interior` looped over the 4000 table radii and, *inside* the loop,
rebuilt the k-grid (`n_phi = 2000` plus `n_s` points) and made four
`plane_reflections` calls.  Every one of those quantities depends on `d_img`,
`t0` and `f` only - `d_img` is a property of the two planes, not of the radius.
The same ~2500-point grid was therefore rebuilt, and the same reflections
recomputed, 4000 times.  Measured 9-27 ms per radius.

## The fix

Hoist the grid, the weights, the reflections and the transfer functions out of
the loop; the only radius-dependent factor is `J0(k r)`, so the two sums become
one matrix product per chunk:

    ga = mu0 * (direct + (a_te @ J0(kk (x) rho)) / (2 pi))
    gq = (direct + (a_tm @ J0(kk (x) rho)) / (2 pi)) / eps0

chunked to ~2e6 complex entries (32 MB) so the outer product never materialises
whole for 4000 radii.

`_spatial_interior_loop` keeps the original implementation as an oracle: the
quadrature is identical, so the only legitimate difference is summation order.

## Result

Per plane pair, vectorised against the loop:

| z, z' / mm | relative difference | speed-up |
|---|---|---|
| 0.000, 0.000 | 1.0e-15 | 17.4x |
| 0.254, 0.254 | 6.9e-17 | 24.5x |
| 0.254, 0.000 | 1.5e-15 | 20.4x |
| 0.400, 0.100 | 4.1e-15 | 24.7x |
| 0.508, 0.508 | 6.2e-16 | 15.4x |

End to end on the 34-unknown assembly: **133 s -> 26.6 s (5.0x)**, with the
answer unchanged to 4e-15.

## What is left, in order

1. **The interface path is now the hot spot** and binning it was tried and
   **not adopted**.  The `(0,0)` pair still uses `spatial`, whose k-range grows
   as `1/r`, so it cannot be hoisted the way the interior path was.  Grouping
   radii by range and evaluating one outer product per bin gave **4.2x**, but
   the result differed from the per-radius reference by 6.5e-5 (1.15 radius
   ratio) and 1.8e-4 with per-radius masking: the bin's k-grid is offset from
   each radius's own by up to half a step and the oscillatory tail is not smooth
   enough for that to be free.  A 2e-4 change to every interface-plane kernel is
   not worth 4x while the published gates depend on it, so `spatial` still calls
   the per-radius loop and the binned version is kept as
   `_spatial_interface_binned` for the record.  A quadrature that is uniform in
   `k` (as `spatial_zz` already uses for its evanescent branch) is the way to
   make this exact, and that is a change of quadrature, not of loop structure.
   **That was tried too, on 2026-11-02, and also rejected**: one `dk` cannot
   serve radii spanning three decades -- resolving `J0(k*1e-5)` needs
   `dk ~ 1e5`, resolving `J0(k*1e-2)` needs `dk ~ 100` -- so the shared grid
   measured **0.9x (slower)** and **2.3e-4** against the per-radius loop.  The
   interface pair stays at ~18 s of the 26.6 s until a different representation
   (not a different grid) is found.
2. **The pair loop** -- done, 2026-11-02: ~11 ms/pair, and 24 % of the loop
   was `_cell_quad` recomputed for the *i*-side of the same cell on every `j`
   (548 calls for 26 distinct cases).  Caching the i-side quadrature and shape
   values gives **1.62x** on the loop (1.85 s -> 1.14 s for 169 pairs) with the
   matrix **bit-identical** (`array_equal`).  That is exact, not approximate.
   Batching the far pairs across `j` would be the next factor, but it changes
   the quadrature layout and is subsumed by CG-FFT (ADR 0012).
3. **CG-FFT** (ADR 0010): the only change that survives 20 000 unknowns.  A
   constant factor of 20 still leaves a day per frequency at that size.
4. **GPU: there is one, and it is the wrong kind.**  The machine has an NVIDIA
   GeForce GTX 1060 6 GB (Pascal, compute capability 6.1, 1923 MHz, 6 GB).
   Consumer Pascal runs fp64 at **1/32** of fp32: roughly 4.4 TFLOP/s fp32 but
   ~0.14 TFLOP/s fp64, against ~50-100 GFLOP/s fp64 from the i9-9900K's AVX2
   across 8 cores.  This solver is complex128 throughout, and the Sommerfeld sum
   cancels, so fp32 is not an option.  The GPU would therefore be roughly
   competitive with the CPU, not 20-50x, and it would need a CuPy/CUDA path that
   cannot be validated against a fp64 reference on the same device.  Revisit if
   a card with 1/2 or 1/4 fp64 (Tesla/Quadro-class) is available.

## Gates

* the vectorised path matches the loop to 1e-12 relative for every `(z, z')`
  pair tested - `tests/test_layered_interior_fast.py`;
* the out-of-range guard still raises;
* the full suite stays green and the published gates keep their values.
