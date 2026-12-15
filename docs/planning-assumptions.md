# Planning assumptions

Every phase estimate and gate assignment in the build plan rests on assumptions
that were mostly implicit. This register makes them explicit, records which have
been tested, and — where one was wrong — what it cost.

**Status key:** `validated` = supported by a test or measurement; `revised` = the
plan changed because of evidence; `open` = still unproven; `falsified` = proven
wrong, with the consequence noted.

---

## A. Scope assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| A1 | Metal is planar and zero-thickness; dielectrics are laterally infinite | 3D meshing, orders of magnitude more work | validated for the intended class; documented limit |
| A2 | One uniform cell size per run is adequate; Manhattan geometry dominates PCB work | needs a mesher, doubles the project | validated (area error 0.6%, thin features rejected) |
| A3 | All unknowns of a solve sit on one z plane | needs a per-layer kernel set; FFT structure breaks | open — implemented, untested for multi-plane |
| A4 | Frequency domain, 10 MHz to 40 GHz, is the useful range | transient/EMC needs time domain, a different solver | open; DC breakdown below 10 MHz is declared out of scope |
| A5 | Vias and connectors can be deferred to v2 | some PCBs are dominated by 3D transitions | open |
| A6 | Non-magnetic materials (mu_r = 1) | magnetic substrates need a different recursion | open, documented |

## B. Numerical and physics assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| B1 | Translation invariance holds, so the operator is Toeplitz and FFT-able | loses the O(N log N) path entirely | validated — FFT matvec matches dense to 8e-16 |
| B2 | Rooftop basis, 2 polarisations per cell, is sufficient resolution | need higher-order or RWG basis | validated indirectly (dipole at 0.469 lambda) |
| B3 | Polar quadrature with corner-sector splitting resolves the 1/R singularity | results wrong near the source | validated — convergence 2.6e-4 |
| B4 | Quadrature defaults (order 5, theta 6, radial 12) are adequate across the band | accuracy drifts at some frequencies | **open** — convergence was measured at 5 GHz only |
| B5 | The sin/cosh substitution makes the Sommerfeld excess converge for coplanar layers | the spatial transform is unusable | validated on free space and air-over-PEC (1e-9, 3e-6) |
| B6 | The TM/TE assignment (G_A from TE, G_q from TM) is the correct MPIE split | layered results are systematically wrong | **open** — see E3; the mixture is not field-validated for eps_r > 1 |
| B7 | Circulant embedding of size 2n-1 is exact for a Toeplitz product | wrap-around corruption | validated (padding invariance to 1e-12) |
| B8 | Circuit-level reciprocity and quadrature convergence are sufficient correctness evidence without an external solver | a systematic modelling error passes unnoticed | open by construction — this is what Gate 7 exists for |

## C. Port and measurement assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| C1 | A delta-gap is an adequate feed for anything we want to measure | wide-line S-parameters are meaningless | **falsified** — measured \|S21\| ~ 1e-8 on a 4-cell strip. Criterion moved from Gate 2 to Gate 5 |
| C2 | Port discontinuity can be calibrated out later with a thru-line method | systematic few-percent S-parameter error that never converges away | open — no calibration exists yet |
| C3 | 50 ohm reference impedance per port is an adequate default | needs per-port reference planes | implemented, untested |
| C4 | Two ports are enough to extract Z0 via sqrt(Z11^2 - Z12^2) | needs a multi-line or multi-thru method | open — untested with real ports |

## D. Effort and sequencing assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| D1 | Estimates assume one engineer who already knows MoM; 1.5x if learning on the job | plans underrun or overrun by 50% | open — no calibration |
| D2 | Phases are sequential and each gate is a hard stop, with no rework | schedule compresses or collapses | **falsified** — Gates 2 and 3 both required criterion changes after evidence |
| D3 | Gate criteria can be written before implementation and will hold | effort is spent on the wrong proof | **falsified** — the microstrip-Z0 gate was physically unachievable at its phase |
| D4 | The dense reference stays feasible as a test oracle | gate tests become too slow to run often | **falsified in degree** — 66 s at N=110, 281 s at N=256, so N was cut and the suite now takes ~128 s |
| D5 | Offset-table construction is a one-off cost, amortised over frequencies | the tool is unusable interactively | open — measured 146 s for a 100x100 grid, not yet amortised over a sweep |
| D6 | A 2x iteration reduction from a preconditioner is achievable | Gate 4 stays open | **measured 2026-12-15**: near-field band false (116 -> 236), full-plane circulant false (1153 -> 1265), **mask-aware overlapping Schwarz RAS true**: irregular stub-notch benchmark (3496 unknowns) plain GMRES not converged in 600 iterations -> 39 iterations (>=15.4x fewer). Gate 4 PASS; limited to single-plane planar blocks. |
| D7 | 20k unknowns represents a real board | the target is wrong in either direction | open — plausible for 100x100 mm at 10 GHz |
| D8 | Complex images are needed for the spatial kernel | a whole phase item is unnecessary | **revised** — dropped after measuring 4000 spectral evaluations per point; the FFT path never uses them |

## E. Validation assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| E1 | Dipole resonance at ~0.47 lambda with ~73 ohm proves propagation and radiation | the solver is only accidentally right | validated — measured 0.469 lambda, ~73 ohm |
| E2 | A matched stack and an air-over-PEC slab validate the layer recursion | sign or normalisation errors hide | validated — 1e-12 and 1e-16 against independent derivations |
| E3 | The TM0 pole validates the eps_r > 1 physics | the TM/TE mixture is wrong but resonant | **weak** — it exercises one eigenvalue, not the field solution |
| E4 | 1% area error is a good proxy for discretisation quality | S-parameters are worse than the proxy suggests | open |
| E5 | Reference data (commercial solver seat or a measured coupon) will be available at Gate 7 | the tool can never be certified | **open and unsecured** — no budget or coupon exists |

## F. Environment and process assumptions

| ID | Assumption | If wrong | Status |
|---|---|---|---|
| F1 | The working tree persists between sessions | total loss | **falsified** — the workspace was deleted by a mistyped recursive remove |
| F2 | Version control is unnecessary for a solo prototype | no undo, no history, no remote copy | **falsified** — no repository or remote existed; this is the single largest process failure |
| F3 | Document generators in a temp directory are enough to regenerate artefacts | documents are lost with the tree | revised — the generators survived, which is why the documents came back |
| F4 | Python 3.11 with numpy and scipy is available and stable | the project cannot run | validated on this machine |
| F5 | No GPU is required | performance target missed | open — CPU FFT currently meets the 2 s matvec target by a wide margin |

---

## What the falsified assumptions cost

| Assumption | Consequence |
|---|---|
| C1 delta-gap for lines | A phase-2 criterion was unachievable; the gate was rewritten and Z0 moved to phase 5 |
| D2/D3 gates written up front | Rework in two phases; the acceptance file needed a documented scope correction |
| D4 dense oracle feasible | Gate 4's N=2000 comparison was cut to N=49; the suite is now the slowest part of the project |
| D6 preconditioner benefit | Near-field band and full-plane circulant failed; mask-aware Schwarz RAS closed Gate 4 (>=15.4x fewer iterations on the irregular 3496-unknown benchmark) |
| D8 complex images needed | A phase-3 deliverable was removed after measuring its cost, not before planning it |
| F1/F2 persistence and VCS | The entire tree was lost and rebuilt by hand; the other 60-odd projects are still not recovered |

## What this implies for the next phase

Gate 5 depends on assumptions that are **all still open or falsified**: C1 says
the current port cannot measure a line, C2 says calibration is unproven, and C4
says the extraction method has never run with real ports. Phase 5 should
therefore start by proving the *port* on a known line before any PCB geometry is
attempted — and its estimate should be treated as the least reliable in the
plan, because it is the first phase whose central assumption (C1) has already
failed once.
