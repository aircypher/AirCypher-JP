# PIPE-Cypher — benchmark identity

Source: Hugging Face dataset `suraj-ranganath/PIPE-Cypher-benchmarks` at
revision `a9ecdf6bed7e965b113b30b8b926cb46f2bac507`, fetched by
`../scripts/fetch_artifacts.sh` into `external/hf_pipecypher-benchmarks/` and
never redistributed from this repository. See `ARTIFACT_IDENTITY.md` for
provenance and checksums.

## 1. Which export is the paper benchmark

The revision contains exactly two exports. Both are final accepted benchmarks,
not generation logs, and both correspond to reported paper experiments.

| export | items | role in the paper |
|---|---:|---|
| `finbench_snb_full_qwen9b` | 3,000 | **the main benchmark** — the "3,000 accepted FinBench/SNB examples" of the abstract, RQ1, and `tables_benchmark_export.tex` |
| `icij_offshoreleaks_target100` | 800 | the third-graph (ICIJ Offshore Leaks) enterprise-onboarding benchmark, `tables_icij_onboarding.tex` |

There is no third export and no alternative version of either, so no export
conflict has to be resolved. The headline structural result — the row PIPE-Cypher
contributes to the canonical five-resource table in
`../order_limit_scan/order_limit_audit.csv` — is the main 3,000-item benchmark.
The 800-item ICIJ export and the combined 3,800-item release are reported
separately in `order_limit_summary.csv`, and never substituted for the headline
benchmark size.

**Final benchmark, not an intermediate ledger.** Both `manifest.json` files set
`"accepted_only": true`; every row carries `gates.accepted == true`; the release
contains no `records.jsonl`, no rejected-candidate pool, and no repair/generation
ledger. The 4,925 raw candidates and 1,925 rejects reported in the paper are
**not** in the release, so no filtering of rejected rows was necessary and none
was done.

## 2. Files and sizes

| export | `all.jsonl` | `train.jsonl` | `dev.jsonl` | `test.jsonl` | aux |
|---|---:|---:|---:|---:|---|
| `finbench_snb_full_qwen9b` | 3,000 | 2,408 | 296 | 296 | `stats.json`, `manifest.json` |
| `icij_offshoreleaks_target100` | 800 | 640 | 80 | 80 | `stats.json`, `manifest.json` |

`all.jsonl` is exactly the union of the three split files in both exports (id
sets equal; no row appears in `all.jsonl` that is absent from the splits, and
none the other way round). **The scan reads the three split files**, so every
row is counted once and each row carries a split label.

## 3. Graphs and domains

| export | graph_profile | items | domain |
|---|---|---:|---|
| `finbench_snb_full_qwen9b` | `finbench` | 2,000 | LDBC FinBench — finance / risk |
| `finbench_snb_full_qwen9b` | `snb` | 1,000 | LDBC SNB — social network |
| `icij_offshoreleaks_target100` | `icij_offshoreleaks` | 800 | ICIJ Offshore Leaks — finance / compliance |

Category balance is exact: 375 per category × 8 categories in the main export
(250 FinBench + 125 SNB each), 100 per category × 8 in the ICIJ export. The
eight official categories are `simple_retrieval`, `complex_retrieval`,
`simple_aggregation`, `complex_aggregation`, `boolean_existence`,
`negation_difference`, `path_temporal`, `ranking_topk`. `category` is a stable
first-party field, so the per-category breakdown in `order_limit_summary.csv`
uses the publisher's own labels.

## 4. Fields used by the scan

The loader is `../scripts/benchmarks.py::load_pipecypher`. It maps these
fields onto the shape every other benchmark loader produces and does nothing
else; the detector receives the same `cypher` string it would receive from any
other resource.

| purpose | field | note |
|---|---|---|
| item identifier | `id` | publisher-assigned, stable, unique across all 3,800 rows. **No identifier was invented**, and it is the key under which every classification is published in `order_limit_items_derived.csv`. |
| reference Cypher | **`cypher`** | documented in `docs/benchmark_format.md` as "accepted read-only Cypher query" |
| natural-language question | **`question`** | documented as "generated NL question" |
| graph / domain | `graph_profile` | |
| category | `category` | |
| split | file the row was read from | `train.jsonl` / `dev.jsonl` / `test.jsonl` |

A second field, `normalized_cypher`, also exists. It is **byte-identical to
`cypher` in all 3,800 rows**, so the choice of field cannot affect any count and
no sensitivity variant is needed.

## 5. Integrity checks

| check | main export (3,000) | ICIJ export (800) |
|---|---|---|
| rows with empty/missing `cypher` | 0 | 0 |
| rows with empty/missing `question` | 0 | 0 |
| duplicate `id` | 0 | 0 |
| distinct `cypher` strings (whitespace-normalised) | 3,000 of 3,000 | 800 of 800 |
| distinct `question` strings | 3,000 | 800 |
| identical Cypher shared across splits | 0 (train/dev, train/test, dev/test all 0) | 0 |
| identical question shared across splits | 0 | 0 |
| `gates.accepted` true | 3,000 | 800 |
| `gates.execution_success` true | 3,000 | 800 |
| `gates.read_only` / `syntax_valid` / `schema_valid` / `judge_pass` true | 3,000 each | 800 each |

**Duplicates across splits: none**, on either exact query text or exact question
text. Because every query string is already unique, the deduplicated variant of
the structural scan is identical to the raw scan; it is not reported separately.

**Executable reference Cypher: every row.** The publisher's own gate metadata
records execution success and a non-empty result for all 3,800 rows, and each
row carries `result_row_count_observed` ≥ 1. This audit did **not** re-execute
anything — no database was deployed — so "executable" here is the publisher's
recorded gate outcome, not an independent verification.

## 6. What was deliberately not scanned

Nothing had to be excluded: the release contains only final accepted rows. No
rejected candidate, generation ledger, candidate pool, ablation run, or
intermediate export was read, because none is published in this dataset
revision.

## 7. What is published here, and what is not

`order_limit_items_derived.csv` carries one row per benchmark item — all 3,800 —
with the publisher's stable `id`, its export, split, graph and category, and the
detector's output. It carries **no `question`, no `cypher`, no
`normalized_cypher`, and no other publisher text field**, because the PIPE-Cypher
release is fetched at a pinned revision rather than redistributed from this
repository (`external_audit/source_versions.md`, §Redistribution). PIPE-Cypher
rows also appear in the shared
`../order_limit_scan/order_limit_items_derived.csv`, which uses the same
derived-only schema for all five resources and carries no query text.

Nothing about the counts depends on that choice: the same detector runs over the
same rows either way, and anyone who fetches the release can regenerate the full
item table, and the full text of the sanity sample, with

```bash
bash scripts/fetch_artifacts.sh
python3 scripts/run_pipecypher_scan.py
python3 scripts/pipecypher_sanity_sample.py --with-text
```
