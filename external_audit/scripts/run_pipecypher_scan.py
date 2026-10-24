#!/usr/bin/env python3
"""PIPE-Cypher structural ORDER BY / LIMIT scan.

The five-resource headline table is produced by run_order_limit_audit.py, which
registers PIPE-Cypher's 3,000-item main benchmark alongside the other four
resources. This script adds the PIPE-Cypher-specific breakdowns that table has
no column for:

  * the 800-item ICIJ Offshore Leaks onboarding export, reported separately;
  * a combined figure over both released exports;
  * per-split, per-graph and per-category breakdowns;
  * per-item classifications by publisher id, WITHOUT any publisher text.

It imports the same detector module and the same `analyze()` function used for
every other benchmark. The detector is not forked, subclassed or reconfigured.

Deterministic. No LLM. No network. Writes results/pipecypher/.

    python3 scripts/run_pipecypher_scan.py
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import cypher_order_limit_detector as D                   # noqa: E402
from cypher_order_limit_detector import analyze           # noqa: E402
import benchmarks as B                                     # noqa: E402

RES = os.path.join(ROOT, "results", "pipecypher")

EXPORTS = [
    ("pipecypher", B.PIPECYPHER_MAIN_EXPORT, B.load_pipecypher),
    ("pipecypher_icij", B.PIPECYPHER_ICIJ_EXPORT, B.load_pipecypher_icij),
]

# ── advisory notes ───────────────────────────────────────────────────────────
# These flag constructs a lexical scanner could plausibly mis-read, so that a
# reader can see the scan was not silently applied to syntax outside the
# detector's documented scope. They are recorded only; nothing here changes a
# classification, and no record is reclassified by hand.
RE_CALL_SUB = re.compile(r'(?<![\w.$`])CALL\s*\{', re.IGNORECASE)
RE_UNION = re.compile(r'(?<![\w.$`])UNION(?![\w])', re.IGNORECASE)
RE_FOREACH = re.compile(r'(?<![\w.$`])FOREACH(?![\w])', re.IGNORECASE)
RE_PARAM = re.compile(r'\$\w+')
RE_COUNT_SUB = re.compile(r'(?<![\w.$`])(COUNT|COLLECT|EXISTS)\s*\{', re.IGNORECASE)

WARNING_NOTES = {"call_subquery", "count_collect_exists_subquery", "union",
                 "foreach", "multiple_governed_pairs",
                 "order_by_and_limit_not_governed",
                 "order_by_with_zero_parsed_expressions"}


def notes_for(query, r):
    s = D.sanitize(D.normalize_escapes(str(query)))
    n = []
    if RE_CALL_SUB.search(s):
        n.append("call_subquery")
    if RE_COUNT_SUB.search(s):
        n.append("count_collect_exists_subquery")
    if RE_UNION.search(s):
        n.append("union")
    if RE_FOREACH.search(s):
        n.append("foreach")
    if RE_PARAM.search(s):
        n.append("parameter")
    if r["n_governed_pairs"] > 1:
        n.append("multiple_governed_pairs")
    if r["n_order_by_clauses"] > 1:
        n.append("multiple_order_by_clauses")
    if r["n_limit_clauses"] > 1:
        n.append("multiple_limit_clauses")
    if r["has_order_by"] and r["has_limit"] and not r["governed"]:
        n.append("order_by_and_limit_not_governed")
    if r["has_order_by"] and r["n_expressions"] == 0:
        n.append("order_by_with_zero_parsed_expressions")
    return ";".join(n)


def blank():
    return dict(total=0, ob=0, lim=0, both=0, gov=0, gov1=0, govN=0)


def bump(d, r):
    d["total"] += 1
    d["ob"] += r["has_order_by"]
    d["lim"] += r["has_limit"]
    d["both"] += r["cooccur"]
    if r["governed"]:
        d["gov"] += 1
        if r["has_tiebreak"]:
            d["govN"] += 1
        else:
            d["gov1"] += 1


def pct(a, b):
    return "" if b == 0 else round(100.0 * a / b, 4)


HDR = ["scope", "dataset_version", "N_total", "N_with_ORDER_BY", "N_with_LIMIT",
       "N_with_both_anywhere", "N_governed_ORDER_BY_LIMIT",
       "N_governed_single_sort_expression",
       "N_governed_multiple_sort_expressions", "single_key_rate_pct"]

REV = ("hf:suraj-ranganath/PIPE-Cypher-benchmarks@"
       "a9ecdf6bed7e965b113b30b8b926cb46f2bac507")


def row(label, version, d):
    return [label, version, d["total"], d["ob"], d["lim"], d["both"], d["gov"],
            d["gov1"], d["govN"], pct(d["gov1"], d["gov"])]


def main():
    os.makedirs(RES, exist_ok=True)

    item_f = open(os.path.join(RES, "order_limit_items_derived.csv"), "w",
                  newline="", encoding="utf-8")
    item_w = csv.writer(item_f)
    # Derived metadata only. No `question`, no `cypher`, no `normalized_cypher`,
    # no other publisher text field: the release is not redistributed from this
    # repository, and every classification stays traceable through the stable
    # publisher id.
    item_w.writerow([
        "source_item_id", "export", "split", "graph_or_domain", "category",
        "has_order_by", "has_limit", "governed_pair_count",
        "single_sort_expression", "sort_expression_count", "detector_warning",
    ])

    agg = {}
    by_split, by_graph, by_cat = {}, {}, {}
    combined = blank()
    warn_rows = []

    for name, export, loader in EXPORTS:
        agg[name] = blank()
        for rec in loader():
            r = analyze(rec["cypher"])
            note = notes_for(rec["cypher"], r)
            warning = ";".join(n for n in note.split(";") if n in WARNING_NOTES)
            g = rec["graph_or_domain"]
            bump(agg[name], r)
            bump(combined, r)
            bump(by_split.setdefault((name, rec["split"]), blank()), r)
            bump(by_graph.setdefault((name, g), blank()), r)
            bump(by_cat.setdefault((name, rec["category"]), blank()), r)
            item_w.writerow([
                rec["item_id"], export, rec["split"], g, rec["category"],
                int(r["has_order_by"]), int(r["has_limit"]),
                r["n_governed_pairs"],
                1 if (r["governed"] and not r["has_tiebreak"]) else 0,
                r["n_expressions"], warning,
            ])
            if warning:
                warn_rows.append([rec["item_id"], export, rec["split"], warning])
    item_f.close()

    with open(os.path.join(RES, "order_limit_summary.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HDR)
        w.writerow(row("pipecypher_main_" + B.PIPECYPHER_MAIN_EXPORT,
                       B.VERSIONS["pipecypher"], agg["pipecypher"]))
        w.writerow(row("pipecypher_icij_" + B.PIPECYPHER_ICIJ_EXPORT,
                       B.VERSIONS["pipecypher_icij"], agg["pipecypher_icij"]))
        w.writerow(row("pipecypher_combined_release", REV, combined))
        for (n, c), d in sorted(by_cat.items()):
            w.writerow(row(f"{n}::category::{c}", B.VERSIONS[n], d))

    with open(os.path.join(RES, "order_limit_by_split.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HDR)
        for (n, s), d in sorted(by_split.items()):
            w.writerow(row(f"{n}::{s}", B.VERSIONS[n], d))

    with open(os.path.join(RES, "order_limit_by_graph.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HDR)
        for (n, g), d in sorted(by_graph.items()):
            w.writerow(row(f"{n}::{g}", B.VERSIONS[n], d))

    with open(os.path.join(RES, "detector_warnings.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_item_id", "export", "split", "detector_warning"])
        w.writerows(warn_rows)

    print(f"detector       : {os.path.join(HERE, 'cypher_order_limit_detector.py')}")
    print(f"main   ({B.PIPECYPHER_MAIN_EXPORT}): "
          f"{agg['pipecypher']['total']} items, {agg['pipecypher']['gov']} governed, "
          f"{agg['pipecypher']['gov1']} single-key, "
          f"{pct(agg['pipecypher']['gov1'], agg['pipecypher']['gov'])}%")
    print(f"icij   ({B.PIPECYPHER_ICIJ_EXPORT}): "
          f"{agg['pipecypher_icij']['total']} items, {agg['pipecypher_icij']['gov']} governed, "
          f"{agg['pipecypher_icij']['gov1']} single-key, "
          f"{pct(agg['pipecypher_icij']['gov1'], agg['pipecypher_icij']['gov'])}%")
    print(f"combined       : {combined['total']} items, {combined['gov']} governed, "
          f"{combined['gov1']} single-key, {pct(combined['gov1'], combined['gov'])}%")
    print(f"detector warnings: {len(warn_rows)}")


if __name__ == "__main__":
    main()
