"""Reproducible record of Phase 3 and Phase 4.

Every assertion below states what an UPSTREAM comparator or extractor actually
does, not what we think it should do. If an upstream repository is re-cloned at
a different commit and its behaviour changes, these tests fail -- which is the
point: the numbers in REPORT.md are only valid for the pinned commits recorded
in results/run_manifest.json.

Run with:  python3 -m pytest tests/ -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import pytest                                        # noqa: E402
import upstream_adapters as U                        # noqa: E402
from conformance_cases import CASES                  # noqa: E402
import run_extractor_conformance as X                # noqa: E402

BY_ID = {c["test_id"]: c for c in CASES}


def cb(tid):
    c = BY_ID[tid]
    return U.cypherbench_verdict(c["pred"], c["target"], c["target_cypher"])


def n4j(tid):
    c = BY_ID[tid]
    return U.neo4j_labs_verdict(c["pred"], c["target"], c["target_cypher"])


# --------------------------------------------------------------- CypherBench
@pytest.mark.parametrize("tid,expected", [
    ("C01", 1.0),   # identical
    ("C02", 1.0),   # rows reversed, reference has no ORDER BY -> order ignored
    ("C02b", 0.0),  # rows reversed, reference has ORDER BY    -> order enforced
    ("C03", 0.0),   # duplicate added on prediction side
    ("C04", 0.0),   # duplicate added on reference side
    ("C05", 1.0),   # columns reordered -> permutation search finds a match
    ("C06", 1.0),   # column names differ -> names are discarded
    ("C07", 1.0),   # int 1 vs float 1.0 -> Python equality
    ("C08", 0.0),   # 1e-7 difference -> no numeric tolerance
    ("C09", 1.0),   # NULL vs NULL
    ("C10", 0.0),   # NULL vs 0
    ("C11", 0.0),   # same distinct set, different multiplicity
    ("C12", 1.0),   # empty vs empty
    ("C13", 0.0),   # empty vs one all-NULL row
    ("C14", 0.0),   # tied top-k, equally valid orderings, ORDER BY present
    ("C14b", 1.0),  # same pair without ORDER BY in the reference
])
def test_cypherbench_execution_accuracy(tid, expected):
    assert cb(tid) == expected


def test_cypherbench_order_switch_is_the_only_difference_for_C14():
    """C14 and C14b hold identical tables. The verdict flips purely because the
    reference query text contains the characters 'order by'."""
    assert BY_ID["C14"]["target"] == BY_ID["C14b"]["target"]
    assert BY_ID["C14"]["pred"] == BY_ID["C14b"]["pred"]
    assert cb("C14") == 0.0 and cb("C14b") == 1.0


def test_cypherbench_order_switch_fires_on_a_string_literal():
    """The switch is an untokenised substring test, so 'order by' inside a
    string literal turns ordered comparison on."""
    rows_a = [{"a": 1}, {"a": 2}]
    rows_b = [{"a": 2}, {"a": 1}]
    plain = "MATCH (n) WHERE n.t = 'x' RETURN n.a AS a"
    literal = "MATCH (n) WHERE n.t = 'order by' RETURN n.a AS a"
    assert U.cypherbench_verdict(rows_b, rows_a, plain) == 1.0
    assert U.cypherbench_verdict(rows_b, rows_a, literal) == 0.0


# ------------------------------------------- neo4j-labs/text2cypher notebook
@pytest.mark.parametrize("tid,expected_pass1", [
    ("C01", 1), ("C02", 1), ("C02b", 0), ("C03", 0), ("C04", 0), ("C05", 1),
    ("C06", 1), ("C07", 1), ("C08", 0), ("C09", 1), ("C10", 0), ("C11", 0),
    ("C12", 1), ("C13", 0), ("C14", 0), ("C14b", 1),
])
def test_neo4j_labs_pass_at_1(tid, expected_pass1):
    assert (1 if n4j(tid) == 1 else 0) == expected_pass1


def test_neo4j_labs_order_switch_reads_the_predicted_query_too():
    """df_sim_pair concatenates both query strings before testing for 'order by',
    so a prediction that adds ORDER BY switches the comparison into ordered mode
    even when the reference has none."""
    rows_a = [{"a": 1}, {"a": 2}]
    rows_b = [{"a": 2}, {"a": 1}]
    ref = "MATCH (n) RETURN n.a AS a"
    assert U.neo4j_df_sim_pair((ref, rows_a), ("", rows_b)) == 1.0
    assert U.neo4j_df_sim_pair(
        (ref, rows_a), ("MATCH (n) RETURN n.a AS a ORDER BY n.a", rows_b)) != 1.0


def test_neo4j_labs_collapses_equal_values_within_a_row():
    """Values in a row become a set, so a row (1, 1) and a row (1,) compare equal."""
    assert U.neo4j_df_sim_pair(("MATCH (n) RETURN n.a, n.b", [{"a": 1, "b": 1}]),
                               ("", [{"a": 1}])) == 1.0


# ------------------------------------------------------ Phase 4: extraction
@pytest.mark.parametrize("tid,should_equal_intended", [
    ("E01", True),   # raw query
    ("E02", True),   # ```cypher fence
    ("E03", True),   # generic fence
    ("E04", False),  # "Cypher: " prefix survives
    ("E05", False),  # leading prose survives
    ("E06", False),  # trailing prose survives
    ("E07", False),  # prose on both sides survives
    ("E08", False),  # both fenced blocks are concatenated
    ("E09", True),   # multiline query passes through untouched
    ("E10", False),  # trailing semicolon survives
    ("E11", False),  # a non-lowercase fence tag becomes part of the query
    ("E12", True),   # surrounding whitespace stripped
    ("E13", True),   # <end_of_turn> stripped by the evaluator
    ("E14", True),   # fence + <end_of_turn>
])
def test_cypherbench_extraction(tid, should_equal_intended):
    tid_, desc, raw, intended = next(c for c in X.CASES if c[0] == tid)
    assert (X.cypherbench_full_pipeline(raw) == intended) is should_equal_intended


def test_cypherbench_extractor_is_two_upstream_lines():
    """Guards the citation: if upstream edits these lines, the audit must be redone."""
    assert X.INFER_SRC.strip() == \
        "r = r.replace('```cypher', '').replace('```', '').strip()"
    assert "<end_of_turn>" in X.EVAL_SRC
