"""Regression assertions for the canonical five-resource external audit.

Repo-only: reads the committed result CSVs. No network, no clone, no database,
no model. These lock the published numbers so a later change to the detector,
a loader, or a fetch pin fails loudly instead of quietly moving a paper figure.

The four pre-PIPE-Cypher expectations are the values that were already
published; they are asserted unchanged, not adjusted to accommodate the fifth
resource.

`ROOT` is the directory holding `tests/`: the research tree in development, and
`external_audit/` in the released artifact. The result files sit at different
relative paths in the two, so each is looked up in both places.
"""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _find(*candidates: str) -> Path:
    for c in candidates:
        p = ROOT / c
        if p.is_file():
            return p
    raise AssertionError(f'none of these result files exist: {candidates}')


def _rows(path: Path) -> list[dict]:
    with open(path, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope='module')
def audit() -> dict[str, dict]:
    path = _find('results/order_limit_audit.csv',          # research tree
                 'order_limit_scan/order_limit_audit.csv')  # released artifact
    return {r['benchmark']: r for r in _rows(path)}


@pytest.fixture(scope='module')
def pipe() -> dict[str, dict]:
    path = _find('results/pipecypher/order_limit_summary.csv',
                 'pipecypher/order_limit_summary.csv')
    return {r['scope']: r for r in _rows(path)}


@pytest.fixture(scope='module')
def pipe_splits() -> dict[str, dict]:
    path = _find('results/pipecypher/order_limit_by_split.csv',
                 'pipecypher/order_limit_by_split.csv')
    return {r['scope']: r for r in _rows(path)}


# ── the canonical five-resource table ────────────────────────────────────────
# benchmark -> (items, governed pairs, single sort expression, rate string)
EXPECTED = {
    'neo4j_text2cypher_2024v1': (44387, 11684, 11620, '99.4522'),
    'spcql':                    (10008,  1094,  1082, '98.9031'),
    'mind_the_query':           (27529,   266,   266, '100.0'),
    'cypherbench':              (10882,   429,   429, '100.0'),
    'pipecypher':               ( 3000,   375,   375, '100.0'),
}


def test_exactly_five_resources(audit):
    assert set(audit) == set(EXPECTED)


@pytest.mark.parametrize('name', sorted(EXPECTED))
def test_resource_counts(audit, name):
    items, governed, single, rate = EXPECTED[name]
    row = audit[name]
    assert int(row['total_items']) == items
    assert int(row['order_limit_count']) == governed
    assert int(row['order_limit_without_tiebreak_count']) == single
    assert float(row['order_limit_without_tiebreak_pct']) == float(rate)


def test_reported_range_is_98_9_to_100(audit):
    rates = [float(r['order_limit_without_tiebreak_pct']) for r in audit.values()]
    assert round(min(rates), 4) == 98.9031
    assert max(rates) == 100.0


def test_pipecypher_pinned_to_the_audited_dataset_revision(audit):
    assert 'a9ecdf6bed7e965b113b30b8b926cb46f2bac507' in audit['pipecypher']['dataset_version']
    assert 'finbench_snb_full_qwen9b' in audit['pipecypher']['dataset_version']


# ── PIPE-Cypher, main / ICIJ / combined ──────────────────────────────────────
PIPE_EXPECTED = {
    'pipecypher_main_finbench_snb_full_qwen9b':     (3000, 375, 375, 0),
    'pipecypher_icij_icij_offshoreleaks_target100': ( 800, 100, 100, 0),
    'pipecypher_combined_release':                  (3800, 475, 475, 0),
}


@pytest.mark.parametrize('scope', sorted(PIPE_EXPECTED))
def test_pipecypher_scopes(pipe, scope):
    items, governed, single, multi = PIPE_EXPECTED[scope]
    row = pipe[scope]
    assert int(row['N_total']) == items
    assert int(row['N_governed_ORDER_BY_LIMIT']) == governed
    assert int(row['N_governed_single_sort_expression']) == single
    assert int(row['N_governed_multiple_sort_expressions']) == multi
    assert float(row['single_key_rate_pct']) == 100.0


def test_pipecypher_main_splits(pipe_splits):
    for split, n in (('train', 2408), ('dev', 296), ('test', 296)):
        assert int(pipe_splits[f'pipecypher::{split}']['N_total']) == n
    assert sum(int(pipe_splits[f'pipecypher::{s}']['N_total'])
               for s in ('train', 'dev', 'test')) == 3000


def test_pipecypher_icij_splits(pipe_splits):
    for split, n in (('train', 640), ('dev', 80), ('test', 80)):
        assert int(pipe_splits[f'pipecypher_icij::{split}']['N_total']) == n
    assert sum(int(pipe_splits[f'pipecypher_icij::{s}']['N_total'])
               for s in ('train', 'dev', 'test')) == 800


def test_combined_is_main_plus_icij(pipe):
    main = pipe['pipecypher_main_finbench_snb_full_qwen9b']
    icij = pipe['pipecypher_icij_icij_offshoreleaks_target100']
    both = pipe['pipecypher_combined_release']
    for col in ('N_total', 'N_with_ORDER_BY', 'N_with_LIMIT',
                'N_governed_ORDER_BY_LIMIT', 'N_governed_single_sort_expression'):
        assert int(main[col]) + int(icij[col]) == int(both[col]), col


def test_no_detector_warnings():
    path = _find('results/pipecypher/detector_warnings.csv',
                 'pipecypher/detector_warnings.csv')
    assert _rows(path) == []


def test_derived_items_carry_no_publisher_text():
    """The PIPE-Cypher release is not redistributed from this repository."""
    path = _find('results/pipecypher/order_limit_items_derived.csv',
                 'pipecypher/order_limit_items_derived.csv')
    with open(path, newline='', encoding='utf-8') as fh:
        header = next(csv.reader(fh))
    for forbidden in ('question', 'cypher', 'reference_cypher',
                      'normalized_cypher', 'result_rows_sample'):
        assert forbidden not in header
    rows = _rows(path)
    assert len(rows) == 3800
    assert len({r['source_item_id'] for r in rows}) == 3800
    assert sum(int(r['single_sort_expression']) for r in rows) == 475
    assert sum(1 for r in rows if int(r['governed_pair_count']) > 0) == 475


def test_shared_item_csv_is_derived_only_for_all_resources():
    path = _find('results/order_limit_items_derived.csv',
                 'order_limit_scan/order_limit_items_derived.csv')
    with open(path, newline='', encoding='utf-8') as fh:
        header = next(csv.reader(fh))
    assert header == [
        'resource', 'source_item_id', 'split', 'has_order_by', 'has_limit',
        'governed_order_limit', 'sort_expression_count',
        'single_sort_expression', 'detector_status', 'derived_category',
        'source_revision',
    ]
    forbidden = {'question', 'cypher', 'reference_cypher', 'normalized_cypher',
                 'publisher_prose', 'source_file', 'order_by_expressions'}
    assert forbidden.isdisjoint(header)
    rows = _rows(path)
    assert len(rows) == sum(v[1] for v in EXPECTED.values())
    assert {r['resource'] for r in rows} == set(EXPECTED)
    assert all(r['detector_status'] == 'OK' for r in rows)
