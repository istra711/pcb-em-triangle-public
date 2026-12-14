# Inner-layer via, interior copper planes and multi-plane FFT (2026-11-08)

**Status: implemented and gated.**

## What changed

- `vias[].to_layer = k` ends a via on an inner copper layer instead of the
  bottom PEC. The chain runs from the source layer to the target layer and is
  welded at **both** ends: the top to the source-layer copper and the bottom to
  the target-layer cell. A via without `to_layer` keeps the old bottom-PEC
  behaviour.
- `copper_z_mm` places a copper layer at an arbitrary z inside one dielectric
  layer. When several dielectric layers have the same eps_r, one equivalent
  layer with interior copper planes is the same transverse problem without a
  multi-dielectric via.
- The FFT operator already supports several planes: `build_tables` fills every
  ordered (z_obs, z_src) pair and `FFTOperator.matvec` applies them. The job
  `horizontal="fft"` path therefore runs the multi-plane FFT. The new gate
  compares it with the dense two-layer stripline (the same physics as one
  equivalent layer with interior copper).
- A via that crosses an inner ground plane is welded to that plane at its
  chain node when the plane has copper at the via cell; a clearance cell (no
  copper) passes through. This is needed for ground-return vias that cross an
  inner ground.
- Port construction now selects the copper band that actually reaches the
  domain edge when a row also contains an interior plane, and maps a port y to
  the cell containing it (`floor`) instead of the nearest cell index. The old
  `round` put a port at y = 0 into row 18 while the one-row trace occupied
  row 17, so a valid edge feed could be refused.

## Gates

`test_job.test_buried_stripline_dense`:
- top ground layer 0, stripline layer 1, bottom PEC at 0.5 mm;
- 164 unknowns, dense, 1 GHz;
- `|S21| = 0.988`, `|S11|^2 + |S21|^2 = 1` within 1e-3;
- `S21` phase -16.3 deg against the homogeneous stripline -13.8 deg (2.5 deg).

`test_job.test_signal_via_to_inner_layer`:
- top trace layer 0 -> signal via -> inner trace layer 1, both ends welded;
- 25 unknowns, 3 vertical elements (`nseg=2`), dense;
- `S21 = 0.086 + 0.168j` (`|S21| = 0.189`), reciprocal to 1.3e-10,
  passive.

`test_job.test_single_layer_stripline_multiplane_fft`:
- the same buried stripline as the dense test, but one equivalent 0.5 mm
  dielectric with `copper_z_mm = {"1": 0.25}` and `horizontal="fft"`;
- 164 unknowns; the multi-plane FFT reproduces `|S21| = 0.9878` and the
  -16.3 deg phase in 30.8 s (dense takes about 140 s).

`test_job.test_single_layer_copper_z_inner_via`:
- the signal-via test in one equivalent layer with `copper_z_mm`; it reproduces
  the two-layer dense `S21 = 0.086319 + 0.168836j` to 1e-5;
- 25 unknowns, 1 reported dielectric layer.

`test_job.test_grv_midplane_weld_matters`:
- a bottom-terminated via through an inner ground; copper at the via cell
  welds to the plane, a clearance cell does not; the input reflection changes
  by more than 1e-3.

`test_job.test_copper_z_validation`:
- `copper_z_mm` for a layer without copper, or outside the stack, is refused
  at load time.

## Remaining

- The job `line` port is a lumped strip-to-ground port, not a GCPW mode or
  coax feed with coplanar ground; a real edge feed remains open.
- The via is a single vertical element. A converged launch/via model and
  resolved antipads are open; the current model is not a matched transition.
- The equal-eps single-layer representation applies only when all dielectric
  layers have the same eps_r. A multi-dielectric stack still uses one layer per
  dielectric (the cross-layer path is implemented, but the via model is
  deferred, ADR 0014).

## Reproduce

    $env:PYTHONPATH='src'
    python tests/test_job.py JobRun.test_buried_stripline_dense
    python tests/test_job.py JobRun.test_single_layer_stripline_multiplane_fft
    python tests/test_job.py JobRun.test_single_layer_copper_z_inner_via
    python tests/test_job.py JobRun.test_grv_midplane_weld_matters
    python tests/test_job.py JobRun.test_copper_z_validation
