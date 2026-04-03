"""
render.py — Floor plan rendering and radar chart using matplotlib.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
from typing import List
from generator import Room
from domain import SPACE_TYPES


def render_floor_plan(rooms: List[Room], floor_w: float, floor_h: float,
                      scores=None, title="", figsize=None):
    """Render floor plan as matplotlib figure."""
    if figsize is None:
        aspect = floor_w / floor_h
        figsize = (min(12, 6 * aspect), min(10, 6 / aspect))

    fig, ax = plt.subplots(1, 1, figsize=figsize)
    ax.set_xlim(-0.5, floor_w + 0.5)
    ax.set_ylim(-0.5, floor_h + 0.5)
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.set_facecolor("#1a1d27")
    fig.patch.set_facecolor("#0f1117")

    # Floor boundary
    ax.add_patch(plt.Rectangle((0, 0), floor_w, floor_h, linewidth=2.5,
                                edgecolor="#e4e5ea", facecolor="none", zorder=10))

    for i, r in enumerate(rooms):
        st = SPACE_TYPES.get(r.code)
        if r.is_hallway:
            ax.add_patch(plt.Rectangle((r.x, r.y), r.w, r.h,
                                        facecolor="#3a3d4a", edgecolor="#555",
                                        linewidth=0.5, linestyle="--", alpha=0.6, zorder=5))
            if r.w > 3 and r.h > 1:
                ax.text(r.cx, r.cy, "CORRIDOR", ha="center", va="center",
                        fontsize=6, color="#888", family="monospace", zorder=6)
            continue

        color = st.color if st else "#cccccc"
        edge = "#ef4444" if r.is_blind else "#444444"
        lw = 1.8 if r.is_blind else 0.8

        ax.add_patch(plt.Rectangle((r.x, r.y), r.w, r.h,
                                    facecolor=color, edgecolor=edge,
                                    linewidth=lw, alpha=0.88, zorder=5))

        # Labels
        fs_code = max(6, min(11, min(r.w, r.h) * 1.8))
        fs_area = max(5, min(8, min(r.w, r.h) * 1.3))

        label = r.code
        if r.is_blind:
            label += " ⚠"

        ax.text(r.cx, r.cy - r.h * 0.12, label, ha="center", va="center",
                fontsize=fs_code, fontweight="bold", color="#1a1a1a", zorder=7)
        ax.text(r.cx, r.cy + r.h * 0.15, f"{r.area:.1f}m²", ha="center", va="center",
                fontsize=fs_area, color="#555555", family="monospace", zorder=7)

        # Score in corner if available
        if scores and i < len(scores) and not r.is_hallway:
            sc = scores[i]["total"]
            sc_color = "#22c55e" if sc >= 80 else "#eab308" if sc >= 60 else "#ef4444"
            ax.text(r.x + r.w - 0.3, r.y + 0.3, f"{sc:.0f}", ha="right", va="top",
                    fontsize=5, color=sc_color, fontweight="bold", family="monospace", zorder=8)

    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    if title:
        ax.set_title(title, fontsize=10, color="#e4e5ea", pad=8)

    plt.tight_layout()
    return fig


def render_radar(components: dict, figsize=(3.5, 3.5)):
    """Render radar chart for layout components."""
    keys = ["area", "adj", "W", "L", "facade", "prop", "ata"]
    labels = ["Area", "Adjacency", "Width", "Length", "Facade", "Proportion", "A/TA"]
    values = [components.get(k, 0) / 100.0 for k in keys]
    values.append(values[0])  # close polygon

    angles = np.linspace(0, 2 * np.pi, len(keys), endpoint=False).tolist()
    angles.append(angles[0])

    fig, ax = plt.subplots(1, 1, figsize=figsize, subplot_kw={"projection": "polar"})
    fig.patch.set_facecolor("#1a1d27")
    ax.set_facecolor("#1a1d27")

    ax.fill(angles, values, color="#3B82F6", alpha=0.2)
    ax.plot(angles, values, color="#3B82F6", linewidth=1.5)
    ax.scatter(angles[:-1], values[:-1], color="#3B82F6", s=20, zorder=5)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=7, color="#8b8d98")
    ax.set_ylim(0, 1)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["25", "50", "75", "100"], fontsize=5, color="#555")
    ax.spines["polar"].set_color("#2a2d3a")
    ax.grid(color="#2a2d3a", linewidth=0.5)

    plt.tight_layout()
    return fig
