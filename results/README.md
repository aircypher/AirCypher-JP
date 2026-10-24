# Results

Every file here is **recomputed** by `scripts/reproduce_paper_results.py` from
the frozen predictions and the item-level audit records. None of it is
transcribed, and a disagreement between a released file and its recomputation
fails the run.

## The matrices

| file | what it holds | produced by |
|---|---|---|
| `execution_accuracy.csv` | the 12 x 6 execution-accuracy matrix, per cent | `scripts/score_predictions.py` |
| `query_executability.csv` | the 12 x 6 query-executability matrix, per cent | `scripts/score_predictions.py` |
| `result_matrix.csv` | the same 72 cells in long form, with the counts the matrices reduce: item count, denominator, matches, executable queries, extraction failures, execution failures | `scripts/score_predictions.py` |

```
EA%  = 100 * sum(match) / n     QER% = 100 * sum(qer) / n
```

over the rows whose `gold_status` is `OK`. Rows are models, columns are the six
prompt configurations in ladder order.

## Statistics

| file | what it holds |
|---|---|
| `paired_statistics.csv` | 354 rows, one per correction x cell: item count, improved, worsened, unchanged, EA before and after, delta, 95% paired-bootstrap interval, exact McNemar p |
| `paired_statistics_meta.json` | bootstrap seed 20260820, 10,000 replicates, and the test and interval definitions |
| `paired_statistics.md` | the reader-facing discussion |
| `before_after_cell_scores.csv` | the same 354 cells under the release schema, with the delta recomputed from before and after and a `scope_notes` column saying what kind of change each correction was |
| `annotation_reliability.json` | observed agreement, Fleiss kappa and Gwet AC1, each validated against analytic fixtures before use and cross-checked against `irrCAC` when it is installed |

The design is **paired by construction**: the same item is scored twice, under
the harness before and after one correction. The right summary is therefore the
discordant-pair count, not two independent proportions. The bootstrap resamples
items with replacement, preserving the pairing in every resample. The McNemar
test is exact — a two-sided binomial on the discordant pairs — not the
chi-square approximation, because the discordant counts are small in most
cells.

**Do not pool these intervals across cells, and do not read them as covering
decoding variance.** `N_RUNS = 1`; there is no decoding-variance term anywhere
in this artifact.

Cells whose correction produced no discordant pair have a degenerate interval
`[0, 0]` and no p-value. They are reported as such rather than dropped.

## Audit quantities

| file | what it holds |
|---|---|
| `audit_summary.json` | every audit figure, re-derived from the released audit tables, with each percentage re-checked against its own numerator and denominator |
| `audit_effects.csv` | the same quantities as a flat table, each row naming the released file it is computed from |

## Figure data

`figure_data/` holds the exact values each figure plots, as CSV. Two matplotlib
installations do not produce byte-identical PDFs, so **this is what
verification compares** — a figure that differs in bytes but not in
`figure_data/` is the same figure.

| file | figure |
|---|---|
| `figure_data/execution_accuracy_heatmap.csv` | all 72 cells, in the row order the heatmap uses |
| `figure_data/model_best_configuration.csv` | best configuration per model, with its EA and QER |
| `figure_data/prompt_ladder.csv` | open-weight mean EA per configuration |

## Three scopes, and why they are all correct

The artifact reports cell counts of 72, 66 and 44. They are different scopes,
not competing counts:

- **72** = the full matrix, 12 models x 6 configurations.
- **66** = 11 open-weight models x 6 configurations, used for the ORDER BY /
  LIMIT repair. The closed model's six cells postdate the before-snapshot for
  that repair, so they have no authoritative before state and are absent rather
  than excluded.
- **44** = 11 open-weight models x the 4 ladder configurations, used for the
  prompt-grounding correction.

Each is stated wherever it is used. `+13.392` in particular means nothing
without its scope: it is the maximum over the 44.
