"""Synthetic four-port even/odd TRL round trip.

Known even/odd error boxes are used to build 4-port Thru, Reflect, Line and DUT
measurements.  The same even/odd TRL and 50-ohm renormalisation used by
``tools/trl_4port.py`` must recover the unembedded DUT.

This is a validation utility; scikit-rf is optional.
"""

from __future__ import annotations

import sys

import numpy as np


def _u():
    return np.array([[1, 0, 1, 0], [1, 0, -1, 0],
                     [0, 1, 0, 1], [0, 1, 0, -1]], float) / np.sqrt(2)


def from_modes(e, o):
    u = _u()
    eo = np.zeros((4, 4), complex)
    eo[np.ix_([0, 2], [0, 2])] = e
    eo[np.ix_([1, 3], [1, 3])] = o
    return u.T @ eo @ u


def main() -> int:
    from mom2d.deembed import cascade_2port, ideal_line_s, s_to_abcd
    import skrf as rf

    z0 = 50.0
    f = rf.Frequency(1, 1, 1, unit="GHz")
    gamma = 0.02 + 1j * 40.0
    # Different fixture error boxes for even and odd modes.
    fe = ideal_line_s(60.0, 0.20 + 1j * 20.0, 0.002, z0)
    fo = ideal_line_s(40.0, 0.25 + 1j * 22.0, 0.003, z0)

    # Compose each mode separately: fixture -> ideal -> fixture.
    def embed_mode(s, fixture):
        return cascade_2port(cascade_2port(fixture, s, z0), fixture, z0)

    reflect = np.array([[1.0, 0.0], [0.0, 1.0]], complex)
    thru = np.array([[0.0, 1.0], [1.0, 0.0]], complex)
    line = ideal_line_s(50.0, gamma, 0.010, z0)
    dut = ideal_line_s(50.0, gamma, 0.020, z0)

    def measured(ideal):
        return from_modes(embed_mode(ideal, fe), embed_mode(ideal, fo))

    standards = {
        "thru": measured(thru),
        # A reflect standard is a termination at each reference plane, not a
        # cascade through two fixtures.  The ideal fixture is transparent on
        # reflection here, so the measured reflect is the ideal open.
        "reflect": from_modes(reflect, reflect),
        "line": measured(line),
    }
    measured_dut = measured(dut)

    u = _u()

    def modes(s):
        eo = u @ s @ u.T
        return eo[np.ix_([0, 2], [0, 2])], eo[np.ix_([1, 3], [1, 3])]

    calibrated = []
    for index in (0, 1):
        nets = [
            rf.Network(frequency=f, s=np.array([modes(standards[n])[index]]))
            for n in ("thru", "reflect", "line")]
        cal = rf.calibration.TRL(
            measured=nets, ideals=[None, +1.0, None],
            estimate_line=True)
        dut_n = rf.Network(frequency=f,
                           s=np.array([modes(measured_dut)[index]]))
        calibrated.append(cal.apply_cal(dut_n).s[0])
    recovered = from_modes(calibrated[0], calibrated[1])
    expected = from_modes(dut, dut)
    error = float(np.abs(recovered - expected).max())
    print("recovered first column", recovered[:, 0])
    print("expected first column", expected[:, 0])
    print(f"max |S_recovered - S_expected| = {error:.3e}")
    ok = error < 1e-8
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
