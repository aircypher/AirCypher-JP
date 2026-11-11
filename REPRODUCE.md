# Reproducing AirCypher

Three levels, separated by what they require. **Level A reproduces the
reported aggregate statistics, audit quantities and figure data from frozen
outputs, item-level evaluation records and released evidence. It does not
independently regenerate JAPAQ-backed query execution or comparator verdicts.**
Level B re-derives the external audit from pinned upstream sources. Level C is
outside this release and would require the unavailable graph and inference
environment.

---

## Level A — paper result reproduction

**Requires:** Python 3.10+ and the pinned dependencies.
**Does not require:** any LLM inference, any model API or key, any Neo4j
database, any GPU, or any network access.

### Setup

The code is in the GitHub repository and the data in the Zenodo package. Put
them together first (see `README.md`, Steps 1 to 3):

```bash
git clone https://github.com/arjunpogaku/AirCypher-JP.git && cd AirCypher-JP
# download AirCypher-JP-Data-1.0.zip from https://doi.org/10.5281/zenodo.22033779
python3 scripts/install_data.py AirCypher-JP-Data-1.0.zip
```

Then:

```bash
python3 -m venv .venv
. .venv/bin/activate                     # Windows: .venv\Scripts\activate
pip install -r environment/requirements.txt
```

`environment/requirements-lock.txt` pins the exact Python package versions
used for the released analysis, while `requirements.txt` specifies the
compatible environment used by the standard reproduction path.

### Run

```bash
python3 scripts/verify_artifact.py        # integrity first
python3 scripts/reproduce_paper_results.py
```

The second command runs ten steps and **fails loudly** — non-zero exit, and it
stops at the first failing step — if any regenerated value differs from what is
released.

| # | step | script | what it produces or proves |
|---|---|---|---|
| 1 | benchmark to JSONL | `export_benchmark_jsonl.py` | rewrites the four JSONL distributions and proves the CSV round-trips field-for-field on all 4,000 rows |
| 2 | matrices | `score_predictions.py` | `results/execution_accuracy.csv`, `results/query_executability.csv`, `results/result_matrix.csv`, recomputed from the 72 prediction files |
| 3 | extractor provenance | `verify_extractor_provenance.py` | replays the released extractor over all 57,528 stored raw outputs and requires 57,528/57,528 character-for-character agreement with the stored `extracted_cypher` column |
| 4 | audit quantities | `reproduce_audit_effects.py` | `results/audit_summary.json`, every audit figure re-derived from its own counts |
| 5 | paired statistics | `reproduce_statistics.py` | `results/paired_statistics.csv` — paired bootstrap intervals and exact McNemar tests over the item-level records, seed 20260820, 10,000 replicates |
| 6 | reliability | `reproduce_reliability.py` | `results/annotation_reliability.json` — observed agreement, Fleiss kappa, Gwet AC1, each validated against analytic fixtures first |
| 7 | derived tables | `build_result_tables.py` | `results/before_after_cell_scores.csv`, `results/audit_effects.csv` |
| 8 | figures | `reproduce_figures.py` | the four figures and `results/figure_data/` |
| 9 | external audit, offline | `reproduce_external_audit.py` | the five-resource structural table, the PIPE-Cypher breakdowns, the conformance verdicts and the CypherBench execution result, checked against the released tables, plus 41 regression tests |
| 10 | headline claims | `check_headline_claims.py` | asserts every claim in `CLAIMS_AND_EVIDENCE.md` |

### What Level A reproduces

- 72 cells and 57,528 predictions (72 x 799)
- the 12 x 6 execution-accuracy matrix
- the 12 x 6 query-executability matrix
- the heatmap data and every other figure's data
- the audit quantities the paper's correction table reports
- paired bootstrap intervals and exact McNemar tests for every correction x cell
- the prompt-grounding summary, scoped to the 44 open-weight ladder cells
- the extractor effect summary
- the ORDER BY / LIMIT effect summary, including the containment result
- the CypherBench execution result, as frozen evidence
- inter-rater reliability over the 5,593 seven-way judgements
- every headline claim assertion

### Verifying figures

Two matplotlib installations do not produce byte-identical PDFs, so **figure
data is what is verified, not figure bytes**. Every figure reads its values
from `results/`, and `scripts/reproduce_figures.py` writes those values to
`results/figure_data/` as CSV. Compare those tables; a rendered PDF that
differs in bytes but not in `figure_data/` is the same figure.

If matplotlib is unavailable:

```bash
python3 scripts/reproduce_paper_results.py --skip-figures
```

The figure data tables are still written and still verified.

### Expected runtime and footprint

18 seconds on our server; a laptop is slower. Step 3 dominates: it re-extracts from
57,528 stored model outputs. Peak memory stays under about 2 GB; no step loads
all predictions at once. Nothing is written outside the artifact.

Step 8 redraws the figures, so a later run of `verify_artifact.py` reports the
eight rendered figure files as changed. Restore them with
`python3 scripts/install_data.py --force AirCypher-JP-Data-1.0.zip`.

---

## Level B — evaluator and static audit reproduction

**Requires:** network access and `git` for the fetch step; Docker only for the
optional live CypherBench execution step.
**Does not require:** any LLM inference.

Offline, against the released tables:

```bash
python3 scripts/reproduce_external_audit.py
```

Against the upstream sources at their pinned revisions:

```bash
python3 scripts/fetch_external_resources.py --list    # print every pin
python3 scripts/fetch_external_resources.py           # retrieve them
python3 scripts/reproduce_external_audit.py --with-upstream
```

Every fetch uses an immutable commit or dataset revision, never a branch tip.
Every downloaded PIPE-Cypher file is verified twice — against this artifact's
recorded digests and against the publisher's own manifest shipped in the same
revision — and any mismatch aborts rather than proceeding on unverified bytes.
The pinned revisions cannot change, so a mismatch means a corrupt or
substituted download.

Two resources could not be retrieved and **no substitute was used**:

| resource | status | why |
|---|---|---|
| SpCQL Neo4j database | `NOT_RETRIEVED` | distributed only through a share requiring an account |
| PIPE-Cypher graph snapshots | `NOT_PUBLISHED` | no frozen author-published database exists, and the third-party sources its loaders rebuild from are not pinned end to end |

### The three evidence levels of the external audit

They are reported separately and **must never be merged**.

1. **Structural exposure**, all five resources: the proportion of governed
   `ORDER BY … LIMIT` reference queries that use a single sort expression.
   98.9%–100%. This is a property of the query text — **not** a defect rate,
   error rate, ambiguity rate or evaluator failure rate.
2. **Comparator semantics**: conformance batteries run against the upstream
   implementations, unmodified. Three of the five resources publish no
   evaluator at all.
3. **Live execution**: CypherBench only. 3 graphs, 57 governed references, 12
   boundary ties, 12/12 valid deterministic alternatives rejected by the
   unmodified upstream evaluator, 45/45 untied controls accepted.

### Live CypherBench execution validation

This is the only step that deploys a database, and it is optional:

```bash
bash external_audit/scripts/run_execution_validation.sh
docker rm -f aircypher-audit-cypherbench-{nba,flight_accident,terrorist_attack}
```

It deploys three CypherBench graphs from the upstream container image. The
result is already released in
`external_audit/cypherbench/execution_validation.csv` and is checked offline by
Level A step 9.

**No PIPE-Cypher database is deployed at any level.** PIPE-Cypher's own
comparator is order-insensitive, so its structural exposure does not propagate
into the scores its paper reports, and the CypherBench execution failure does
not transfer to it.

---

## Level C — optional model inference regeneration

**NOT REQUIRED TO REPRODUCE THE PAPER'S REPORTED RESULTS.**

The step-by-step commands are in `README.md`, Path A: `scripts/setup_environment.sh`
(Python, Ollama, models), `scripts/build_reference_cache.py` (reference results
from JAPAQ-KG, checked against `reference_results/manifest.csv`),
`scripts/run_benchmark.py` (any Ollama models, or Claude Sonnet 5) and
`scripts/analyze_results.py` (the paper's model tables for the new run). This
section records how the paper's own predictions were produced.

Reported score aggregates come from the frozen predictions in `predictions/`;
paired audit quantities also use released item-level before/after records.
Regenerating model outputs is offered for completeness and cannot be expected
to reproduce them exactly.

### What was run

`provenance/model_inventory.csv` records, for each of the twelve models: the
exact model identifier, quantization, runtime, temperature, whether it is open
weight or closed, and its role. `provenance/prompt_inventory.csv` records the
six prompt configurations with the SHA-256 of the code that builds each.

Shared decoding settings, from `evaluation/config.py`:

| setting | value |
|---|---|
| runs per cell | `N_RUNS = 1` |
| temperature (open weight) | `0.0` |
| max output tokens | `1024` |
| context window | `131072`, with a documented per-model VRAM override to `16384` for three models |
| numeric normalization | values rounded to 4 decimal places before comparison |
| server-side query timeout | 120 s |

### Open-weight models

Served through Ollama at the tags recorded in `provenance/model_inventory.csv`.
Original hardware is recorded in `ENVIRONMENT.md`. **Exact regeneration is not
guaranteed**: served models are not bit-reproducible across driver,
quantization, batching and runtime changes even at temperature 0.

### The closed API model

`claude_sonnet_5`, provider Anthropic, API model identifier `claude-sonnet-5`.
Sampling parameters were **not** passed; provider defaults applied.

- The historical raw outputs are **frozen in this artifact** and are the
  archival scientific object used for paper reproduction.
- Provider implementations may evolve, and the identifier may resolve
  differently in future.
- **Exact future bitwise regeneration is not guaranteed** and is not claimed.

No API key is included, and none is needed for Levels A or B. Do not put a key
into this artifact.

### Regenerating reference results

`reference_results/verify_reference_cache.py` checks a regenerated reference
cache against the released per-item manifest — 4,000 row counts and digests —
item by item. Doing so needs the JAPAQ-KG graph, which is not redistributed
here; see `DATA_AVAILABILITY.md`.

---

## Determinism, stated plainly

| component | reproducible? |
|---|---|
| every number in Level A | **yes, exactly** — same inputs, same outputs, fixed bootstrap seed |
| extraction from the stored outputs | **yes, exactly** — 57,528 / 57,528 |
| the external structural scan and conformance batteries | **yes** at the pinned revisions; the regression suite fails loudly on upstream drift |
| CypherBench execution validation | **yes** — all 57 stored reference results reproduced byte-for-byte against freshly loaded databases |
| rendered figure PDFs | **no**, byte-wise; **yes** for the data behind them |
| re-running a model cell | **no** — `N_RUNS = 1`, and served models are not bit-reproducible |

The design point is that the paper's claims are re-derivable from **stored
outputs**, so checking them never requires re-running a model. That is why the
raw model output is stored alongside every prediction.

## Known limitations

- **`N_RUNS = 1`.** No decoding-variance term exists anywhere in this artifact.
  Where uncertainty is reported it comes from paired resampling over items,
  never from repeated generation.
- **The ORDER BY detector is lexical**, not a Cypher parser — in this
  evaluator and in every external one audited.
- **Numeric comparison rounds values to 4 decimal places** before comparing
  them. The rounding is at a fixed number of decimal places rather than
  scaled to each value's magnitude.
- **One graph, one language, one domain.** Nothing here establishes that the
  measured effects transfer to another schema.
- **The external execution validation covers 3 of CypherBench's 11 graphs** and
  57 of its 429 governed items. The tie rate is consistent across the three,
  but they are the smallest graphs.
- **The prompt-grounding correction regenerated model outputs**, so its effect
  is not separable from run-to-run variation at `N_RUNS = 1`. It is labelled
  input-changing wherever it is reported.
- **Three external resources publish no evaluator at all** — SpCQL, Mind the
  Query, and the released Neo4j-Text2Cypher (2024) benchmark — so their
  comparison semantics are `UNKNOWN`, not absent. No proxy was substituted.
- **PIPE-Cypher is static structure plus comparator conformance only.** Its 475
  governed queries sit in one publisher-defined category and use six distinct
  sort expressions between them, so its 100% describes a templated generation
  family rather than 475 independent query-design decisions.
- **One external disagreement is open**, not resolved: this artifact measures
  99.4522% structural exposure for Neo4j-Text2Cypher against a draft figure of
  about 95.6%. Nine alternative framings were tried and all landed between
  99.1% and 99.8%. It is carried as an open disagreement and no generalised
  claim is made from that benchmark.
