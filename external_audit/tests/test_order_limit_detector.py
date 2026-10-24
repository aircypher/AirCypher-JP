"""Unit tests for the Phase 1 detector (scripts/cypher_order_limit_detector.py).

These pin the documented behaviour of every step of the detector spec.
Run with:  python3 -m pytest tests/ -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import pytest                                            # noqa: E402
from cypher_order_limit_detector import analyze, sanitize, normalize_escapes  # noqa: E402


def A(q):
    return analyze(q)


# ------------------------------------------------------------ basic detection
def test_single_expression_order_by_with_limit():
    r = A("MATCH (n) RETURN n.a ORDER BY n.a DESC LIMIT 5")
    assert r["governed"] and r["n_expressions"] == 1 and not r["has_tiebreak"]


def test_two_expression_order_by_counts_as_tiebreak():
    r = A("MATCH (n) RETURN n.a ORDER BY n.a DESC, n.id ASC LIMIT 5")
    assert r["governed"] and r["n_expressions"] == 2 and r["has_tiebreak"]


def test_skip_between_order_by_and_limit_still_pairs():
    r = A("MATCH (n) RETURN n ORDER BY n.a SKIP 2 LIMIT 5")
    assert r["governed"] and r["n_governed_pairs"] == 1


def test_limit_without_a_preceding_order_by_is_not_governed():
    r = A("MATCH (n) RETURN n LIMIT 5")
    assert r["has_limit"] and not r["has_order_by"] and not r["governed"]


def test_order_by_without_limit_is_not_governed():
    r = A("MATCH (n) RETURN n ORDER BY n.a")
    assert r["has_order_by"] and not r["has_limit"] and not r["governed"]


def test_ungoverned_second_limit_is_counted_separately():
    q = "MATCH (n) WITH n ORDER BY n.a LIMIT 10 MATCH (n)-->(m) RETURN m LIMIT 2"
    r = A(q)
    assert r["n_limit_clauses"] == 2 and r["n_governed_pairs"] == 1


# --------------------------------------------------------------- sanitisation
def test_keywords_inside_string_literals_are_ignored():
    r = A("MATCH (n) WHERE n.s = 'ORDER BY x LIMIT 1' RETURN n")
    assert not r["has_order_by"] and not r["has_limit"]


def test_keywords_inside_double_quoted_literals_are_ignored():
    r = A('MATCH (n) WHERE n.s = "order by y limit 3" RETURN n')
    assert not r["has_order_by"] and not r["has_limit"]


def test_backticked_identifiers_are_ignored():
    r = A("MATCH (n) RETURN n.`ORDER BY` AS x")
    assert not r["has_order_by"]


def test_line_comments_are_ignored():
    r = A("MATCH (n) RETURN n // ORDER BY n.a LIMIT 1")
    assert not r["has_order_by"] and not r["has_limit"]


def test_block_comments_are_ignored():
    r = A("MATCH (n) /* ORDER BY n.a LIMIT 1 */ RETURN n")
    assert not r["has_order_by"] and not r["has_limit"]


def test_sanitize_preserves_length():
    q = "MATCH (n) WHERE n.s = 'abc' RETURN n // trailing"
    assert len(sanitize(q)) == len(q)


# ------------------------------------------------------------- word boundaries
@pytest.mark.parametrize("q", [
    "MATCH (n) RETURN n.limit",
    "MATCH (n) RETURN n.myLimit",
    "MATCH (n) WHERE n.x = $limit RETURN n",
    "MATCH (n) RETURN n LIMITED",
])
def test_limit_lookalikes_do_not_match(q):
    assert not A(q)["has_limit"]


def test_property_named_order_does_not_match():
    assert not A("MATCH (n) RETURN n.order BY")["has_order_by"]


# ------------------------------------------------------- sort-item extraction
def test_commas_inside_function_calls_do_not_split_sort_items():
    r = A("MATCH (n) RETURN n ORDER BY coalesce(n.a, n.b) LIMIT 1")
    assert r["n_expressions"] == 1 and not r["has_tiebreak"]


def test_commas_inside_a_function_call_plus_a_real_second_key():
    r = A("MATCH (n) RETURN n ORDER BY coalesce(n.a, n.b), n.c LIMIT 1")
    assert r["n_expressions"] == 2 and r["has_tiebreak"]


def test_direction_keywords_do_not_add_expressions():
    r = A("MATCH (n) RETURN n ORDER BY n.a DESCENDING LIMIT 1")
    assert r["n_expressions"] == 1


def test_sort_item_list_stops_at_the_next_clause_keyword():
    r = A("MATCH (n) WITH n ORDER BY n.a LIMIT 5 RETURN n.b, n.c")
    assert r["n_expressions"] == 1


# ----------------------------------------------------- escape normalisation
def test_literal_backslash_n_between_clauses_is_handled():
    q = "MATCH (s) WITH s ORDER BY s.a DESC\\nLIMIT 5\\nRETURN s"
    r = A(q)
    assert r["governed"] and r["n_expressions"] == 1


def test_normalize_escapes_only_touches_the_two_char_sequences():
    assert normalize_escapes("a\\nb") == "a b"
    assert normalize_escapes("a\nb") == "a\nb"


# --------------------------------------------------------------- degenerate
def test_empty_and_none_inputs():
    for q in (None, "", "   "):
        r = A(q)
        assert not r["has_order_by"] and not r["has_limit"] and r["n_expressions"] == 0
