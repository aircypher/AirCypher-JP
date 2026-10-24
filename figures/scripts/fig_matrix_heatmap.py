#!/usr/bin/env python3
"""72-cell execution-accuracy heatmap: 12 models x 6 prompt configurations.

Reads results/execution_accuracy.csv. Every value is the one
scripts/score_predictions.py derived from the prediction files.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _data import CONFIGS, CLOSED, load_cells, outdir  # noqa: E402

import matplotlib
matplotlib.use("Agg")
# IEEE PDF production: embed TrueType outlines, never Matplotlib Type 3 fonts.
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

LABEL = {
    "schema_grounded": "L0\nSchema", "few_shot": "L1\nFew-shot",
    "dkb": "L2\nDomain", "cot": "L3\nCoT",
    "naive_few_shot": "Naive\nfew-shot", "naive_cot": "Naive\nCoT",
}
DISPLAY = {
    "claude_sonnet_5": "Claude Sonnet 5", "llama31_70b": "Llama-3.1 70B",
    "codestral_22b": "Codestral 22B", "gemma3_27b": "Gemma-3 27B",
    "qwen25_coder_32b": "Qwen2.5-Coder 32B", "neo4j_gemma3_27b": "Neo4j-Gemma-3 27B",
    "qwen25_coder_7b": "Qwen2.5-Coder 7B", "gemma2_9b": "Gemma-2 9B",
    "qwen25_coder_7b_t2c": "Qwen2.5-Coder-T2C 7B", "deepseek_coder_v2": "DeepSeek-Coder-V2",
    "llama3.2_3b": "Llama-3.2 3B", "phi3_mini": "Phi-3-mini 3.8B",
}
SHORT = {
    "claude_sonnet_5": "Sonnet5", "llama31_70b": "L70B",
    "codestral_22b": "C22B", "gemma3_27b": "G3-27B",
    "qwen25_coder_32b": "Q32B", "neo4j_gemma3_27b": "N4J-G3",
    "qwen25_coder_7b_t2c": "Q7B-T2C", "qwen25_coder_7b": "Q7B",
    "deepseek_coder_v2": "DS-V2", "gemma2_9b": "G2-9B",
    "llama3.2_3b": "L3.2-3B", "phi3_mini": "Phi3",
}

cells = load_cells()
order = [CLOSED] + sorted((m for m in cells if m != CLOSED),
                          key=lambda m: max(cells[m][c][0] for c in CONFIGS),
                          reverse=True)
M = np.array([[cells[m][c][0] for m in order] for c in CONFIGS])

fig, ax = plt.subplots(figsize=(7.2, 2.45))
im = ax.imshow(M, cmap="YlGnBu", vmin=0, vmax=float(M.max()), aspect="auto")

ax.set_xticks(range(len(order)))
ax.set_xticklabels([SHORT[m] for m in order], fontsize=6.2, rotation=35,
                   ha="right", rotation_mode="anchor")
ax.set_yticks(range(len(CONFIGS)))
ax.set_yticklabels([LABEL[c].replace("\n", " ") for c in CONFIGS], fontsize=6.5)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)

hi = M.max()
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=5.7,
                color="white" if v > 0.58 * hi else "#20303a",
                fontweight="bold" if v == hi else "normal")

ax.axhline(3.5, color="#444", lw=0.8, ls=(0, (3, 2)))
cb = fig.colorbar(im, ax=ax, fraction=0.018, pad=0.012)
cb.ax.tick_params(labelsize=6, length=0)
cb.outline.set_visible(False)

fig.tight_layout()
out = str(outdir() / "execution_accuracy_heatmap.pdf")
fig.savefig(out, bbox_inches="tight")
fig.savefig(out.replace(".pdf", ".png"), dpi=210, bbox_inches="tight")
print("wrote", out)
flat = int(np.argmax(M))
print(f"  best cell: {order[flat % M.shape[1]]}/"
      f"{CONFIGS[flat // M.shape[1]]} = {hi:.3f}%")
