# Extractor provenance — which extractor produced the authoritative matrix

**Verdict: CONFIRMED.**

The authoritative 57,528-prediction matrix was produced by

```
evaluation/cypher_extractor.py
  source: JAPAQ/japaq_kg_eval/benchmark_quality_assessment/v3_eval_system/core/cypher_extractor.py
  sha256: f684010a8781720dbb80548843e272e99bf0b88d65611d9ce16a97b93ec68eb5
```

composed with the literal normaliser

```
evaluation/literal_normalizer.py
  sha256: c87ad629ca4bbd75238a15d00748110f87ffe2a041b80f1a1bdceb216abb032b
```

`harness_sensitivity/extractor_v2.py`
(sha256 `13c3b07431f99f4627a40237699d4a534f20483981eb9c15493ad8ac57698e2c`)
**is not a competing extractor.** It is a measurement wrapper, and its fix was
merged into the core extractor before the matrix was finalised. Detail below.

---

## 1. Static evidence

### 1.1 The runner imports exactly one extractor

`v3_eval_system/run_eval.py:64`:

```python
from core.cypher_extractor import extract_cypher
```

That is the only extractor import in the runner. `run_eval.py` contains no
reference to `extractor_v2` or `extract_cypher_v2`. Neither does `config.py`,
nor any `rescore_*.py`, nor any file under `v3_eval_system/`.

### 1.2 `extractor_v2.py` does not implement an extractor

Its own `make_extractors()` **imports the core extractor** and returns two
closures over it:

```python
from core.cypher_extractor import extract_cypher as _raw_v1
...
def v2(text):
    return _post(_raw_v1(unescape_outside_literals(text)))
```

So `v2` is `core` plus one preprocessing step. Its module docstring says so:
*"`extract_cypher_v2` is a preprocessing wrapper: it does not fork the
extractor, so any behaviour difference is attributable to this one change."*

### 1.3 The v2 change was merged into core on 2026-08-04

`harness_sensitivity/apply_labelfix.py` patches the core extractor in place,
adding both halves of the defect-#6 fix and guarding against double-application
with the marker `# --- defect #6 fix (2026-08-04)`. That marker is present in
the current core extractor at lines 181–249, together with
`_unescape_outside_literals` (line 189) and `_strip_inline_query_label`
(line 230). It is **absent** from the retained pre-fix copy
`cypher_extractor.py.pre_labelfix_20260804`
(sha256 `0a9493c79cba99842434dd45e8a863ee62837ba9b7d262b72982aaec967e20ee`).

The before-state of the matrix is retained as
`v3_eval_system/results_backup_pre_labelfix_20260804/`.

So the ordering is: `extractor_v2.py` measured the defect → `apply_labelfix.py`
merged the fix into core → the matrix was re-scored with core. `extractor_v2.py`
belongs to the audit trail, not to the pipeline. It is released as
`internal_audit/extractor/extractor_v2_measurement_wrapper.py` under a name that
says what it is.

---

## 2. Executed evidence — deterministic replay over the full matrix

Not a sample. Every stored `raw_output` in all 72 cells was re-extracted with
each candidate and compared, character for character, against the stored
`extracted_cypher` column.

The literal normaliser is composed onto every candidate, because the 2026-08-02
literal-normalisation rescore wrote normalised text back into that column;
omitting it would confound two corrections. This is the same convention
`extractor_v2.make_extractors(normalize_literals=True)` documents.

| candidate | rows matching stored `extracted_cypher` | rows differing |
|---|---:|---:|
| **`core/cypher_extractor.py` (current)** | **57,528 / 57,528 — 100.0000 %** | **0** |
| `extractor_v2.py` wrapper | 57,528 / 57,528 — 100.0000 % | 0 |
| `cypher_extractor.py.pre_labelfix_20260804` | 57,021 / 57,528 — 99.1187 % | **507** |

Two things follow.

1. **The current core extractor reproduces the stored column exactly, with zero
   exceptions across 57,528 rows.** No other artifact in this tree is
   reproduced to that standard.
2. **`core` and `v2` agree on every one of the 57,528 rows.** That is the
   expected consequence of the merge: once core performs the unescape itself,
   v2's preprocessing is idempotent. The two are not rival candidates — after
   2026-08-04 they are the same function on this corpus.

The 507-row gap against the pre-labelfix extractor is the measured size of the
defect-#6 correction, and it is what makes the replay discriminating: the test
can tell the candidates apart, and it selects the current core extractor.

### 2.1 Representative cases

Drawn from the matrix by shape, as required. Every one reproduces exactly.

| case class | example | core == stored |
|---|---|---|
| fenced ` ```cypher ` block | `claude_sonnet_5/cot` item 1803 | yes |
| generic ` ``` ` fence | `claude_sonnet_5/cot` item 1850 | yes |
| prose before the query | `claude_sonnet_5/cot` item 40 | yes |
| multiline RETURN | `claude_sonnet_5/cot` item 40 | yes |
| SQL-style `GROUP BY` in the output | `claude_sonnet_5/cot` item 326 | yes |
| inline `Cypher:` label on the query line | `claude_sonnet_5/naive_cot` item 326 | yes |
| literal `\n` escapes inside the query | `neo4j_gemma3_27b/cot` item 40 | yes |
| recorded extraction failure | `claude_sonnet_5/cot` item 2797 | yes |

The inline-label class is the one the pre-labelfix extractor gets wrong. On
`claude_sonnet_5/naive_cot` item 3100 the stored value begins `MATCH (op:…`
while the pre-labelfix extractor returns `Cypher: MATCH (op:…` — the label
survives, because `_trim_to_query` anchors on lines whose first token is a
Cypher keyword and a labelled line is not one. That is exactly the failure
`_strip_inline_query_label` was added to fix.

### 2.2 Reproducing this test

`python3 scripts/verify_extractor_provenance.py` re-runs the full replay and
exits non-zero if the current extractor stops reproducing the stored column.
It is part of `scripts/reproduce_paper_results.py`.

---

## 3. What this does and does not establish

**Established.** The released extractor, composed with the released literal
normaliser, reproduces the `extracted_cypher` column of the authoritative
matrix for all 57,528 predictions, and the retained pre-fix extractor does not.
The extractor released here is the one that produced the matrix.

**Not established.** This is a replay of extraction only. It does not re-execute
any query against Neo4j, so it says nothing about whether the stored
`pred_rows`, `match` or `qer` columns would reproduce — that needs the graph
and is covered by `REPRODUCE.md (Level C)`. It also does not establish
that the extractor is *correct*, only that it is the one that ran; the external
conformance audit in `external_audit/conformance/` is where extraction
behaviour is assessed against alternatives.
