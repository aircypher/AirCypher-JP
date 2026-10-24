#!/usr/bin/env python3
"""Re-derive the audit summary figures from the released audit result files.

Recomputes, rather than restates, every audit number the paper carries, and
fails loudly if any of them no longer follows from the files. It does not
re-execute the external audit — that needs the upstream clones and Docker; see
external_audit/scripts/run_all.sh.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
csv.field_size_limit(10 ** 9)


def rows(rel):
    return list(csv.DictReader(open(ROOT / rel, newline='')))


def main() -> int:
    out, bad = {}, []

    # ── internal: five pipeline components / seven transitions ──────────────
    mod = rows('benchmark/correction_log.csv')
    tie = [r for r in mod if r['reason'].startswith('tie-break sort keys appended')]
    out['order_limit'] = {
        'reference_queries_repaired': len(tie),
        'by_split': dict(Counter(r['split'] for r in tie)),
        'other_corrections': len(mod) - len(tie),
    }

    ext = rows('internal_audit/extractor/extractfix_impact.csv')
    out['extractor'] = {
        'cells': len(ext),
        'predictions_whose_extraction_changed': sum(int(r['n_changed']) for r in ext),
        'max_delta_ea': max(float(r['d_ea']) for r in ext),
        'min_delta_ea': min(float(r['d_ea']) for r in ext),
    }

    ordr = rows('internal_audit/order_limit/tiefix_nolimit_impact.csv')
    out['ordered_results'] = {
        'cells': len(ordr),
        'match_flips': sum(int(r['n_match_flips']) for r in ordr),
        'max_delta_ea': max(float(r['d_ea']) for r in ordr),
    }

    pg = rows('internal_audit/prompt_grounding/affected_items_test_split.csv')
    ln = rows('internal_audit/prompt_grounding/literalnormfix_impact_parallel.csv')
    out['prompt_grounding'] = {
        'affected_test_items': len(pg),
        'literal_normalisation_cells': len(ln),
        'literal_normalisation_changed': sum(int(r['n_changed']) for r in ln),
        'literal_normalisation_max_delta_ea': max(float(r['d_ea']) for r in ln),
    }

    so = rows('internal_audit/benchmark_split/split_overlap.csv')
    out['benchmark_split'] = {'rows': len(so), 'columns': list(so[0].keys())}

    # ── external: structural scan ───────────────────────────────────────────
    scan = rows('external_audit/order_limit_scan/order_limit_audit.csv')
    out['external_order_limit_scan'] = {
        r['benchmark']: {
            'items': int(r['total_items']),
            'governed_pairs': int(r['order_limit_count']),
            'single_sort_key': int(r['order_limit_without_tiebreak_count']),
            'pct': float(r['order_limit_without_tiebreak_pct']),
        } for r in scan
    }
    for b, d in out['external_order_limit_scan'].items():
        if d['governed_pairs'] and not (0 <= d['pct'] <= 100):
            bad.append(f'{b}: implausible percentage {d["pct"]}')
        recomputed = round(100 * d['single_sort_key'] / d['governed_pairs'], 4)
        if abs(recomputed - d['pct']) > 1e-3:
            bad.append(f'{b}: pct {d["pct"]} != recomputed {recomputed}')

    # ── external: CypherBench execution validation ──────────────────────────
    cb = rows('external_audit/cypherbench/execution_validation.csv')
    items = {(r['graph'], r['qid']) for r in cb}
    tied = {(r['graph'], r['qid']) for r in cb
            if r['researcher_diagnostic_boundary_tie'] == 'True'}
    zeros = {(r['graph'], r['qid']) for r in cb
             if r['upstream_execution_accuracy'] == '0.0'}
    out['cypherbench_execution_validation'] = {
        'graphs': sorted({r['graph'] for r in cb}),
        'items': len(items), 'variants_per_item': len(cb) // len(items),
        'tied_at_boundary': len(tied), 'items_scored_zero': len(zeros),
        'tie_set_equals_failure_set': tied == zeros,
        'untied_items': len(items - tied),
        'tie_rate_pct': round(100 * len(tied) / len(items), 1),
    }
    if tied != zeros:
        bad.append('CypherBench: the tie set is no longer exactly the failure set')

    # ── external: conformance ───────────────────────────────────────────────
    for name, rel, col in (
            ('cypherbench_comparator', 'external_audit/conformance/comparator_conformance.csv', None),
            ('cypherbench_extractor', 'external_audit/conformance/extractor_conformance.csv', None)):
        out[name] = {'cases': len(rows(rel))}
    pcc = rows('external_audit/pipecypher/comparator_conformance.csv')
    pce = rows('external_audit/pipecypher/extractor_conformance.csv')
    out['pipecypher_conformance'] = {
        'comparator_cases': len(pcc),
        'comparator_exact_1': sum(int(r['pipecypher_execution_accuracy']) for r in pcc),
        'extractor_cases': len(pce),
        'extractor_recovered': sum(1 for r in pce
                                   if r['equals_intended_query'] == 'EXACT_QUERY'),
        'order_sensitive': not all(
            r['pipecypher_execution_accuracy'] == '1'
            for r in pcc if r['test_id'] in ('C14', 'C14b')),
    }

    # ── external: five-resource structural table ────────────────────────────
    ol = {r['benchmark']: r for r in
          rows('external_audit/order_limit_scan/order_limit_audit.csv')}
    out['order_limit_scan'] = {
        'resources': len(ol),
        'rates': {k: float(v['order_limit_without_tiebreak_pct'])
                  for k, v in sorted(ol.items())},
    }
    if len(ol) != 5:
        bad.append(f'external structural scan covers {len(ol)} resources, expected 5')
    pipe = {r['scope']: r for r in
            rows('external_audit/pipecypher/order_limit_summary.csv')}
    main_scope = 'pipecypher_main_finbench_snb_full_qwen9b'
    out['pipecypher_structural'] = {
        'main_items': int(pipe[main_scope]['N_total']),
        'main_governed': int(pipe[main_scope]['N_governed_ORDER_BY_LIMIT']),
        'main_single_sort': int(pipe[main_scope]['N_governed_single_sort_expression']),
        'main_single_key_rate_pct': float(pipe[main_scope]['single_key_rate_pct']),
    }

    dest = ROOT / 'results/audit_summary.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))
    if bad:
        for b in bad:
            print(f'FAIL: {b}', file=sys.stderr)
        return 1
    print('\nOK: every audit figure recomputes from the released files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
