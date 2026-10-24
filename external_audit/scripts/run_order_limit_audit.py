#!/usr/bin/env python3
"""Phase 1: static ORDER BY / LIMIT audit over all five resources.

Writes:
  results/order_limit_audit.csv           one row per benchmark (all splits)
  results/order_limit_items_derived.csv   derived fields only, one row per
                                          governed ORDER BY+LIMIT item
  results/order_limit_audit_variants.csv  per-split rows + the loose
                                          (co-occurrence) definition and a
                                          deduplicated variant, for the
                                          sensitivity analysis in
                                          results/reproduction_notes.md

Deterministic. No LLM. No network.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from cypher_order_limit_detector import analyze          # noqa: E402
import benchmarks as B                                    # noqa: E402

RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)


def pct(num, den):
    return "" if den == 0 else round(100.0 * num / den, 4)


def main():
    audit_rows = []
    variant_rows = []
    item_f = open(os.path.join(RES, "order_limit_items_derived.csv"), "w",
                  newline="", encoding="utf-8")
    item_w = csv.writer(item_f)
    item_w.writerow([
        "resource", "source_item_id", "split", "has_order_by", "has_limit",
        "governed_order_limit", "sort_expression_count",
        "single_sort_expression", "detector_status", "derived_category",
        "source_revision",
    ])

    for name, loader in B.LOADERS.items():
        version = B.VERSIONS[name]
        per_split = {}
        agg = dict(total=0, ob=0, lim=0, gov=0, gov_nt=0, co=0, co_nt=0)
        seen = set()
        dedup = dict(total=0, gov=0, gov_nt=0)
        files = set()

        for rec in loader():
            r = analyze(rec["cypher"])
            files.add(rec["source_file"])
            s = rec["split"]
            ps = per_split.setdefault(s, dict(total=0, ob=0, lim=0, gov=0,
                                              gov_nt=0, co=0, co_nt=0,
                                              files=set()))
            ps["files"].add(rec["source_file"])
            for d in (agg, ps):
                d["total"] += 1
                d["ob"] += r["has_order_by"]
                d["lim"] += r["has_limit"]
                d["gov"] += r["governed"]
                d["co"] += r["cooccur"]
                if r["governed"] and not r["has_tiebreak"]:
                    d["gov_nt"] += 1
                if r["cooccur"] and not r["has_tiebreak"]:
                    d["co_nt"] += 1

            key = " ".join(str(rec["cypher"]).split())
            if key not in seen:
                seen.add(key)
                dedup["total"] += 1
                dedup["gov"] += r["governed"]
                if r["governed"] and not r["has_tiebreak"]:
                    dedup["gov_nt"] += 1

            if r["governed"]:
                item_w.writerow([
                    name, rec["item_id"], s, int(r["has_order_by"]),
                    int(r["has_limit"]), int(r["governed"]),
                    r["n_expressions"], int(r["n_expressions"] == 1),
                    "OK", rec.get("category", ""), version,
                ])

        src = ";".join(sorted(files)) if len(files) <= 4 else \
            f"{len(files)} files under " + os.path.commonpath(sorted(files))
        audit_rows.append([
            name, agg["total"], agg["ob"], agg["lim"], agg["gov"],
            agg["gov_nt"], pct(agg["gov_nt"], agg["gov"]), src, version,
        ])

        variant_rows.append([name, version, "ALL", "governed_pair", agg["total"],
                             agg["gov"], agg["gov_nt"], pct(agg["gov_nt"], agg["gov"])])
        variant_rows.append([name, version, "ALL", "loose_cooccurrence", agg["total"],
                             agg["co"], agg["co_nt"], pct(agg["co_nt"], agg["co"])])
        variant_rows.append([name, version, "ALL", "governed_pair_deduplicated",
                             dedup["total"], dedup["gov"], dedup["gov_nt"],
                             pct(dedup["gov_nt"], dedup["gov"])])
        for s, d in per_split.items():
            variant_rows.append([name, version, s, "governed_pair", d["total"],
                                 d["gov"], d["gov_nt"], pct(d["gov_nt"], d["gov"])])

    item_f.close()

    with open(os.path.join(RES, "order_limit_audit.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["benchmark", "total_items", "order_by_count", "limit_count",
                    "order_limit_count", "order_limit_without_tiebreak_count",
                    "order_limit_without_tiebreak_pct", "source_file",
                    "dataset_version"])
        w.writerows(audit_rows)

    with open(os.path.join(RES, "order_limit_audit_variants.csv"), "w",
              newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["benchmark", "dataset_version", "split", "definition",
                    "total_items", "order_limit_count",
                    "order_limit_without_tiebreak_count",
                    "order_limit_without_tiebreak_pct"])
        w.writerows(variant_rows)

    for r in audit_rows:
        print(r[:7])


if __name__ == "__main__":
    main()
