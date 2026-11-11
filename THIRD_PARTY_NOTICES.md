# Third-party notices

**No third-party dataset or repository is redistributed in this artifact.**

Every external resource the audit touched is recorded below with its exact
pinned revision and is fetched from its original public location by
`scripts/fetch_external_resources.py`. Each remains under its own licence, and
nothing here grants any right over any of them.

Pinned revisions are better evidence than copies: a copy proves only what was
copied, and diverges silently when upstream moves. The five clones plus the
Hugging Face downloads total about 5.4 GB, of which the CypherBench graph data
alone is 5.0 GB.

Machine-readable: `external_audit/source_versions.csv`. Full narrative,
including what could not be obtained: `external_audit/source_versions.md`.

---

## Redistribution classification

Every third-party resource is classified `REDISTRIBUTABLE`, `FETCH_ONLY` or
`UNKNOWN`. **The default is `FETCH_ONLY` when licensing is unclear**, and no
resource in this artifact is classified `REDISTRIBUTABLE`, because none is
redistributed.

| resource | licence as the source states it | class | redistributed here |
|---|---|---|---|
| Neo4j-Text2Cypher (2024) | repository CC0 1.0; dataset card apache-2.0 | FETCH_ONLY | no |
| SpCQL | **none stated** | FETCH_ONLY | no |
| Mind the Query | Apache-2.0 | FETCH_ONLY | no |
| CypherBench | Apache-2.0 | FETCH_ONLY | no |
| PIPE-Cypher | declared MIT, no licence text at the audited commit | FETCH_ONLY | no |

Apache-2.0 and CC0 would permit redistribution with attribution. It was still
not done, for the reason above. SpCQL carries no licence and therefore no
redistribution right at all. Mind the Query contains third-party personal data
— roughly 350 email addresses in two of its synthetic graphs — which is a
further reason not to copy it.

---

## Neo4j-Text2Cypher (2024)

| | |
|---|---|
| authors | Ozsoy et al. |
| paper | *Text2Cypher: Bridging Natural Language and Graph Databases*, arXiv:2412.10064 |
| repository | `https://github.com/neo4j-labs/text2cypher` |
| commit | `9d84a99596018178aaa876253fe5ebd29d69405c` |
| dataset | `https://huggingface.co/datasets/neo4j/text2cypher-2024v1` |
| dataset revision | `d9f15541ab2f99a0f54797a0109b50663554f512` |
| successor also checked | `neo4j/text2cypher-2025v1` @ `d88b8a7d477c8c1809218f6c566bd31f1ad1e504` |
| licence | repository CC0 1.0 (`LICENSE`); dataset card apache-2.0 |
| redistributed | no |
| reason | pinned revision is stronger evidence than a copy |

The repository and the benchmark are **different objects and must not be
conflated**. `neo4j-labs/text2cypher` holds generation notebooks and raw
synthetic CSVs; the benchmark is the Hugging Face dataset. The repository's only
evaluation code is a tutorial notebook applied to a 27-item hand-written movie
set, audited here under that name. The released benchmark itself publishes no
evaluator.

## SpCQL

| | |
|---|---|
| authors | Guo et al. |
| paper | *SpCQL: A Semantic Parsing Dataset for Converting Natural Language into Cypher*, CIKM 2022, pp. 3973-3977 |
| repository | `https://github.com/Guoaibo/Text-to-CQL` |
| commit | `302267dd604ae7a505e5d548bdeda01ba49c4734` |
| licence | **none stated** — no `LICENSE` file; the repository tracks two files, `README.md` and `dataset.zip` |
| redistributed | no |
| reason | **no licence means no redistribution right.** Only the commit hash, the upstream URL and this project's derived counts are carried here. |

Its Neo4j database is `NOT_RETRIEVED`: distributed only through a share
requiring an account. Its evaluation code is `NOT_AVAILABLE`. No substitute was
used for either.

## Mind the Query

| | |
|---|---|
| paper | *Mind the Query*, EMNLP 2025 Industry Track, ACL Anthology `2025.emnlp-industry.133` |
| repository | `https://github.com/endeavorXx/Mind-the-Query` |
| commit | `ec4054a1b7df7e6310efa95c56bb6e7cebc4d161` |
| licence | Apache-2.0 (`LICENSE` in repository) |
| redistributed | no |
| reason | pinned revision is stronger evidence than a copy; **and the dataset contains third-party personal data** — roughly 350 email addresses in its `pole` and `er` synthetic graphs |

Publishes no evaluator. Its paper defines the metric as "identical results"
without further specification, so its comparison semantics are `UNKNOWN` rather
than absent, and no proxy was substituted.

## CypherBench

| | |
|---|---|
| authors | Feng et al. |
| paper | *CypherBench: Towards Precise Retrieval over Full-scale Modern Knowledge Graphs in the LLM Era*, arXiv:2412.18702 |
| repository | `https://github.com/megagonlabs/cypherbench` |
| commit | `94605181d12d9bc837f737a37b9d46471c2f3eff` |
| dataset | `https://huggingface.co/datasets/megagonlabs/cypherbench` |
| dataset revision | `efdfde14c04fe174b4960544c1b1001530e2a178` |
| container image | `megagonlabs/neo4j-with-loader:2.4` |
| licence | Apache-2.0 (repository `LICENSE` and dataset card) |
| redistributed | no |

CypherBench publishes both a comparator and an extractor, and **both were
called unmodified** in the conformance batteries and in the execution
validation. The container image is pulled from its published tag; it is not
rebuilt or modified. The full 11-graph deployment was `NOT_ATTEMPTED` — upstream
asks for 64 GB of RAM and seven containers — and three graphs were deployed
instead.

## PIPE-Cypher

| | |
|---|---|
| authors | Ranganath and Raghavendra |
| paper | *PIPE-Cypher: Automatic Enterprise Benchmark Generation for Text-to-Cypher Systems*, arXiv:2606.08481 v1 |
| repository | `https://github.com/suraj-ranganath/PIPE-Cypher` |
| commit | `0f127208746eb1035d95803348cc5cde36d47d7e` (a branch commit; the repository has no tags) |
| dataset | `https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks` |
| dataset revision | `a9ecdf6bed7e965b113b30b8b926cb46f2bac507` |
| licence | recorded exactly as the sources state it: the dataset card declares `license: mit`, and `pyproject.toml` declares `license = {text = "MIT"}`, but **no `LICENSE` file is present at the audited commit** — a licence *declaration* rather than a licence *text* |
| redistributed | no |
| reason | pinned revision is stronger evidence than a copy, and the licensing is a declaration without a text |

**Fetched, never vendored, and deliberately stripped of publisher text.** This
artifact's per-item PIPE-Cypher classifications are published under the
publisher's own stable ids in
`external_audit/pipecypher/order_limit_items_derived.csv`, carrying the
detector's output and **no `question`, `cypher`, `normalized_cypher` or any
other publisher text field**. The shared table
`external_audit/order_limit_scan/order_limit_items_derived.csv` applies the
same derived-only policy to all five resources. Regression tests assert that
no publisher-text column is present. Anyone who
fetches the release at the pinned revision can regenerate the full table from
the released scripts.

Its graph snapshots are `NOT_PUBLISHED` and no PIPE-Cypher database was
deployed; that is a deliberate scope decision.

---

## What this artifact does contain from those sources

Its own derived outputs, and nothing else. The released per-item structural
table contains stable identifiers and detector classifications, not questions
or reference queries:

- per-item structural classifications produced by this project's detector;
- comparator and extractor conformance verdicts produced by running the
  upstream implementations unmodified;
- execution-validation results from three deployed CypherBench graphs;
- an evidence file quoting **short cited line ranges** of upstream source, each
  with repository, commit and line numbers, verified against the pinned
  sources at build time.

Short cited excerpts of upstream source appear only in
`external_audit/evidence/evaluator_evidence.json` and only to substantiate a
specific claim about that evaluator's semantics, with the citation attached.

## Software dependencies

This artifact's own code is MIT (`LICENSE`). It depends on, and does
not redistribute, the packages listed in `environment/requirements.txt`: numpy
(BSD-3-Clause), scipy (BSD-3-Clause), pandas (BSD-3-Clause), matplotlib
(matplotlib licence, PSF-based), PyYAML (MIT), irrCAC (MIT) and pytest (MIT).
Each remains under its own licence. Running the benchmark on models (README,
Path A) additionally uses Ollama (MIT), the Neo4j Python driver (Apache-2.0),
requests (Apache-2.0), python-dotenv (BSD-3-Clause), the Anthropic Python SDK
(MIT, for Claude Sonnet 5 only) and Neo4j itself; each model pulled through
Ollama is under its own licence. Level B additionally uses `git`,
`huggingface_hub` (Apache-2.0), `datasets` (Apache-2.0), `pyarrow`
(Apache-2.0) and Docker.

## Underlying measurement data

The air-quality measurements behind the knowledge graph are third-party
government data — Japanese national and prefectural ambient air-quality
monitoring — and appear here only in derived, aggregated form as reference
result digests and row counts. Their original terms govern the source
measurements; this artifact grants no rights over them. See `LICENSE-DATA.txt`
in the Zenodo data package.
