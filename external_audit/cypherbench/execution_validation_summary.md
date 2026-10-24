# Phase 5 — Execution validation: results

**Status: RUN.** Executed 2026-08-19 on three CypherBench graphs deployed locally
from the official `megagonlabs/neo4j-with-loader:2.4` image. This turns the
Phase 3 C14 finding from source inspection into executed evidence.

Reproduce with `bash scripts/run_execution_validation.sh`.

## What was deployed

| graph | source JSON | nodes | relationships | bolt port |
|---|---:|---:|---:|---:|
| nba | 6.2 MB | 4,327 | 18,991 | 15095 |
| flight_accident | 1.3 MB | 1,683 | 2,212 | 15096 |
| terrorist_attack | 1.0 MB | 1,556 | 1,525 | 15097 |

Three of CypherBench's eleven graphs, chosen as the smallest that carry
ORDER BY + LIMIT reference queries. The remaining eight (art, biology, soccer,
geography, movie, politics, company, fictional_character) were not deployed;
between them they hold a further 372 such items.

## What is upstream and what is ours

**Upstream, imported unmodified and called exactly as `cypherbench/evaluate.py`
calls it:** `cypherbench.metrics.execution_accuracy.execution_accuracy`,
`cypherbench.metrics.executable.executable`,
`cypherbench.neo4j_connector.Neo4jConnector`. Every `EX` verdict below is that
function's own return value against a live database.

**Ours, and labelled as such:**

1. *The tie diagnostic.* A researcher-side probe that re-runs the reference
   query without its LIMIT, exposing the sort key, and reports whether the k-th
   and (k+1)-th rows share a sort value — i.e. whether which rows the LIMIT
   keeps is arbitrary. It is not part of any benchmark metric.
2. *The candidate predictions.* **These are not model output.** They are
   hand-written queries that answer the same question as the reference and
   differ from it only in tie-breaking or surface text:
   - `V0_reference_reformatted` — the reference with one extra space. Semantically
     identical; textually different, so it bypasses the
     `pred_cypher == target_cypher` short circuit and forces the executed path.
     A sanity check: it must score 1.0.
   - `V1_secondary_key_asc` — same primary sort key and same k, plus an explicit
     secondary key ascending. A strictly *more* deterministic query.
   - `V2_secondary_key_desc` — the same, descending.

## Results

57 items across the three graphs have a reference query in which an ORDER BY
governs a LIMIT. All 57 are `LIMIT 1` argmax-style questions ("the oldest…",
"the most…", "the fewest…").

**Ties are common.** In 12 of 57 (21.1 %) the sort key is tied at the LIMIT
boundary in the actual database, so the single row the reference keeps is one
arbitrary choice among several equally valid ones:

| graph | items | tied at the boundary |
|---|---:|---:|
| nba | 5 | 1 (20.0 %) |
| flight_accident | 5 | 1 (20.0 %) |
| terrorist_attack | 47 | 10 (21.3 %) |
| **total** | **57** | **12 (21.1 %)** |

**Every tied item produces a false zero.**

| variant | n | scored 0.0 by upstream `execution_accuracy` |
|---|---:|---:|
| V0_reference_reformatted | 57 | 0 |
| V1_secondary_key_asc | 57 | 4 |
| V2_secondary_key_desc | 57 | 8 |

- V0 scoring 1.0 on all 57 confirms the executed path works and that nothing
  here is an artefact of the harness.
- The 12 zeros fall on exactly the 12 items the tie diagnostic flagged. Not one
  falls on an untied item. **The set of items where a correct alternative is
  scored wrong is exactly the set of items with a boundary tie.**
- For each of the 12, exactly one of the two tie-break directions is scored
  wrong and the other is scored right. Which one depends on the order the
  database happened to return the tied rows in — a property of the store, not
  of the query.

Worked example (`nba`, qid `7117ce19`), *"Who is the youngest player to have
ever played for the same team as Billy Donovan?"*:

```
reference : ... RETURN n.name ORDER BY n.date_of_birth DESC LIMIT 1   -> Mike Terpstra
candidate : ... RETURN n.name ORDER BY n.date_of_birth DESC, n.name ASC LIMIT 1
                                                                       -> Mark Daigneault
```

Two players share the maximum `date_of_birth` among the 591 qualifying rows.
Both answers are correct answers to the question. The candidate is the *more*
deterministic query. Upstream `execution_accuracy` returns **0.0**.

**The benchmark data itself is stable.** All 57 stored `answer_json` values
reproduce byte-for-byte against the freshly loaded databases, so the zeros are
not data drift — they are the comparison semantics.

## What this does and does not establish

**Established.** On real CypherBench data, a semantically correct Cypher query
can be scored wrong by the official evaluator solely because the reference
query's ORDER BY does not determine a total order. Roughly one in five
ORDER BY + LIMIT items in these three graphs is exposed. This is the executed
counterpart of conformance case C14 and upgrades that finding from *structural
risk* to *demonstrated evaluation failure*.

**Not established.**

- **This is not a measured effect on any published score.** The candidate
  queries are researcher-written probes, not model output. How often a real
  model emits a tie-broken variant is not measured here, so no claim is made
  about how much any reported accuracy number would move.
- Three of eleven graphs, 57 of 429 ORDER BY + LIMIT items in CypherBench. The
  21 % tie rate is consistent across the three but the sample is small and the
  graphs are the smallest ones.
- Nothing here says the reference queries are wrong, or that a single-key
  ORDER BY is a defect. A benchmark may legitimately decide that the reference
  ordering *is* the specification. The finding is that the evaluator does not
  distinguish "different answer" from "same answer, different tie order", and
  reports both as 0.
- Nothing is established for SpCQL, Mind the Query or Neo4j-Text2Cypher, none
  of which publishes an evaluator to run.

## Cleanup

The three containers are named `aircypher-audit-cypherbench-*` and are separate
from every other Neo4j container in this tree. Remove with:

```bash
docker rm -f aircypher-audit-cypherbench-nba \
             aircypher-audit-cypherbench-flight_accident \
             aircypher-audit-cypherbench-terrorist_attack
```
