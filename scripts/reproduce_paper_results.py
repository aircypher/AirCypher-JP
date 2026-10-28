#!/usr/bin/env python3
"""Level A: reproduce reported aggregates from released frozen evidence.

No model inference, no model API, no Neo4j database, no GPU, no network.

Runs, in order:

    1  benchmark -> JSONL, with a field-for-field round-trip proof
    2  execution-accuracy and query-executability matrices from the 72
       prediction files
    3  extractor provenance replay over all 57,528 stored raw outputs
    4  audit quantities re-derived from the released audit tables
    5  paired bootstrap and exact McNemar over the item-level records
    6  inter-rater reliability
    7  the two derived result tables
    8  figures and the values behind them
    9  the offline external-audit regression suite
   10  every headline claim

Any step that fails aborts the run with a non-zero exit status. Nothing is
written outside this artifact.

    python3 scripts/reproduce_paper_results.py
    python3 scripts/reproduce_paper_results.py --skip-figures
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

STEPS = [
    ('benchmark -> JSONL, with round-trip proof',
     [PY, 'scripts/export_benchmark_jsonl.py']),
    ('execution accuracy and query executability from the prediction files',
     [PY, 'scripts/score_predictions.py']),
    ('extractor provenance replay over all 57,528 stored outputs',
     [PY, 'scripts/verify_extractor_provenance.py']),
    ('audit quantities re-derived from the released audit tables',
     [PY, 'scripts/reproduce_audit_effects.py']),
    ('paired bootstrap and exact McNemar (seed 20260820)',
     [PY, 'scripts/reproduce_statistics.py']),
    ('inter-rater reliability',
     [PY, 'scripts/reproduce_reliability.py']),
    ('derived result tables',
     [PY, 'scripts/build_result_tables.py']),
    ('figures and figure data',
     [PY, 'scripts/reproduce_figures.py']),
    ('external audit, offline regression suite',
     [PY, 'scripts/reproduce_external_audit.py']),
    ('headline claims',
     [PY, 'scripts/check_headline_claims.py']),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--skip-figures', action='store_true',
                    help='skip figure rendering (matplotlib not installed); '
                         'the figure data tables are still written')
    ap.add_argument('--quiet', action='store_true',
                    help='print only the step result lines')
    args = ap.parse_args()

    steps = list(STEPS)
    if args.skip_figures:
        steps = [(n, c + ['--data-only'] if 'reproduce_figures' in c[1] else c)
                 for n, c in steps]

    print(f'AirCypher artifact — Level A reproduction')
    print(f'root   : {ROOT}')
    print(f'python : {sys.version.split()[0]}\n')

    failures = []
    for i, (name, cmd) in enumerate(steps, 1):
        head = f'[{i}/{len(steps)}] {name}'
        print(f'\033[1m{head}\033[0m' if sys.stdout.isatty() else head)
        t0 = time.time()
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        dt = time.time() - t0
        if r.returncode:
            failures.append(name)
            sys.stdout.write(r.stdout[-4000:])
            sys.stderr.write(r.stderr[-4000:])
            print(f'    FAILED after {dt:.1f}s')
            break
        if not args.quiet:
            tail = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-3:]
            for ln in tail:
                print(f'    {ln}')
        print(f'    ok ({dt:.1f}s)')

    print()
    if failures:
        print('LEVEL A REPRODUCTION FAILED at: ' + failures[0], file=sys.stderr)
        return 1
    print('AIRCYPHER-JP ARTIFACT 1.0: LEVEL A REPRODUCTION COMPLETE')
    print('reported aggregates, audit quantities, and figure data were '
          'recomputed from frozen outputs and released evidence; JAPAQ-backed '
          'execution and comparator verdicts were not regenerated')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
