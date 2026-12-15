"""Gate 6 helpers: complex propagation constant, loss formulas, image theory."""

from __future__ import annotations

import math
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from mom2d.conductor import surface_impedance
from mom2d.mode_port import beta_from_profile, gamma_from_profile
import check_copper_loss_band as copper
import check_loss_band as loss
import check_radiation as radiation


def test_gamma_from_profile_recovers_lossy_two_wave():
    gamma = 0.35 + 40.0j
    cell = 0.25e-3
    k = np.arange(20)
    x = k * cell
    a, b = 1.2 + 0.3j, -0.4 - 0.2j
    prof = a * np.exp(-gamma * x) + b * np.exp(gamma * x)
    got = gamma_from_profile(prof, cell, 4, 15)
    assert got.real == pytest.approx(0.35, rel=1e-9)
    assert abs(got.imag) == pytest.approx(40.0, rel=1e-9)
    assert beta_from_profile(prof, cell, 4, 15) == pytest.approx(
        40.0, rel=1e-9)


def test_gamma_from_profile_validation():
    with pytest.raises(ValueError):
        gamma_from_profile(np.ones(3), 1e-3, 1, 2)
    with pytest.raises(RuntimeError):
        gamma_from_profile(np.zeros(8), 1e-3, 2, 6)


def test_copper_alpha_uses_the_factor_two_power_relation():
    w, z0 = 0.4e-3, 95.4127
    want = surface_impedance(1e9).real / (2.0 * z0 * w)
    got = copper.alpha_copper(1e9, z0, w)
    assert got == pytest.approx(want, rel=1e-14)
    assert got == pytest.approx(0.1081, abs=1e-4)
    # the old check's R_s/(Z0 w) was twice this
    assert got != pytest.approx(2.0 * got, rel=1e-3)


def test_dielectric_alpha_scales_with_frequency_and_tand():
    a1 = loss.alpha_want(1e9, 0.01)
    assert a1 == pytest.approx(0.2005, abs=1e-4)
    assert loss.alpha_want(2e9, 0.01) == pytest.approx(2.0 * a1, rel=1e-14)
    assert loss.alpha_want(1e9, 0.02) == pytest.approx(2.0 * a1, rel=1e-14)
    assert copper.alpha_dielectric(1e9, 4.4, 3.057, 0.02) \
        == pytest.approx(0.3191, abs=1e-4)


def test_image_dipole_factor_reference_values():
    assert radiation.image_dipole_factor(0.0) == 0.0
    assert radiation.image_dipole_factor(0.25) == pytest.approx(1.1713,
                                                                abs=2e-3)
    assert radiation.image_dipole_factor(0.5) == pytest.approx(0.9452,
                                                               abs=2e-3)
    # small-h limit is positive and quadratic in h/lambda
    f1 = radiation.image_dipole_factor(0.01)
    f2 = radiation.image_dipole_factor(0.02)
    assert f1 > 0.0
    assert f2 / f1 == pytest.approx(4.0, rel=1e-2)
