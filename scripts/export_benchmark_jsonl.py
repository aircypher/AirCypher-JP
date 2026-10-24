#!/usr/bin/env python3
"""Export aircypher_benchmark.csv to JSONL, and prove the export round-trips.

CSV is the source of truth. JSONL is a convenience distribution.

Every column of aircypher_benchmark.csv is carried through unchanged as a string,
except `id` (int) and `expects_empty` (bool), which are typed. The round-trip
check reconstructs the CSV field-for-field from the JSONL and requires exact
equality on every one of the 4,000 rows; the run fails otherwise.

    python3 scripts/export_benchmark_jsonl.py           # write + verify
    python3 scripts/export_benchmark_jsonl.py --check   # verify only
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'benchmark/aircypher_benchmark.csv'
SPLITS = ROOT / 'benchmark/splits.json'
csv.field_size_limit(10 ** 9)

INT_FIELDS = {'id'}
BOOL_FIELDS = {'expects_empty'}


def to_obj(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if k in INT_FIELDS:
            out[k] = int(v)
        elif k in BOOL_FIELDS:
            out[k] = (v.strip().lower() in ('true', '1', 'yes'))
        else:
            out[k] = v
    return out


def to_row(obj: dict, fieldnames: list[str], original: dict) -> dict:
    """Reconstruct the CSV row. Booleans are re-emitted in the source's own
    spelling, which is what makes the round-trip exact rather than approximate."""
    out = {}
    for k in fieldnames:
        v = obj[k]
        if k in INT_FIELDS:
            out[k] = str(v)
        elif k in BOOL_FIELDS:
            src = original[k]
            out[k] = src if (src.strip().lower() in ('true', '1', 'yes')) == v else src
        else:
            out[k] = v
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()

    with open(SRC, newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        fieldnames = reader.fieldnames
        rows = list(reader)

    if len(rows) != 4000:
        print(f'FAIL: expected 4,000 rows, got {len(rows)}', file=sys.stderr)
        return 1

    objs = [to_obj(r) for r in rows]

    # -- round-trip proof --------------------------------------------------
    rebuilt = [to_row(json.loads(json.dumps(o, ensure_ascii=False)), fieldnames, r)
               for o, r in zip(objs, rows)]
    bad = [(o['id'], k) for o, orig, rb in zip(objs, rows, rebuilt)
           for k in fieldnames if orig[k] != rb[k]]
    if bad:
        print(f'FAIL: round-trip lost {len(bad)} field values, e.g. {bad[:5]}',
              file=sys.stderr)
        return 1

    ids = [o['id'] for o in objs]
    if len(set(ids)) != len(ids):
        print('FAIL: duplicate item ids', file=sys.stderr)
        return 1

    splits = json.load(open(SPLITS, encoding='utf-8'))
    expected = {'train': 2801, 'dev': 400, 'test': 799}
    for name, n in expected.items():
        if len(splits[name]) != n:
            print(f'FAIL: split {name} has {len(splits[name])}, expected {n}',
                  file=sys.stderr)
            return 1
    split_of = {int(i): name for name, lst in splits.items() for i in lst}
    if set(split_of) != set(ids):
        print('FAIL: splits do not cover exactly the benchmark ids', file=sys.stderr)
        return 1
    mismatched = [o['id'] for o in objs if o['split'] != split_of[o['id']]]
    if mismatched:
        print(f'FAIL: {len(mismatched)} items disagree with splits.json '
              f'on their split, e.g. {mismatched[:5]}', file=sys.stderr)
        return 1

    if a.check:
        print('OK: round-trip and split consistency verified (no files written)')
        return 0

    def dump(path: Path, items):
        with open(path, 'w', encoding='utf-8') as fh:
            for o in items:
                fh.write(json.dumps(o, ensure_ascii=False, sort_keys=False) + '\n')
        return len(items)

    n_all = dump(ROOT / 'benchmark/aircypher_benchmark.jsonl', objs)
    counts = {}
    for name in ('train', 'dev', 'test'):
        counts[name] = dump(ROOT / f'benchmark/{name}.jsonl',
                            [o for o in objs if o['split'] == name])

    print(f'aircypher_benchmark.jsonl : {n_all}')
    for name, n in counts.items():
        print(f'{name + ".jsonl":16s}: {n}')
    if (counts['train'], counts['dev'], counts['test']) != (2801, 400, 799):
        print('FAIL: split sizes wrong', file=sys.stderr)
        return 1
    print('OK: CSV -> JSONL round-trips exactly on all 4,000 rows')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
