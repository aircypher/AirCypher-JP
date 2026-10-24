# External measurement audit

The same questions asked of five text-to-Cypher benchmarks nobody here built:
Neo4j-Text2Cypher, SpCQL, Mind the Query, CypherBench and PIPE-Cypher.
Every number was produced by a deterministic script; no LLM classified any
query; **no upstream repository was modified**, and none is vendored here.

Main report: **`REPORT.md`**. PIPE-Cypher: **`pipecypher/REPORT.md`**.
Pinned revisions, licences and retrieval dates:
`source_versions.md`.

| directory | contents |
|---|---|
| `order_limit_scan/` | structural ORDER BY / LIMIT audit of **95,806** reference queries across five benchmarks, plus per-item classifications and rule variants |
| `evaluator_source/` | what each evaluator stage actually does, per benchmark |
| `evidence/` | 28 source citations — repository, commit, file, line range, quoted text — **verified at build time**, so the table fails loudly rather than drifting |
| `conformance/` | 16 comparator cases and 14 extractor cases, executed against the **upstream implementations** |
| `cypherbench/` | execution validation on three deployed CypherBench graphs |
| `pipecypher/` | the PIPE-Cypher sub-audit: artifact and benchmark identity, the ICIJ/combined breakdowns, per-item classifications by publisher id, the sanity sample, the conformance batteries against its released evaluator, and `pipecypher/REVISION_NOTE.md` |
| `scripts/`, `tests/` | the audit code and its 92 tests (24 detector, 51 conformance, 17 five-resource regression) |
| `run_manifest.json` | environment, dependency versions, every artifact revision, access failures, result checksums |

## Three levels of evidence

They are not interchangeable and no claim mixes them.

| level | what it is | resources |
|---|---|---|
| **1 — static structure** | deterministic lexical scan of every released reference query | **all five**: Neo4j-Text2Cypher, SpCQL, Mind the Query, CypherBench, PIPE-Cypher |
| **2 — comparator conformance** | runnable comparison implementations executed against controlled synthetic result tables | CypherBench's released evaluator; PIPE-Cypher's released evaluator; the neo4j-labs notebook comparator, which is a **tutorial** implementation and **not** the Neo4j-Text2Cypher benchmark's evaluator. SpCQL and Mind the Query publish none |
| **3 — live execution failure** | a deployed database, the unmodified upstream evaluator, a measured failure | **CypherBench only** |

**Level 1 result:** 98.9 %–100 % of governed ORDER BY + LIMIT references use a
single sort expression.

**Level 3 result:** 3 graphs, 57 governed ORDER BY + LIMIT references, **12**
actual boundary ties, **12 / 12** valid deterministic alternate resolutions
rejected, **45 / 45** untied controls accepted.

**Not every benchmark released an evaluator.** Three of the five did not, and no
proxy was substituted for them.

**PIPE-Cypher is Level 1 + Level 2 only. No PIPE-Cypher database was deployed** —
a deliberate scope decision recorded in `pipecypher/REPORT.md` §12.

## The four findings

**1. The ORDER BY test is a substring match on query text.** Two of the three
runnable comparators — CypherBench's evaluator and the neo4j-labs notebook —
decide order-sensitivity with an untokenised `"order by" in text`. Neither asks
whether the ordering governs a LIMIT, nor whether the sort key determines a total
order. It fires on `order by` inside a string literal. The third, PIPE-Cypher's
evaluator, never inspects the query at all.

**2. Identical tables, opposite verdicts.** Conformance cases C14 and C14b hold
the two result tables fixed and change only whether the reference query text
contains the characters "order by". CypherBench and neo4j-labs return 0.0 and
1.0 respectively; PIPE-Cypher returns 1 for both.

**3. On real data the failure is reachable, and its set is exact.** Across three
deployed CypherBench graphs, **12 of 57** ORDER BY + LIMIT reference queries
(21.1 %) have a tied sort key at the boundary. For all 12, a semantically
correct variant — the reference plus an explicit secondary sort key — is scored
**0.0** by the unmodified upstream evaluator. The other **45** score 1.0 on
every variant, so the failure set is exactly the tie set. All 57 stored
reference results reproduced byte-for-byte, so this is a comparison property,
not data drift.

**4. No two implementations agree on what "the same result" means.** Adding
PIPE-Cypher makes this sharp. It is fully order-insensitive, so it is immune to
finding 2 — and it pays for that elsewhere: it erases duplicate rows, compares
values as strings so integer `1` and float `1.0` differ, and treats a RETURN
alias as significant on multi-column results but not on single-column ones. Each
comparator trades one silent false verdict for another, and every one of them is
reported to users as the model's score. None of these choices is called
incorrect here; the finding is that they differ.

**A consequence worth stating plainly.** Because PIPE-Cypher's own comparator is
order-insensitive, the Level 3 failure measured on CypherBench does **not**
propagate through it. PIPE-Cypher's 100 % structural exposure and CypherBench's
12/57 boundary ties are two different findings at two different evidence levels,
and they are never merged.

## What this audit does not establish

- **Nothing about how much any published accuracy number would move.** The
  execution-validation candidates are researcher-written probes, not model
  output. The tie *rate* is a property of the data and is measured; the failure
  rate under real predictions is not.
- **Nothing beyond 3 of CypherBench's 11 graphs**, and 57 of its 429 ORDER BY +
  LIMIT items. The three agree closely on the tie rate, but they are the
  smallest graphs.
- **Nothing about SpCQL's or Mind the Query's comparison semantics**, nor the
  released Neo4j-Text2Cypher benchmark's. None publishes an evaluator, so all
  three are `UNKNOWN`, not absent, and no proxy was substituted.
- **Nothing about ties, false zeros or score movement in PIPE-Cypher.** Its
  100 % is Level 1 structure. No PIPE-Cypher database was deployed, so no
  boundary tie is demonstrated for it, and its own comparator would not produce
  a false zero from one if there were. Its 475 governed queries also sit in a
  single publisher-defined category and use six distinct sort expressions
  between them, so the rate describes a templated generation family rather than
  475 independent query-design decisions.
- **Nothing about whether a single-key ORDER BY is a defect.** The structural
  percentages count a property of query text. A benchmark may legitimately
  decide the reference ordering *is* the specification; the finding is that the
  evaluator cannot tell "different answer" from "same answer, different tie
  order".
- **The Neo4j-Text2Cypher discrepancy is unresolved.** The scanner finds
  99.45 % where a draft reported ~95.6 %; nine alternative framings all land
  between 99.1 % and 99.8 %. Treat that row as an open disagreement, not a
  correction. See `reproduction_notes.md`.

## Reproducing

```bash
python3 ../scripts/fetch_external_resources.py          # pinned revisions, ~5.4 GB, digests verified
bash scripts/run_all.sh                       # phases 1-4b, no database
bash scripts/run_execution_validation.sh      # phase 5, Docker, CypherBench only

# offline, no clone needed: 24 detector tests + 17 five-resource regression
# assertions over the released tables
python3 -m pytest tests/test_order_limit_detector.py \
                 tests/test_external_order_limit_regression.py -q

python3 -m pytest tests/ -q                   # adds the comparator conformance
                                              # tests, which import the upstream
                                              # CypherBench package from the clone
```
