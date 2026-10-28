# Release notes

This file records how the review copy (internal build 1.0.0) was assembled.
The changes made for public release 1.0 are listed in `CHANGELOG.md` and,
file by file with digests, in `provenance/changes_review_to_1_0.csv`.

How this artifact was assembled, what was left out, and why.

| | |
|---|---|
| artifact version | review copy (internal build 1.0.0) |
| built | 2026-08-20 |
| built from | the AirCypher working repository at commit `9b7d2ec9e479d31edf88397e8f8a5c0c1688c44c`, clean tree |
| built by | a build script that reads the working repository and writes only into a separate staging tree; the working repository was never modified |

**No scientific value was changed in preparing this release.** Every released
file is either a byte-identical copy of a file in the working repository, a
copy with internal paths rewritten to their release names, or a table derived
from released files by a script that is itself released.
`provenance/source_map.csv` records, for every released path, the internal
source it came from, both SHA-256 digests, the transformation applied and the
file's scientific role. Where the two digests are equal the file is
byte-identical to its source.

---

## 1. What was renamed, and why

Development filenames were replaced by canonical ones **where a reader
consults the file directly**. Column names and table schemas were left
untouched throughout, because renaming a column could break a reproduction for
purely cosmetic gain.

| release path | internal source |
|---|---|
| `benchmark/aircypher_benchmark.csv` | `benchmark/benchmark_v3.csv` |
| `benchmark/aircypher_benchmark.jsonl` | `benchmark/aircypher.jsonl` |
| `benchmark/splits.json` | `benchmark/splits_v3.json` |
| `benchmark/test_split.csv` | `benchmark/test_split_v3.csv` |
| `benchmark/alternate_questions.csv` | `benchmark/paraphrases_v3.csv` |
| `benchmark/correction_log.csv` | `benchmark/modification_log.csv` |
| `predictions/<model>/<configuration>.csv` | `predictions/raw/<model>/<config>/predictions_run1.csv` |
| `predictions/run_logs/<model>/<configuration>.log` | `predictions/raw/<model>/<config>/run.log` |
| `annotations/` | `validation/` |
| `evaluation/` | `evaluator/` and `configs/`, flattened into one directory |
| `reference_results/` | `references/frozen_results/` |
| `internal_audit/` | `audit/internal/` |
| `external_audit/` | `audit/external/` |
| `results/execution_accuracy.csv` | `results/corrected_matrix.csv` |
| `results/query_executability.csv` | `results/corrected_qer_matrix.csv` |
| `results/result_matrix.csv` | `results/cell_summary.csv` |
| `results/paired_statistics.csv` | `results/statistical_analysis/paired_effects.csv` |
| `results/audit_summary.json` | `results/audit_effects/audit_summary.json` |
| `results/annotation_reliability.json` | `results/statistical_analysis/annotation_reliability.json` |
| `figures/execution_accuracy_heatmap.*` | `figures/final/fig_matrix_heatmap.*` |
| `figures/model_best_configuration.*` | `figures/final/fig_models.*` |
| `figures/model_best_configuration_single_column.*` | `figures/final/fig_models_1col.*` |
| `figures/prompt_ladder.*` | `figures/final/fig_ladder_concerns.*` |
| `provenance/matrix_provenance.md` | `results/matrix_discrepancy.md` |
| `provenance/benchmark_generation.md` | `docs/provenance/nl_generation_provenance.md` |
| `external_audit/source_versions.md` | `docs/external_artifact_versions.md` |
| `scripts/score_predictions.py` | `scripts/reproduce_scores.py` |
| `scripts/reproduce_statistics.py` | `scripts/paired_uncertainty.py` |
| `scripts/reproduce_reliability.py` | `scripts/annotation_reliability.py` |
| `scripts/reproduce_audit_effects.py` | `scripts/reproduce_audit.py` |
| `scripts/export_benchmark_jsonl.py` | `scripts/export_jsonl.py` |
| `scripts/check_headline_claims.py` | `tests/test_headline_claims.py` |

### What was deliberately **not** renamed

- **The evaluator's module filenames.** `cypher_extractor.py`,
  `literal_normalizer.py` and `result_comparator.py` are already
  publication-quality names, and other released source refers to them by name.
  Renaming them to `extractor.py` and `comparator.py` would make the artifact
  internally inconsistent for no gain.
- **The prompt configuration names.** `schema_grounded`, `few_shot`, `dkb` and
  `cot` appear in the `config` column of all 72 prediction files, in every run
  log and in the paper. Renaming them to `L0`–`L3` would break the chain from a
  figure back to the file that produced it. The mapping is in
  `provenance/prompt_inventory.csv` and `prompts/README.md`.
- **The internal audit filenames.** Names like `extractfix_impact.csv` and
  `tiefix_nolimit_impact_dryrun.csv` encode which correction each table belongs
  to and which run was the dry-run control; they are meaningful, not
  placeholders. The archival rescoring scripts write exactly those names, so
  renaming the tables would leave the scripts describing files that no longer
  exist.
- **The external audit's internal layout.** Its released regression tests
  locate the result tables by path. Renaming
  `external_audit/order_limit_scan/order_limit_audit.csv` to
  `order_limit_summary.csv` would break the tests that verify it — a worse
  outcome than a slightly longer path.
- **Any column name, in any table.**

## 2. Content changes, in full

Three, and only three, released files differ from their source in content
rather than in path text. Each is recorded in `provenance/source_map.csv` with
both digests.

### 2.1 `annotations/human_judgements.csv`

The seven-way and one-way verdict tables were concatenated into one file with a
leading `annotation_set` column. **No verdict, note, item id or annotator label
was altered**, and the count is unchanged at 5,593 + 3,201 = 8,794. The
reliability computation, which now filters this file to
`annotation_set = test_split_7way`, reproduces the released observed agreement,
Fleiss kappa and Gwet AC1 exactly.

### 2.2 `figures/scripts/fig_ladder_concerns.py` — a label correction

The prompt-ladder figure labelled its rung heights **"median EA"** while the
value it computes and plots is the open-weight **mean** EA per configuration —
which is what the figure's own documentation says, what `config_means()`
computes, and what this artifact reports everywhere else. The label now reads
"mean EA".

**No plotted value changed.** The regenerated figure differs from the released
PDF only in that label, and `results/figure_data/prompt_ladder.csv` carries the
values so anyone can check. This is flagged here rather than fixed quietly
because the same figure and caption may appear in the manuscript, where the
same correction is owed.

### 2.3 `evaluation/config.py` — two stale development comments

Removed, above the model roster:

```
# ── Models under evaluation (PLACEHOLDER — fill in before a real run) ─────────
# TODO(user): finalize this list. These mirror the v2 study for continuity.
```

replaced by:

```
# ── Models under evaluation ──────────────────────────────────────────────────
# This roster is final. The twelve models below are the ones evaluated,
# and every one of the 72 released cells comes from this list.
```

Neither statement was true of the final roster: the twelve models below those
lines are exactly the twelve evaluated, and every one of the 72 released cells
comes from that list. **No configuration value, model entry, threshold or
comment of substance was touched** — every per-model note explaining a context
override or an exclusion decision is preserved verbatim.

### 2.4 Path text in documentation

Copied documentation had internal paths rewritten to their release names — for
example `results/corrected_matrix.csv` became
`results/execution_accuracy.csv` throughout. This changes only path strings.
The staged tree is scanned afterwards for any surviving internal path, and the
build fails if one is found.

## 3. What was left out, and why

| omitted | why |
|---|---|
| `.git/`, `.gitignore`, `.pytest_cache/`, `__pycache__/` | version-control and cache state; the archive is the snapshot |
| `scripts/build_artifact.py`, `scripts/build_artifact_manifest.py`, `scripts/release_audit.py` | tooling for building and auditing the working repository against the authors' research tree. It refers to paths that do not exist in this artifact and would not run here. Its outputs — the manifests and the audit result — are released. |
| `scripts/build_paired_records.py`, `scripts/build_gold_manifest.py` | build the item-level records and the reference manifest from working-tree inputs that are not part of this release. Their outputs are released, and the analyses over them are reproducible. |
| `scripts/verify_gold.py`, `scripts/reproduce_with_graph.md`, `scripts/reproduce_all_fast.sh`, `scripts/fetch_external.sh` | superseded by `reference_results/verify_reference_cache.py`, the Level C section of `REPRODUCE.md`, `scripts/reproduce_paper_results.py` and `scripts/fetch_external_resources.py` respectively |
| `ARTIFACT_FINAL_REPORT.md`, `FINAL_PRE_MANUSCRIPT_CHECK.md`, `RELEASE_AUDIT.md`, `PIPE_CYPHER_INTEGRATION_REPORT.md` | internal status reports addressed to the authors. They discuss what still had to be done before release, name working-tree paths, and quote superseded values in a working context. Everything in them that a reader of this artifact needs is in `CHANGELOG.md`, `CLAIMS_AND_EVIDENCE.md`, `provenance/matrix_provenance.md` and `external_audit/pipecypher/REVISION_NOTE.md`. |
| `docs/artifact_manifest.md`, `docs/provenance/SOURCE_MAP.csv`, `docs/provenance/path_rewrites.log`, `docs/provenance/allowlisted_matches.log` | provenance of the *working repository's* own build, superseded here by `provenance/source_map.csv` and `provenance/file_manifest.csv`, which describe this artifact |
| `docs/provenance/headline_claims.md`, `docs/reproduction.md` | superseded by `CLAIMS_AND_EVIDENCE.md` plus `provenance/headline_claims.csv`, and by `REPRODUCE.md` |
| `paper/README.md` | a note to the authors about which manuscript to copy into the working repository. Not a research record. |
| `results/audit_effects/release_audit.json` | the working repository's own release-audit result |
| the manuscript | not yet accepted; no manuscript file exists to include |
| `benchmark/schema` domain data beyond what is released | nothing was withheld: the full schema contract, join paths and domain rules are included |

### Proposed files with no authoritative source, omitted rather than invented

The release plan proposed a `figures/measurement_pipeline.pdf` and a
`figures/external_validation.pdf`. **Neither exists.** The study produced four
figures — the execution-accuracy heatmap, two model-comparison figures and the
prompt ladder — and all four are released with their generating scripts and
their data. No diagram of the measurement pipeline and no external-validation
figure was ever drawn, and inventing one for the artifact would be fabricating
a paper asset.

The plan also proposed a single `annotations/adjudication_log.csv`. The two
adjudication passes have genuinely different schemas — the test-split pass
records per-annotator verdicts, a majority count and a resolution bucket; the
train/dev pass records a root cause and whether a gold correction was made — so
they are released as two files rather than forced into one.

## 4. Superseded values retained in provenance

Each is kept because deleting a superseded number destroys the record of how
the current one was arrived at. **None of them is presented anywhere as a
current result**, and each carries its label at every occurrence.

| value | status | where it is, and what it is |
|---|---|---|
| `neo4j_gemma3_27b` / `cot` = 11.77 EA / 40.43 QER | **HISTORICAL — SUPERSEDED EVALUATOR STATE** | `provenance/matrix_provenance.md`. The same cell one day before the 2026-08-04 extractor label fix, over 799 / 799 byte-identical model outputs. Not a competing estimate. The released value is **31.665 / 81.101**. |
| PIPE-Cypher `NOT TESTABLE FROM RELEASED ARTIFACT` | **HISTORICAL — SUPERSEDED** | `external_audit/pipecypher/REVISION_NOTE.md` and the documents that cite it. The benchmark *is* released; the earlier audit missed the author-published dataset. No previously published number changed. |
| 57,530 predictions | **HISTORICAL — INCORRECT** | 72 x 799 = 57,528 and no cell deviates from 799. |
| 393 prompt-grounding items | **HISTORICAL — INTERMEDIATE PASS** | 412 is the final scope; the earlier pass left all 72 released prediction files byte-identical. |
| about 95.6% for Neo4j-Text2Cypher | **OPEN DISAGREEMENT, NOT SUPERSEDED** | `external_audit/reproduction_notes.md`. This artifact measures 99.4522%; nine framings were tried and all landed between 99.1% and 99.8%. Carried as unresolved. No generalised claim is made from that benchmark. |
| the run-log summary EA of 33 cells | **HISTORICAL — AT-RUN-TIME VALUE** | `predictions/run_logs/README.md` lists every one against its released value. Written before the corrections were applied; the prediction CSVs are authoritative. |
| the prompt-ladder figure's "median EA" label | **CORRECTED IN THIS RELEASE** | §2.2 above. |

## 5. Identifiers

`JAPAQ_PUBLIC_DOI_STATUS = RESERVED_PRIVATE_PEER_REVIEW`

A persistent DOI has been reserved for the JAPAQ-KG dataset:
`10.5281/zenodo.21458239` (`https://doi.org/10.5281/zenodo.21458239`). The
dataset record remains private during peer review. Only this persistent DOI is
released; no secret or tokenized preview URL is present. When the dataset record
is published, update its access status in `DATA_AVAILABILITY.md`, `README.md`
and this file together.

The AirCypher artifact's reserved Zenodo DOI is `10.5281/zenodo.22033779`
(`https://doi.org/10.5281/zenodo.22033779`). It is a **different identifier for
a different object** and does not substitute for the JAPAQ-KG DOI. The DOI is
recorded in `CITATION.cff` and `README.md`, and the integrity manifests are
rebuilt over this final metadata before archive creation.

## 6. Privacy

- Human annotators appear only under pseudonymous IDs (role codes in
  the review copy). No name, institutional
  identifier, credential or contact detail is present. The annotation
  application is released without its data directory, which held per-user
  progress files and an assignments file with plaintext credentials.
- No API key, token, password or private access link is present. The one
  password-shaped string in the artifact is `cypherbench`, the **published
  default of the upstream `megagonlabs/neo4j-with-loader` image**, used for
  throwaway audit containers; it is not a credential of this project. The one
  URL carrying a share code is the SpCQL Baidu Pan link recorded in
  `external_audit/scripts/fetch_artifacts.sh`, reproduced from that project's
  own public README to document why its database is `NOT_RETRIEVED`.
- No absolute filesystem path from the authors' machines appears anywhere.
  Local paths in the run logs were rewritten to `<LOCAL_HOME>` before release.
