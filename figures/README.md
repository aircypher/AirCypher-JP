# Figure scripts

Every quantitative figure reads its values from `results/execution_accuracy.csv`
and `results/query_executability.csv` through `scripts/_data.py`. **No figure carries a
hard-coded score.** Regenerate all of them into `figures/`:

```bash
python3 scripts/score_predictions.py     # rebuild the matrices first
python3 scripts/reproduce_figures.py
```

| script | figure | reads |
|---|---|---|
| `scripts/fig_models.py` | best configuration per model, full text width | EA and QER per cell |
| `scripts/fig_models_1col.py` | the same, single column | EA and QER per cell |
| `scripts/fig_ladder_concerns.py` | the four-rung ablation ladder and the two naive baselines | open-weight mean EA per configuration |
| `scripts/fig_matrix_heatmap.py` | the full 72-cell EA heatmap | `results/execution_accuracy.csv` |

## Provenance

The first three are adapted from `paper/figure_scripts/` in the research tree.
They are **maintained here, not copied at build time**, because the originals do
two things an artifact must not:

1. they load a `cells.json` that is not part of this release, and
2. `scripts/fig_ladder_concerns.py` had its six rung heights **hard-coded** — and by the
   time this artifact was built those values (15.6 / 27.0 / 28.8 / 22.7, with
   naive baselines 24.3 / 9.8) were stale. The current open-weight means are
   18.20 / 27.07 / 25.87 / 23.76, with 24.62 / 9.20. The figure now computes
   them, so it cannot drift from the matrix again.

`scripts/fig_matrix_heatmap.py` is new for this artifact.

## Adding a figure

Read from a file in `results/`. If a value cannot come from a result file, say
so in a comment naming what it is and where it came from — a number that appears
only in a figure is a number nobody can check.
