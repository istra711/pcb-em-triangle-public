# Layered frill -- closed (2026-11-06)

**Status: closed.  The 2.3 nH "port excess" is the line inductance omitted from
the parts sum.  No code changed.**

## Measured baseline

`via_line_two_port`, 10 cells, `nseg = 8`, 1 GHz, fr4 (`eps_r = 4.4`), `b = 0.3 mm`:

    z0   = 95.413 ohm
    S11  = 0.03135 + 0.08853j
    Zin  = 99.96 + 17.86j

## The parts sum

| piece | value |
|---|---|
| `L_via` each | 0.2836 nH |
| `2 L_via` | 0.5672 nH |
| `L_line` (4 mm, 1 cell wide, uniform mode) | **2.0491 nH** |
| predicted `X = w(2 L_via + L_line)` | **16.439 ohm** |
| measured `X` | **17.855 ohm** |
| residual | 1.42 ohm = 0.226 nH (**8.6 %**) |

The residual is inside the same 15 % reactance-sum band as
`test_via_port.test_reactance_is_the_sum_of_its_parts`.

## Retraction

The claim "the port adds 14.3 ohm / 2.3 nH that the via, junction and line do
not account for" is **wrong**.  The 14.3 ohm was the DUT minus `2 L_via` only,
so it counted the line's 2.05 nH (12.9 ohm) as a port artifact.  There is no
2.3 nH source excess: the frill is consistent with the via+line parts to 8.6 %.

The launch-inductance falsification (`tools/probe_reactance.py`, 0.235 nH)
stands, but it was answering a question that did not need to be asked.

## Consequence

Do **not** implement a layered frill "to remove the 2.3 nH".  A layered frill
may still be worth doing for general accuracy, but it is not the fix for an
excess that is actually the line.

## Gate to add

A frill-DUT reactance-sum test with the 4 mm line:
`X` against `w(2 L_via + L_line)` within 15 %, using the same uniform-mode
`L_line` as the shorted-line test.  That is the check that would have caught the
bookkeeping error.
