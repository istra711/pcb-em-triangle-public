# Gate 7 wave results

Raw results of `tools/check_gate7_waves.py` (2026-12-14, ADR 0016), one JSON per
frequency and configuration (`<f>GHz_n<nside>_m<margin>_r<ring>_<neutral|legacy>.json`).

The stored files are the raw two-excitation matrices `S = B A^-1`: `s11`, `s21`,
`s12` and `s22`.  The published Gate 7 table in `validation/acceptance.md` and
`validation/gate7/SUMMARY.md` uses the reciprocity-symmetrised transmission

    |S21| = sqrt(|s21| * |s12|),
    arg S21 = mean phase of s21 and s12,

because |S11| and |S22| need no impedance and the assumed line impedances cancel
in the geometric mean.  `tools/check_gate7_waves_table.py` reconstructs the
published table from these raw files and the openEMS reference
`validation/reference/ems_strip2msl_5mm.csv` and checks every Gate 7 row.
