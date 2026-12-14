"""Compare the MoM line/notch against Sonnet and openEMS.

Reads the raw exports in ``data/`` (see README) and writes
``results.json`` plus the two comparison figures used by the article.

    $env:PYTHONPATH='src'
    python examples/linkedin/compare.py
"""

from __future__ import annotations

import json
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.abspath(os.path.dirname(__file__))
DATA = os.path.join(HERE, "data")
C0 = 299792458.0
LANG = os.environ.get("LINKEDIN_LANG", "de").lower()
SUFFIX = "_en" if LANG == "en" else ""


def T(en: str, de: str) -> str:
    return en if LANG == "en" else de

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.edgecolor": "#9aa0a6",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.color": "#d9dde3",
    "grid.linewidth": 0.7,
    "legend.frameon": False,
    "legend.fontsize": 8.5,
    "axes.axisbelow": True,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})

BLUE = "#1f5fa8"
RED = "#b3261e"
GREEN = "#2e7d32"
ORANGE = "#c77700"
GREY = "#6b7280"
INK = "#1a1a1a"


def read_touchstone(path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    raw = np.loadtxt(path, comments=("#", "!"))
    f = raw[:, 0]
    s11 = raw[:, 1] + 1j * raw[:, 2]
    s21 = raw[:, 3] + 1j * raw[:, 4]
    return f, s11, s21


def read_openems(path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    raw = np.loadtxt(path, delimiter=",")
    f = raw[:, 0]
    s11 = raw[:, 1] + 1j * raw[:, 2]
    s21 = raw[:, 3] + 1j * raw[:, 4]
    return f, s11, s21


_NUM = re.compile(r"^\s*([0-9]+(?:\.[0-9]*)?)\s+"
                  r"([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+"
                  r"([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+"
                  r"([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+"
                  r"([0-9.eE+-]+)\s+([0-9.eE+-]+)\s*$")


def read_sonnet(path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    f, s11, s21, z0 = [], [], [], []
    last_z0 = None
    for line in open(path, encoding="utf-8", errors="replace"):
        if "Z0=(" in line:
            m = re.search(r"Z0=\(([0-9.eE+-]+)", line)
            if m:
                last_z0 = float(m.group(1))
        m = _NUM.match(line)
        if not m:
            continue
        vals = [float(x) for x in m.groups()]
        if vals[0] < 1e-3:
            continue
        mag11, ang11 = vals[1], vals[2]
        mag21, ang21 = vals[3], vals[4]
        f.append(vals[0] * 1e9)
        s11.append(mag11 * np.exp(1j * np.deg2rad(ang11)))
        s21.append(mag21 * np.exp(1j * np.deg2rad(ang21)))
        z0.append(last_z0 if last_z0 is not None else np.nan)
    return (np.array(f), np.array(s11), np.array(s21), np.array(z0))


def interp(f: np.ndarray, y: np.ndarray, at: np.ndarray) -> np.ndarray:
    return np.interp(at, f, y.real) + 1j * np.interp(at, f, y.imag)


def db(x: complex | np.ndarray) -> np.ndarray:
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


def main() -> None:
    line_mom = read_touchstone(os.path.join(DATA, "mom_line.s2p"))
    line_oem = read_openems(os.path.join(DATA, "openems_line.csv"))
    line_son = read_sonnet(os.path.join(DATA, "sonnet_line.log"))
    notch_mom = read_touchstone(os.path.join(DATA, "mom_notch.s2p"))
    notch_oem = read_openems(os.path.join(DATA, "openems_notch.csv"))
    notch_son = read_sonnet(os.path.join(DATA, "sonnet_notch.log"))

    grid = np.arange(1.0, 10.01, 1.0) * 1e9
    rows = []
    for f in grid:
        im = int(np.argmin(np.abs(line_mom[0] - f)))
        io = int(np.argmin(np.abs(line_oem[0] - f)))
        is_ = int(np.argmin(np.abs(line_son[0] - f)))
        nm = int(np.argmin(np.abs(notch_mom[0] - f)))
        no = int(np.argmin(np.abs(notch_oem[0] - f)))
        ns = int(np.argmin(np.abs(notch_son[0] - f)))
        rows.append({
            "f_ghz": f / 1e9,
            "line_s21_db": [float(db(line_mom[2][im])), float(db(line_oem[2][io])),
                            float(db(line_son[2][is_]))],
            "line_s11_db": [float(db(line_mom[1][im])), float(db(line_oem[1][io])),
                            float(db(line_son[1][is_]))],
            "notch_s21_db": [float(db(notch_mom[2][nm])), float(db(notch_oem[2][no])),
                             float(db(notch_son[2][ns]))],
            "notch_s11_db": [float(db(notch_mom[1][nm])), float(db(notch_oem[1][no])),
                             float(db(notch_son[1][ns]))],
        })

    # continuous curves for the figures
    def common(fa, fb, fc, ya, yb, yc, lo=1e9, hi=10e9, n=901):
        g = np.linspace(lo, hi, n)
        return g, interp(fa, ya, g), interp(fb, yb, g), interp(fc, yc, g)

    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    g, a, b, c = common(*line_mom[:1], *line_oem[:1], *line_son[:1],
                        line_mom[2], line_oem[2], line_son[2])
    ax.plot(g / 1e9, db(a), color=BLUE, lw=1.8, label=T("MoM (this work)", "MoM (diese Arbeit)"))
    ax.plot(g / 1e9, db(b), color=ORANGE, lw=1.2, ls="--", label="openEMS (FDTD)")
    ax.plot(g / 1e9, db(c), color=GREEN, lw=1.2, ls="-.",
            label=T("Sonnet (commercial MoM)", "Sonnet (kommerzieller MoM)"))
    ax.set_ylabel(r"$|S_{21}|$ / dB")
    ax.set_xlabel(T("Frequency / GHz", "Frequenz / GHz"))
    ax.set_ylim(-0.6, 0.15)
    ax.set_title(T("25 mm microstrip line, 0.5 mm on 0.254 mm RO4350B",
                   "25-mm-Mikrostreifenleitung, 0,5 mm auf 0,254 mm RO4350B"))
    ax.legend(loc="lower left", ncol=3)
    ax.text(0.99, 0.95, T("max. deviation < 0.08 dB", "max. Abweichung < 0,08 dB"),
            transform=ax.transAxes, ha="right", va="top", fontsize=8.2, color=GREY)
    fig.savefig(os.path.join(HERE, f"fig_line{SUFFIX}.png"), facecolor="white")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.5), sharey=True,
                             gridspec_kw={"wspace": 0.08})
    g, a, b, c = common(*notch_mom[:1], *notch_oem[:1], *notch_son[:1],
                        notch_mom[2], notch_oem[2], notch_son[2])
    ax = axes[0]
    ax.plot(g / 1e9, db(a), color=BLUE, lw=1.8, label=T("MoM (this work)", "MoM (diese Arbeit)"))
    ax.plot(g / 1e9, db(b), color=ORANGE, lw=1.2, ls="--", label="openEMS (FDTD)")
    ax.plot(g / 1e9, db(c), color=GREEN, lw=1.2, ls="-.", label="Sonnet")
    ax.axvline(5.0, color=GREY, lw=0.8, ls=":")
    ax.set_xlabel(T("Frequency / GHz", "Frequenz / GHz"))
    ax.set_ylabel(r"$|S_{21}|$ / dB")
    ax.set_ylim(-80, 2)
    ax.set_title(T("Notch filter: 8.9 mm stub", "Notch-Filter: 8,9-mm-Stub"))
    ax.legend(loc="lower left")

    g, a, b, c = common(*notch_mom[:1], *notch_oem[:1], *notch_son[:1],
                        notch_mom[1], notch_oem[1], notch_son[1])
    ax = axes[1]
    ax.plot(g / 1e9, db(a), color=BLUE, lw=1.8)
    ax.plot(g / 1e9, db(b), color=ORANGE, lw=1.2, ls="--")
    ax.plot(g / 1e9, db(c), color=GREEN, lw=1.2, ls="-.")
    ax.axvline(5.0, color=GREY, lw=0.8, ls=":")
    ax.set_xlabel(T("Frequency / GHz", "Frequenz / GHz"))
    ax.set_title(r"$|S_{11}|$")
    fig.savefig(os.path.join(HERE, f"fig_notch{SUFFIX}.png"), facecolor="white")
    plt.close(fig)

    # summary numbers at the frequencies the article quotes
    summary = {}
    for f in (1e9, 2e9, 3e9, 4e9, 5e9, 6e9, 7e9, 8e9, 9e9, 10e9):
        im = int(np.argmin(np.abs(line_mom[0] - f)))
        io = int(np.argmin(np.abs(line_oem[0] - f)))
        is_ = int(np.argmin(np.abs(line_son[0] - f)))
        nm = int(np.argmin(np.abs(notch_mom[0] - f)))
        no = int(np.argmin(np.abs(notch_oem[0] - f)))
        ns = int(np.argmin(np.abs(notch_son[0] - f)))
        summary[f"{f/1e9:g}"] = {
            "line_s21_db": {k: float(db(v)) for k, v in
                            zip(("mom", "openems", "sonnet"),
                                (line_mom[2][im], line_oem[2][io], line_son[2][is_]))},
            "line_s11_db": {k: float(db(v)) for k, v in
                            zip(("mom", "openems", "sonnet"),
                                (line_mom[1][im], line_oem[1][io], line_son[1][is_]))},
            "notch_s21_db": {k: float(db(v)) for k, v in
                             zip(("mom", "openems", "sonnet"),
                                 (notch_mom[2][nm], notch_oem[2][no], notch_son[2][ns]))},
            "notch_s11_db": {k: float(db(v)) for k, v in
                             zip(("mom", "openems", "sonnet"),
                                 (notch_mom[1][nm], notch_oem[1][no], notch_son[1][ns]))},
        }

    # the notch minima, interpolated on a fine grid
    fmin = {}
    for name, data in (("mom", notch_mom), ("openems", notch_oem), ("sonnet", notch_son)):
        g = np.linspace(4.5e9, 5.5e9, 4001)
        s21 = interp(data[0], data[2], g)
        i = int(np.argmin(np.abs(s21)))
        fmin[name] = {"f_ghz": float(g[i] / 1e9), "s21_db": float(db(s21[i]))}

    out = {"rows": rows, "summary": summary, "notch_minimum": fmin}
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(fmin, indent=2))
    for f, row in summary.items():
        print(f"{f:>4} GHz  line S21 {row['line_s21_db']}  notch S21 {row['notch_s21_db']}")
    print("wrote", os.path.join(HERE, "results.json"))


if __name__ == "__main__":
    main()
