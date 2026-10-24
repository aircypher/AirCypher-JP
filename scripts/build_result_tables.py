#!/usr/bin/env python3
"""Build the two derived result tables from the released analysis outputs.

    results/before_after_cell_scores.csv
    results/audit_effects.csv

Both are views over files that are themselves released: nothing here is
transcribed from prose, and re-running this after
`scripts/reproduce_statistics.py` and `scripts/reproduce_audit_effects.py`
must reproduce both files byte for byte.

    python3 scripts/build_result_tables.py
    python3 scripts/build_result_tables.py --check   # verify, write nothing
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
csv.field_size_limit(10 ** 9)

KIND_NOTE = {
    'reference-repair':
        'Reference queries repaired; no model output regenerated.',
    'rescoring':
        'Stored model output rescored under the corrected evaluator; '
        'no model output regenerated.',
    'input-changing rerun':
        'Prompt inputs changed, so affected cells were re-run. '
        'Not separable from run-to-run variation at N_RUNS = 1.',
}


def _rows(rel: str) -> list[dict]:
    with open(ROOT / rel, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def _render(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO(newline='')
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def before_after() -> tuple[list[str], list[list]]:
    header = ['correction', 'model', 'configuration', 'n_items', 'before_ea',
              'after_ea', 'delta_ea_pp', 'improved', 'worsened', 'unchanged',
              'bootstrap_ci_low', 'bootstrap_ci_high', 'mcnemar_p',
              'model_outputs_regenerated', 'scope_notes']
    out = []
    for r in _rows('results/paired_statistics.csv'):
        delta = round(float(r['ea_after']) - float(r['ea_before']), 3)
        out.append([r['correction'], r['model'], r['config'], r['n'],
                    r['ea_before'], r['ea_after'], f'{delta:.3f}',
                    r['improved'], r['worsened'], r['unchanged'],
                    r['ci95_low'], r['ci95_high'], r['mcnemar_exact_p'],
                    r['regenerated_outputs'], KIND_NOTE[r['kind']]])
    return header, out


def _order_limit_cell_counts() -> dict:
    """Direction and significance counts for the ORDER BY / LIMIT repair."""
    rows = [r for r in _rows('results/paired_statistics.csv')
            if r['correction'] == 'order_limit']
    fell = sum(1 for r in rows if float(r['delta_ea']) < 0)
    rose = sum(1 for r in rows if float(r['delta_ea']) > 0)
    flat = sum(1 for r in rows
               if int(r['improved']) == 0 and int(r['worsened']) == 0)
    sig = sum(1 for r in rows if r['mcnemar_exact_p'] != ''
              and float(r['mcnemar_exact_p']) < 0.05)
    return {'cells': len(rows), 'fell': fell, 'rose': rose, 'unaffected': flat,
            'significant': sig,
            'improved': sum(int(r['improved']) for r in rows),
            'worsened': sum(int(r['worsened']) for r in rows)}


def _order_limit_containment() -> dict:
    """Verdict changes inside vs outside the 81 repaired test items."""
    repaired = {r['id'] for r in _rows('benchmark/correction_log.csv')
                if r['split'] == 'test'
                and r['reason'].startswith('tie-break sort keys appended')}
    inside = outside = 0
    for r in _rows('internal_audit/order_limit/item_level/order_limit.csv'):
        if r['match_before'] == r['match_after']:
            continue
        if r['id'] in repaired:
            inside += 1
        else:
            outside += 1
    return {'repaired_test_items': len(repaired), 'changes_inside': inside,
            'changes_outside': outside}


def _prompt_grounding_ladder() -> dict:
    rows = [r for r in _rows('results/paired_statistics.csv')
            if r['correction'] == 'prompt_grounding'
            and r['model'] != 'claude_sonnet_5'
            and r['config'] in ('schema_grounded', 'few_shot', 'dkb', 'cot')]
    deltas = [float(r['delta_ea']) for r in rows]
    return {'cells': len(rows),
            'mean': round(sum(deltas) / len(deltas), 3),
            'max': round(max(deltas), 3)}


def audit_effects() -> tuple[list[str], list[list]]:
    a = json.loads((ROOT / 'results/audit_summary.json').read_text())
    ol = _order_limit_cell_counts()
    cont = _order_limit_containment()
    pg = _prompt_grounding_ladder()
    by_split = a['order_limit']['by_split']

    header = ['correction', 'quantity', 'value', 'unit', 'evidence_file']
    rows = [
        ['order_limit', 'reference queries repaired',
         a['order_limit']['reference_queries_repaired'], 'count',
         'benchmark/correction_log.csv'],
        ['order_limit', 'repairs in the train split', by_split['train'], 'count',
         'benchmark/correction_log.csv'],
        ['order_limit', 'repairs in the dev split', by_split['dev'], 'count',
         'benchmark/correction_log.csv'],
        ['order_limit', 'repairs in the test split', by_split['test'], 'count',
         'benchmark/correction_log.csv'],
        ['order_limit', 'cells analysed', ol['cells'], 'count',
         'results/paired_statistics.csv'],
        ['order_limit', 'cells unaffected', ol['unaffected'], 'count',
         'results/paired_statistics.csv'],
        ['order_limit', 'cells that fell', ol['fell'], 'count',
         'results/paired_statistics.csv'],
        ['order_limit', 'cells that rose', ol['rose'], 'count',
         'results/paired_statistics.csv'],
        ['order_limit', 'cells significant at exact McNemar p<0.05',
         ol['significant'], 'count', 'results/paired_statistics.csv'],
        ['order_limit', 'verdicts changed', ol['improved'] + ol['worsened'],
         'count', 'internal_audit/order_limit/item_level/order_limit.csv'],
        ['order_limit', 'verdicts improved', ol['improved'], 'count',
         'internal_audit/order_limit/item_level/order_limit.csv'],
        ['order_limit', 'verdicts worsened', ol['worsened'], 'count',
         'internal_audit/order_limit/item_level/order_limit.csv'],
        ['order_limit', 'verdict changes inside the repaired test items',
         cont['changes_inside'], 'count',
         'internal_audit/order_limit/item_level/order_limit.csv'],
        ['order_limit', 'verdict changes outside the repaired test items',
         cont['changes_outside'], 'count',
         'internal_audit/order_limit/item_level/order_limit.csv'],
        ['extractor', 'cells', a['extractor']['cells'], 'count',
         'internal_audit/extractor/extractfix_impact.csv'],
        ['extractor', 'predictions whose extraction changed',
         a['extractor']['predictions_whose_extraction_changed'], 'count',
         'internal_audit/extractor/extractfix_impact.csv'],
        ['extractor', 'maximum cell effect', a['extractor']['max_delta_ea'],
         'percentage points', 'internal_audit/extractor/extractfix_impact.csv'],
        ['extractor', 'minimum cell effect', a['extractor']['min_delta_ea'],
         'percentage points', 'internal_audit/extractor/extractfix_impact.csv'],
        ['ordered_results', 'cells', a['ordered_results']['cells'], 'count',
         'internal_audit/order_limit/tiefix_nolimit_impact.csv'],
        ['ordered_results', 'match flips', a['ordered_results']['match_flips'],
         'count', 'internal_audit/order_limit/tiefix_nolimit_impact.csv'],
        ['ordered_results', 'maximum cell effect',
         a['ordered_results']['max_delta_ea'], 'percentage points',
         'internal_audit/order_limit/tiefix_nolimit_impact.csv'],
        ['prompt_grounding', 'affected test items',
         a['prompt_grounding']['affected_test_items'], 'count',
         'internal_audit/prompt_grounding/affected_items_test_split.csv'],
        ['prompt_grounding', 'open-weight ladder cells', pg['cells'], 'count',
         'results/paired_statistics.csv'],
        ['prompt_grounding', 'mean effect over those cells', pg['mean'],
         'percentage points', 'results/paired_statistics.csv'],
        ['prompt_grounding', 'maximum effect over those cells', pg['max'],
         'percentage points', 'results/paired_statistics.csv'],
        ['literal_normalisation', 'cells',
         a['prompt_grounding']['literal_normalisation_cells'], 'count',
         'internal_audit/prompt_grounding/literalnormfix_impact_parallel.csv'],
        ['literal_normalisation', 'predictions changed',
         a['prompt_grounding']['literal_normalisation_changed'], 'count',
         'internal_audit/prompt_grounding/literalnormfix_impact_parallel.csv'],
        ['literal_normalisation', 'maximum cell effect',
         a['prompt_grounding']['literal_normalisation_max_delta_ea'],
         'percentage points',
         'internal_audit/prompt_grounding/literalnormfix_impact_parallel.csv'],
        ['benchmark_split', 'overlap comparisons recorded',
         a['benchmark_split']['rows'], 'count',
         'internal_audit/benchmark_split/split_overlap.csv'],
    ]
    return header, rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    targets = {
        'results/before_after_cell_scores.csv': _render(*before_after()),
        'results/audit_effects.csv': _render(*audit_effects()),
    }
    bad = []
    for rel, text in targets.items():
        p = ROOT / rel
        if args.check:
            if not p.is_file():
                bad.append(f'{rel}: missing')
            elif p.read_text(encoding='utf-8') != text:
                bad.append(f'{rel}: content differs from the recomputed table')
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')
            print(f'wrote {rel} ({text.count(chr(10)) - 1} rows)')
    if bad:
        for m in bad:
            print(f'FAIL: {m}', file=sys.stderr)
        return 1
    if args.check:
        print('OK: both derived result tables match their sources')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
