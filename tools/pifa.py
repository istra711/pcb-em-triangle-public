"""A PIFA input-impedance demo: patch, shorting wall, feed via, S11 plot.

The patch and the shorting wall are the planar/vertical structures the job can
represent; the ground is the **infinite** bottom PEC of the layered Green's
function.  This is therefore an infinite-ground PIFA, not a finite-PCB antenna:
the resonance and input impedance are useful, the radiation pattern and gain are
not computed.

Geometry: a patch on the top surface over an air layer, a row of shorting vias
along the shorted edge, and one interior feed via with a 50 ohm via port.  The
shorting vias are non-port vias welded to the edge half-rooftops; the feed via
is welded to the X/Y rooftops at its own cell.

    $env:PYTHONPATH='src'
    python tools/pifa.py --freqs 2.2e9 2.4e9 2.6e9 2.8e9 --plot docs/figures/pifa_s11.png
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.job import run_job                     # noqa: E402
from mom2d.sparams import read_touchstone         # noqa: E402


def build_job(length_mm, width_mm, height_mm, cell_mm, eps_r, feed_x_mm,
              feed_y_mm, via_r_mm, freqs, nseg=2):
    """The PIFA job: patch, shorting wall at x = 0, one feed via."""
    ncell_y = int(round(width_mm / cell_mm))
    if abs(ncell_y * cell_mm - width_mm) > 1e-9:
        raise ValueError("width_mm must be a whole number of cells")
    # The job picks a via's row with round(y/cell) and then puts the chain at
    # the row centre; grid-line y values therefore select rows 0..n-1.
    y_rows = [j * cell_mm for j in range(ncell_y)]
    vias = [{"layer": 0, "x_mm": feed_x_mm, "y_mm": feed_y_mm,
             "r_mm": via_r_mm}]
    # A row of posts along the shorted edge; each is welded to the edge
    # half-rooftop at its row.  They are not ports.
    vias += [{"layer": 0, "x_mm": 0.0, "y_mm": y, "r_mm": via_r_mm}
             for y in y_rows]
    return {
        "version": 1,
        "stackup": {"layers": [{"h_mm": height_mm, "eps_r": eps_r,
                                "tan_d": 0.0}],
                    "top": "open", "bottom": "pec"},
        "grid": {"cell_mm": cell_mm, "margin_mm": 0.0},
        "copper": {"0": [{"x0_mm": 0.0, "y0_mm": 0.0,
                           "x1_mm": length_mm, "y1_mm": width_mm}]},
        "vias": vias,
        "ports": [{"name": "P1", "type": "via", "via": 0}],
        "sweep": {"f_hz": [float(f) for f in freqs]},
        "solver": {"z0": 50.0, "tol": 1e-9, "maxiter": 4000,
                   "n_z": 11, "nseg": nseg},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freqs", type=float, nargs="+",
                    default=[2.2e9, 2.4e9, 2.6e9, 2.8e9])
    ap.add_argument("--length", type=float, default=28.0, help="patch x / mm")
    ap.add_argument("--width", type=float, default=10.0, help="patch y / mm")
    ap.add_argument("--height", type=float, default=5.0, help="air gap / mm")
    ap.add_argument("--cell", type=float, default=1.0, help="mm (demo mesh)")
    ap.add_argument("--eps-r", type=float, default=1.0, help="air gap")
    ap.add_argument("--feed-x", type=float, default=14.5, help="mm")
    ap.add_argument("--feed-y", type=float, default=5.5, help="mm")
    ap.add_argument("--via-r", type=float, default=0.25, help="mm")
    ap.add_argument("--plot", default=None, help="PNG output")
    args = ap.parse_args(argv)

    job = build_job(args.length, args.width, args.height, args.cell,
                    args.eps_r, args.feed_x, args.feed_y, args.via_r,
                    args.freqs)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        jp = tmp / "pifa.json"
        jp.write_text(json.dumps(job), encoding="utf-8")
        out = tmp / "pifa.s1p"
        rep = run_job(jp, out=out)
        f, s, z0 = read_touchstone(str(out))

    s11 = s[:, 0, 0]
    zin = z0 * (1.0 + s11) / (1.0 - s11)
    print("job:", {k: rep[k] for k in ("cells", "unknowns", "ports", "residual")})
    print(f"{'f/GHz':>7} {'|S11|/dB':>9} {'phase/deg':>10} "
          f"{'Re Zin':>9} {'Im Zin':>9}")
    for fk, sk, zk in zip(f, s11, zin):
        print(f"{fk/1e9:7.3f} {20*np.log10(max(abs(sk), 1e-30)):9.3f} "
              f"{np.degrees(np.angle(sk)):10.2f} {zk.real:9.3f} {zk.imag:9.3f}")
    k = int(np.argmin(np.abs(s11)))
    print(f"\nminimum |S11| = {20*np.log10(max(abs(s11[k]), 1e-30)):.3f} dB "
          f"at {f[k]/1e9:.3f} GHz; passivity max |S11| = "
          f"{np.max(np.abs(s11)):.6f}")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.6))
        ax1.plot(f / 1e9, 20 * np.log10(np.maximum(np.abs(s11), 1e-30)),
                 "o-", color="#1f5fa8", lw=1.4, ms=4)
        ax1.axhline(-10.0, color="#b3261e", ls="--", lw=0.9)
        ax1.set_xlabel("frequency / GHz")
        ax1.set_ylabel("$|S_{11}|$ / dB")
        ax1.set_title("PIFA input reflection (infinite ground)", loc="left",
                      fontsize=9.5)
        ax1.grid(True, color="#e3e7ec")
        ax2.plot(f / 1e9, zin.real, "o-", color="#2e7d32", lw=1.4, ms=4,
                 label="$\\mathrm{Re}\\,Z_{in}$")
        ax2.plot(f / 1e9, zin.imag, "s--", color="#c77700", lw=1.3, ms=3.5,
                 label="$\\mathrm{Im}\\,Z_{in}$")
        ax2.axhline(50.0, color="#6b7280", ls=":", lw=0.9)
        ax2.set_xlabel("frequency / GHz")
        ax2.set_ylabel("$Z_{in}$ / $\\Omega$")
        ax2.set_title("input impedance", loc="left", fontsize=9.5)
        ax2.grid(True, color="#e3e7ec")
        ax2.legend(fontsize=7.5)
        fig.suptitle(f"PIFA: patch {args.length:g} x {args.width:g} mm, "
                     f"{args.height:g} mm air, shorting wall, feed at "
                     f"x = {args.feed_x:g} mm", x=0.015, ha="left",
                     fontsize=10.0, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        outp = pathlib.Path(args.plot)
        outp.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(outp, dpi=170, facecolor="white")
        plt.close(fig)
        print("wrote", outp)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
