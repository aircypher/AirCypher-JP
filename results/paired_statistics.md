# Paired effects of the measurement corrections

No model was run for this analysis. Every number comes from the stored
item-level before/after correctness records in `internal_audit/*/item_level/`,
produced by `scripts/build_paired_records.py` and analysed by
`scripts/reproduce_statistics.py`.

Full table: `results/paired_statistics.csv` (354 rows).
Parameters: `results/paired_statistics_meta.json`.

## Why paired

The same 799 test items are scored twice, under the harness before and after
one correction. The two EA values are not independent samples, so an unpaired
interval on each would be both wrong and needlessly wide. What carries the
information is the **discordant pairs**: items that changed verdict.

- `b` = improved (0 → 1), `c` = worsened (1 → 0)
- `Δ EA = 100 × (b − c) / n`, which is exactly `EA_after − EA_before`
- **Interval**: paired bootstrap, 10,000 resamples of *items* with replacement,
  95 % percentile. Seed **20260820**, fixed and reported.
- **Test**: exact McNemar — a two-sided binomial test of `b` successes in
  `b + c` trials against `p = 0.5`. Exact rather than the χ² approximation,
  because `b + c` is under 15 in most cells.

Cells with `b + c = 0` get a degenerate interval `[0, 0]` and no test. They are
reported, not dropped.

**One caveat that applies throughout.** `N_RUNS = 1`
(`evaluation/config.py:151`), so none of these intervals contains a
decoding-variance term. They quantify item-sampling uncertainty for a fixed set
of stored outputs, which is the right quantity for a *harness* correction and
the wrong one for a claim about a model's expected score.

---

## A. Extractor correction

### A.1 Headline cell — the "2.9 point" claim

| cell | n | improved | worsened | Δ EA | 95 % CI | exact McNemar |
|---|---:|---:|---:|---:|---|---:|
| `claude_sonnet_5` / `naive_cot` | 799 | **23** | **0** | **+2.879** | **[+1.752, +4.130]** | p < 1e-6 |
| `claude_sonnet_5` / `schema_grounded` | 799 | 17 | 0 | +2.128 | [+1.126, +3.129] | p = 1.5e-05 |

The correction is **strictly one-directional in both**: 23 and 17 items
recovered, none lost. That is what makes the effect credible at this size — a
correction that only ever recovers a query the model actually wrote cannot be
a scoring accident in the other direction.

Across all 72 cells the extractor correction reaches p < 0.05 in **5**.

### A.2 The cell where a conclusion changed

**No leaderboard *leader* changed under the extractor correction** — checked for
all six configs. One ordering did move: the `cot` **runner-up** flipped from
`qwen25_coder_32b` to `llama31_70b`.

| cell | n | improved | worsened | Δ EA | 95 % CI | exact McNemar |
|---|---:|---:|---:|---:|---|---:|
| `qwen25_coder_32b` / `cot` | 799 | 0 | **8** | −1.001 | [−1.752, −0.375] | p = 0.0078 |
| `llama31_70b` / `cot` | 799 | 1 | 0 | +0.125 | [+0.000, +0.375] | p = 1.00 |

Read honestly: the flip is driven **entirely by one side**. `qwen25_coder_32b`
lost eight items, significantly; `llama31_70b` gained one, which is
indistinguishable from noise. The correct claim is *"correcting the extractor
cost `qwen25_coder_32b` 1.0 points at `cot`, enough to move it below
`llama31_70b`"* — **not** that the two models' relative capability was
re-estimated.

`qwen25_coder_32b` / `schema_grounded` shows the same pattern (0 improved,
8 worsened, −1.001 [−1.752, −0.375], p = 0.0078). The extractor correction is
not uniformly favourable: it removes accidental credit as well as restoring
lost credit, and it does so unevenly across models.

### A.3 The label fix — the largest single-cell correction in the artifact

| cell | n | improved | worsened | Δ EA | 95 % CI | exact McNemar |
|---|---:|---:|---:|---:|---|---:|
| `neo4j_gemma3_27b` / `cot` | 799 | **159** | **0** | **+19.900** | **[+17.146, +22.778]** | p < 1e-6 |

159 items recovered, none lost. Extraction failures in that cell fall from 442
to 51. This is the discrepancy documented in `provenance/matrix_provenance.md`;
it changes only one other cell by more than 0.4 points.

---

## B. Prompt-grounding correction — **input-changing, not rescoring**

**This one is different in kind and must be labelled as such wherever it is
reported.** The other four corrections re-score stored outputs. This one
regenerated them: 12,165 raw model outputs across the 72 cells changed, because
the models were re-prompted with corrected literal values and re-run on GPU.

Pairing is still by benchmark item — the same 799 questions — but the model's
answer is not held fixed. So the paired interval below is an interval on *this
rerun*, and it does not separate the effect of the prompt correction from
run-to-run decoding variation. With `N_RUNS = 1` there is no way to separate
them from the stored data, and this artifact does not claim to.

### B.1 The reported maximum

| cell | n | improved | worsened | Δ EA | 95 % CI | exact McNemar |
|---|---:|---:|---:|---:|---|---:|
| **`codestral_22b` / `schema_grounded`** | 799 | **113** | **6** | **+13.392** | **[+11.014, +16.020]** | p < 1e-6 |

This reproduces the paper's +13.39 exactly, and adds what the point estimate
alone does not say: the interval excludes zero comfortably, and the correction
recovered 113 items while costing 6.

### B.2 The pattern across cells

Reaches p < 0.05 in **32 of 72** cells. The nine other cells above +6 points:

| cell | improved | worsened | Δ EA | 95 % CI |
|---|---:|---:|---:|---|
| `llama31_70b` / `schema_grounded` | 96 | 4 | +11.514 | [+9.262, +13.892] |
| `qwen25_coder_32b` / `schema_grounded` | 89 | 2 | +10.889 | [+8.761, +13.141] |
| `gemma3_27b` / `schema_grounded` | 79 | 3 | +9.512 | [+7.384, +11.640] |
| `neo4j_gemma3_27b` / `schema_grounded` | 74 | 5 | +8.636 | [+6.633, +10.763] |
| `qwen25_coder_7b_t2c` / `schema_grounded` | 62 | 1 | +7.635 | [+5.757, +9.637] |
| `gemma2_9b` / `schema_grounded` | 57 | 4 | +6.633 | [+4.756, +8.511] |
| `qwen25_coder_7b` / `schema_grounded` | 53 | 0 | +6.633 | [+5.006, +8.385] |
| `gemma3_27b` / `dkb` | 54 | 3 | +6.383 | [+4.631, +8.260] |
| `llama31_70b` / `few_shot` | 52 | 2 | +6.258 | [+4.506, +8.010] |

Eight of the nine are `schema_grounded` — the config with no self-correcting
content, exactly where a prompt-value defect should bite hardest. That
concentration is the strongest evidence that this is the prompt correction
rather than rerun noise.

### B.3 What not to compute

**Do not report a single confidence interval for the "+3.43 mean across 44
cells."** The 44 cells are neither independent (the same 799 items and the same
prompt correction recur in every one) nor exchangeable (the effect is
systematically larger at `schema_grounded`). A naive interval over 44 cell
deltas would understate correlation and hide the structure that carries the
finding. A defensible pooled estimate needs a hierarchical model with random
effects for model and config, which is not implemented here and is not needed:
**report the per-cell paired effects, and state the mean as a descriptive
summary with no interval attached.**

---

## C. ORDER BY / LIMIT reference repair

Also a different kind: this correction changed the **reference queries**, not
the harness. 480 reference queries gained explicit tie-break sort keys, 81 of
them in the test split (`benchmark/correction_log.csv`). Before and after are
therefore scored against different references — which is the point, and must be
stated.

### C.1 The effect set is exactly the repaired set

| item group | items × cells | improved | worsened |
|---|---:|---:|---:|
| the 81 repaired test items | 5,346 | **7** | **249** |
| all other 718 test items | 47,388 | **0** | **0** |

**All 256 verdict changes fall inside the 81 repaired items; not one falls
outside.** That containment is the cleanest single check in this analysis: the
repair did what it was scoped to do and nothing else.

### C.2 Representative cells

| cell | n | improved | worsened | Δ EA | 95 % CI | exact McNemar |
|---|---:|---:|---:|---:|---|---:|
| `llama31_70b` / `naive_few_shot` | 799 | 0 | 13 | **−1.627** | [−2.503, −0.751] | p = 0.00024 |
| `qwen25_coder_32b` / `naive_few_shot` | 799 | 1 | 14 | −1.627 | [−2.628, −0.751] | p = 0.00098 |
| `llama31_70b` / `few_shot` | 799 | 0 | 11 | −1.377 | [−2.253, −0.626] | p = 0.00098 |
| `codestral_22b` / `dkb` | 799 | 0 | 10 | −1.252 | [−2.003, −0.501] | p = 0.0020 |
| `neo4j_gemma3_27b` / `few_shot` | 799 | 0 | 10 | −1.252 | [−2.003, −0.501] | p = 0.0020 |

**The direction is the finding.** The repair is negative in every cell where it
does anything, and reaches p < 0.05 in 18 of 66. Making the reference ordering
deterministic **takes accuracy away** from every model: those predictions had
been matching a tie order the reference query never actually specified. This is
over-crediting by execution accuracy, measured on this paper's own benchmark,
and it is the internal counterpart of the CypherBench result in
`external_audit/cypherbench/` (12 of 57 ORDER BY + LIMIT items tied at the
boundary, every one a false zero in the other direction).

---

## Recommended for the paper — four statistics, not more

1. **Discordant pair counts `(b, c)` per cell.** The primary descriptive. They
   make one-directional corrections visible at a glance, and one-directionality
   is the strongest evidence in this analysis (23/0, 159/0, 0/249).
2. **Δ EA with the paired bootstrap 95 % interval.** The effect size in the
   paper's own units, with pairing preserved.
3. **Exact McNemar p, per cell.** For whether a cell's direction is real.
   Report it per cell; do not aggregate p-values across cells.
4. **The containment check for the reference repair** (C.1). One line, and it
   establishes scope in a way no interval can.

**Do not** report a pooled interval across cells (§B.3), and do not report these
intervals as though they covered decoding variance (`N_RUNS = 1`).

## Reproducing

```bash
python3 scripts/build_paired_records.py   # needs the research tree's snapshots
python3 scripts/reproduce_statistics.py     # repo-only; seed 20260820
```

`build_paired_records.py` is a one-time extraction from the retained
before-state snapshots. Its outputs are committed, so
`paired_uncertainty.py` reproduces every number above from this repository
alone.

## Snapshot naming — a trap worth documenting

The before-state directories are named for the fix applied *after* they were
taken, and two names do not describe the transition they open:

| transition | directory names suggest | what it actually contains (measured) |
|---|---|---|
| `pre_extractfix_20260731` → `pre_selective_rerun_…_v1_393ids` | extractor fix | extractor fix — confirmed, per-cell deltas match `extractfix_impact.csv` to within one item |
| `…v1_393ids` → `…v2_412ids` → `pre_literalnormfix` | two reruns | **nothing changed**; these are re-snapshots |
| `pre_literalnormfix_20260802` → `pre_cityfix_20260803` | literal normalisation | **the input-changing prompt-grounding GPU rerun** — 12,165 raw outputs regenerated; contains the +13.392 |
| `pre_cityfix_20260803` → `pre_labelfix_20260804` | city fix | **the literal normalisation rescore** — matches `literalnormfix_impact_parallel.csv` to 0.0008 points |
| `pre_labelfix_20260804` → `results` | label fix | label fix — 5 cells, contains the +19.900 |

The mapping was established empirically: whether `raw_output` changed
identifies the rerun, and per-cell deltas were matched against the
purpose-built impact CSVs. Anyone reading the directory names alone will
attribute two corrections to the wrong transition.
