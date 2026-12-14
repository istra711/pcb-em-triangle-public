"""Top view and cross-section of the notch-filter example (schematic)."""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.abspath(os.path.dirname(__file__))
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
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})

BLUE = "#1f5fa8"
COPPER = "#c77700"
SUB = "#cfe3c8"
GREY = "#6b7280"


def main() -> None:
    fig = plt.figure(figsize=(7.2, 4.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.55, 1.0], hspace=0.45)

    # ---------------------------------------------------------------- top view
    ax = fig.add_subplot(gs[0])
    ax.add_patch(Rectangle((0, 0), 25, 1.5, facecolor=COPPER,
                           edgecolor="#7a4a00", lw=0.8))
    ax.add_patch(Rectangle((9.4, 1.5), 1.2, 8.9, facecolor=COPPER,
                           edgecolor="#7a4a00", lw=0.8))
    ax.plot([0, 0], [-0.9, 2.4], color=BLUE, lw=2.4)
    ax.plot([25, 25], [-0.9, 2.4], color=BLUE, lw=2.4)
    ax.text(0, -1.25, "P1", ha="center", va="top", color=BLUE, fontweight="bold")
    ax.text(25, -1.25, "P2", ha="center", va="top", color=BLUE, fontweight="bold")
    ax.annotate(T("8.9 mm", "8,9 mm"), xy=(10.6, 10.4), xytext=(12.2, 9.5),
                color=GREY, fontsize=8.5,
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.7))
    ax.annotate("", xy=(0, -0.45), xytext=(9.4, -0.45),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax.text(4.7, -0.3, "10 mm", color=GREY, ha="center", va="bottom", fontsize=8.5)
    ax.annotate("", xy=(10.6, -0.45), xytext=(25, -0.45),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax.text(17.8, -0.3, "15 mm", color=GREY, ha="center", va="bottom", fontsize=8.5)
    ax.text(25.6, 0.75, T("0.5 mm", "0,5 mm"), color=GREY, rotation=90, va="center",
            fontsize=8.5)
    ax.set_xlim(-1.5, 28.0)
    ax.set_ylim(-1.8, 11.0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(T("Top view: 25 mm line with an 8.9 mm open stub (y exaggerated)",
                   "Draufsicht: 25-mm-Leitung mit 8,9-mm-Stub (y überhöht)"))

    # ------------------------------------------------------------ cross-section
    bx = fig.add_subplot(gs[1])
    sx, sy = 8.0, 1.6   # 0.254 mm drawn as 1.6 units
    bx.add_patch(Rectangle((0, 0), sx, sy, facecolor=SUB,
                           edgecolor="#5f7d55", lw=0.9))
    bx.add_patch(Rectangle((2.8, sy), 0.5, 0.55, facecolor=COPPER,
                           edgecolor="#7a4a00", lw=0.8))
    bx.add_patch(Rectangle((0, -0.28), sx, 0.28, facecolor="#9aa0a6",
                           edgecolor="#5f6368", lw=0.8))
    bx.annotate(T("0.5 mm", "0,5 mm"), xy=(3.05, sy + 0.28), xytext=(4.1, sy + 0.75),
                color=GREY, fontsize=8.5, ha="left",
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.7))
    bx.annotate(T("0.254 mm RO4350B", "0,254 mm RO4350B"),
                xy=(7.1, sy / 2), xytext=(3.4, sy / 2),
                color="#3f5a37", fontsize=8.5, ha="center", va="center")
    bx.text(sx / 2, -0.14, T("Ground plane", "Massefläche"), color="white",
            ha="center", va="center", fontsize=8, fontweight="bold")
    bx.set_xlim(-0.4, 8.4)
    bx.set_ylim(-0.45, sy + 1.15)
    bx.set_aspect("equal")
    bx.axis("off")
    bx.set_title(T("Cross-section (thickness exaggerated)",
                   "Querschnitt (Dicke überhöht)"))

    fig.savefig(os.path.join(HERE, f"fig_geometry{SUFFIX}.png"), facecolor="white")
    plt.close(fig)
    print("wrote", os.path.join(HERE, f"fig_geometry{SUFFIX}.png"))


if __name__ == "__main__":
    main()
