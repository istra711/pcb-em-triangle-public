# Via-port convergence -- h/R, not nseg (2026-11-06)

**Status: measured.  The "22 % nseg drift" is a basis-validity artifact at
`h/R = 0.25`, not a physical non-convergence.  A guard is added; the report
claim is retracted in the next docs pass.**

## Measurement

Frill DUT, 10 cells, 4 mm line, `n_z = 41`, 1 GHz, fr4 (`eps_r = 4.4`),
`radius = 0.1 mm`, `height = 0.8 mm`:

| nseg | h/R | \|S11\| | passivity | Im Zin |
|---|---|---|---|---|
| 4 | 2.00 | 0.09430 | 0.99957 | 17.970 |
| 8 | 1.00 | 0.09391 | 0.99947 | 17.855 |
| 12 | 0.67 | 0.09369 | 0.99922 | 17.824 |
| 16 | 0.50 | 0.09590 | 0.99862 | 18.256 |
| 32 | 0.25 | 0.11434 | 0.99633 | 22.007 |

The table effect at fixed `nseg = 8`:

| n_z | \|S11\| | Im Zin |
|---|---|---|
| 9 | 0.09695 | 18.497 |
| 21 | 0.09565 | 18.212 |
| 41 | 0.09391 | 17.855 |

## Reading

* `n_z` is **not** the driver: 3 % in `|S11|` and 0.6 ohm over `n_z` 9 -> 41.
* The `nseg` drift tracks `h/R = (height/nseg)/radius`.
* `h/R >= 2/3` (nseg <= 12): `|S11|` 0.09430 / 0.09391 / 0.09369, a 0.6 %
  spread; `Im Zin` 17.970 / 17.855 / 17.824, a 0.15 ohm spread.
* `h/R = 0.5` (nseg = 16): 2.1 % and 0.43 ohm, passivity 0.99862.
* `h/R = 0.25` (nseg = 32): 19 % and 3.8 ohm, passivity 0.99633.

The tent charge density is `+/-1/h` and the aperture current is the tent peak;
as `h/R` falls, the near-field electric/magnetic cancellation and the aperture
readout degrade.  The model is valid for `h >= R/2`, and best for `h >= 2R/3`.

## Decision

* **Retract** the "nseg not converged" claim: the 22 % is the `h/R = 0.25`
  point, outside the basis validity.
* **Guard** the via chain: refuse `height/nseg < radius/2` with a clear error.
  For this geometry that allows nseg <= 16 and refuses nseg = 32.
* The S-parameters are quotable in the valid range with a 2 % `|S11|` band
  (`h >= R/2`) or 0.6 % (`h >= 2R/3`).

## Gates

1. nseg 4 / 8 / 12: `|S11|` spread < 1 %, `Im Zin` spread < 0.2 ohm.
2. nseg = 16: `< 3 %`; nseg = 32: refused by the guard.
3. The existing `test_frill` nseg 8 -> 16 drift gate (< 5 %) stays.

## Next

* Add the guard in the via-chain builder and a test that nseg = 32 is refused.
* Retract the "22 % nseg" claim in the EN/DE reports: the remaining open item
  is the basis for `h < R/2`, not a physical drift.
