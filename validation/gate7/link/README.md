# AP 3c — 6 mm isolated link, AP 3b one-row junction rule

Job: 6 mm microstrip on L0, 6 mm stripline on L2, middle ground with a 0.4 mm
antipad, one through-via at (4.75, 2.75) mm, 0.5 mm cells, dense path,
`nseg=2`, `n_z=11`.

`solver.via_surface` = `{excess: "surface", excess_f_hz: 1e6, hybrid: true,
self: true}`.  A single attached row keeps the full axis surface cross (the
1-D contact limit); two or more rows use the variable cross on the attached
rows only.

| f/GHz | `|S11|` | `|S21|` | power |
|---:|---:|---:|---:|
| 1 | 0.6829 | **0.7305** | 1.00000 |
| 3 | 0.1791 | **0.9838** | 0.99985 |
| 5 | 0.1150 | **0.9926** | 0.99857 |

AP 3c requires `|S21| > 0.9` at all three; 3 and 5 GHz pass, 1 GHz fails on
the series-via charge (ADR 0015).  A 0.25 mm / two-row version at 1 GHz gives
0.549, so the 1 GHz failure is not the 0.5 mm mesh.

The `*.json` job and `*.report.json` files are the exact inputs/outputs; the
`*.s2p` files are the Touchstone results.
