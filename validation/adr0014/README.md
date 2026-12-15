# ADR 0014 multi-dielectric via results

Raw result of `tools/check_multidielectric_via.py` (2026-12-15) in
`multidielectric_via.json`.

Stack: 0.4 mm `eps_r=4.4` over 0.4 mm `eps_r=2.2`, top open, bottom PEC,
via radius 0.1 mm, 1 GHz.

| Gate | Result |
|---|---|
| 1 | tree/loop basis: `cond(Z)` 2.48e4 -> 75, `|Ze|/|Zm|` 3.41e4 -> 15, port `L` 0.292610 nH unchanged (`tools/check_via_charge_basis.py`) |
| 2 | 2-eps `L` = 0.295007 .. 0.296979 nH over `n_z=10/18/26`, `nseg=2/4/8`; spread 0.70 %, worst error 4.71 % vs analytic 0.2836 nH |
| 3 | 2-eps two-port S: residual 9.66e-10, reciprocity 2.73e-11, max column power 0.999993 |
| 4 | two-material board NEXT/FEXT unchanged: -67.65/-67.59 dB, -68.71/-67.93 dB; reciprocity 2.52e-8 |

Robustness (`robustness.json`, `tools/check_multidielectric_robustness.py`):
equal-eps thickness splits 0.25/0.55 and 0.55/0.25 give L=0.29560/0.29584 nH;
unequal 2-layer 0.25 mm eps 4.4 / 0.55 mm eps 2.2 gives L=0.312347 nH;
3-layer 0.20/0.30/0.30 mm eps 4.4/3.0/2.2 gives L=0.279376 nH; signal via to
inner layer 2 across two interfaces (N=25) gives residual 1.47e-14,
reciprocity 1.64e-7, column power 1.000008, |S21|=0.0927 -> PASS.

Reproduce:

    $env:PYTHONPATH='src'
    python tools/check_via_charge_basis.py
    python tools/check_multidielectric_via.py --out validation/adr0014/multidielectric_via.json
    python tools/check_multidielectric_robustness.py --out validation/adr0014/robustness.json
    python tools/check_multilayer.py
