# ADR 0002 — Vertical ports: a microstrip port is a current through the substrate

Status: accepted; step 1 in progress
Date: 2026-10-27

**Progress (2026-10-27).** `LayeredGreen.plane_admittances` and
`plane_reflections` are implemented: one-sided admittances at an arbitrary plane
inside layer 0. Gated by `tests/test_phase6_kernel.py` (9 tests): the z = 0
reduction matches the existing interface kernel to 1e-12 for four stackups in
both polarisations, `Y_up` is independent of the layers below, `Y_dn`
transports consistently, and a PEC bottom face gives |r| = 1.

The **two-point transfer (z != z') was attempted and is not shipped.** A
source-plane construction was measured against all three gates:

| Gate | Result |
|---|---|
| reduce to the interface kernel at `z = z'` | **1e-12, pass** |
| image oracle, homogeneous slab over PEC | **1e-12, pass** |
| reciprocity `G(z,z') = G(z',z)` | **0.8%, FAIL** |

The construction is kept as `LayeredGreen._two_point` with a docstring stating
it is wrong, and `spectral()` refuses `z != z'`.

**The durable lesson:** the reduction gate and the image oracle were both blind
to this defect. The homogeneous slab has no dielectric interface above the
source, so it cannot expose a source-plane-versus-interface-referred error, and
a reduction only probes a single point. Only reciprocity saw it. The next
attempt needs interface-referred coefficients (image summation), and reciprocity
is the gate to watch.

**Second attempt: the Wronskian construction (2026-10-27).** Instead of
transporting reflection coefficients, build the two one-sided homogeneous
solutions directly — `u1` from the top boundary condition, `u2` from the bottom
— and write `g = -u1(z_<) u2(z_>) / W` with `W = u1 u2' - u1' u2`. This is the
standard Sturm-Liouville construction, so reciprocity is structural rather than
hoped for. Measured:

| Gate | Result |
|---|---|
| reciprocity `G(z,z') = G(z',z)` | **0.0 — exact, structural** |
| reduce to the interface kernel at `z = z'` | **1.2 relative — FAIL** |

The failure is precise and diagnosable: at `z = z' = 0` the construction yields
`(1+R1)(1+rd0) / (2 j kz (R1 - rd0))` where the verified kernel has
`(1+R1)(1+rd0) / (2 j kz (1 - R1 rd0))`. The two agree only when `R1 = 1` or
`rd0 = -1`, so the bottom-wall solution carries the wrong phase convention.
`plane_reflections` is also singular exactly at `z = t` (`tan(0)` in the
transport), which is where the bottom coefficient has to come from.

Not shipped. The construction is the right frame — it fixed reciprocity
exactly — but the boundary-solution convention must be derived rather than
guessed before the reduction gate will pass.

**Resolved 2026-10-27: the four-image transfer.** The Wronskian route was set
aside in favour of writing the answer as an explicit image sum, which exposes
the structure instead of hiding it in a normalisation:

```
G = [ e^{-jkz|z-z'|} + r1 e^{-jkz(z+z')}
      + R2 e^{-jkz(2t-z-z')} + r1 R2 e^{-jkz(2t-|z-z'|)} ]
    / (2 j kz (1 - r1 rd0))
```

with `r1` the top reflection at `z = 0`, `rd0` the bottom reflection referred to
`z = 0`, and the bottom *wall* coefficient `R2 = rd0 exp(2 j kz t)`.

Each property is then structural rather than fitted:

| Gate | Result |
|---|---|
| reciprocity: every exponential is symmetric in `z <-> z'` | **1e-15** |
| reduction at `z = z'`: numerator becomes `(1+r1)(1+rd0)` | **7e-15** |
| homogeneous slab over PEC (`r1 = 0`, `R2 = -1`): the image series | **3.5e-15** |

The earlier `(R1 - rd0)` denominator was the symptom, not the disease: it had no
geometric-series interpretation. `(1 - r1 rd0)` is the sum of round trips
`1 + r1 rd0 + (r1 rd0)^2 + ...`, which is what the physics demands.

`spectral()` now accepts any source/observer pair inside layer 0. `GAzz` and
`GAzx` remain `NaN`: they need the TM kernel with the opposite PEC image sign
and the mixed term respectively, which is the next piece of the vertical port.
Supersedes part of: `validation/acceptance.md` Gate 5 rationale

## Context

On a real board the microstrip layer sits above a dedicated ground layer. A port
therefore connects the strip on one side and the ground plane on the other, as a
**vertical** current through the substrate (a via, a probe, a coax centre pin).
It is not a break in the metal plane.

The current solver has no vertical direction at all:

| Piece | Today | Consequence |
|---|---|---|
| `greens/base.py` | `SpectralGF` has `GAzz`, `GAzx` | fields exist |
| `greens/layered.py:110` | `GAzz = MU0*f_te/(2j kz0)`, i.e. **equal to `GAxx`**; `GAzx = 0` | wrong by construction for a vertical source |
| `greens/layered.py:100` | raises for `z != 0` | source cannot sit inside a layer |
| `assembly.py:199` | one `z` for both bases, `spatial(rho, z, z, f)` | only coplanar pairs |
| `basis.py:21` | `axis ∈ {0, 1}` | no vertical unknown |

`GAzz = GAxx` is not a weak approximation, it is a TE value in a slot that
requires the TM kernel. Nothing reads it today, which is why no test fails. Any
vertical basis added on top of it would silently produce wrong physics.

Two things are *not* required, and this keeps the job finite:

- The ground plane does not need to be meshed. It stays a PEC boundary in the
  Green's function; the vertical current terminates on it.
- The port does not need a mode solver. A vertical delta gap plus a defined
  voltage/current pair is enough to measure a quasi-TEM line.

## Decision

Add vertical current support as its own phase, in this order, each step gated.

### 1. Generalise the kernel to embedded sources

`LayeredGreen.spectral(k_rho, z, z', f)` must accept `z, z'` anywhere in the
stack. The existing implementation already builds the TM/TE transmission-line
cascade bottom-up to `z = 0`; the generalisation is to *stop the cascade at the
source plane* and use the two one-sided reflection coefficients `R̃_up(z')` and
`R̃_dn(z')` there.

The spectral kernel becomes the two-sided form

    G̃(z, z') = (1 / (2 j k_z)) * [ e^{-j k_z |z - z'|}
                                   + R̃_up(z') e^{-j k_z (z + z')}
                                   + R̃_dn(z') e^{+j k_z (z + z')}
                                   + R̃_up R̃_dn e^{-j k_z (2 h - z - z')} ]

with the last term and the exponential arguments reduced to the correct form for
the chosen `z` axis convention (in this code the axis points *downwards* and the
strip is at `z = 0`). The same construction gives `GAxx`, `GAzz`, `GAzx` and `Gq`
by substituting the TE admittance for the vector potential and the TM admittance
for the scalar potential, as `_reflections` already does.

**Regression gate, non-negotiable:** with `z = z' = 0` the generalised kernel
must reproduce the current `spectral()` output to 1e-12, including the TM0 pole
position. If it does not, the embedded-source form is wrong.

### 2. Vertical basis

A vertical unknown is a pulse in `z` over one cell column:

    J = (I / (Δx Δy)) ẑ   on  [z_a, z_b] × (one cell)

so its divergence is a pair of point charges of `±I` at the two ends. That
changes the scalar-potential integral from an edge integral to a point charge,
and it couples a vertical unknown to the *cell* charges of horizontal rooftops,
not to their edge samples. The assembly therefore needs a third basis kind
(`axis = 2`) with its own divergence representation.

### 3. Assembly blocks

The operator becomes block structured by `(z, z')` pairs:

| Block | Kernel | Used by |
|---|---|---|
| (h, h) at `z = 0` | existing path, unchanged | all current tests |
| (v, v) at `(z, z')` | `GAzz`, `Gq` | via self and mutual terms |
| (h, v) at `(0, z')` | `GAzx`, `Gq` | port driving the strip |

Every block is translation invariant in the plane, so the FFT path keeps
working: one table set per `(z, z')` pair rather than one overall. For a board
with the strip at `z = 0` and one ground at `z = h`, that is three table sets,
not one per layer.

### 4. Vertical port

`VerticalPort(spec, cell, z_top, z_bottom)`:

- excitation: a vertical delta gap of `V` volts at the cell column
- current: the vertical coefficient at that column
- impedance: `V / I`, which already includes the via inductance because the via
  is a meshed conductor, not a lumped `jωL`

## Validation ladder

Each rung is a test, and no rung is skipped.

1. **Kernel reduction**: `z = z' = 0` matches the current kernel to 1e-12.
2. **Reciprocity of the vertical kernel**: `G(z, z') = G(z', z)` to 1e-12.
3. **Short monopole over PEC in a homogeneous medium**: input impedance against
   image theory. This is the exact case, so it is a real oracle, not a sanity
   check.
4. **Via in a homogeneous slab**: inductance against the Goldfarb–Pucel closed
   form, within the accuracy that formula actually has (a few percent).
5. **Microstrip with a vertical port**: Z0 against Hammerstad at 20 cells per
   substrate height. This is the Gate 5 criterion, and the first honest number
   the project will have for it.
6. **Passivity and reciprocity at port level**, which must hold exactly.

Until rung 5 passes, no microstrip S-parameter is published.

## Consequences

- `GAzz` must stop being a copy of `GAxx`. Until step 1 lands, it should be
  marked as unsupported rather than left as a plausible-looking wrong number.
- The FFT operator gains block structure; the existing horizontal-only path must
  stay bit-identical (regression).
- Gate 5 moves behind this work. The alternative — a lumped `jωL` via in series
  with a planar gap — is a calibrated fudge that cannot pass the Z0 criterion
  honestly, so it is rejected.

## Effort

1–2 weeks, with step 1 and its two regression gates roughly half of it. The
risk is not the algebra, it is the TM0 pole and the `z = 0` reduction: if the
generalised kernel disagrees there, no amount of downstream validation rescues
it.

## Amendment (2026-10-28) — the junction is built, rung 5 is not

The board and the geometry that is actually meshed are drawn in
`docs/figures/pcb-3d.png` (`examples/pcb_3d.py`): panel A is the 1.64 mm 4-layer
stackup with the microstrip on L1, the two port vias down to the L2 ground and one
through-via as context; panel B is the 2.5D cross-section the solver integrates —
one dielectric, strip at `z = 0`, PEC at `z = t`, vertical currents on cylinders of
radius `a`, and the delta gap at each via foot, which is the port.

### The delta gap has to go (2026-10-28)

Two-port S-parameters exist now (`src/mom2d/via_sparams.py`), and they expose the
port model rather than the physics. `|S11|` is 0.14-0.17 where the via inductance
alone predicts 0.019; the excess is a shunt capacitance of ~0.53 pF at each port
(constant to 6 % over 0.5-2 GHz, `Im Z_in < 0`), and — the part that decides it —
that capacitance **grows** by 30 % when the via is segmented 6 → 16 times.
A physical capacitance converges; this one sharpens. It is the same defect this
project already rejected in `ModalPort`: a cell-localised voltage source with a
charge singularity.

So the port must become a **real gap of fixed height**: the via stops `h_g` short
of the ground layer, the driving field `V/h_g` is integrated over that gap, and
only the *mesh* is refined. That is the "vertical gap at the via foot" route this
ADR opened with; the delta gap was the shortcut, and it is now measured to be
wrong. `tools/check_port_reflection.py` fails until it is replaced.

### The finite gap was built, and it is not enough (2026-10-29)

The paragraph above is **half retracted**. The finite gap exists
(`via_line_two_port(gap_m=...)`, port current `b^T x`, `gap_m = 0` reproduces the
delta gap exactly) and it halves the excess -- `C_eff` 0.53 -> 0.26 pF, `|S11|`
0.156 -> 0.076 at `nseg = 8` -- but it does not converge:

* `C_eff` still grows with refinement: 0.257 / 0.268 / 0.358 pF at `nseg`
  8 / 16 / 32 (+39 %);
* it depends on the arbitrary gap height: 0.893 / 0.481 / 0.358 / 0.229 pF for
  `h_g` = 0.05 / 0.10 / 0.20 / 0.40 mm, i.e. `C_eff ~ K/h_g` with `K ~ 0.07 pF mm`.

Both follow from the source being *electric*: the impressed field steps at the gap
edge (a charge singularity, hence the refinement drift) and the gap is itself a
lumped capacitor of size `~ K/h_g`. No choice of `h_g` makes this a converged
number.

So the fix is **not** an electric gap. It is the magnetic frill of the coax
aperture -- a source whose field is divergence-free in the aperture plane and
therefore deposits no charge -- which is a design of its own and needs ADR 0007.
Until then `tools/check_port_reflection.py` fails (it now also checks that
`C_eff` is independent of the gap height), and the S-parameters in Gate 5 carry a
port error of `|S11| ~ 0.08` that is *not* physics.



Rung 5 above assumed the strip/via corner could be assembled once the vertical
kernel existed. It could not: see ADR 0006. The missing pieces were *basis*
pieces, not kernel pieces — a via that carries current at both terminals, and a
strip basis whose peak can sit on the strip's end edge. Without the latter, a
via welded at a rooftop peak shares the junction with a falling half-cell whose
charge grows as the cell shrinks; measured `-425 -> -577 ohm` while refining, and
`+17.2 ohm` for the same loop once the ramp is used.

What the amendment fixes and what it does not:

- **Fixed**: the junction conducts. A shorted line is inductive, the same line
  open is capacitive, and the reactance grows with length (1.74x for 2x length).
- **Fixed, second pass**: `Z0` is still not quoted, but nothing stands in the
  way of measuring it any more. Two readings of the line inductance were wrong
  in turn -- "a fifth of `mu0*h/w`" (wide-strip limit used as the reference) and
  "a 15-25 % bias" (an infinite-line `L'` compared with a strip 2.5 h long).
  With the end effect removed by the interior slope the model is 1.01-1.04x
  Hammerstad across `w/h = 0.25 .. 2`, on the right side of the variational
  bound. Rung 5 has its number: `Z0 = sqrt(L'/C')` from the model's own interior
  slopes reads **96.5 ohm vs Hammerstad's 95.4 (+1.2 %)** at `w/h = 0.5` and 8
  cells per substrate height -- inside the 2 % criterion -- and 98.6 (+3.4 %) at
  2 cells, so what remains is mesh refinement, not physics. The transverse
  profile turned out not to matter for a symmetric strip; the variational
  machinery stays for asymmetric cross-sections. `Z0` needed no port, no long
  line and no termination after all.

The lumped `j*omega*L` alternative stays rejected: it would have hidden exactly
this defect.
