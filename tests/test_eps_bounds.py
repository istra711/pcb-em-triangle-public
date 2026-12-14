"""Physical bounds and the one exact answer a line extraction must reproduce.

These are the gates that would have caught the 2026-12-14 mistake: the
two-length fixture returned `eps_eff` above `eps_r`, and the fully embedded
stripline - whose answer is *exactly* `eps_r` - returned 3.93-4.33.
"""

from __future__ import annotations

import math

import pytest

from mom2d.eps_bounds import C0, effective_permittivity, require_physical_eps_eff
from mom2d.mode_port import beta_from_profile


def test_bound_rejects_above_material():
    with pytest.raises(ValueError):
        require_physical_eps_eff(3.83, 3.66)
    with pytest.raises(ValueError):
        require_physical_eps_eff(4.33, 3.66)


def test_bound_rejects_below_air():
    with pytest.raises(ValueError):
        require_physical_eps_eff(0.9, 3.66)


def test_bound_accepts_physical_values():
    assert require_physical_eps_eff(2.85, 3.66) == 2.85
    # the stripline sits exactly on the upper bound
    assert require_physical_eps_eff(3.66, 3.66) == 3.66


def test_effective_permittivity_from_beta():
    eps = 2.896
    beta = 2.0 * math.pi * 5e9 * math.sqrt(eps) / C0
    assert abs(effective_permittivity(beta, 5e9) - eps) < 1e-12


def test_estimator_returns_the_beta_it_was_given():
    cell = 0.25e-3
    n = 60
    beta = 2.0 * math.pi * 3e9 * math.sqrt(3.66) / C0
    gamma = 1j * beta
    x = (__import__("numpy").arange(n) + 1) * cell
    import numpy as np
    prof = np.exp(-gamma * x) + 0.4j * np.exp(gamma * x)
    got = beta_from_profile(prof, cell, 8, 48)
    assert abs(got / beta - 1.0) < 1e-10


def test_stripline_returns_eps_r():
    """The exact-answer gate: fully embedded stripline -> eps_eff == eps_r.

    Was ``xfail`` (4.56 / 5.19): ``current_profile`` summed every layer, so
    the meshed ground's return current entered the strip's profile.  With the
    strip layer alone the line returns 3.66 (ADR 0016, 2026-12-14).
    """
    from mom2d.mode_port import beta_from_profile, current_profile
    from mom2d.pad_fixture import line_with_local_pads

    cell = 0.25e-3
    f = 1e9
    r = line_with_local_pads(f, kind="sl", ncell=24, cell=cell, margin=6,
                             stitch_step=4, order=5, return_state=True)
    pm = r["pm"]
    assert pm.x is not None
    cur = r["block"].currents(pm.x[0])
    prof = current_profile(r["space"], cur, cell, layer=2)
    n = 24
    lo, hi = 6, n - 7
    beta = beta_from_profile(prof, cell, lo, hi)
    eps = effective_permittivity(beta, f)
    eps = require_physical_eps_eff(eps, 3.66)
    assert abs(eps / 3.66 - 1.0) < 0.01, eps
