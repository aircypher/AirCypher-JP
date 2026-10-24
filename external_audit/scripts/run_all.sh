#!/usr/bin/env bash
# Reproduce every result in this study from a clean checkout.
# Requires network access for the fetch step only; everything after is offline.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== Phase 0: fetch artifacts =="
bash scripts/fetch_artifacts.sh

echo "== Phase 1: ORDER BY / LIMIT static audit =="
python3 scripts/run_order_limit_audit.py

echo "== Phase 1b: PIPE-Cypher breakdowns (ICIJ export, combined, per-item derived) =="
python3 scripts/run_pipecypher_scan.py
python3 scripts/pipecypher_sanity_sample.py

echo "== Phase 2: evaluator source audit (citations verified at build time) =="
python3 scripts/build_evaluator_audit.py

echo "== Phase 3: comparator conformance =="
python3 scripts/run_comparator_conformance.py

echo "== Phase 4: extractor conformance =="
python3 scripts/run_extractor_conformance.py

echo "== Phase 4b: PIPE-Cypher comparator/extractor conformance =="
python3 scripts/run_pipecypher_conformance.py

echo "== Tests =="
python3 -m pytest tests/ -q

echo "== Phase 0 (cont.): run manifests =="
python3 scripts/build_run_manifest.py
python3 scripts/build_pipecypher_manifest.py

echo "== Done. See REPORT.md =="
