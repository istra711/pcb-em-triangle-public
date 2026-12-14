"""Step 2c, done properly: de-embed a series element from the two-port.

The first version of this tool fitted `Z_in` directly and failed its own gate --
correctly, because `Z_in` is the input impedance of port *and* line, and removing
a series element from it ignores the line's transformation. De-embedding is an
ABCD operation: convert S to ABCD, multiply by the inverse of the embedding
network at each port, convert back.

    S --(ABCD)--> T --(T_series^-1 both sides)--> T' --(S)--> S'

The fitted `L` is the one that minimises the residual `|S11|` of the de-embedded
two-port over 1-3 GHz, per line. A single series inductance per port is the
claim; the gates are residual `< 0.02` and `L` stable to 10 % between the 4 mm
and 10 mm lines.

    $env:PYTHONPATH='src'
    python tools/deembed_port.py
"""

from __future__ import annotations

import argparse
import csv
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SWEEP = os.path.join(ROOT, "docs", "figures", "report", "data", "sweep.csv")
Z0 = 95.4


def s_to_abcd(s, z0=Z0):
    """Two-port S -> ABCD for equal real reference impedances."""
    s11, s12, s21, s22 = s[0, 0], s[0, 1], s[1, 0], s[1, 1]
    d = 2.0 * s21
    a = ((1 + s11) * (1 - s22) + s12 * s21) / d
    b = z0 * ((1 + s11) * (1 + s22) - s12 * s21) / d
    c = (1.0 / z0) * ((1 - s11) * (1 - s22) - s12 * s21) / d
    dd = ((1 - s11) * (1 + s22) + s12 * s21) / d
    return np.array([[a, b], [c, dd]], dtype=complex)


def abcd_to_s(t, z0=Z0):
    a, b, c, d = t[0, 0], t[0, 1], t[1, 0], t[1, 1]
    den = a + b / z0 + c * z0 + d
    return np.array([[(a + b / z0 - c * z0 - d) / den, 2 * (a * d - b * c) / den],
                     [2.0 / den, (-a + b / z0 - c * z0 + d) / den]], dtype=complex)


def deembed(t, z_series):
    """Remove one series impedance at each port."""
    inv = np.array([[1.0, -z_series], [0.0, 1.0]], dtype=complex)
    return inv @ t @ inv


def load():
    rows = []
    with open(SWEEP, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({k: (v if k == "model" else float(v)) for k, v in r.items()})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fmin", type=float, default=1.0)
    ap.add_argument("--fmax", type=float, default=3.0)
    args = ap.parse_args(argv)

    rows = load()
    print(f"sweep: {SWEEP}\nZ0 reference {Z0:.1f} ohm, "
          f"band {args.fmin}-{args.fmax} GHz, series element at both ports\n")

    results = {}
    for ncell, label in ((10, "4 mm"), (25, "10 mm")):
        sel = [r for r in rows if r["model"] == "frill" and r["ncell"] == ncell]
        if not sel:
            continue
        sel.sort(key=lambda r: r["f_ghz"])
        f = np.array([r["f_ghz"] for r in sel])
        s = [np.array([[r["re_s11"], r["im_s11"]],
                       [r["re_s21"], r["im_s21"]]], dtype=complex)
             for r in sel]
        # the sweep stores only S11 and S21; reciprocity gives S12 = S21
        mats = []
        for sm in s:
            full = np.array([[sm[0, 0], sm[1, 0]], [sm[1, 0], 0.0 + 0.0j]])
            mats.append(full)
        # S22 is not in the file; approximate it by S11 (symmetric DUT)
        mats = []
        for sm in s:
            full = np.array([[sm[0, 0], sm[1, 0]], [sm[1, 0], sm[0, 0]]])
            mats.append(full)

        band = (f >= args.fmin - 1e-9) & (f <= args.fmax + 1e-9)
        best = None
        for L in np.linspace(0.0, 4e-9, 801):
            zs = 1j * 2 * np.pi * f * 1e9 * L
            res = 0.0
            for i in np.where(band)[0]:
                t = deembed(s_to_abcd(mats[i]), zs[i])
                res += abs(abcd_to_s(t)[0, 0]) ** 2
            if best is None or res < best[1]:
                best = (L, res)
        L = best[0]
        results[label] = L

        print(f"{label:>6} line: fitted series L = {L*1e9:.3f} nH per port")
        print(f"  {'f/GHz':>6} {'|S11| raw':>10} {'|S11| de-emb':>13} "
              f"{'|S21| raw':>10} {'|S21| de-emb':>13}")
        for i, fi in enumerate(f):
            t = s_to_abcd(mats[i])
            sd = abcd_to_s(deembed(t, 1j * 2 * np.pi * fi * 1e9 * L))
            print(f"  {fi:6.1f} {abs(mats[i][0,0]):10.4f} {abs(sd[0,0]):13.4f} "
                  f"{abs(mats[i][1,0]):10.4f} {abs(sd[1,0]):13.4f}")
        print()

    if len(results) == 2:
        a, b = results["4 mm"], results["10 mm"]
        drift = abs(a - b) / (0.5 * (a + b))
        print(f"L drift between the two lengths: {100*drift:.1f} %  "
              f"(gate 10 % -> {'PASS' if drift <= 0.10 else 'FAIL'})")
    print("\nA de-embedding that needs a different L per length is a fit, not a "
          "calibration; that is the gate this reports.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
