#!/usr/bin/env python3
"""Level B: reproduce the external audit.

Two modes.

  offline (the default)
      Recompute the five-resource structural table, the PIPE-Cypher
      breakdowns and the conformance verdicts from the released result
      tables, and run the detector unit tests and the regression suite
      against them. No network, no LLM, no database, no upstream clone.

  --with-upstream
      Additionally re-run the scans against the pinned upstream artifacts,
      which must already have been retrieved by
      `scripts/fetch_external_resources.py`. This is what regenerates the
      tables rather than checking them.

    python3 scripts/reproduce_external_audit.py
    python3 scripts/reproduce_external_audit.py --with-upstream

Live CypherBench execution validation is a third step and is deliberately
separate: it needs Docker and three deployed graphs. See
external_audit/scripts/run_execution_validation.sh and REPRODUCE.md.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import filecmp
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / 'external_audit'
csv.field_size_limit(10 ** 9)

EXPECTED = {
    'neo4j_text2cypher_2024v1': (44387, 11684, 11620, 99.4522),
    'spcql':                    (10008,  1094,  1082, 98.9031),
    'mind_the_query':           (27529,   266,   266, 100.0),
    'cypherbench':              (10882,   429,   429, 100.0),
    'pipecypher':               ( 3000,   375,   375, 100.0),
}

problems: list[str] = []


def rows(path: Path) -> list[dict]:
    with open(path, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def level1_structure() -> None:
    """Five-resource structural exposure. STRUCTURAL EXPOSURE, NOT A DEFECT RATE."""
    table = {r['benchmark']: r for r in
             rows(EXT / 'order_limit_scan/order_limit_audit.csv')}
    if sorted(table) != sorted(EXPECTED):
        problems.append(f'structural scan covers {sorted(table)}, expected '
                        f'{sorted(EXPECTED)}')
        return
    print('  Level 1 — structural exposure of governed ORDER BY + LIMIT references')
    print(f'    {"resource":26s} {"items":>7s} {"governed":>9s} {"single-key":>11s} '
          f'{"rate %":>9s}')
    for name, (n_items, gov, single, pct) in EXPECTED.items():
        r = table[name]
        got = (int(r['total_items']), int(r['order_limit_count']),
               int(r['order_limit_without_tiebreak_count']),
               float(r['order_limit_without_tiebreak_pct']))
        if got != (n_items, gov, single, pct):
            problems.append(f'{name}: {got} != {(n_items, gov, single, pct)}')
        recomputed = round(100 * single / gov, 4)
        if abs(recomputed - pct) > 1e-9:
            problems.append(f'{name}: rate {pct} does not recompute from '
                            f'{single}/{gov} = {recomputed}')
        print(f'    {name:26s} {n_items:7,d} {gov:9,d} {single:11,d} {pct:9.4f}')
    lo = min(p for _, _, _, p in EXPECTED.values())
    hi = max(p for _, _, _, p in EXPECTED.values())
    print(f'    range: {lo:.4f}% – {hi:.4f}%  '
          f'(structural exposure, not a defect rate)')

    pipe = {r['scope']: r for r in rows(EXT / 'pipecypher/order_limit_summary.csv')}
    for scope, (n_items, gov, single) in {
            'pipecypher_main_finbench_snb_full_qwen9b':     (3000, 375, 375),
            'pipecypher_icij_icij_offshoreleaks_target100': ( 800, 100, 100),
            'pipecypher_combined_release':                  (3800, 475, 475)}.items():
        r = pipe[scope]
        got = (int(r['N_total']), int(r['N_governed_ORDER_BY_LIMIT']),
               int(r['N_governed_single_sort_expression']))
        if got != (n_items, gov, single):
            problems.append(f'{scope}: {got} != {(n_items, gov, single)}')
        if int(r['N_governed_multiple_sort_expressions']) != 0:
            problems.append(f'{scope}: multiple-sort count is not 0')
    print('    PIPE-Cypher: main 3,000 / 375 / 375; ICIJ 800 / 100 / 100; '
          'combined 3,800 / 475 / 475')


def level2_conformance() -> None:
    """Comparator and extractor conformance against the upstream implementations."""
    cc = rows(EXT / 'conformance/comparator_conformance.csv')
    ce = rows(EXT / 'conformance/extractor_conformance.csv')
    pcc = rows(EXT / 'pipecypher/comparator_conformance.csv')
    pce = rows(EXT / 'pipecypher/extractor_conformance.csv')
    print('  Level 2 — comparator and extractor conformance')
    print(f'    CypherBench:  {len(cc)} comparator cases, {len(ce)} extractor cases')
    print(f'    PIPE-Cypher:  {len(pcc)} comparator cases, {len(pce)} extractor cases')
    order_sensitive = not all(
        r['pipecypher_execution_accuracy'] == '1'
        for r in pcc if r['test_id'] in ('C14', 'C14b'))
    if order_sensitive:
        problems.append("PIPE-Cypher's comparator is recorded as order-sensitive; "
                        'the released finding is that it is order-insensitive')
    print("    PIPE-Cypher's own comparator is order-insensitive, so its "
          'structural exposure')
    print('    does not propagate into the scores its paper reports.')


def level3_execution() -> None:
    """Live execution evidence. CypherBench only."""
    cb = rows(EXT / 'cypherbench/execution_validation.csv')
    items = {(r['graph'], r['qid']) for r in cb}
    tied = {(r['graph'], r['qid']) for r in cb
            if r['researcher_diagnostic_boundary_tie'] == 'True'}
    zeros = {(r['graph'], r['qid']) for r in cb
             if r['upstream_execution_accuracy'] == '0.0'}
    print('  Level 3 — live execution evidence (CypherBench only)')
    print(f'    graphs deployed         : {len(sorted({r["graph"] for r in cb}))}')
    print(f'    governed items examined : {len(items)}')
    print(f'    tied at the boundary    : {len(tied)}')
    print(f'    scored 0.0 upstream     : {len(zeros)}')
    print(f'    untied controls at 1.0  : {len(items - tied)}')
    for label, got, want in (('items', len(items), 57),
                             ('tied', len(tied), 12),
                             ('zeros', len(zeros), 12),
                             ('untied', len(items - tied), 45)):
        if got != want:
            problems.append(f'CypherBench {label}: {got}, expected {want}')
    if tied != zeros:
        problems.append('CypherBench: the tie set is no longer exactly the failure set')
    else:
        print('    the tie set is exactly the failure set')
    print('    No PIPE-Cypher database was deployed; nothing here demonstrates '
          'a PIPE-Cypher tie.')


def run_tests() -> None:
    print('  offline regression suite')
    try:
        import pytest  # noqa: F401
    except ImportError:
        print('    pytest is not installed; skipping the suite. '
              'Install it with: pip install pytest', file=sys.stderr)
        problems.append('pytest not installed, so the regression suite did not run')
        return
    r = subprocess.run(
        [sys.executable, '-m', 'pytest', '-q',
         str(EXT / 'tests/test_order_limit_detector.py'),
         str(EXT / 'tests/test_external_order_limit_regression.py')],
        cwd=EXT, capture_output=True, text=True)
    tail = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-2:]
    for ln in tail:
        print(f'    {ln}')
    if r.returncode:
        sys.stderr.write(r.stdout[-3000:])
        problems.append('the offline external-audit regression suite failed')
    print('    (test_comparator_conformance.py needs the upstream CypherBench '
          'package and is not run offline)')


def with_upstream() -> None:
    if not (EXT / 'external').is_dir():
        problems.append('external_audit/external/ is absent; run '
                        'scripts/fetch_external_resources.py first')
        return
    for script in ('run_order_limit_audit.py', 'run_pipecypher_scan.py',
                   'run_pipecypher_conformance.py'):
        print(f'  re-running scripts/{script}')
        r = subprocess.run([sys.executable, f'scripts/{script}'], cwd=EXT,
                           capture_output=True, text=True)
        if r.returncode:
            sys.stderr.write(r.stdout[-2000:] + r.stderr[-2000:])
            problems.append(f'{script} failed')
    comparisons = [
        ('results/order_limit_audit.csv', 'order_limit_scan/order_limit_audit.csv'),
        ('results/order_limit_audit_variants.csv',
         'order_limit_scan/order_limit_audit_variants.csv'),
        ('results/order_limit_items_derived.csv',
         'order_limit_scan/order_limit_items_derived.csv'),
        ('results/pipecypher/order_limit_summary.csv',
         'pipecypher/order_limit_summary.csv'),
        ('results/pipecypher/order_limit_by_split.csv',
         'pipecypher/order_limit_by_split.csv'),
        ('results/pipecypher/order_limit_by_graph.csv',
         'pipecypher/order_limit_by_graph.csv'),
        ('results/pipecypher/order_limit_items_derived.csv',
         'pipecypher/order_limit_items_derived.csv'),
    ]
    for regenerated, canonical in comparisons:
        a, b = EXT / regenerated, EXT / canonical
        if not a.is_file() or not b.is_file():
            problems.append(f'upstream comparison missing {regenerated} or {canonical}')
        elif not filecmp.cmp(a, b, shallow=False):
            problems.append(f'upstream regeneration mismatch: {regenerated} != {canonical}')
        else:
            print(f'    exact match: {canonical}')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--with-upstream', action='store_true')
    args = ap.parse_args()

    print('AirCypher external audit — three evidence levels, never merged\n')
    if args.with_upstream:
        with_upstream()
        print()
    level1_structure()
    print()
    level2_conformance()
    print()
    level3_execution()
    print()
    run_tests()

    print()
    if problems:
        for p in problems:
            print(f'FAIL: {p}', file=sys.stderr)
        return 1
    print('OK: the external audit reproduces from the released tables')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
