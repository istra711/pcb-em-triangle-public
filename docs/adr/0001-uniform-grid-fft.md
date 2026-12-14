# ADR 0001 — Uniform cell grid + rooftop basis + FFT, instead of RWG + hierarchical matrices

- **Status:** accepted
- **Date:** 2026-10-26
- **Phase:** 0, revisited in 4

## Context

A 2.5D planar MoM solver needs a discretisation and a matrix strategy. Two
credible options exist, and the choice determines roughly two thirds of the work.

**A — uniform grid, rooftop basis, FFT convolution.** Cells on a regular lattice,
two rooftop unknowns per cell, Green's function evaluated on the lattice,
convolution by FFT, Krylov solve.

**B — unstructured triangles, RWG basis, ACA/H-matrix.** Gmsh/Triangle meshing,
RWG assembly with singular quadrature, block compression, GMRES.

## Decision

**Option A.**

## Rationale

1. **No mesher.** Option B needs a robust 2D mesher, edge-pair bookkeeping and
   per-pair singularity handling — months before the first meaningful number.
2. **No matrix.** Option A never stores `Z`; memory is O(N) and each matvec is
   O(N log N). Measured: 12 ms per matvec at ~20k unknowns.
3. **Geometry fit.** PCBs are overwhelmingly Manhattan; uniform cells model
   traces and planes with bounded error and no degeneracy.
4. **Verified in phase 4.** On a uniform grid the operator is Toeplitz, so the
   FFT matvec reproduces the dense matrix to 8e-16 — this is an exact
   reformulation, not an approximation.

## Consequences

- **Accepted:** staircase error at polygon edges, bounded by `cell_m/2`.
  Mitigation: refine the grid; the area-error gate measures it.
- **Accepted:** one cell size for the whole job. A 25 um feature and a 100 mm
  board cannot share a grid; sub-gridding is a v2 feature.
- **Accepted:** the offset kernel table costs O(nx*ny) quadrature calls once per
  frequency. Measured ~146 s for a 100x100 grid, amortised across all matvecs
  and Krylov iterations.
- **Rejected for now:** arbitrary-angle traces, curved edges. Modelled by
  staircasing; the error is measured, not hidden.
- **Revisit if:** edge fidelity becomes the dominant error term in Gate 7, or
  curved geometry becomes a primary use case. `GreenFunctionProvider` is
  discretisation-agnostic, so an RWG path can be added without touching kernels.
