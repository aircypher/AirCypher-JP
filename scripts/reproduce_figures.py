#!/usr/bin/env python3
"""Regenerate every paper figure, and the table of values behind each one.

Figures are written to `figures/`; the values each figure plots are written to
`results/figure_data/` so a reader can check the data without rendering
anything, and so verification can compare data rather than PDF bytes (two
matplotlib builds do not produce byte-identical PDFs).

    python3 scripts/reproduce_figures.py
    python3 scripts/reproduce_figures.py --data-only   # skip rendering
"""
from __future__ import annotations

import argparse
import csv
import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'figures/scripts'))

FIGURES = [
    ('fig_matrix_heatmap.py', 'execution_accuracy_heatmap'),
    ('fig_models.py', 'model_best_configuration'),
    ('fig_models_1col.py', 'model_best_configuration_single_column'),
    ('fig_ladder_concerns.py', 'prompt_ladder'),
]


def _write(rel: str, header: list[str], rows: list[list]) -> str:
    buf = io.StringIO(newline='')
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(buf.getvalue(), encoding='utf-8')
    return rel


def write_figure_data() -> list[str]:
    from _data import CONFIGS, CLOSED, load_cells, config_means

    cells = load_cells()
    written = []

    # 1 — the heatmap: every cell, in the row order the figure uses.
    order = [CLOSED] + sorted((m for m in cells if m != CLOSED),
                              key=lambda m: max(cells[m][c][0] for c in CONFIGS),
                              reverse=True)
    rows = [[i, m, c, f'{cells[m][c][0]:.3f}']
            for i, m in enumerate(order) for c in CONFIGS]
    written.append(_write('results/figure_data/execution_accuracy_heatmap.csv',
                          ['row_index', 'model', 'configuration',
                           'execution_accuracy_pct'], rows))

    # 2 — best configuration per model (both the wide and single-column figure
    #     plot exactly this).
    best = {m: max(cfgs.items(), key=lambda kv: kv[1][0])
            for m, cfgs in cells.items()}
    openw = sorted((m for m in cells if m != CLOSED),
                   key=lambda m: best[m][1][0], reverse=True)
    rows = [[i, m, best[m][0], f'{best[m][1][0]:.3f}', f'{best[m][1][1]:.3f}']
            for i, m in enumerate([CLOSED] + openw)]
    written.append(_write('results/figure_data/model_best_configuration.csv',
                          ['row_index', 'model', 'best_configuration',
                           'execution_accuracy_pct', 'query_executability_pct'],
                          rows))

    # 3 — the prompt ladder: open-weight mean EA per configuration.
    means = config_means(cells, open_weight_only=True)
    rows = [[c, f'{means[c]:.3f}'] for c in CONFIGS]
    written.append(_write('results/figure_data/prompt_ladder.csv',
                          ['configuration', 'open_weight_mean_execution_accuracy_pct'],
                          rows))
    return written


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-only', action='store_true')
    args = ap.parse_args()

    if not (ROOT / 'results/execution_accuracy.csv').is_file():
        print('run scripts/score_predictions.py first', file=sys.stderr)
        return 1

    for rel in write_figure_data():
        print(f'wrote {rel}')

    if args.data_only:
        return 0

    failed = []
    for script, stem in FIGURES:
        p = ROOT / 'figures/scripts' / script
        r = subprocess.run([sys.executable, str(p)], capture_output=True, text=True)
        if r.returncode:
            failed.append(script)
            print(r.stderr.rstrip()[-800:], file=sys.stderr)
            continue
        for ext in ('pdf', 'png'):
            if not (ROOT / f'figures/{stem}.{ext}').is_file():
                failed.append(f'{script} -> {stem}.{ext}')
        print(f'wrote figures/{stem}.pdf, figures/{stem}.png')

    if failed:
        print(f'FAIL: {failed}', file=sys.stderr)
        return 1
    print('OK: 4 figures and 3 figure-data tables regenerated')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
