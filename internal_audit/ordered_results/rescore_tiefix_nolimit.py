"""
One-off targeted re-score for the 2026-07-31 tied-ORDER-BY-without-LIMIT
comparator fix (PAPER_METHODS.md §10.5.5).

No LLM is re-run and NO Cypher is re-executed. The fix changes exactly one
input to the canonical comparator: the `ordered` flag for gold queries that
have ORDER BY, no LIMIT, and whose gold rows tie on every sort key. Flipping
`ordered` True->False can change a stored verdict in exactly one way:

    ORDER_MISMATCH  (rows equal as a multiset, sequence differs)  ->  EXACT

because every other match_type is computed identically under both branches of
`compare()` (EXACT implies multiset equality; CONTENT_MISMATCH, PRED_EMPTY,
EMPTY_MATCH, GOLD_EMPTY_PRED_NONEMPTY and PRED_NOT_EXECUTED never consult row
order). The re-score therefore reads each cell's frozen predictions and rewrites
only `ordered` / `order_reason` (metadata, all affected ids) and, for
ORDER_MISMATCH rows on affected ids, `match` / `match_type`. QER is untouched by
construction. summary.json is regenerated with the canonical compute_run_summary.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import GOLD_CACHE, RESULTS_DIR
from core.result_comparator import is_ordered_query
from core.summary import compute_run_summary

DRY = '--dry-run' in sys.argv
BENCH = Path(__file__).resolve().parents[1] / 'v3_implementation' / 'benchmark_v3.csv'

gold = json.loads(Path(GOLD_CACHE).read_text())
bench = pd.read_csv(BENCH)
bench['id'] = bench['id'].astype(str)

# New ordered-decision for every benchmark id, computed once from frozen gold.
new_flags = {}
for _, r in bench.iterrows():
    recs = gold.get(r['id'], {}).get('records')
    new_flags[r['id']] = is_ordered_query(r['gold_cypher'], r['category'],
                                          r['motif_signature'], gold_records=recs)
affected = {i for i, (o, _) in new_flags.items() if not o and
            'every row ties' in new_flags[i][1]}
print(f'affected ids (ORDER BY, no LIMIT, fully tied): {len(affected)}')

report = []
for pred_path in sorted(RESULTS_DIR.glob('*/*/predictions_run1.csv')):
    model_id, config = pred_path.parts[-3], pred_path.parts[-2]
    df = pd.read_csv(pred_path)
    df['id'] = df['id'].astype(str)
    n = len(df)
    old_ea = round(100.0 * pd.to_numeric(df['match']).sum() / n, 3)
    old_qer = round(100.0 * pd.to_numeric(df['qer']).sum() / n, 3)

    n_meta, n_flip = 0, 0
    for idx, row in df.iterrows():
        if row['id'] not in affected:
            continue
        ordered, reason = new_flags[row['id']]
        if int(row['ordered']) != int(bool(ordered)) or row['order_reason'] != reason:
            df.at[idx, 'ordered'] = int(bool(ordered))
            df.at[idx, 'order_reason'] = reason
            n_meta += 1
        if row['match_type'] == 'ORDER_MISMATCH':
            df.at[idx, 'match'] = 1
            df.at[idx, 'match_type'] = 'EXACT'
            n_flip += 1

    new_ea = round(100.0 * pd.to_numeric(df['match']).sum() / n, 3)
    new_qer = round(100.0 * pd.to_numeric(df['qer']).sum() / n, 3)
    assert new_ea >= old_ea and new_qer == old_qer, (model_id, config, old_ea, new_ea)
    rec = dict(model=model_id, config=config, n=n, n_meta_updated=n_meta,
               n_match_flips=n_flip, old_ea=old_ea, new_ea=new_ea,
               d_ea=round(new_ea - old_ea, 3), old_qer=old_qer, new_qer=new_qer,
               d_qer=round(new_qer - old_qer, 3))
    report.append(rec)
    print(rec, flush=True)

    if not DRY and (n_meta or n_flip):
        df.to_csv(pred_path, index=False)
        summary_path = pred_path.parent / 'summary.json'
        old_summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
        rs = compute_run_summary(pred_path, model_id, config, run_index=1)
        summary_path.write_text(json.dumps({
            'model_id': model_id,
            'model_display': old_summary.get('model_display', model_id),
            'config': config,
            'benchmark_csv': old_summary.get('benchmark_csv', ''),
            'gold_cache': str(GOLD_CACHE),
            'mock': old_summary.get('mock', False),
            'generated_at': old_summary.get('generated_at', ''),
            'rescored_at_tiefix_20260728': old_summary.get('rescored_at_tiefix_20260728', False),
            'rescored_at_extractfix_20260731': old_summary.get('rescored_at_extractfix_20260731', False),
            'rescored_at_tiefix_nolimit_20260731': True,
            'aggregate': {
                'model_id': model_id, 'config': config, 'n_runs': 1,
                'total_per_run': rs['total'],
                'ea_pct': {'mean': rs['ea_pct'], 'std': 0.0, 'ci95_low': rs['ea_pct'],
                           'ci95_high': rs['ea_pct'], 'n': 1, 'single_run': True},
                'qer_pct': {'mean': rs['qer_pct'], 'std': 0.0, 'ci95_low': rs['qer_pct'],
                            'ci95_high': rs['qer_pct'], 'n': 1, 'single_run': True},
                'per_run': [{'run_index': 1, 'ea_pct': rs['ea_pct'], 'qer_pct': rs['qer_pct'],
                             'match_count': rs['match_count'],
                             'extraction_failure_count': rs['extraction_failure_count'],
                             'execution_failure_count': rs['execution_failure_count'],
                             'llm_error_count': rs['llm_error_count'],
                             'blocked_count': rs['blocked_count']}],
                'mean_extraction_failure': float(rs['extraction_failure_count']),
                'mean_execution_failure': float(rs['execution_failure_count']),
                'mean_llm_error': float(rs['llm_error_count']),
            },
            'runs': [rs],
        }, indent=2))

out = Path(__file__).resolve().parent / ('tiefix_nolimit_impact%s.csv' % ('_dryrun' if DRY else ''))
pd.DataFrame(report).to_csv(out, index=False)
print('\nWrote', out)
