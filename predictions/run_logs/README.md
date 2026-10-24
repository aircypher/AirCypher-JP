# Prediction run logs

One log per cell, written while that cell was being produced.

```
run_logs/<model>/<configuration>.log
```

These are **contemporaneous operational records**, kept because they are part
of the measurement provenance: they show the model tag and display name the
run used, the prompt size, the item count, the per-run progress, the database
notifications each predicted query raised, and — for the closed API model — the
metered cost of the cell.

## Read this before reading a number out of a log

**The summary lines in these logs are at-run-time values, and 33 of the 72 do
not equal the released result.** They were written before the measurement
corrections the paper reports, and a few also record a partial or resumed run
that was later completed. In every case the authoritative value is the
prediction CSV and the matrices derived from it.

Nothing in this artifact computes anything from a run log. They are here as a
record, not as a source.

The full list, so nobody has to discover it by surprise:

| cell | run-log summary EA | released EA |
|---|---:|---:|
| `claude_sonnet_5` / `schema_grounded` | 23.632 | **41.927** |
| `claude_sonnet_5` / `few_shot` | 28.786 | **46.934** |
| `claude_sonnet_5` / `dkb` | 40.801 | **41.677** |
| `claude_sonnet_5` / `cot` | 45.181 | **48.561** |
| `claude_sonnet_5` / `naive_few_shot` | 49.437 | **49.937** |
| `claude_sonnet_5` / `naive_cot` | 39.800 | **43.930** |
| `codestral_22b` / `cot` | 33.792 | **33.917** |
| `codestral_22b` / `naive_few_shot` | 30.413 | **30.914** |
| `codestral_22b` / `naive_cot` | 18.148 | **20.526** |
| `deepseek_coder_v2` / `naive_few_shot` | 18.899 | **19.274** |
| `deepseek_coder_v2` / `naive_cot` | 3.254 | **3.504** |
| `gemma2_9b` / `schema_grounded` | 12.891 | **13.016** |
| `gemma2_9b` / `naive_few_shot` | 24.656 | **24.280** |
| `gemma2_9b` / `naive_cot` | 3.379 | **4.255** |
| `gemma3_27b` / `naive_few_shot` | 35.795 | **35.044** |
| `gemma3_27b` / `naive_cot` | 13.267 | **15.645** |
| `llama31_70b` / `dkb` | 38.423 | **38.548** |
| `llama31_70b` / `naive_few_shot` | 33.292 | **32.541** |
| `llama31_70b` / `naive_cot` | 13.141 | **14.018** |
| `llama3.2_3b` / `naive_few_shot` | 10.889 | **11.139** |
| `llama3.2_3b` / `naive_cot` | 2.128 | **2.503** |
| `neo4j_gemma3_27b` / `cot` | 11.765 | **31.665** |
| `neo4j_gemma3_27b` / `naive_few_shot` | 33.667 | **33.417** |
| `neo4j_gemma3_27b` / `naive_cot` | 11.765 | **11.890** |
| `phi3_mini` / `naive_few_shot` | 1.377 | **1.627** |
| `qwen25_coder_32b` / `schema_grounded` | 28.786 | **28.911** |
| `qwen25_coder_32b` / `cot` | 38.673 | **38.798** |
| `qwen25_coder_32b` / `naive_few_shot` | 36.546 | **36.170** |
| `qwen25_coder_32b` / `naive_cot` | 11.139 | **14.393** |
| `qwen25_coder_7b` / `naive_few_shot` | 22.403 | **22.653** |
| `qwen25_coder_7b` / `naive_cot` | 3.254 | **4.756** |
| `qwen25_coder_7b_t2c` / `naive_few_shot` | 24.155 | **23.780** |
| `qwen25_coder_7b_t2c` / `naive_cot` | 8.260 | **9.762** |

33 of 72 cells. The other 39 agree.

The largest gap, `neo4j_gemma3_27b` / `cot` at 11.765 against a final 31.665,
is the resolved matrix-provenance case: the same stored model output read by
the evaluator one day before and one day after the extractor label fix, over
**799 / 799 byte-identical raw outputs**. It is documented in full in
`provenance/matrix_provenance.md`, and it is exactly the paper's own argument
happening to the paper's own harness.

The `claude_sonnet_5` logs additionally show item counts below 799 on some
lines. Those cells were produced across resumed sessions under a spend cap; the
released cell files each hold the full 799 items, which
`scripts/verify_artifact.py` checks.

## Database notifications

Most of the volume in each log is Neo4j driver notifications — warnings that a
relationship type or property named in a *predicted* query does not exist in
the graph. Those are model errors being reported by the database, not problems
with the harness, and they are exactly what a low-scoring cell looks like from
the inside.

## Paths

Local filesystem paths were rewritten to the placeholder `<LOCAL_HOME>` before
release. No absolute path from the authors' machines appears in this artifact.
