# ADR 0014 multi-dielectric via results

Raw result of `tools/check_multidielectric_via.py` (2026-12-15) in
`multidielectric_via.json`.

Stack: 0.4 mm `eps_r=4.4` over 0.4 mm `eps_r=2.2`, top open, bottom PEC,
via radius 0.1 mm, 1 GHz.

| Gate | Result |
|---|---|
| 1 | tree/loop basis: `cond(Z)` 2.48e4 -> 75, `|Ze|/|Zm|` 3.41e4 -> 15, port `L` 0.292610 nH unchanged (`tools/check_via_charge_basis.py`) |
| 2 | 2-eps `L` = 0.282194 .. 0.284083 nH over `n_z=10/18/26`, `nseg=2/4/8`; spread 0.67 %, worst error 0.50 % vs analytic 0.2836 nH |
| 3 | 2-eps two-port S: residual 9.15e-10, reciprocity 8.81e-12, max column power 0.999995 |
| 4 | two-material board NEXT/FEXT unchanged: -67.65/-67.59 dB, -68.71/-67.93 dB; reciprocity 2.52e-8 |

Reproduce:

    $env:PYTHONPATH='src'
    python tools/check_via_charge_basis.py
    python tools/check_multidielectric_via.py --out validation/adr0014/multidielectric_via.json
    python tools/check_multilayer.py
