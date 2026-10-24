# Matrix provenance — `neo4j_gemma3_27b` / `cot` — **RESOLVED**

> **HISTORICAL PRE-FIX RESULT:** 11.77 EA / 40.43 QER
> **FINAL CORRECTED RESULT:** **31.665 EA / 81.101 QER**
> **CAUSE:** extractor label/preprocessing fix, applied 2026-08-04
> **SCIENTIFIC STATUS:** not two competing estimates — two successive states of
> the evaluator, one day apart, over identical model output
> **MANUSCRIPT VALUE:** **31.665 % EA (31.7 %) and 81.101 % QER are correct.**

This was previously recorded here as an open release blocker. It is not a
blocker: nothing about it is unresolved, and nothing about it is a disagreement
between two measurements. It is a dated provenance chain, re-verified in full on
2026-08-20, and this file is now the record of that chain.

The older values survive in the research tree's internal methods document
(`the project's internal methods record` §7.2, dated 2026-08-03), which is retained as a historical
working record and is **not** part of the released artifact. Nothing there has
been rewritten to remove the old number. **No value in the released artifact and
no value in the manuscript should be taken from §7.2 for this cell.**

---

## 1. What the two numbers are

| | EA | QER | what it is |
|---|---:|---:|---|
| `the project's internal methods record` §7.2 (2026-08-03) | 11.77 | 40.43 | the cell **before** the extractor label fix |
| `results/execution_accuracy.csv` (authoritative) | **31.665** | **81.101** | the cell **after** it |

§7.2 carries its own header: *"Updated 2026-08-03 — supersedes the 2026-07-31
pass. Reflects every scoring fix to date."* It was accurate when written. The
label fix (defect #6) landed **2026-08-04**, one day later, and §7.2 was never
refreshed. That is the whole of it.

## 2. Provenance chain, re-verified 2026-08-20

Each link was re-run from the released files and the retained snapshots, not
quoted from the earlier version of this document.

### 2.1 The final value reproduces from the released predictions

```
predictions/neo4j_gemma3_27b/cot/predictions_run1.csv   799 rows
  100 * mean(match) = 31.665      → results/execution_accuracy.csv
  100 * mean(qer)   = 81.101      → results/query_executability.csv
```

Recomputed directly from the CSV; both agree to three decimals with the released
matrices. `scripts/score_predictions.py` regenerates both.

### 2.2 The pre-fix state is retained, and is exactly §7.2's number

`results_backup_pre_labelfix_20260804/neo4j_gemma3_27b/cot/predictions_run1.csv`
in the research tree recomputes to **11.765 EA / 40.426 QER** — §7.2's
11.77 / 40.43 to the precision §7.2 prints. The four earlier snapshots
(`pre_extractfix_20260731`, `pre_literalnormfix_20260802`, both
`pre_selective_rerun_20260802` states) all hold 10.889 / 41.302, and
`pre_cityfix_20260803` holds 11.765 / 40.426. The chain is continuous.

### 2.3 No model was re-run — the change is entirely evaluator-side

Comparing the pre-labelfix snapshot to the released file, item by item:

| | |
|---|---|
| items | 799 |
| **`raw_output` byte-identical** | **799 / 799** |
| extraction failures before → after | **442 → 51** |
| items whose `extracted_cypher` changed | 402 |
| of those, previously **no query extracted at all** | **391** |
| `match` 0 → 1 | **159** |
| `match` 1 → 0 | **0** |

Every stored model output is identical on both sides. Nothing was regenerated,
re-prompted, or re-sampled. The only thing that changed is what the harness
managed to read out of text the model had already written — which is why these
are two evaluator states and not two estimates of the same quantity.

The direction is strictly one-way: **no item that scored correct became
incorrect.** That is the defect-#6 signature.

### 2.4 The extractor that produced the released column is the released one

`provenance/extractor_provenance.md`, re-run by
`scripts/verify_extractor_provenance.py` inside `reproduce_all_fast.sh`:

| candidate | rows reproducing the stored `extracted_cypher` |
|---|---|
| **`evaluation/cypher_extractor.py` (released)** | **57,528 / 57,528 — 100.0000 %** |
| `cypher_extractor.py.pre_labelfix_20260804` | 57,021 / 57,528 — 99.1187 % |

The released extractor reproduces the authoritative column exactly; the pre-fix
extractor does not, and the 507-row gap is the measured size of the fix.

### 2.5 Scope — the fix touched 5 of 72 cells, and only one materially

Recomputed cell by cell against the pre-labelfix snapshot:

| cell | EA before | EA after | Δ EA | in §7.2's 44-cell table? |
|---|---:|---:|---:|---|
| `neo4j_gemma3_27b` / `cot` | 11.765 | **31.665** | **+19.900** | **yes** |
| `gemma3_27b` / `naive_cot` | 15.269 | 15.645 | +0.376 | no |
| `llama31_70b` / `naive_cot` | 13.892 | 14.018 | +0.126 | no |
| `claude_sonnet_5` / `naive_cot` | 43.805 | 43.930 | +0.125 | no |
| `neo4j_gemma3_27b` / `naive_cot` | 12.015 | 11.890 | −0.125 | no |

The other 67 cells are bit-identical across the fix. Of §7.2's 44 cells, 43
reproduce to 2 dp on both EA and QER; this is the one that does not.

## 3. Why the mechanism matters

`neo4j_gemma3_27b` is a Cypher-fine-tuned model. Under `cot` it emits its query
behind an inline `Cypher:` label and with literal `\n` escapes inside reasoning
prose — precisely the shape the pre-fix extractor could not parse
(`provenance/extractor_provenance.md` §1.3, `internal_audit/extractor/`).

For **391 of 799 items** the pre-fix harness found no query at all in output
that contained one. An 11.77 % score that read as a fine-tuned model collapsing
under chain-of-thought was, for nearly half the test split, the harness failing
to find a query the model had written.

**This is the paper's own argument happening to the paper's own harness**, and
saying so is stronger for the paper than the original reading, not weaker.

## 4. Claims affected and unaffected

**Unaffected — verified.**
- *"`codestral_22b` reaches 41.55 % EA at `dkb`, the best cell in the matrix"* —
  41.552 reproduced; 31.665 does not approach it.
- *"`llama31_70b` is the top `cot` performer at 41.18 %"* — 41.176 reproduced;
  31.665 does not overtake it.
- **The +13.39 maximum prompt-grounding correction** —
  `codestral_22b`/`schema_grounded`, untouched by the label fix.
- Every other before→after pair in the prompt-grounding analysis: the label fix
  post-dates both sides of each.

**Superseded — do not carry forward.**
1. §7.2's `neo4j_gemma3_27b` / `cot` cell: `11.77 / 40.43` is the pre-fix state.
   The releasable value is **`31.665 / 81.101`**.
2. Any prose reading that cell as a fine-tuned model collapsing under
   chain-of-thought. After the fix the collapse is largely a harness artefact.
3. §7.4 (naive baselines) and §7.5 (`claude_sonnet_5`) of `the project's internal methods record`,
   which that document already flags as stale and says *"do not trust their
   numbers until updated"*. `results/execution_accuracy.csv` and
   `results/query_executability.csv` carry the current values for all six
   configs of all 12 models. Those two sections were not independently checked
   here, because the document itself declares them stale.

## 5. Status

**RESOLVED — not a release blocker.**

The artifact is internally consistent and always was: every released number
derives from the released prediction files by `scripts/score_predictions.py`.
What was outstanding was a manuscript-side wording decision, and the
manuscript-safe values are stated at the top of this file. A regression
assertion now pins them, so the cell cannot drift silently:

```
scripts/check_headline_claims.py
  neo4j_gemma3_27b/cot final EA  = 31.665
  neo4j_gemma3_27b/cot final QER = 81.101
```

Reproduce the whole chain:

```bash
python3 scripts/score_predictions.py             # writes results/execution_accuracy.csv
python3 scripts/verify_extractor_provenance.py  # 57,528 / 57,528
python3 scripts/check_headline_claims.py           # asserts the cell and the 43 agreeing cells
```
