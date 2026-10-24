#!/usr/bin/env python3
"""Provenance manifest and checksums for the PIPE-Cypher sub-audit.

Written by script, never by hand. Run after run_pipecypher_scan.py and
run_pipecypher_conformance.py.

Records the external pins, the detector identity, the upstream evaluator
identity, and the SHA-256 of every result file this sub-audit produces.

    python3 scripts/build_pipecypher_manifest.py
"""
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results", "pipecypher")
CLONE = os.path.join(ROOT, "external", "PIPE-Cypher")

PINNED_COMMIT = "0f127208746eb1035d95803348cc5cde36d47d7e"
DATASET_REVISION = "a9ecdf6bed7e965b113b30b8b926cb46f2bac507"

RESULT_FILES = [
    "order_limit_summary.csv", "order_limit_by_split.csv",
    "order_limit_by_graph.csv", "order_limit_items_derived.csv",
    "detector_warnings.csv", "manual_sanity_sample.md",
    "comparator_conformance.csv", "extractor_conformance.csv",
]

SCRIPTS = [
    "cypher_order_limit_detector.py", "benchmarks.py", "run_order_limit_audit.py",
    "run_pipecypher_scan.py", "run_pipecypher_conformance.py",
    "pipecypher_sanity_sample.py", "pipecypher_files.sha256",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sh(*args):
    try:
        return subprocess.check_output(args, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}"


def upstream(rel):
    p = os.path.join(CLONE, rel)
    return sha256(p) if os.path.isfile(p) else "NOT_FETCHED"


def main():
    clone_head = (sh("git", "-C", CLONE, "rev-parse", "HEAD")
                  if os.path.isdir(os.path.join(CLONE, ".git")) else "NOT_FETCHED")
    clone_dirty = (sh("git", "-C", CLONE, "status", "--porcelain")
                   if clone_head not in ("NOT_FETCHED",) else "")

    m = {
        "sub_audit": "PIPE-Cypher — structural ORDER BY / LIMIT scan and "
                     "comparator/extractor conformance",
        "generated_at": datetime.datetime.now().astimezone().isoformat(),
        "no_llm_used": True,
        "no_database_deployed": True,
        "no_benchmark_regenerated": True,
        "no_upstream_repository_was_modified": True,
        "upstream": {
            "repository": "https://github.com/suraj-ranganath/PIPE-Cypher",
            "pinned_commit": PINNED_COMMIT,
            "clone_head": clone_head,
            "clone_matches_pin": clone_head == PINNED_COMMIT,
            "clone_worktree_clean": clone_dirty == "",
            "tags": [],
            "releases": [],
            "other_public_branches": {
                "develop": "c2bdb71781a4bfa64604385d2ec2e078e209d103",
                "anonymous-acl-submission": "bd8ba76ffa08ab507cc6d594589f5c5155d1efef",
            },
            "dataset": "https://huggingface.co/datasets/"
                       "suraj-ranganath/PIPE-Cypher-benchmarks",
            "dataset_revision": DATASET_REVISION,
            "dataset_revision_ref": "refs/heads/main",
            "dataset_created": "2026-06-06T10:27:00.000Z",
            "dataset_last_modified": "2026-06-09T11:13:56.000Z",
            "dataset_card_licence": "mit",
            "repository_licence": "pyproject.toml declares MIT; no LICENSE file "
                                  "exists at the audited commit",
            "paper": "arXiv:2606.08481v1",
            "paper_published": "2026-06-07T06:53:09Z",
            "main_export": "finbench_snb_full_qwen9b (3,000 items)",
            "secondary_export": "icij_offshoreleaks_target100 (800 items)",
            "expected_file_digests": "scripts/pipecypher_files.sha256",
        },
        "detector": {
            "path": "scripts/cypher_order_limit_detector.py",
            "sha256": sha256(os.path.join(HERE, "cypher_order_limit_detector.py")),
            "function": "analyze",
            "shared_with": ["neo4j_text2cypher_2024v1", "spcql", "mind_the_query",
                            "cypherbench"],
            "modified_for_pipecypher": False,
        },
        "upstream_evaluator_under_test": {
            "comparator": "pipecypher/evaluation.py::answer_set_scores",
            "extractor": "pipecypher/text2cypher.py::clean_predicted_cypher",
            "evaluation_py_sha256": upstream("pipecypher/evaluation.py"),
            "text2cypher_py_sha256": upstream("pipecypher/text2cypher.py"),
            "validator_py_sha256": upstream("pipecypher/validator.py"),
            "called_unmodified": True,
        },
        "environment": {
            "os": platform.platform(),
            "python_version": sys.version.split()[0],
        },
        "audit_scripts": {},
        "result_file_checksums": {},
    }

    for s in SCRIPTS:
        p = os.path.join(HERE, s)
        m["audit_scripts"][f"scripts/{s}"] = (
            sha256(p) if os.path.isfile(p) else "MISSING")
    for f in RESULT_FILES:
        p = os.path.join(RES, f)
        m["result_file_checksums"][f] = (
            {"sha256": sha256(p), "bytes": os.path.getsize(p)}
            if os.path.isfile(p) else "MISSING")

    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, "run_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=2)
        fh.write("\n")

    lines = ["# SHA-256 of every file the PIPE-Cypher sub-audit produces, and of",
             "# every script that produces them. Written by",
             "# scripts/build_pipecypher_manifest.py; never hand-edited.",
             "#",
             "# Expected digests of the FETCHED upstream files are recorded",
             "# separately, in scripts/pipecypher_files.sha256, and are verified by",
             "# scripts/fetch_artifacts.sh at download time.",
             ""]
    for f in RESULT_FILES:
        p = os.path.join(RES, f)
        if os.path.isfile(p):
            lines.append(f"{sha256(p)}  {f}")
    for s in SCRIPTS:
        p = os.path.join(HERE, s)
        if os.path.isfile(p):
            lines.append(f"{sha256(p)}  ../../scripts/{s}")
    with open(os.path.join(RES, "checksums.sha256"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"wrote {RES}/run_manifest.json and checksums.sha256")
    missing = [k for k, v in m["result_file_checksums"].items() if v == "MISSING"]
    if missing:
        print("MISSING result files:", ", ".join(missing))
    print("clone matches pin:", m["upstream"]["clone_matches_pin"],
          "| worktree clean:", m["upstream"]["clone_worktree_clean"])


if __name__ == "__main__":
    main()
