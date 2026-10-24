#!/usr/bin/env python3
"""Frontier-release-style model comparison figure for the AirCypher paper."""
# Adapted for the AirCypher artifact: values are read from
# results/execution_accuracy.csv via _data.py, never hard-coded or loaded from a
# file outside this repository. See figures/README.md.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _data import load_cells, outdir  # noqa: E402

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

d = load_cells()

# display name, params, class
META = {
    "claude_sonnet_5":     ("Claude Sonnet 5",      "—",  "closed"),
    "llama31_70b":         ("Llama-3.1",            "70B",  "general"),
    "codestral_22b":       ("Codestral",            "22B",  "code"),
    "gemma3_27b":          ("Gemma-3",              "27B",  "general"),
    "qwen25_coder_32b":    ("Qwen2.5-Coder",        "32B",  "code"),
    "neo4j_gemma3_27b":    ("Neo4j-Gemma-3",        "27B",  "ft"),
    "qwen25_coder_7b":     ("Qwen2.5-Coder",        "7B",   "code"),
    "gemma2_9b":           ("Gemma-2",              "9B",   "general"),
    "qwen25_coder_7b_t2c": ("Qwen2.5-Coder-T2C",    "7B",   "ft"),
    "deepseek_coder_v2":   ("DeepSeek-Coder-V2",    "15.7B", "code"),
    "llama3.2_3b":         ("Llama-3.2",            "3B",   "general"),
    "phi3_mini":           ("Phi-3-mini",           "3.8B", "general"),
}

CONFIG_LABEL = {
    "schema_grounded": "L0 Schema",
    "few_shot": "L1 Few-shot",
    "dkb": "L2 Domain",
    "cot": "L3 CoT",
    "naive_few_shot": "Naive few-shot",
    "naive_cot": "Naive CoT",
}

COLORS = {
    "general": "#3B6EA5",
    "code":    "#2E8B78",
    "ft":      "#B5793A",
    "closed":  "#6B5B95",
}
CLASS_LABEL = {
    "general": "General-purpose",
    "code":    "Code-specialised",
    "ft":      "Cypher fine-tune",
    "closed":  "Closed reference",
}

# best config per model
best = {}
for m, cfgs in d.items():
    cfg, (ea, qer) = max(cfgs.items(), key=lambda kv: kv[1][0])
    best[m] = (cfg, ea, qer)

openw = [m for m in d if m != "claude_sonnet_5"]
openw.sort(key=lambda m: best[m][1], reverse=True)
order = ["claude_sonnet_5"] + openw           # closed first
# plot top-down: highest y = first entry
ypos = list(range(len(order) - 1, -1, -1))

fig, ax = plt.subplots(figsize=(7.0, 3.34))

CI = 3.5  # 95% binomial half-width at n=799

for y, m in zip(ypos, order):
    cfg, ea, qer = best[m]
    cls = META[m][2]
    c = COLORS[cls]
    # QER as a pale backdrop bar: "produced runnable Cypher"
    ax.barh(y, qer, height=0.62, color=c, alpha=0.16, zorder=1,
            edgecolor="none")
    # EA as the solid bar
    ax.barh(y, ea, height=0.62, color=c, zorder=3, edgecolor="none")
    # CI whisker on EA
    ax.errorbar(ea, y, xerr=CI, fmt="none", ecolor="#2B2B2B", elinewidth=0.9,
                capsize=2.4, capthick=0.9, alpha=0.75, zorder=4)
    # QER label tucked inside the right end of the pale bar
    ax.text(qer - 1.4, y, f"{qer:.0f}", va="center", ha="right",
            fontsize=7.0, color="#8F8F8F", zorder=5)
    # EA value, then the config that achieved it, in fixed right-hand columns
    ax.text(107, y, f"{ea:.1f}", va="center", ha="right",
            fontsize=8.8, fontweight="bold", color="#1A1A1A", zorder=5)
    ax.text(112, y, CONFIG_LABEL[cfg], va="center", ha="left", fontsize=7.4,
            color="#5A5A5A", zorder=5)

labels = [f"{META[m][0]}  ({META[m][1]})" for m in order]
ax.set_yticks(ypos)
ax.set_yticklabels(labels, fontsize=8.6)
ax.set_ylim(-0.75, len(order) - 0.25)

# separator between open-weight roster and the closed reference point
sep = len(openw) - 0.5   # between closed row and the open-weight roster
ax.axhline(sep, color="#BBBBBB", lw=0.8, ls=(0, (4, 3)), zorder=2)

ax.set_xlim(0, 142)
ax.set_xticks([0, 20, 40, 60, 80, 100])
ax.set_xlabel("Execution accuracy (%)", fontsize=8.6)
ax.xaxis.set_label_coords(0.35, -0.085)
ax.tick_params(axis="x", labelsize=8.2, length=0)
for xv in (20, 40, 60, 80, 100):
    ax.axvline(xv, ymin=0, ymax=1, color="#E8E8E8", lw=0.7, zorder=0)
ax.set_axisbelow(True)
for sp in ("top", "right", "left"):
    ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color("#CCCCCC")
ax.spines["bottom"].set_bounds(0, 100)

# column headers for the two text columns on the right
top_y = len(order) - 0.62
ax.text(107, top_y, "EA", va="bottom", ha="right", fontsize=7.4,
        fontweight="bold", color="#6E6E6E")
ax.text(112, top_y, "Best configuration", va="bottom", ha="left",
        fontsize=7.4, fontweight="bold", color="#6E6E6E")

ax.set_title("Best configuration per model, 799-item test split",
             fontsize=10.5, fontweight="bold", loc="left", pad=26)

handles = [Patch(facecolor=COLORS[k], label=CLASS_LABEL[k])
           for k in ("general", "code", "ft", "closed")]
ax.legend(handles=handles, fontsize=7.6, frameon=False, ncol=4,
          handlelength=1.1, handleheight=0.85, columnspacing=1.5,
          loc="lower left", bbox_to_anchor=(0.0, 1.005), borderaxespad=0.0)


fig.tight_layout()
out = str(outdir() / "model_best_configuration.pdf")
fig.savefig(out, bbox_inches="tight")
fig.savefig(out.replace(".pdf", ".png"), dpi=210, bbox_inches="tight")
print("wrote", out)
for m in order:
    print(f"  {META[m][0]:22s} {best[m][0]:16s} EA={best[m][1]:6.2f} QER={best[m][2]:6.2f}")
