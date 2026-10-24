#!/usr/bin/env python3
"""Ablation ladder: what each rung adds and which concern it addresses."""
# Adapted for the AirCypher artifact: values are read from
# results/execution_accuracy.csv via _data.py, never hard-coded or loaded from a
# file outside this repository. See figures/README.md.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _data import load_cells, config_means, outdir  # noqa: E402

import matplotlib
matplotlib.use("Agg")

# Rung heights: open-weight mean EA per configuration, read from
# results/execution_accuracy.csv.
_MEANS = config_means(load_cells(), open_weight_only=True)
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

RUNGS = [
    ("L0  Schema-grounded",
     "Graph schema, canonical join\npaths, stored values, filters",
     "Can the model address\nthis graph at all?",
     _MEANS["schema_grounded"], "#C6D8EC"),
    ("L1  + Few-shot",
     "Curated worked question–\nquery pairs for this schema",
     "Does it know what a correct\nquery here looks like?",
     _MEANS["few_shot"], "#94B9DC"),
    ("L2  + Domain rules",
     "Pollutant thresholds, value,\ntemporal and location rules",
     "Does it know what the\nschema does not encode?",
     _MEANS["dkb"], "#5B90C4"),
    ("L3  + Chain of thought",
     "Six labelled steps, intent\nthrough filters to output",
     "Can it decompose a\nmulti-clause question?",
     _MEANS["cot"], "#2E6BA6"),
]

BASELINES = [
    (0.30, "Naive few-shot", "minimal schema, six fixed uncurated examples",
     "isolates the method from the curation put into it", _MEANS["naive_few_shot"], 1),
    (2.11, "Naive chain of thought", "minimal schema, a zero-shot trigger phrase",
     "isolates the prompt from the structured protocol", _MEANS["naive_cot"], 3),
]

fig, ax = plt.subplots(figsize=(7.2, 2.72))
ax.set_xlim(0, 4.0)
ax.set_ylim(0.185, 1.60)
ax.axis("off")

BW, BH = 0.925, 0.66
GAP = 0.99
STEP = 0.058
BASE_Y = 0.80

for i, (title, adds, concern, ea, col) in enumerate(RUNGS):
    x = 0.03 + i * GAP
    y = BASE_Y + i * STEP
    top = y + BH

    ax.add_patch(FancyBboxPatch((x, y), BW, BH,
                                boxstyle="round,pad=0.008,rounding_size=0.022",
                                linewidth=0.9, edgecolor=col,
                                facecolor=col + "30", zorder=2))
    ax.add_patch(FancyBboxPatch((x, top - 0.155), BW, 0.155,
                                boxstyle="round,pad=0.008,rounding_size=0.022",
                                linewidth=0, facecolor=col, zorder=3))
    ax.text(x + 0.04, top - 0.078, title, va="center", ha="left",
            fontsize=7.6, fontweight="bold", color="#0F2E4A", zorder=4)

    tx = x + 0.04
    ax.text(tx, top - 0.205, "ADDS", va="top", ha="left", fontsize=5.5,
            fontweight="bold", color="#71808C", zorder=4)
    ax.text(tx, top - 0.263, adds, va="top", ha="left", fontsize=6.3,
            color="#22303A", linespacing=1.42, zorder=4)

    ax.text(tx, top - 0.442, "CONCERN ADDRESSED", va="top", ha="left",
            fontsize=5.5, fontweight="bold", color="#71808C", zorder=4)
    ax.text(tx, top - 0.500, concern, va="top", ha="left", fontsize=6.5,
            color="#0F2E4A", style="italic", linespacing=1.42, zorder=4)

    ax.text(x + BW / 2, top + 0.035, f"mean EA  {ea:.1f}%", va="bottom",
            ha="center", fontsize=7.2, fontweight="bold", color="#0F2E4A",
            zorder=4)

    if i < 3:
        ax.add_patch(FancyArrowPatch((x + BW + 0.005, y + BH / 2),
                                     (x + GAP - 0.006, y + STEP + BH / 2),
                                     arrowstyle="-|>", mutation_scale=8,
                                     linewidth=1.0, color="#8397A8", zorder=4))

ax.annotate("", xy=(3.98, 0.735), xytext=(0.02, 0.735),
            arrowprops=dict(arrowstyle="-|>", color="#B7C3CD", lw=1.0))

ax.text(0.02, 0.475, "CONTROL\nBASELINES", fontsize=5.9, fontweight="bold",
        color="#71808C", va="center", ha="left", linespacing=1.35)

for x, name, desc, purpose, ea, target in BASELINES:
    ax.add_patch(FancyBboxPatch((x, 0.235), 1.60, 0.42,
                                boxstyle="round,pad=0.008,rounding_size=0.022",
                                linewidth=0.9, edgecolor="#BDBDBD",
                                facecolor="#F2F2F2", zorder=2))
    ax.text(x + 0.045, 0.578, name, va="center", ha="left", fontsize=7.0,
            fontweight="bold", color="#3C3C3C", zorder=4)
    ax.text(x + 1.555, 0.578, f"mean EA  {ea:.1f}%", va="center", ha="right",
            fontsize=6.8, fontweight="bold", color="#3C3C3C", zorder=4)
    ax.text(x + 0.045, 0.455, desc, va="center", ha="left", fontsize=6.2,
            color="#4A4A4A", zorder=4)
    ax.text(x + 0.045, 0.325, purpose, va="center", ha="left", fontsize=6.2,
            color="#2E6BA6", style="italic", zorder=4)

    tgt_x = 0.03 + target * GAP + BW / 2
    ax.add_patch(FancyArrowPatch((x + 0.80, 0.672),
                                 (tgt_x, BASE_Y + target * STEP - 0.010),
                                 arrowstyle="-|>", mutation_scale=7,
                                 linewidth=0.85, color="#9AA7B2",
                                 linestyle=(0, (3.0, 2.2)), zorder=1))

fig.tight_layout()
out = str(outdir() / "prompt_ladder.pdf")
fig.savefig(out, bbox_inches="tight")
fig.savefig(out.replace(".pdf", ".png"), dpi=210, bbox_inches="tight")
print("wrote", out)
