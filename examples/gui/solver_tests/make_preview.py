"""Draw a one-page overview of the solver test projects.

    $env:PYTHONPATH='src'
    python examples\\gui\\solver_tests\\make_preview.py

Writes ``overview.png`` next to the jobs.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
FILES = [
    ("line_50ohm_coarse.json", "50 ohm line, 0.5 mm"),
    ("line_50ohm_0100um.json", "50 ohm line, 0.1 mm"),
    ("line_50ohm_0050um.json", "50 ohm line, 0.05 mm"),
    ("u_bend_delay.json", "U-bend, 0.25 mm"),
    ("coupled_pair_4port.json", "coupled pair, 4 ports"),
    ("stub_notch.json", "open-stub notch, 0.25 mm"),
    ("patch_5ghz.json", "patch, 0.25 mm"),
    ("ring_resonator.json", "ring resonator, 0.25 mm"),
]

fig, axes = plt.subplots(2, 4, figsize=(14.0, 7.0))
axes = axes.ravel()
for ax, (name, title) in zip(axes, FILES):
    raw = json.loads((HERE / name).read_text(encoding="utf-8"))
    for layer, rects in raw.get("copper", {}).items():
        for r in rects:
            ax.add_patch(Rectangle(
                (r["x0_mm"], r["y0_mm"]),
                r["x1_mm"] - r["x0_mm"], r["y1_mm"] - r["y0_mm"],
                facecolor="#c9a227", edgecolor="#7a5f10", linewidth=0.6))
    for p in raw.get("ports", []):
        ax.plot(p["x_mm"], p["y_mm"], "o", color="#b3261e", markersize=4)
        ax.annotate(p["name"], (p["x_mm"], p["y_mm"]),
                    textcoords="offset points", xytext=(3, 3), fontsize=7,
                    color="#b3261e")
    ax.set_title(title, fontsize=8.5)
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(True, color="#e2e5e9", linewidth=0.5)
    ax.tick_params(labelsize=6)
    ax.set_xlabel("x / mm", fontsize=6.5)
    ax.set_ylabel("y / mm", fontsize=6.5)
for ax in axes[len(FILES):]:
    ax.axis("off")
fig.tight_layout()
out = HERE / "overview.png"
fig.savefig(out, dpi=180)
plt.close(fig)
print("wrote", out)
