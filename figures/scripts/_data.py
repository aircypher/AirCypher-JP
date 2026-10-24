"""Shared figure data loader.

Every quantitative figure reads its values from results/execution_accuracy.csv
and results/query_executability.csv, which scripts/reproduce_scores.py derives
from the prediction files. No figure carries a hard-coded score.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CONFIGS = ['schema_grounded', 'few_shot', 'dkb', 'cot', 'naive_few_shot', 'naive_cot']
CLOSED = 'claude_sonnet_5'


def load_cells() -> dict:
    """{model: {config: (ea_pct, qer_pct)}} straight from the released matrices."""
    ea = {r['model']: r for r in csv.DictReader(
        open(ROOT / 'results/execution_accuracy.csv', newline=''))}
    qer = {r['model']: r for r in csv.DictReader(
        open(ROOT / 'results/query_executability.csv', newline=''))}
    if set(ea) != set(qer):
        raise SystemExit('EA and QER matrices disagree on the model list')
    return {m: {c: (float(ea[m][c]), float(qer[m][c])) for c in CONFIGS} for m in ea}


def config_means(cells: dict, open_weight_only: bool = True) -> dict:
    """{config: mean EA} — the ladder figure's rung heights."""
    models = [m for m in cells if not (open_weight_only and m == CLOSED)]
    return {c: sum(cells[m][c][0] for m in models) / len(models) for c in CONFIGS}


def outdir() -> Path:
    d = ROOT / 'figures'
    d.mkdir(parents=True, exist_ok=True)
    return d
