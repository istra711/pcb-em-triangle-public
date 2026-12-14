# ADR 0007 — the port is a magnetic frill, and it converges

**Status: OPEN, but the qualitative defect is fixed.** The port capacitance no
longer depends on the mesh. A residual `+18.7 ohm` of launch reactance (2.4 nH)
above the expected `+3.6` remains, so `|S11| = 0.098` where `~0.02-0.03` is
expected -- one open item, not the old divergence.

## What was wrong

An electric gap (delta, or spread over a fixed height `h_g`) charges the gap it
sits in. Measured, `tools/check_port_reflection.py`:

| | delta gap | finite gap 0.2 mm |
|---|---|---|
| `C_eff` at `nseg` 8 | 0.53 pF | 0.26 pF |
| drift, `nseg` 8 -> 32 | +30 % (6 -> 16) | +39 % |
| dependence on the drive geometry | -- | 136 % over `h_g` 0.05..0.4 mm |

`C_eff ~ K/h_g` with `K ~ 0.07 pF mm`: the gap *is* a lumped capacitor whose value
is a modelling parameter. No `h_g` converges, and the step in the impressed field
is a charge singularity that sharpens under refinement.

## The frill

A coax with inner conductor = the via and outer conductor = the ground plane feeds
through the annulus `a < rho < b` in the ground plane. The TEM aperture field is
`E_rho = V/(rho ln(b/a))`, so the equivalent magnetic current is
`M_phi = -V/(rho ln(b/a))`. Integrating the dual of the on-axis field of an
electric loop gives the axial field that drives the via:

    E_z(z) = (1/(2 ln(b/a))) ( e^{-jk R_a}/R_a - e^{-jk R_b}/R_b )
    R_a = hypot(a, t-z),  R_b = hypot(b, t-z),  k = k0 sqrt(eps_r)

per unit coax volt. `src/mom2d/frill.py`; the substrate wavenumber is used because
the frill radiates into the substrate (the top interface's reflection belongs to
the MoM response, so this is an approximation for the *source* only).

Checks on the formula, not on its plausibility: the static limit agrees with a
direct quadrature of the annulus to **3.2e-14**, and the far field decays as
`1/d^3` (magnetic dipole) with the measured ratios 3.34 and 7.95 for distance
ratios 1.5 and 2.

## Measured (0.4 mm line, 4 mm, 0.8 mm FR-4, 1 GHz, `a` = 0.1 mm, `b` = 0.3 mm)

| `nseg` | `abs(S11)` | `Z_in` [ohm] | passivity |
|---|---|---|---|
| 8 | 0.0970 | 99.81 + 18.50j | 0.9995 |
| 16 | 0.0979 | 99.87 + 18.67j | 0.9995 |
| 32 | 0.1009 | 100.18 + 19.25j | 0.9992 |

**+4 % over a 4x refinement**, against +39 % for the electric gap. Antipad sweep at
`nseg = 16`: `b` = 0.2/0.3/0.5/1.0 mm -> `abs(S11)` 0.093/0.098/0.106/0.125, i.e.
weak and monotone -- a *physical* parameter (the coax impedance changes), not a
numerical one.

## The port current had to change too

For a frill the port current is the coax's inner-conductor current **at the
aperture**, i.e. the via current where it meets the ground plane. The
reaction-consistent `b^T x` equals that only if the frill is the exact aperture
field; with the homogeneous-substrate approximation it is not, and using it costs
phantom reactance -- measured:

| readout | `abs(S11)` | `Z_in` |
|---|---|---|
| `b^T x` | 0.3127 | 101.84 + 64.59j |
| aperture coefficient | 0.0979 | 99.87 + 18.67j |

So `via_line_two_port(frill_b=...)` reads the aperture coefficient. (For the *gap*
source the two coincide exactly, which is why the delta-gap regression still
holds.)

## What is still open

`Z_in = 99.9 + 18.7j` where the DUT (via + matched line + via) should be
`96.5 + 3.6j`: `+15 ohm` of reactance, 2.4 nH, above the two vias' 0.57 nH. It is
converged, so it is not a discretisation artefact; the candidates are the launch's
own inductance (a real effect, but 2.4 nH is a lot for a 0.8 mm board) and the
homogeneous-substrate approximation in the frill's field.

Until that is separated, the S-parameters of Gate 5 are **not quoted**. What *is*
established is the qualitative point that blocked them: a port whose answer does
not depend on the mesh, with a physical geometry parameter instead of a numerical
one.
