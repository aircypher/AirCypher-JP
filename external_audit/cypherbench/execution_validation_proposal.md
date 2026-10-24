# Phase 5 — Optional execution validation: requirements and proposal

> **STATUS: SUPERSEDED — the experiment was approved and run on 2026-08-19.**
> Results are in `results/execution_validation_summary.md`. This document is kept
> as the record of what was proposed and on what cost estimate, before the fact.
> Two deviations from the plan below, both noted here for honesty: the disk was
> freed by the user rather than by deleting this audit's graph copies, and the
> experiment was run on **three** small graphs (nba, flight_accident,
> terrorist_attack; 57 items) rather than one, because the two extra graphs cost
> under 3 MB of JSON each and raised the sample from 5 items to 57.

Per the brief, this file reported the resource cost first and proposed the
experiment for approval.

## What the upstream artifacts require

**CypherBench** is the only one of the four with a public, runnable execution
harness (evaluator + Docker deployment).

- Upstream's own warning (`external/cypherbench/README.md:61`): *"Deploying the
  graphs requires significant memory. We recommend using a machine with at least
  64GB of RAM when deploying the 7 test graphs and 128GB when deploying all 11
  graphs."*
- `docker/docker-compose-test.yml` starts **7 separate Neo4j containers**, one
  per test domain, each on image `megagonlabs/neo4j-with-loader:2.4` with the
  APOC and Graph Data Science plugins loaded.
- Source graph JSON already downloaded, 7 test domains: politics 663 MB,
  movie 507 MB, geography 333 MB, company 209 MB, fictional_character 18 MB,
  nba 7 MB, flight_accident 2 MB — **4.9 GB of JSON**, which each container
  expands into a Neo4j store plus indexes on first start.
- Upstream states loading "typically takes at least 10 minutes".

**SpCQL** cannot be executed at all: its Neo4j database is distributed only via
a Baidu Pan share (see `results/run_manifest.json` → `spcql_neo4j_database`).

**Mind the Query** ships 11 Neo4j `.dump` files (192 MB total in the repo) but
no evaluator, so executing them would mean writing a comparator — which the
brief forbids.

**Neo4j-Text2Cypher (2024v1)** ships no evaluator and no database bundle.

## What this machine can actually do

| resource | state |
|---|---|
| RAM | 314 GB total, ~162 GB available — sufficient |
| CPU | 128 cores — sufficient |
| Docker | 29.1.2, working; `megagonlabs/neo4j-with-loader:2.4` not yet pulled |
| **Disk** | **`/home` is 3.5 TB, 3.3 TB used, 2.5 GB free — 100 % full** |

**Disk is the blocker, not memory.** There is not enough free space to pull the
image, let alone materialise seven Neo4j stores. The machine is also already
running 10+ containers, including the ~108 GB `japaq-kg-v2` JVM.

Note also that this audit's own `external/` tree is 5.4 GB, of which 5.0 GB is
the CypherBench full-scale graph JSON. That 5.0 GB is needed **only** for this
phase; deleting `external/hf_cypherbench/graphs/simplekg/` reclaims it without
affecting Phases 1–4, which use `test.json` / `train.json` only.

## Proposed limited experiment (not run — awaiting approval)

Deploy **one small graph**, not seven, and use it to convert the Phase 3
findings from source-code inspection into executed evidence.

Candidate: the `nba` graph (7 MB JSON, 270 test items) or `flight_accident`
(2 MB JSON, 189 test items). Each has exactly 5 test items whose reference query
has an ORDER BY governing a LIMIT.

1. Free ~10 GB on `/home` (including dropping this audit's copy of the
   full-scale graphs).
2. `docker run` a single `megagonlabs/neo4j-with-loader:2.4` container for that
   one graph, following the single-graph recipe at
   `external/cypherbench/README.md:145-152`, on a port that does not collide
   with the four Neo4j containers already in this tree.
3. Run the **unmodified** upstream `cypherbench.metrics.execution_accuracy`
   against real query results, on hand-built prediction/reference query *pairs*
   chosen so that the two queries are semantically equivalent and differ only in
   a tie-broken ordering — the executed counterpart of conformance case C14.
4. Record whichever way it comes out. A confirmed C14 failure on real data would
   upgrade "structural risk" to "demonstrated evaluation failure"; a pass would
   mean the graph happens to have no ties on the sort keys involved, which is
   equally worth reporting.

Estimated cost: ~10 GB disk, a few GB RAM, well under an hour of wall time, no
LLM inference, no writes to any upstream repository.

**This is a proposal. Say the word and it runs; otherwise every claim in
`REPORT.md` remains labelled as source inspection, not executed evidence.**
