# PIPE-Cypher audit result

Official artifact: `github.com/suraj-ranganath/PIPE-Cypher` @ `0f127208746eb1035d95803348cc5cde36d47d7e` (main HEAD) + Hugging Face dataset `suraj-ranganath/PIPE-Cypher-benchmarks`
Dataset revision: `a9ecdf6bed7e965b113b30b8b926cb46f2bac507` (pinned; `refs/heads/main`, no tags)
Total accepted benchmark items: 3,000 main export (FinBench/SNB); 3,800 across both released exports (adds 800 ICIJ Offshore Leaks)
Train/dev/test: 2,408 / 296 / 296 (main export); 640 / 80 / 80 (ICIJ export)
Governed ORDER BY + LIMIT: 375 of 3,000 main export; 475 of 3,800 combined
Single-sort governed cases: 375 of 375 main export; 475 of 475 combined
Structural exposure: **100.0000 %** (main export and combined; zero governed queries name a secondary sort expression)
Execution database publicly reproducible: **PARTIAL**
Comparator audited: YES — `pipecypher/evaluation.py::answer_set_scores`, unmodified, at the pinned commit
Extractor audited: YES — `pipecypher/text2cypher.py::clean_predicted_cypher`, unmodified, at the pinned commit
Previous NOT_TESTABLE conclusion: **SUPERSEDED — the public artifact already existed and the earlier audit missed it** (see `REVISION_NOTE.md`)
Paper effect: PIPE-Cypher becomes the fifth resource in the static structural analysis; the reported range stays **98.9 %–100 %**

---

## 1. Artifact provenance

Full evidence in `ARTIFACT_IDENTITY.md`. In brief:

- The repository has **no tags and no releases**; `main` HEAD is `0f12720…`
  (2026-06-08). Public branches `develop` (`c2bdb71…`) and
  `anonymous-acl-submission` (`bd8ba76…`) were also inspected.
- The benchmark is published as a **Hugging Face dataset**, pinned here at
  commit `a9ecdf6…`. Every file is fetched by immutable revision, never via the
  mutable `main` branch, and every digest is verified twice at download time —
  against `../scripts/pipecypher_files.sha256` and against the publisher's own
  `PIPE_CYPHER_HF_MANIFEST.json` shipped in the same revision. A mismatch aborts
  the fetch.
- Officiality rests on five first-party links: the repository's own
  `docs/reproducing_paper_experiments.md` points at the dataset; the frozen paper
  source (`develop:paper_arxiv/main_arxiv.tex:410`) carries a data-availability
  statement naming it; the dataset card points back at both the repository and
  arXiv:2606.08481; the GitHub owner and Hugging Face namespace are the first
  author's; and the **file digests match, byte for byte**, the evidence manifest
  committed upstream at
  `develop:experiments/snapshots/20260604_review_remediation/manifest.json`. The
  paper's export-table caption cites manifest hash `cf274344be2abe7e`, the prefix
  of the export checksum recorded in the release.
- Licence: dataset card `mit`; `pyproject.toml` declares MIT; **no `LICENSE`
  file exists in the repository** at the audited commit. Nothing is
  redistributed here in any case.
- One discrepancy is recorded rather than resolved silently: the dataset
  `README.md` differs from its own publisher manifest by the 41-byte YAML
  dataset-card header Hugging Face adds. No data file is affected.

## 2. Benchmark identity

Full detail in `BENCHMARK_IDENTITY.md`.

The revision contains exactly two exports, both final accepted benchmarks:

| export | items | train/dev/test | graphs | paper role |
|---|---:|---|---|---|
| `finbench_snb_full_qwen9b` | 3,000 | 2,408 / 296 / 296 | FinBench 2,000, SNB 1,000 | the main benchmark of the abstract and RQ1 |
| `icij_offshoreleaks_target100` | 800 | 640 / 80 / 80 | ICIJ Offshore Leaks 800 | third-graph enterprise-onboarding experiment |

- Reference Cypher field: **`cypher`**. Question field: **`question`**.
  Identifier: **`id`** (publisher-assigned, unique across all 3,800 rows; no ID
  was invented). `normalized_cypher` is byte-identical to `cypher` in every row,
  so the choice of field cannot move a count.
- Final benchmark, not a generation log: both manifests set
  `"accepted_only": true`, all rows carry `gates.accepted == true`, and the
  release contains no candidate pool, ledger, or rejected rows at all. The
  4,925 raw candidates the paper reports are not in the release, so no filtering
  was necessary and none was done.
- **No duplicates across splits** on exact query text or exact question text;
  every one of the 3,800 query strings is distinct, so the deduplicated variant
  of the scan equals the raw scan.
- Every row has non-empty reference Cypher, and the publisher's gate metadata
  records execution success and a non-empty result for all 3,800. This audit did
  not re-execute anything.

## 3. Static structural results

Detector: **`../scripts/cypher_order_limit_detector.py`**, sha256
`e1cc1dde559a80a76cdd369a225361018d703c4f85ed9b14d974c83412cabead`, function
`analyze` — the same file and the same function used for Neo4j-Text2Cypher,
SpCQL, Mind the Query and CypherBench. It was not forked, patched or
reconfigured for PIPE-Cypher; only a dataset adapter
(`benchmarks.py::load_pipecypher`) maps the release's fields onto the shape the
detector already consumes.

| metric | main export (3,000) | ICIJ export (800) | combined released (3,800) |
|---|---:|---:|---:|
| `N_total` | 3,000 | 800 | 3,800 |
| `N_with_ORDER_BY` | 375 | 100 | 475 |
| `N_with_LIMIT` | 1,849 | 500 | 2,349 |
| `N_with_both_anywhere` | 375 | 100 | 475 |
| `N_governed_ORDER_BY_LIMIT` | 375 | 100 | 475 |
| `N_governed_single_sort_expression` | 375 | 100 | 475 |
| `N_governed_multiple_sort_expressions` | **0** | **0** | **0** |
| **single_key_rate** | **100.0000 %** | **100.0000 %** | **100.0000 %** |

`single_key_rate = 100 × 375 / 375 = 100.0000 %` for the main paper benchmark,
and `100 × 475 / 475 = 100.0000 %` for the combined release. Source:
`order_limit_summary.csv`; the main export's row also appears in the canonical
five-resource table, `../order_limit_scan/order_limit_audit.csv`.

**Terminology.** This is *structural exposure* — the fraction of governed
`ORDER BY … LIMIT` reference queries that lack an explicit secondary sort
expression. It is not a defect rate, an error rate, an ambiguity rate, or an
evaluator failure rate. A single-key `ORDER BY … LIMIT` is not wrong.

Three structural facts belong beside the headline:

1. Every `ORDER BY` in the release is governed — `N_with_ORDER_BY` equals
   `N_governed_ORDER_BY_LIMIT` in both exports. No `ORDER BY` has a detached
   `LIMIT`, and none appears without one.
2. Every `ORDER BY` sits in the `ranking_topk` category and nowhere else.
3. The remaining 1,874 rows carry a `LIMIT` with **no `ORDER BY` at all** —
   uniformly `LIMIT 300` or `LIMIT 200`, the generation-time result caps
   documented in PIPE-Cypher's reproduction guide. That is a different structure
   (unordered truncation) and is not counted in the exposure figure.

## 4. Split / domain / category breakdown

By split (`order_limit_by_split.csv`):

| export | split | N | governed | single-sort | exposure |
|---|---|---:|---:|---:|---:|
| main | train | 2,408 | 301 | 301 | 100.0000 % |
| main | dev | 296 | 37 | 37 | 100.0000 % |
| main | test | 296 | 37 | 37 | 100.0000 % |
| ICIJ | train | 640 | 80 | 80 | 100.0000 % |
| ICIJ | dev | 80 | 10 | 10 | 100.0000 % |
| ICIJ | test | 80 | 10 | 10 | 100.0000 % |

By graph (`order_limit_by_graph.csv`):

| graph | N | governed | single-sort | exposure |
|---|---:|---:|---:|---:|
| `finbench` | 2,000 | 250 | 250 | 100.0000 % |
| `snb` | 1,000 | 125 | 125 | 100.0000 % |
| `icij_offshoreleaks` | 800 | 100 | 100 | 100.0000 % |

By category (`order_limit_summary.csv`) — `category` is a stable first-party
field, so the breakdown uses the publisher's own labels. All 475 governed pairs
are `ranking_topk` (375 main + 100 ICIJ); the other seven categories contribute
zero governed pairs in both exports.

## 5. Detector sanity checks

`manual_sanity_sample.md` records a deterministic stratified sample (seed
20260820), regenerable with `../scripts/pipecypher_sanity_sample.py`. Nothing
there overrides the detector and no classification was repaired.

| stratum | population | inspected | outcome |
|---|---:|---:|---|
| governed, single sort expression | 475 | 10 | all correct |
| governed, multiple sort expressions | **0** | 0 | population empty — nothing to inspect |
| `ORDER BY` without a governed `LIMIT` | **0** | 0 | population empty — nothing to inspect |
| `LIMIT` without a governed `ORDER BY` | 1,874 | 10 | all correct |
| detector warnings | **0** | — | see below |

Inspected single-key cases are all of the form
`… WITH x, COUNT(DISTINCT y) AS c RETURN … ORDER BY c DESC LIMIT k` or
`… SUM(t.amount) AS totalAmount … ORDER BY totalAmount DESC LIMIT 1` — one sort
expression, correctly extracted. Inspected `LIMIT`-only cases are plain
retrieval or negation queries ending in `LIMIT 300` / `LIMIT 200` with no
ordering anywhere, correctly classified as not governed.

**Detector warnings: none.** An advisory pass over all 3,800 sanitised queries
found zero occurrences of the constructs that could stress a lexical scanner —
no `CALL {}` subquery, no `COUNT {}` / `COLLECT {}` / `EXISTS {}` subquery, no
`UNION`, no `FOREACH`, no query with more than one `ORDER BY` or more than one
governed pair, and no `ORDER BY` from which zero sort expressions could be
parsed. `detector_warnings.csv` is written with a header and no rows.

**No DETECTOR LIMITATION was found, and no record required classification to be
stopped.** PIPE-Cypher's released queries are single-statement, single-clause
Cypher well inside the detector's specified scope. The whole release uses six
distinct sort expressions (`totalAmount DESC` ×249, `relatedCount DESC` ×143,
`memberCount DESC` ×79, `entityCount DESC` ×2, `totalWithdrawn DESC` ×1,
`likedPostCount DESC` ×1) — a fact that matters for interpretation (§9) rather
than for the detector.

### Detector robustness

- The detector's own unit tests run **unmodified**:
  `../tests/test_order_limit_detector.py`, 24 passed. The full external-audit
  suite is now 92 tests (75 pre-existing + 17 new five-resource regression
  assertions), all passing. No existing test was edited and no previously
  expected value was relaxed.
- Adding PIPE-Cypher changed no previously reported count:

  | benchmark | previously reported | after adding PIPE-Cypher |
  |---|---:|---:|
  | Neo4j-Text2Cypher | 99.4522 % | **99.4522 %** |
  | SpCQL | 98.9031 % | **98.9031 %** |
  | Mind the Query | 100.0000 % | **100.0000 %** |
  | CypherBench | 100.0000 % | **100.0000 %** |

  All item counts, ORDER BY counts, LIMIT counts and source pins are unchanged;
  `../tests/test_external_order_limit_regression.py` asserts each of them.

## 6. Comparator / extractor results

Full detail in `evaluator_semantics.md`; raw rows in
`comparator_conformance.csv` and `extractor_conformance.csv`.

The repository has **not moved** since the earlier audit: current `main` HEAD is
the same commit `0f12720…` that was pinned then. The battery was nonetheless
re-run against a freshly fetched, `git status`-clean clone, and the runner
refuses to proceed if the clone drifts off the pin.

| # | case | `execution_accuracy` |
|---|---|:--:|
| C01 | identical results | 1 |
| C02 | reversed rows, unordered reference | 1 |
| C02b | reversed rows, ordered reference | 1 |
| C03 | duplicate prediction row | 1 |
| C04 | duplicate reference row | 1 |
| C05 | column order changed | 1 |
| C06 | aliases changed | 0 |
| C07 | int 1 vs float 1.0 | 0 |
| C08 | tiny float difference (1e-7) | 0 |
| C09 | NULL vs NULL | 1 |
| C10 | NULL vs 0 | 0 |
| C11 | multiplicity change | 1 |
| C12 | empty vs empty | 1 |
| C13 | empty vs all-NULL row | 0 |
| C14 | valid alternate ordering for tied top-k | 1 |

Semantics, read off the code and stated without judgement: **unordered always**
(the reference query text never reaches the comparator); **duplicates erased**
(a Python `set`, not a multiset); **column order ignored**; **aliases
load-bearing for multi-column rows but discarded for single-column rows**, which
are keyed as `_scalar`; **values compared as strings**, so no numeric coercion
and no tolerance; NULL is just `'None'`; empty vs empty is exact, empty vs an
all-NULL row is not; and **the tied alternate ordering in C14 is accepted**.
Extractor: strips fences, a leading label line, leading prose lines beginning
`here` / `this query` / `explanation`, and a trailing `;`; it recovers 11 of 14
shapes, missing trailing prose (E06, E07) and a bare `<end_of_turn>` token (E13).

Both CSVs are **byte-identical** to the ones the earlier AirCypher audit
recorded. The evaluator's behaviour has not changed.

Different comparator semantics are **not** automatically defects, and none of
these choices is called incorrect. The scientific point is comparative:
independently released Text-to-Cypher evaluators operationalise "same execution
result" differently, and each difference is a silent scoring shift attributed to
the model. PIPE-Cypher's set-based comparator is immune by construction to the
ORDER-BY-boundary false zero (C14 = 1) and takes on int/float (C07), alias
(C06), and duplicate-blindness (C03, C04, C11) exposures instead.

## 7. Execution-validation feasibility

**EXECUTION_VALIDATION_FEASIBLE = PARTIAL**, and execution validation was
deliberately **not attempted**. See §12 for why that is a scope decision rather
than an omission.

| ingredient | released? |
|---|---|
| exact graph instances | **No frozen snapshot or dump is published by the authors.** Graphs are rebuilt from third-party sources. |
| reproducible loading instructions | **Yes** — the reproduction guide plus loader scripts for all three graphs, with per-graph node/relationship/label counts to check against. |
| frozen database snapshots | **No.** |
| exact reference results | **Partial.** Each row carries `result_rows_sample` capped at 5 rows plus `result_row_count_observed`. 638 of 3,000 main-export rows and 255 of 800 ICIJ rows have a truncated sample; among governed items, 45 main-export and 92 ICIJ rows are truncated — precisely the `LIMIT 10` cases. |
| evaluator / comparator | **Yes** — audited above. |

Why PARTIAL rather than YES: the instructions are unusually complete, but graph
identity is not pinned end to end. `fetch_ldbc_sources.sh` clones the four LDBC
repositories at whatever their default branches point to — **no commit pin** —
and FinBench is *regenerated* by the datagen script at `SCALE_FACTOR=0.1` rather
than distributed. `fetch_icij_offshoreleaks.sh` pins the Neo4j dump filename
(`icij-offshoreleaks-5.13.0.dump`) but its CSV path is `full-oldb.LATEST.zip`, a
mutable URL. A rebuilt graph would need its node, relationship and label counts
checked against the paper's table before any execution result could be
attributed to the benchmark rather than to a drifted snapshot.

For the record, had it been in scope: 3 graphs (FinBench 10,006 nodes / 57,622
relationships; SNB 34,735 / 70,842; ICIJ Offshore Leaks 2,016,523 / 3,339,267),
roughly 50 GB of disk and 24 GB of RAM, plus a multi-hour LDBC Spark/Maven build
for FinBench, and **475 tie-test candidates**. The exposure profile is the
sharpest of any resource audited: 330 of the 475 governed queries are `LIMIT 1`
argmax questions, and 225 sort on an integer `COUNT` alias, the most tie-prone
quantity on a small graph.

## 8. Relation to the earlier audit

`REVISION_NOTE.md` records this in full. In short: the earlier
**NOT TESTABLE FROM RELEASED ARTIFACT** conclusion is **SUPERSEDED**. The
dataset existed on 2026-06-06, more than ten weeks before that audit, and was
linked from the very commit it pinned. The comparator/extractor half of the
earlier audit is confirmed unchanged.

## 9. Threats to validity

1. **Static structure only.** The scan reads query text. It says nothing about
   whether any sort key actually ties in any database instance. A 100 %
   structural exposure is an upper bound on how often ties *could* matter, not a
   measurement of how often they *do*.
2. **A single-key `ORDER BY … LIMIT` is not an error.** For `LIMIT 1` on a
   strictly-ordered key it is exactly right. The figure is a property of the
   reference queries, not a judgment about them.
3. **The 475 governed queries are a highly templated generation family, not 475
   independent query-design decisions.** Every one of them falls in a single
   publisher-defined category, `ranking_topk`, and between them they use only
   **six distinct sort expressions**. The unit of observation is closer to the
   handful of generator templates behind them than to the item count, so a 100 %
   rate here carries less independent information than the same rate over a
   diverse, hand-written benchmark — even though the governed population (375
   main / 475 combined) is comparable in size to CypherBench's 429 and larger
   than Mind the Query's 266. This is a statement about concentration, not about
   sample size.
4. **Generation caps are not exposure.** 1,874 rows end in a bare `LIMIT 300` /
   `LIMIT 200` with no ordering. The governed-pair definition excludes them,
   which is the correct treatment, but a reader who conflates "has a LIMIT" with
   "is a top-k query" would get a very different number. The loose
   co-occurrence variant gives the same 475 here, so the two definitions do not
   diverge on this benchmark.
5. **ICIJ export checksums are not independently cross-verified.** They appear
   in the Hugging Face publisher manifest but not in the upstream repository. Its
   identity rests on an exact content match against the repository's own
   onboarding snapshot, which is strong but not a hash match.
6. **Publisher-reported executability.** "All rows have executable reference
   Cypher" is the publisher's gate metadata, not an independent re-execution.
7. **Graph identity is not pinned end to end**, which is why execution
   validation is PARTIAL rather than YES.
8. **The dataset revision could move.** `refs/heads/main` is mutable; everything
   here is pinned to commit `a9ecdf6…` and re-verified by digest on every fetch.
9. **Conformance uses synthetic result tables**, not live query output. That is
   what `answer_set_scores` consumes anyway, but the full `evaluate_prediction`
   path was not exercised.

## 10. What can be claimed

- PIPE-Cypher publicly releases an author-published benchmark at Hugging Face
  `suraj-ranganath/PIPE-Cypher-benchmarks`, revision `a9ecdf6…`, linked from the
  repository at `main` HEAD and from the paper's data-availability statement.
- The main released benchmark contains **3,000 accepted items** (FinBench 2,000,
  SNB 1,000; 2,408 / 296 / 296 train/dev/test). A second released export adds
  **800** ICIJ Offshore Leaks items, for **3,800** released items in total.
- Under the same deterministic detector used on the other four resources:
  **375 of the 3,000** main-export reference queries have a governed
  `ORDER BY` + `LIMIT`, and **375 of those 375** use a single sort expression.
  Combined across both exports, **475 of 3,800**, of which **475** are
  single-key.
- **Structural exposure = 100.0000 %** on the main benchmark and on the combined
  release.
- The result holds uniformly across all three splits and all three graphs, and
  is concentrated entirely in the `ranking_topk` category.
- Zero detector warnings; zero unsupported syntax; the detector's unit tests
  pass unmodified; the four previously reported external rates reproduce exactly.
- PIPE-Cypher's released comparator computes execution accuracy as **set
  equality over stringified rows**: order-insensitive regardless of the
  reference query, duplicate-erasing, column-order-insensitive, alias-sensitive
  for multi-column rows but alias-blind for single-column rows, with no numeric
  coercion or tolerance.

## 11. What must NOT be claimed

- **Not** that PIPE-Cypher has a 100 % defect, error, ambiguity, or
  evaluator-failure rate. A single-key `ORDER BY … LIMIT` is not itself wrong.
- **Not** that any actual boundary tie exists in the PIPE-Cypher graphs. No
  database was deployed and no query was executed.
- **Not** any false-zero rate, evaluator false-zero rate, or scoring-impact
  figure for PIPE-Cypher. That requires execution.
- **Not** any statement about PIPE-Cypher's published model scores, its
  leaderboard positions, or how its reported execution accuracies would change.
  Its own comparator is order-insensitive, so the structural exposure measured
  here does **not** propagate into the numbers its paper reports, and the
  order-sensitive false zero demonstrated live on CypherBench does not carry
  across to it.
- **Not** that PIPE-Cypher's comparator is worse, or better, than the others.
  Each trades a different set of false zeros and false positives.
- **Not** benchmark defect prevalence inferred from static structure alone.
- **Not** that the earlier "NOT TESTABLE" conclusion reflected an artifact that
  did not exist. It existed, and was linked from the audited commit.

## 12. Deliberate scope decision: no PIPE-Cypher database deployment

The FinBench, SNB and ICIJ Offshore Leaks graphs were **not** deployed, and this
artifact adds no database-execution requirement for PIPE-Cypher. The reasons:

- no frozen author-published database snapshot exists;
- third-party graph source identity is not pinned end to end (§7);
- the paper already carries live external execution validation, through
  CypherBench: 3 graphs, 57 governed items, 12 boundary ties, 12/12 valid
  deterministic alternate resolutions rejected, 45/45 untied controls accepted
  (`../cypherbench/`);
- PIPE-Cypher's static structural result and its comparator semantics answer the
  additional question — does an independently released evaluator define result
  equivalence differently? — without introducing database-drift uncertainty.

Recorded as a scope decision, not an unavailability.

## 13. Files

| file | contents |
|---|---|
| `REPORT.md` | this report |
| `ARTIFACT_IDENTITY.md` | provenance, pinning, checksums, officiality evidence |
| `BENCHMARK_IDENTITY.md` | which export is the paper benchmark, fields, integrity checks |
| `REVISION_NOTE.md` | the superseded NOT_TESTABLE conclusion and why it was wrong |
| `evaluator_semantics.md` | comparator/extractor semantics, stated without judgement |
| `order_limit_summary.csv` | main / ICIJ / combined counts, and per-category rows |
| `order_limit_by_split.csv` | per-split counts |
| `order_limit_by_graph.csv` | per-graph counts |
| `order_limit_items_derived.csv` | one row per item, all 3,800, by publisher id — derived metadata only, no publisher text |
| `detector_warnings.csv` | advisory syntax/structure flags — header only, zero rows |
| `manual_sanity_sample.md` | stratified sample, seed 20260820 |
| `comparator_conformance.csv` | C01–C14b verdicts from PIPE-Cypher's own comparator |
| `extractor_conformance.csv` | E01–E14 verdicts from PIPE-Cypher's own extractor |
| `run_manifest.json` | pins, detector and evaluator hashes, environment, result checksums |
| `checksums.sha256` | SHA-256 of every file above and of every script that produced it |

Reproduce from a clean checkout:

```bash
bash   ../../../scripts/fetch_external_resources.py     # pinned revisions, digests verified
python3 ../scripts/run_pipecypher_scan.py
python3 ../scripts/pipecypher_sanity_sample.py
python3 ../scripts/run_pipecypher_conformance.py
python3 -m pytest ../tests/ -q
```
