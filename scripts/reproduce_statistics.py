#!/usr/bin/env python3
"""Paired uncertainty for the measurement corrections.

No model is run. Every statistic comes from the stored item-level before/after
correctness records in internal_audit/*/item_level/, built by
the item-level record builder in the working repository.

The design is paired by construction: the same benchmark item is scored twice,
under the harness before and after one correction. The right summary is
therefore the discordant pair count, not two independent proportions.

For each (correction, cell):

    n           items scored under both harness states
    b           0 -> 1  (improved)
    c           1 -> 0  (worsened)
    delta_ea    100 * (b - c) / n   -- identical to (EA_after - EA_before)
    ci          paired bootstrap 95% percentile interval on delta_ea,
                resampling ITEMS with replacement (seed below), so the
                pairing is preserved in every resample
    mcnemar_p   exact McNemar: two-sided binomial test of b successes in
                b + c trials against p = 0.5. Exact, not the chi-square
                approximation, because b + c is small in most cells.

BOOTSTRAP_SEED is fixed and reported. Cells with b + c == 0 have a degenerate
interval [0, 0] and no test; they are reported as such rather than omitted.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parent.parent
BOOTSTRAP_SEED = 20260820
N_BOOTSTRAP = 10000
csv.field_size_limit(10 ** 9)

SOURCES = [
    ('order_limit', 'internal_audit/order_limit/item_level/order_limit.csv',
     'reference-repair'),
    ('extractor', 'internal_audit/extractor/item_level/extractor.csv', 'rescoring'),
    ('extractor_labelfix', 'internal_audit/extractor/item_level/extractor_labelfix.csv',
     'rescoring'),
    ('prompt_grounding',
     'internal_audit/prompt_grounding/item_level/prompt_grounding.csv',
     'input-changing rerun'),
    ('literal_normalisation',
     'internal_audit/prompt_grounding/item_level/literal_normalisation.csv',
     'rescoring'),
]


def paired_stats(pairs: list[tuple[int, int]], rng) -> dict:
    n = len(pairs)
    b = sum(1 for x, y in pairs if x == 0 and y == 1)
    c = sum(1 for x, y in pairs if x == 1 and y == 0)
    before = 100.0 * sum(x for x, _ in pairs) / n
    after = 100.0 * sum(y for _, y in pairs) / n
    delta = after - before

    # Paired bootstrap. Resampling items with replacement and recomputing the
    # delta is equivalent to a multinomial draw over the three per-item
    # outcomes (+1 improved, -1 worsened, 0 unchanged), because the delta is a
    # mean of per-item differences. Drawing the counts directly is the same
    # distribution and is fast enough to run over every cell.
    if b + c == 0:
        lo = hi = 0.0
    else:
        u = n - b - c
        draws = rng.multinomial(n, [b / n, c / n, u / n], size=N_BOOTSTRAP)
        boots = 100.0 * (draws[:, 0] - draws[:, 1]) / n
        lo, hi = np.percentile(boots, [2.5, 97.5])

    p = binomtest(b, b + c, 0.5).pvalue if (b + c) else None
    return {'n': n, 'improved': b, 'worsened': c, 'unchanged': n - b - c,
            'ea_before': round(before, 3), 'ea_after': round(after, 3),
            'delta_ea': round(delta, 3),
            'ci95_low': round(lo, 3), 'ci95_high': round(hi, 3),
            'mcnemar_exact_p': (round(p, 6) if p is not None else '')}


def main() -> int:
    rows = []
    for cid, rel, kind in SOURCES:
        path = ROOT / rel
        cells = defaultdict(list)
        regen = defaultdict(int)
        for r in csv.DictReader(open(path, newline='')):
            key = (r['model'], r['config'])
            cells[key].append((int(r['match_before']), int(r['match_after'])))
            regen[key] += int(r['raw_output_changed'])
        for (m, c), pairs in sorted(cells.items()):
            rng = np.random.default_rng(BOOTSTRAP_SEED)
            s = paired_stats(pairs, rng)
            rows.append({'correction': cid, 'kind': kind, 'model': m, 'config': c,
                         'regenerated_outputs': regen[(m, c)], **s})

    out = ROOT / 'results/paired_statistics.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    meta = {'bootstrap_seed': BOOTSTRAP_SEED, 'n_bootstrap': N_BOOTSTRAP,
            'test': 'exact McNemar (two-sided binomial on discordant pairs)',
            'interval': 'paired bootstrap, 95% percentile, items resampled with replacement',
            'rows': len(rows)}
    (ROOT / 'results/paired_statistics_meta.json').write_text(
        json.dumps(meta, indent=1) + '\n')

    print(f'rows written : {len(rows)}')
    for cid, _, _ in SOURCES:
        sub = [r for r in rows if r['correction'] == cid]
        sig = sum(1 for r in sub
                  if r['mcnemar_exact_p'] != '' and float(r['mcnemar_exact_p']) < 0.05)
        big = max(sub, key=lambda r: abs(r['delta_ea']))
        print(f'  {cid:22s} cells={len(sub):3d} p<0.05 in {sig:3d}  '
              f'largest |delta| {big["model"]}/{big["config"]} = {big["delta_ea"]:+.3f} '
              f'[{big["ci95_low"]:+.3f}, {big["ci95_high"]:+.3f}]')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
