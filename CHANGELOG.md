# Changelog

All notable changes to the AirCypher artifact. Versions follow semantic
versioning, where a change to any scientific value is a major version change.

## 1.0.1

Metadata, labelling and scope release. **No scientific value changed**: every
verdict, prediction, score, statistic and figure is identical to 1.0.0, and
Level A reproduces the same 117 headline checks. Every changed or removed file
is listed with its digest before and after in `provenance/changes_1_0_1.csv`.

- **Benchmark name.** The benchmark is named AirCypher-JP (v1.0), as in the
  accepted paper. Data file names keep the `aircypher_benchmark` prefix, so
  that every script and digest stays valid.
- **Scope.** The release is limited to what is needed to check the reported
  results. Two development tools that no reproduction step uses were removed:
  the benchmark generator (`benchmark/generation/`, 9 files) and the web
  application used for human review (`annotations/platform/`, 15 files). The
  benchmark they produced, every judgement collected with the application, and
  the schema and domain resources the prompts read (`benchmark/schema/`) are
  all still included. The documents that cited the removed files were reworded
  to say they are not released, and their rows were dropped from
  `provenance/source_map.csv`.
- **Annotator IDs.** The role codes `annotator_1` … `annotator_7` were replaced
  by the annotators' assigned pseudonymous IDs (`ANN-XXXXXX`) in
  `annotations/human_judgements.csv`, `annotations/adjudication_test_split.csv`
  and `annotations/annotators.json`. The substitution is one-to-one; no verdict,
  note or item id changed. The records remain de-identified.
- **Citation.** `CITATION.cff` and `README.md` record that the paper is accepted
  at IEEE BigData 2026, and point to the source repository.
- **Licences.** The copyright holder is written consistently as "The AirCypher
  authors". `LICENSE-DATA.txt` no longer lists a second-country data source
  that this artifact does not use.
- **Unrelated datasets.** Mentions of datasets that play no part in this study
  were removed from comments, docstrings and documentation: two internal-audit
  extractor scripts, the annotation procedure, and the external audit report
  and its evaluator notes. No executed statement used by any reproduction step
  changed, and every audited value is unchanged; `external_audit/run_manifest.json` carries the refreshed digests
  of the two audit outputs whose explanatory text changed.
- **Verifier.** `scripts/verify_artifact.py` checks for version 1.0.1 and
  ignores version-control metadata (`.git/`, `.gitattributes`) and the two
  repository-only documents (`ACKNOWLEDGEMENTS.md`, `JAPAQ_KG_ACCESS.md`) when
  run inside a clone of the source repository. The repository's
  `.gitattributes` turns off line-ending conversion, so a clone on Windows
  keeps the bytes that `SHA256SUMS.txt` records. Every other check is unchanged.
- The environment records in `environment/` and `ENVIRONMENT.md` are unchanged
  from 1.0.0: no dependency or computation changed.

## 1.0.0

First public release. Prepared for archival deposit.

### Contents

- The 4,000-item AirCypher benchmark over a Japanese air-quality knowledge
  graph, with splits 2,801 / 400 / 799, the correction log, the schema and
  domain resources, and the full generation pipeline.
- 8,794 de-identified human question-query faithfulness judgements covering all
  4,000 items, the 799-item test split independently by seven annotators, plus
  the adjudication records, the reconstructed annotation procedure and the collection
  application.
- The six prompt configurations as working code.
- The corrected evaluator — extractor, literal normaliser, comparator, metrics,
  run driver — with 31 documented semantic properties, each cited to file,
  function and line.
- All 57,528 stored predictions across 72 model x configuration cells, with the
  raw model output preserved, and the contemporaneous run log for each cell.
- Per-item reference-result manifest for all 4,000 items, a 50-item sample and
  a verifier.
- Five internal measurement-defect audits with item-level before/after records.
- A structural, comparator and execution audit of five public text-to-Cypher
  resources.
- Reproduction and verification scripts covering all three reproducibility
  levels.

### Changes made in preparing this release

No scientific value was changed. The following presentational and provenance
changes were made when the canonical working repository was turned into an
archival package; every one is recorded in `provenance/source_map.csv` with the
digest of the file before and after.

- **Scholarly file naming.** Development names were replaced by canonical ones
  where a reader consults the file directly: `benchmark_v3.csv` became
  `benchmark/aircypher_benchmark.csv`, `predictions_run1.csv` became
  `predictions/<model>/<configuration>.csv`, `corrected_matrix.csv` became
  `results/execution_accuracy.csv`, `paired_effects.csv` became
  `results/paired_statistics.csv`, and the four figures took descriptive names.
  Column names and table schemas were left untouched.
- **Two verdict tables merged.** The seven-way and one-way judgement tables are
  released as one `annotations/human_judgements.csv` with an `annotation_set`
  column. No verdict, note, item id or annotator label was altered, and the
  reliability computation over the seven-way subset reproduces its released
  values exactly.
- **A figure label corrected.** The prompt-ladder figure labelled its rung
  heights "median EA" while computing and plotting the mean, which is what the
  figure's own documentation and this artifact report. The label now reads
  "mean EA". **The plotted values are unchanged.**
- **Two stale development comments removed** from `evaluation/config.py`, above
  the model roster: a "PLACEHOLDER - fill in before a real run" header and a
  "TODO(user): finalize this list" line, neither of which was true of the final
  twelve-model roster. No configuration value was touched. The exact before and
  after text is in `provenance/release_notes.md`.
- **Development-only material omitted**: version-control metadata, caches,
  internal build and release-audit tooling, internal status reports, and the
  working notes that were superseded by the documentation in this artifact.
  `provenance/release_notes.md` lists what was omitted and why.

### Superseded values retained in provenance, never presented as current

- `neo4j_gemma3_27b` / `cot` **31.665 EA / 81.101 QER** is the released value.
  The 11.77 / 40.43 that appears in the project's internal working record is
  the same cell one day before the 2026-08-04 extractor label fix, measured
  over byte-identical model output. It is a **superseded evaluator state**, not
  a competing estimate, and it is preserved with that label in
  `provenance/matrix_provenance.md`.
- An earlier revision of the external audit recorded PIPE-Cypher as
  `NOT TESTABLE FROM RELEASED ARTIFACT`. That conclusion is **superseded**: the
  benchmark is released as a Hugging Face dataset that predates the audit and
  was linked from the pinned repository's own reproduction documentation. The
  correction is recorded in `external_audit/pipecypher/REVISION_NOTE.md`. No
  previously published number changed; the structural range remains
  98.9%-100%.
- The total **57,528** is correct. A working document elsewhere reads 57,530;
  72 x 799 = 57,528 and no cell deviates from 799, so no arithmetic yields the
  larger figure. The percentage it was used in is unaffected.
- **412** is the final prompt-grounding scope. An earlier 393-item pass left
  the released predictions byte-identical in all 72 cells.

### Open, and labelled as open

- The Neo4j-Text2Cypher structural figure measured here, **99.4522%**,
  disagrees with a draft figure of about 95.6%. Nine alternative framings were
  tried and all landed between 99.1% and 99.8%. This is carried as an
  unresolved disagreement, and no generalised claim is made from that
  benchmark.
