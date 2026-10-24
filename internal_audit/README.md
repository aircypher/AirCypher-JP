# Internal measurement audit — five pipeline components, seven transitions

Five components of this project's measurement pipeline required correction.
Because the extractor was corrected twice and benchmark construction includes
both split assignment and reference repair, the retained history contains seven
distinct corrective transitions. Six have paired cell-level measurements; the
split correction occurred before inference and has no paired score matrix.
The retained before-states make the six measured effects recomputable.

| component | transition(s) | directory | what was wrong | scope of the effect |
|---|---|---|---|---|
| benchmark construction | split correction; ORDER BY / LIMIT reference repair | `benchmark_split/`, `order_limit/` | global bucket assignment underrepresented categories; some reference queries did not determine a total order | split correction before inference; **480** references repaired (**81** test) |
| output extraction and preprocessing | early extractor correction; later label/preprocessing correction | `extractor/` | inline labels or literal `\n` escapes in reasoning prose caused extraction failures | **795** extractions changed first; **507** later, with a maximum **+19.900 pp** cell effect |
| ordered-result comparison | ordered-result handling | `ordered_results/` | ORDER BY without LIMIT was compared positionally even when all reference rows tied on all sort keys | **10** verdict flips |
| literal normalization | literal/stored-value normalization | `prompt_grounding/item_level/literal_normalisation.csv` | semantically equivalent stored and predicted literals were not normalized consistently | **1,912** extracted queries touched, **486** verdict flips, maximum **+17.897 pp** |
| prompt grounding | prompt-grounding correction | `prompt_grounding/` | prompts carried literal values the graph does not store (`"Hyogo Prefecture"` where the graph holds `"Hyogo"`) | **412** test items; **12,165** regenerated outputs; maximum **+13.392 pp** across the 44 open-weight ladder cells |

## Item-level records

`*/item_level/*.csv` hold the paired before/after correctness of every item in
every cell, for each correction: `id, model, config, match_before, match_after,
qer_before, qer_after, raw_output_changed`. These are what
`scripts/reproduce_statistics.py` consumes, so the statistical analysis runs from
this repository alone.

`raw_output_changed` is the column that separates the two kinds of correction.
Five measured transitions are **rescorings** — the stored model output is fixed
and only the harness changes. One, prompt grounding, is **input-changing**: the models were
re-prompted and re-run, so 12,165 raw outputs differ. That distinction must
survive into the paper; the two are not comparable evidence.

## The result worth reading first

The ORDER BY / LIMIT repair is **negative in every cell where it does
anything** — 249 items lost, 7 gained, significant in 18 of 66 cells. Making the
reference ordering deterministic *takes accuracy away* from every model, because
those predictions had been matching a tie order the reference query never
specified.

And the effect set is exactly the scoped set: **all 256 verdict changes fall
inside the 81 repaired test items; not one falls outside.**

This is over-crediting by execution accuracy, measured on this paper's own
benchmark. Its external counterpart is in `external_audit/cypherbench/`, where
12 of 57 CypherBench ORDER BY + LIMIT items are tied at the boundary and every
one produces a false *zero* — the same defect, biting in the other direction.

Full analysis with intervals and tests:
`results/paired_statistics.md`.

## A caution about the snapshot names

The retained before-state directories in the research tree are named for the fix
applied *after* they were taken, and two names do not describe the transition
they open. The empirically established mapping is in
`results/paired_statistics.md`. Reading the directory names
alone attributes two corrections to the wrong transition.
