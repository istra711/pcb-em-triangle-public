"""ADR 0016: charge-neutral via welds.

The weld column ``h + w v`` must carry zero net charge.  The old default
(``w = +1`` on a strip end, stitches on full rooftops) did not, which made the
series via a capacitor and every stitching via a source/sink to the reference.
"""

import math

import numpy as np
import pytest

from mom2d.assembly import QuadratureConfig
from mom2d.basis import RooftopSpace, X
from mom2d.fft_ports import fft_solver
from mom2d.geometry import BBox, CellSet, GridSpec
from mom2d.greens.layered import LayeredGreen
from mom2d.multiport import Port, s_matrix
from mom2d.stackup import Layer, Stackup
from mom2d.transition import _chain
from mom2d.via_assembly import assemble_block
from mom2d.weld import (horizontal_charge, neutral_weight, segment_charge,
                        weld_charge_error)

CELL = 0.25e-3
H_TOP, H_PLATE = 0.254e-3, 1.278e-3


def _strip_space():
    grid = GridSpec(CELL, BBox(0, 0, 8 * CELL, 2 * CELL))
    m = np.zeros((2, 8), bool)
    m[:, 2:6] = True
    return RooftopSpace(CellSet(grid=grid, occupancy={0: m}),
                        terminals=((0, X, 2, 0), (0, X, 6, 0)))


def _find(space, ix, terminal):
    return next(k for k, u in enumerate(space.unknowns)
                if u.terminal == terminal and u.ix == ix and u.iy == 0)


def test_charges_of_the_bases():
    space = _strip_space()
    left = _find(space, 1, -1)     # strip starts at edge 2: ramp on cell 2
    right = _find(space, 5, +1)    # strip ends at edge 6: ramp on cell 5
    full = next(k for k, u in enumerate(space.unknowns) if not u.terminal)
    assert horizontal_charge(space, left) == -1.0
    assert horizontal_charge(space, right) == +1.0
    assert horizontal_charge(space, full) == 0.0
    chain = _chain(0.0, 0.5e-3, 0.0, 0.0, 0.1e-3, 2)
    assert segment_charge(chain[0]) == pytest.approx(-1.0)
    assert segment_charge(chain[1]) == pytest.approx(0.0, abs=1e-9)
    assert segment_charge(chain[-1]) == pytest.approx(+1.0)


def test_neutral_weight_and_refusal():
    space = _strip_space()
    chain = _chain(0.0, 0.5e-3, 0.0, 0.0, 0.1e-3, 2)
    right = _find(space, 5, +1)
    w = neutral_weight(space, right, chain[0])
    assert horizontal_charge(space, right) + w * segment_charge(chain[0]) == 0
    assert weld_charge_error(space, chain, {0: [(right, w)]}) == 0.0
    # The old default weight +1 is neutral only by accident of orientation.
    # A strip that *starts* at the via (ramp -1, the Gate 7 microstrip) with
    # the chain's top ramp (-1) gives -2: the "x2.73 corner charge".
    left = _find(space, 1, -1)
    assert weld_charge_error(space, chain, {0: [(left, 1.0)]}) == 2.0
    assert neutral_weight(space, left, chain[0]) == -1.0
    full = next(k for k, u in enumerate(space.unknowns) if not u.terminal)
    with pytest.raises(ValueError, match="full rooftop"):
        neutral_weight(space, full, chain[0])


def _plate_loop(f, neutral):
    """Plate over the bottom PEC, shorted at both x-ends by via rows."""
    nx, ny = 12, 6
    grid = GridSpec(CELL, BBox(0, 0, nx * CELL, ny * CELL))
    plate = np.ones((ny, nx), bool)
    terms = ([(1, X, 0, iy) for iy in range(ny)]
             + [(1, X, nx, iy) for iy in range(ny)])
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: np.zeros_like(plate),
                                                        1: plate}),
                         terminals=tuple(terms))
    green = LayeredGreen(Stackup((Layer("d", H_PLATE, eps_r=3.66),)),
                         top="open", bottom="pec")
    verts, merges, left = [], {}, []
    for edge in (0, nx):
        for iy in range(ny):
            k = next(i for i, u in enumerate(space.unknowns)
                     if u.terminal and u.layer == 1 and u.iy == iy
                     and u.ix == edge - 1)
            c = _chain(H_TOP, H_PLATE, edge * CELL, (iy + 0.5) * CELL,
                       0.1e-3, 2)
            first = len(verts)
            verts += c
            merges[first] = [(k, neutral_weight(space, k, c[0])
                              if neutral else 1.0)]
            if edge == 0:
                left.append(first + 1)
    lz = {0: 0.0, 1: H_TOP}
    block = assemble_block(space, verts, green, f, layer_z_m=lz,
                           merges=merges, n_z=11, order=5, horizontal="fft")
    solver = fft_solver(block, space, green, f, layer_z_m=lz,
                        cfg=QuadratureConfig(order=5))
    solver.direct_max = int(block.size)
    pm = s_matrix(block, [Port("end", tuple(left))], z0=50.0, freq_hz=f,
                  solver=solver)
    s = pm.s[0, 0]
    return 50.0 * (1 + s) / (1 - s), weld_charge_error(space, verts, merges)


def test_plate_loop_is_an_inductor():
    """A plate shorted to the PEC at both ends is a loop: inductive.

    Parallel-plate estimate mu0 d l / w = 1.257e-6 * 1.024e-3 * 3e-3 / 1.5e-3
    = 2.6 nH, less fringing.  The interior (full-rooftop) welds of the old
    stitching returned a capacitance for the same question.
    """
    f = 0.3e9
    z, err = _plate_loop(f, neutral=True)
    assert err == 0.0
    l_nh = z.imag / (2 * math.pi * f) * 1e9
    assert z.imag > 0.0
    assert 0.8 < l_nh < 3.0


def test_neutral_local_pad_transition_is_reciprocal_and_transmits():
    """The local-ground pad ports work when welded charge-neutrally.

    Small 4+4 cell transition at 1 GHz: the old local pads carried ~1 % of the
    port current; with neutral pad vias on the middle-plane boundary ramps the
    two-port is reciprocal to machine precision, passive and transparent.
    """
    from mom2d.ground_transition import transition_ground_plane

    r = transition_ground_plane(
        1e9, ncell_sl=4, ncell_msl=4, margin=2, order=2,
        neutral_welds=True, local_msl_port=True, local_sl_port=True,
        fft_direct=True)
    s = r.s
    assert abs(s[0, 1] - s[1, 0]) < 1e-12
    assert abs(s[0, 0]) < 0.05
    assert abs(s[1, 0]) > 0.99
    assert abs(s[0, 0]) ** 2 + abs(s[1, 0]) ** 2 <= 1.001
