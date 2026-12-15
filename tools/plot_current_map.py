"""Render or export one slice of a saved mom2d currents NPZ.

The NPZ is written by ``python -m mom2d.cli run job.json --currents out.npz``.
Select an excitation (name or index), a frequency in GHz (nearest) and a
copper layer; write PNG/PDF and/or CSV.  This is the headless counterpart of
the GUI Currents tab.

    $env:PYTHONPATH='src'
    python tools/plot_current_map.py out.currents.npz --port P1 --freq 1 \
        --layer 0 --mode db --out current.png --csv current.csv
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.current_map import (load_current_maps,  # noqa: E402
                               save_current_csv,
                               save_vertical_currents_csv)
from mom2d.plot import plot_surface_current  # noqa: E402


def _port_index(data, value: str) -> int:
    text = str(value)
    if text in data.ports:
        return data.ports.index(text)
    try:
        idx = int(text)
    except ValueError:
        raise SystemExit(f"port {value!r} not found in {list(data.ports)}")
    if not 0 <= idx < len(data.ports):
        raise SystemExit(f"port index {idx} out of range")
    return idx


def _via_markers(data, freq_index: int, port_index: int):
    if not data.n_via:
        return []
    vertical = data.get_vertical(freq_index, port_index)
    mags = np.asarray(vertical.magnitude, dtype=float)
    seen = {}
    for k in range(data.n_via):
        key = (round(float(vertical.x_m[k]) * 1e3, 6),
               round(float(vertical.y_m[k]) * 1e3, 6))
        seen[key] = max(seen.get(key, 0.0), float(mags[k]))
    return [(x, y, m) for (x, y), m in sorted(seen.items())]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("currents", type=pathlib.Path)
    ap.add_argument("--port", default="0", help="excitation name or index")
    ap.add_argument("--freq", type=float, default=None,
                    help="frequency in GHz (nearest exported point; default first)")
    ap.add_argument("--layer", type=int, default=None,
                    help="copper layer id (default first exported layer)")
    ap.add_argument("--mode", default="db",
                    choices=("db", "mag_db", "linear", "mag_linear", "phase"),
                    help="heatmap quantity (default db)")
    ap.add_argument("--no-vectors", action="store_true",
                    help="omit the current-direction arrows")
    ap.add_argument("--out", type=pathlib.Path, default=None,
                    help="PNG or PDF output")
    ap.add_argument("--csv", type=pathlib.Path, default=None,
                    help="CSV output for the selected layer slice")
    ap.add_argument("--via-csv", type=pathlib.Path, default=None,
                    help="optional CSV output for vertical basis currents")
    ap.add_argument("--dpi", type=int, default=180)
    args = ap.parse_args(argv)
    data = load_current_maps(args.currents)
    if not data.available:
        print(f"currents unavailable: {data.reason}", file=sys.stderr)
        return 1
    pi = _port_index(data, args.port)
    if args.freq is None:
        fi = 0
    else:
        fi = data.frequency_index(float(args.freq) * 1e9)
    layer_id = int(data.layers[0]) if args.layer is None else int(args.layer)
    li = data.layer_index(layer_id)
    cmap = data.get_map(fi, pi, layer_id)
    peak, px, py = cmap.peak()
    print(f"port={data.ports[pi]} f={float(data.freqs_hz[fi])/1e9:.6g} GHz "
          f"layer={layer_id} max|J|={peak:.4g} A/m "
          f"at ({px:.3g}, {py:.3g}) mm")
    if data.n_via:
        print(f"vertical elements: {data.n_via}, "
              f"max |I_v|={data.get_vertical(fi, pi).peak:.4g} A")
    if args.out is not None:
        title = (f"{data.ports[pi]} @ {float(data.freqs_hz[fi])/1e9:.6g} GHz "
                 f"- layer {layer_id}")
        out = plot_surface_current(
            cmap, args.out, mode=args.mode, vectors=not args.no_vectors,
            title=title, vias=_via_markers(data, fi, pi), dpi=args.dpi)
        print(f"wrote {out}")
    if args.csv is not None:
        print(f"wrote {save_current_csv(args.csv, cmap)}")
    if args.via_csv is not None:
        if not data.n_via:
            print("no vertical elements in this export", file=sys.stderr)
        else:
            print(f"wrote {save_vertical_currents_csv(args.via_csv, data.get_vertical(fi, pi))}")
    if args.out is None and args.csv is None and args.via_csv is None:
        print("no output requested (use --out, --csv and/or --via-csv)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
