#!/usr/bin/env python3
"""Phase 0: reproducibility manifest.

Records the environment, every artifact URL, the exact revision obtained, and
every download or access failure. Run last so it also records the checksums of
the produced result files.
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


def sh(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as e:
        return f"ERROR: {type(e).__name__}"


def gitrev(rel):
    p = os.path.join(ROOT, rel)
    return sh("git", "-C", p, "rev-parse", "HEAD") if os.path.isdir(os.path.join(p, ".git")) else None


def version(mod):
    try:
        m = __import__(mod)
        return getattr(m, "__version__", "unknown")
    except Exception as e:
        return f"NOT_INSTALLED ({type(e).__name__})"


ARTIFACTS = [
    dict(key="neo4j_labs_text2cypher_repo",
         role="official neo4j-labs repository: dataset generation notebooks/CSVs and "
              "the only evaluation code Neo4j Labs publishes in this repo",
         kind="git", url="https://github.com/neo4j-labs/text2cypher",
         local_path="external/text2cypher", revision=gitrev("external/text2cypher"),
         status="OK"),
    dict(key="neo4j_text2cypher_2024v1",
         role="the released Neo4j-Text2Cypher (2024) benchmark itself; the GitHub "
              "repository above does NOT contain it",
         kind="huggingface_dataset",
         url="https://huggingface.co/datasets/neo4j/text2cypher-2024v1",
         local_path="external/hf_text2cypher-2024v1",
         revision="d9f15541ab2f99a0f54797a0109b50663554f512", status="OK"),
    dict(key="neo4j_text2cypher_2025v1",
         role="successor release, audited only as a version-sensitivity check for the "
              "Phase 1 reproduction discrepancy; not part of the headline table",
         kind="huggingface_dataset",
         url="https://huggingface.co/datasets/neo4j/text2cypher-2025v1",
         local_path="external/hf_text2cypher-2025v1",
         revision="d88b8a7d477c8c1809218f6c566bd31f1ad1e504", status="OK"),
    dict(key="spcql",
         role="official repository referenced by the CIKM 2022 SpCQL paper",
         kind="git", url="https://github.com/Guoaibo/Text-to-CQL",
         local_path="external/Text-to-CQL", revision=gitrev("external/Text-to-CQL"),
         status="OK",
         note="dataset.zip unpacked to external/Text-to-CQL_dataset/ (read-only copy; "
              "the repository itself is unmodified)"),
    dict(key="spcql_neo4j_database",
         role="the Neo4j database SpCQL queries run against",
         kind="baidu_pan_link",
         url="https://pan.baidu.com/s/1aqMZFMOOpiB1GWUo5-I7xQ?pwd=b6ix",
         local_path=None, revision=None, status="NOT_RETRIEVED",
         note="Distributed only through a Baidu Pan share, which requires a Baidu "
              "account and client. Not retrieved. No execution-based check of SpCQL "
              "is therefore possible in this study."),
    dict(key="mind_the_query",
         role="official artifact of 'Mind the Query' (EMNLP 2025 Industry Track). "
              "Verified author-provided: the URL is footnote 1 on page 1 of the "
              "published paper (aclanthology.org/2025.emnlp-industry.133.pdf)",
         kind="git", url="https://github.com/endeavorXx/Mind-the-Query",
         local_path="external/Mind-the-Query", revision=gitrev("external/Mind-the-Query"),
         status="OK", artifact_verification="ARTIFACT_VERIFIED"),
    dict(key="mind_the_query_paper",
         role="published paper, used to verify the artifact link and the stated metric",
         kind="pdf", url="https://aclanthology.org/2025.emnlp-industry.133.pdf",
         local_path="external/mindthequery.pdf", revision=None, status="OK"),
    dict(key="cypherbench_repo",
         role="official megagonlabs repository: evaluator, metrics, deployment tooling",
         kind="git", url="https://github.com/megagonlabs/cypherbench",
         local_path="external/cypherbench", revision=gitrev("external/cypherbench"),
         status="OK"),
    dict(key="cypherbench_data",
         role="CypherBench train/test tasks and the 11 property graphs",
         kind="huggingface_dataset",
         url="https://huggingface.co/datasets/megagonlabs/cypherbench",
         local_path="external/hf_cypherbench",
         revision="efdfde14c04fe174b4960544c1b1001530e2a178", status="OK"),
    dict(key="pipecypher_repo",
         role="official repository of PIPE-Cypher (arXiv:2606.08481): pipeline, "
              "evaluator, loaders, and the reproduction documentation that links "
              "the benchmark release",
         kind="git", url="https://github.com/suraj-ranganath/PIPE-Cypher",
         local_path="external/PIPE-Cypher", revision=gitrev("external/PIPE-Cypher"),
         status="OK", artifact_verification="ARTIFACT_VERIFIED",
         note="No tags and no releases exist. Public branches at the audit date: "
              "main 0f127208746eb1035d95803348cc5cde36d47d7e, develop "
              "c2bdb71781a4bfa64604385d2ec2e078e209d103, anonymous-acl-submission "
              "bd8ba76ffa08ab507cc6d594589f5c5155d1efef. pyproject.toml declares "
              "MIT; no LICENSE file is present at the audited commit."),
    dict(key="pipecypher_benchmarks",
         role="the released PIPE-Cypher benchmark: the 3,000-item "
              "finbench_snb_full_qwen9b main export scanned in the five-resource "
              "table, plus the 800-item icij_offshoreleaks_target100 onboarding "
              "export reported separately",
         kind="huggingface_dataset",
         url="https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks",
         local_path="external/hf_pipecypher-benchmarks",
         revision="a9ecdf6bed7e965b113b30b8b926cb46f2bac507", status="OK",
         artifact_verification="ARTIFACT_VERIFIED",
         note="Pinned by commit, never by the mutable main branch. Every downloaded "
              "file is verified twice by scripts/fetch_artifacts.sh: against "
              "scripts/pipecypher_files.sha256 and against the publisher manifest "
              "PIPE_CYPHER_HF_MANIFEST.json shipped in the same revision. The six "
              "finbench_snb_full_qwen9b digests also match the upstream evidence "
              "manifest committed at develop:experiments/snapshots/"
              "20260604_review_remediation/manifest.json, which is what ties this "
              "release to the paper's own experiment record. Dataset card licence: "
              "MIT."),
]

FAILURES = [
    dict(artifact="spcql_neo4j_database", reason="Baidu Pan distribution; not retrievable "
         "non-interactively", impact="no execution-based evidence for SpCQL"),
    dict(artifact="neo4j_text2cypher_2024v1 evaluation code", reason="none published; "
         "the dataset card links no evaluation repository and arXiv:2412.10064 reports "
         "Google-BLEU and Exact Match rather than an execution metric",
         impact="Phases 2-4 record NOT_AVAILABLE for this benchmark"),
    dict(artifact="mind_the_query evaluation code", reason="the artifact contains dataset "
         "generation, validation and consolidation code only",
         impact="Phases 2-4 record NOT_AVAILABLE / UNKNOWN for this benchmark"),
    dict(artifact="PIPE-Cypher graph snapshots (FinBench, SNB, ICIJ Offshore Leaks)",
         reason="no frozen author-published database snapshot exists; the graphs are "
                "rebuilt from third-party sources whose identity is not pinned "
                "end-to-end (the LDBC clones carry no commit pin, FinBench is "
                "regenerated by the datagen script, and the ICIJ CSV URL resolves to "
                "full-oldb.LATEST.zip)",
         impact="execution validation is PARTIAL and was deliberately not attempted; "
                "PIPE-Cypher evidence is static structure plus comparator/extractor "
                "conformance only"),
]

RESULT_FILES = [
    "results/order_limit_audit.csv", "results/order_limit_items_derived.csv",
    "results/order_limit_audit_variants.csv", "results/evaluator_source_audit.csv",
    "results/comparator_conformance.csv", "results/extractor_conformance.csv",
    "results/reproduction_notes.md", "evidence/evaluator_evidence.json",
    "results/execution_validation.csv",
    "results/execution_validation_diagnostics.json",
    "results/execution_validation_summary.md",
    "results/pipecypher/order_limit_summary.csv",
    "results/pipecypher/order_limit_by_split.csv",
    "results/pipecypher/order_limit_by_graph.csv",
    "results/pipecypher/order_limit_items_derived.csv",
    "results/pipecypher/detector_warnings.csv",
    "results/pipecypher/comparator_conformance.csv",
    "results/pipecypher/extractor_conformance.csv",
    "scripts/pipecypher_files.sha256",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    manifest = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(),
        "environment": {
            "os": f"{platform.system()} {platform.release()}",
            "os_full": platform.platform(),
            "distribution": sh("bash", "-lc", "lsb_release -ds 2>/dev/null || cat /etc/os-release | head -1"),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
            "python_version": sys.version.split()[0],
            "python_executable": sys.executable,
            "git_version": sh("git", "--version"),
            "docker_version": sh("docker", "--version"),
        },
        "dependency_versions": {m: version(m) for m in
                                ["pandas", "pyarrow", "numpy", "neo4j", "pydantic",
                                 "huggingface_hub", "datasets", "pytest"]},
        "artifacts": ARTIFACTS,
        "download_or_access_failures": FAILURES,
        "no_upstream_repository_was_modified": True,
        "llm_used_for_classification": False,
        "result_file_checksums": {},
    }
    for rel in RESULT_FILES:
        p = os.path.join(ROOT, rel)
        manifest["result_file_checksums"][rel] = (
            {"sha256": sha256(p), "bytes": os.path.getsize(p)} if os.path.exists(p)
            else "MISSING")

    out = os.path.join(ROOT, "results", "run_manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print("wrote", out)


if __name__ == "__main__":
    main()
