"""Gate 7 without port references: series-gap sources and wave extraction.

ADR 0016.  This is the Gate 7 measurement: no pad, no pad via and no line port
enters the result, and every via is welded charge-neutrally
(the default; ``--legacy-welds`` reproduces the old welds).

The Gate 7 stripline -> microstrip transition (published openEMS geometry:
0.5 mm strips, 0.254 / 0.512 / 0.512 mm, eps_r 3.66, via r 0.25 mm, antipad
r 0.625 mm, middle ground stitched to the bottom PEC at the side edges) is
fed by a **series gap in each line**, far from the via.  A series gap needs no
reference conductor, so no pad, pad via or bottom-PEC return enters the result.

S is read from the waves on the strips only (layer 0 / layer 2 currents):
on each line the current between source and via is fitted to
``I = p e^{-j beta xi} + q e^{+j beta xi}`` with ``xi`` pointing toward the
via and ``xi = 0`` at the 5 mm reference plane.  Power waves follow from
``a = sqrt(Z) p``, ``b = -sqrt(Z) q``; two excitations give ``S = B A^-1``.
|S11| and |S22| need no Z; S21 carries sqrt(Z_msl / Z_sl).

    python gate7_waves.py 5e9 [ncell_side] [margin]
"""
from __future__ import annotations

import json
import math
import sys
import time

import numpy as np

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mom2d.assembly import QuadratureConfig  # noqa: E402
from mom2d.basis import RooftopSpace, X, Y
from mom2d.weld import neutral_weight, weld_charge_error  # noqa: E402
from mom2d.fft_ports import fft_solver  # noqa: E402
from mom2d.geometry import BBox, CellSet, GridSpec  # noqa: E402
from mom2d.greens.layered import LayeredGreen  # noqa: E402
from mom2d.ground_transition import ground_mask, nearest_rooftop  # noqa: E402
from mom2d.multiport import Port, s_matrix  # noqa: E402
from mom2d.stackup import Layer, Stackup  # noqa: E402
from mom2d.transition import _chain  # noqa: E402
from mom2d.via_assembly import assemble_block  # noqa: E402
from mom2d.ground_transition import _find  # noqa: E402

C0 = 299792458.0
CELL = 0.25e-3
EPS_R, H_MSL, H_SL = 3.66, 0.254e-3, 0.512e-3
VIA_R, AP_R = 0.25e-3, 0.625e-3
Z_SL, Z_MSL = 52.28, 52.90          # CST port modes (validation/gate7/cst)
REF_MM = 5.0


def build(f, nside=40, margin=12, ny=2, nseg=2, order=5, stitch_step=4,
          src_from_end=6, with_via=True, ring=0, ring_r=1.0e-3,
          neutral_welds=False):
    nx = 2 * nside
    nrow = ny + 2 * margin
    y0 = -margin * CELL
    grid = GridSpec(CELL, BBox(0.0, y0, nx * CELL, y0 + nrow * CELL))
    rows = list(range(margin, margin + ny))
    jv = nside                      # via plane = edge index nside
    x_v = jv * CELL
    y_v = (margin + 0.5 * ny) * CELL + y0
    gs = src_from_end               # sl gap cell
    gm = nx - 1 - src_from_end      # msl gap cell
    sl = np.zeros((nrow, nx), bool)
    msl = np.zeros((nrow, nx), bool)
    for iy in rows:
        sl[iy, 0:gs] = True
        sl[iy, gs + 1:jv] = True
        msl[iy, jv:gm] = True
        msl[iy, gm + 1:nx] = True
    gnd = ground_mask(grid, (x_v, y_v), AP_R)
    terms = []
    for iy in rows:
        terms += [(2, X, gs, iy), (2, X, gs + 1, iy), (2, X, jv, iy),
                  (0, X, jv, iy), (0, X, gm, iy), (0, X, gm + 1, iy)]
    stitch_ix = [ix for ix in range(2, nx, stitch_step)]
    if neutral_welds:
        for ix in stitch_ix:
            terms += [(1, Y, 0, ix), (1, Y, nrow, ix)]
    space = RooftopSpace(CellSet(grid=grid, occupancy={0: msl, 1: gnd, 2: sl}),
                         terminals=tuple(terms))

    def term(layer, edge, iy, side):
        # every terminal at ``edge`` is stored with ix = edge - 1; side -1 is
        # the ramp on the left cell (terminal +1), +1 the right cell (-1)
        want = 1 if side < 0 else -1
        hits = [k for k, u in enumerate(space.unknowns)
                if u.terminal == want and u.layer == layer and u.axis == X
                and u.iy == iy and u.ix == edge - 1]
        if len(hits) != 1:
            raise RuntimeError((layer, edge, iy, side, hits))
        return hits[0]

    t_total = H_MSL + 2 * H_SL
    z_gnd, z_sl = H_MSL, t_total - H_SL
    green = LayeredGreen(Stackup((Layer("d", t_total, eps_r=EPS_R),)),
                         top="open", bottom="pec")
    verticals, merges = [], {}
    if with_via:
        junc_msl = [_find(space, 0, jv, iy) for iy in rows]
        junc_sl = [_find(space, 2, jv, iy) for iy in rows]
        chain = _chain(0.0, z_sl, x_v, y_v, VIA_R, nseg)
        verticals = list(chain)
        if neutral_welds:
            merges = {0: [(k, neutral_weight(space, k, chain[0]))
                          for k in junc_msl],
                      len(chain) - 1: [(k, neutral_weight(space, k, chain[-1]))
                                       for k in junc_sl]}
        else:
            merges = {0: [(k, 1.0) for k in junc_msl],
                      len(chain) - 1: [(k, 1.0) for k in junc_sl]}
    for ix in stitch_ix:
        for iy in (0, nrow - 1):
            if not gnd[iy, ix]:
                continue
            xs, ys = grid.cell_centre(ix, iy)
            if neutral_welds:
                # land on the plane's boundary edge: a terminal ramp there
                edge = 0 if iy == 0 else nrow
                ys = y0 + edge * CELL
                hit = [k for k, u in enumerate(space.unknowns)
                       if u.terminal and u.layer == 1 and u.axis == Y
                       and u.ix == ix and u.iy == edge - 1]
                assert len(hit) == 1, hit
            sc = _chain(z_gnd, t_total, xs, ys, VIA_R, max(2, nseg // 2))
            first = len(verticals)
            verticals.extend(sc)
            if neutral_welds:
                merges[first] = [(hit[0], neutral_weight(space, hit[0], sc[0]))]
            else:
                merges[first] = [(nearest_rooftop(space, 1, xs, ys), 1.0)]
    for k in range(int(ring)):
        a = 2 * math.pi * (k + 0.5) / ring
        xs, ys = x_v + ring_r * math.cos(a), y_v + ring_r * math.sin(a)
        sc = _chain(z_gnd, t_total, xs, ys, VIA_R, max(2, nseg // 2))
        first = len(verticals)
        verticals.extend(sc)
        merges[first] = [(nearest_rooftop(space, 1, xs, ys), 1.0)]
    if neutral_welds:
        err = weld_charge_error(space, verticals, merges)
        if err > 1e-9:
            raise RuntimeError(f"weld charge {err} is not neutral")
    lz = {0: 0.0, 1: z_gnd, 2: z_sl}
    block = assemble_block(space, verticals, green, f, layer_z_m=lz,
                           merges=merges, n_z=11, order=order,
                           horizontal="fft", allow_shared_h=False)
    solver = fft_solver(block, space, green, f, layer_z_m=lz,
                        cfg=QuadratureConfig(order=order))
    solver.direct_max = int(block.size)
    # series gaps: + on the ramp left of the gap, - on the ramp right of it
    p_sl = Port("sl", tuple(term(2, gs, iy, -1) for iy in rows),
                horizontal=True, sign=1.0,
                negative_olds=tuple(term(2, gs + 1, iy, +1) for iy in rows))
    p_msl = Port("msl", tuple(term(0, gm, iy, -1) for iy in rows),
                 horizontal=True, sign=1.0,
                 negative_olds=tuple(term(0, gm + 1, iy, +1) for iy in rows))
    pm = s_matrix(block, [p_sl, p_msl], z0=50.0, freq_hz=f, solver=solver)
    geo = dict(nx=nx, jv=jv, gs=gs, gm=gm, n=int(block.size))
    return space, block, pm, geo


def strip_profile(space, cur, layer, nx):
    prof = np.zeros(nx + 1, complex)
    for i, u in enumerate(space.unknowns):
        if u.axis == X and u.layer == layer:
            prof[u.ix + 1] += cur[i]   # rooftop u.ix peaks at edge u.ix + 1
    return prof


def fit_waves(prof, edges, x_edges, beta):
    """Least squares I = p e^{-j b xi} + q e^{+j b xi} on the given edges."""
    xi = np.asarray(x_edges)
    m = np.stack([np.exp(-1j * beta * xi), np.exp(1j * beta * xi)], 1)
    sol, res, *_ = np.linalg.lstsq(m, prof[edges], rcond=None)
    fit = m @ sol
    rel = np.linalg.norm(fit - prof[edges]) / np.linalg.norm(prof[edges])
    return sol[0], sol[1], rel


def beta_fit(prof, edges):
    k = np.asarray(edges)[1:-1]
    num = np.sum((prof[k - 1] + prof[k + 1]) * np.conj(prof[k]))
    den = np.sum(np.abs(prof[k]) ** 2)
    s = num / den
    d = np.sqrt(s * s - 4 + 0j)
    q = 0.5 * (s + d) if abs(0.5 * (s + d)) <= abs(0.5 * (s - d)) else 0.5 * (s - d)
    return abs((-np.log(q) / CELL).imag)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("freq", type=float)
    ap.add_argument("--nside", type=int, default=40,
                    help="cells per line (stripline and microstrip)")
    ap.add_argument("--margin", type=int, default=12)
    ap.add_argument("--ring", type=int, default=0,
                    help="diagnostic: extra ground vias around the antipad")
    ap.add_argument("--legacy-welds", action="store_true",
                    help="old welds (weight +1, stitches on full rooftops)")
    a = ap.parse_args(argv)
    f, nside, margin, ring = a.freq, a.nside, a.margin, a.ring
    neu = not a.legacy_welds
    t0 = time.time()
    space, block, pm, g = build(f, nside=nside, margin=margin, ring=ring,
                                neutral_welds=neu)
    t1 = time.time()
    nx, jv, gs, gm = g["nx"], g["jv"], g["gs"], g["gm"]
    guard = 6                                   # 1.5 mm from source / via
    e_sl = list(range(gs + 1 + guard, jv - guard + 1))
    e_msl = list(range(jv + guard, gm - guard + 1))
    k0 = 2 * math.pi * f / C0
    A = np.zeros((2, 2), complex)
    B = np.zeros((2, 2), complex)
    diag = []
    for exc in range(2):
        cur = block.currents(pm.x[exc])
        psl = strip_profile(space, cur, 2, nx)
        pms = strip_profile(space, cur, 0, nx)
        b_sl = beta_fit(psl, e_sl)
        b_ms = beta_fit(pms, e_msl)
        # xi toward the via, 0 at the reference plane
        x_ref_sl = jv * CELL - REF_MM * 1e-3
        x_ref_ms = jv * CELL + REF_MM * 1e-3
        xi_sl = np.array(e_sl) * CELL - x_ref_sl
        xi_ms = x_ref_ms - np.array(e_msl) * CELL
        p1, q1, r1 = fit_waves(psl, e_sl, xi_sl, b_sl)
        # on the msl side the +x current is -(current toward the via)
        p2, q2, r2 = fit_waves(-pms, e_msl, xi_ms, b_ms)
        A[:, exc] = [math.sqrt(Z_SL) * p1, math.sqrt(Z_MSL) * p2]
        B[:, exc] = [-math.sqrt(Z_SL) * q1, -math.sqrt(Z_MSL) * q2]
        pgnd = strip_profile(space, cur, 1, nx)
        net_sl = pgnd[(gs + jv) // 2] / psl[(gs + jv) // 2]
        net_ms = pgnd[(jv + gm) // 2] / (pms[(jv + gm) // 2])
        print(f"  exc {exc}: middle-plane net current / strip: sl region "
              f"{net_sl:.3f}, msl region {net_ms:.3f}")
        diag.append(dict(eps_sl=(b_sl / k0) ** 2, eps_msl=(b_ms / k0) ** 2,
                         fit_res_sl=r1, fit_res_msl=r2))
    S = B @ np.linalg.inv(A)
    # The line impedances enter only S21/S12 (sqrt(Z_msl/Z_sl)).  The
    # physical network is reciprocal, so the MoM's own impedance ratio is the
    # one that makes S12 = S21; this removes the assumed CST values.
    raw_nonrecip = float(abs(S[0, 1] - S[1, 0]) / abs(S[1, 0]))
    k = np.sqrt(S[0, 1] / S[1, 0])
    if abs(np.angle(k)) > math.pi / 2:
        k = -k
    S[1, 0] *= k
    S[0, 1] /= k
    out = dict(f_ghz=f / 1e9, nside=nside, margin=margin, n=g["n"],
               neutral_welds=neu, raw_nonrecip=raw_nonrecip, z_ratio_msl_sl=float(abs(k) ** 2 * Z_MSL / Z_SL),
               solve_s=t1 - t0,
               s11=[S[0, 0].real, S[0, 0].imag], s21=[S[1, 0].real, S[1, 0].imag],
               s12=[S[0, 1].real, S[0, 1].imag], s22=[S[1, 1].real, S[1, 1].imag],
               diag=diag)
    ref = np.loadtxt(ROOT / "validation" / "reference" / "ems_strip2msl_5mm.csv",
                     delimiter=",")
    i = int(np.argmin(abs(ref[:, 0] - f)))
    r11 = ref[i, 1] + 1j * ref[i, 2]
    r21 = ref[i, 3] + 1j * ref[i, 4]
    print(f"f={f/1e9:g} GHz  N={g['n']}  solve {t1-t0:.0f}s")
    for d in diag:
        print(f"  eps_eff sl {d['eps_sl']:.4f} msl {d['eps_msl']:.4f}  "
              f"fit residual {d['fit_res_sl']:.1e} / {d['fit_res_msl']:.1e}")
    s11, s21 = S[0, 0], S[1, 0]
    pw = abs(s11) ** 2 + abs(s21) ** 2
    d21 = 20 * math.log10(abs(s21) / abs(r21))
    print(f"  MoM  |S11| {abs(s11):.4f} |S21| {abs(s21):.4f} "
          f"arg S21 {math.degrees(np.angle(s21)):7.1f}  power {pw:.4f}  "
          f"|S22| {abs(S[1,1]):.4f}  raw non-reciprocity {raw_nonrecip:.1e}")
    print(f"  ref  |S11| {abs(r11):.4f} |S21| {abs(r21):.4f} "
          f"arg S21 {math.degrees(np.angle(r21)):7.1f}")
    print(f"  dS11 {abs(s11)-abs(r11):+.4f}  dS21 {d21:+.3f} dB  -> "
          f"{'PASS' if abs(abs(s11)-abs(r11)) < 0.05 and abs(d21) < 0.5 else 'FAIL'}")
    out.update(ref_s11=abs(r11), ref_s21=abs(r21))
    outdir = ROOT / "validation" / "gate7" / "waves"
    outdir.mkdir(parents=True, exist_ok=True)
    tag = "_neutral" if neu else "_legacy"
    with open(outdir / f"{f/1e9:g}GHz_n{nside}_m{margin}_r{ring}{tag}.json",
              "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
