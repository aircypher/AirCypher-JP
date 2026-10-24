# How execution-based Text-to-Cypher benchmarks implement their measurement pipeline

An audit of five Text-to-Cypher benchmarks: what their evaluation code actually
does with ORDER BY, result comparison, and model-output extraction.

The evidence comes at three different strengths, and they are kept apart
throughout. **Level 1** is static structure over all five resources. **Level 2**
is comparator/extractor conformance, which only exists for the resources that
publish a runnable implementation. **Level 3** is a live execution failure on a
deployed database, which exists for CypherBench alone. §0 states exactly which
resource sits at which level.

Every number here was produced by a deterministic script in `scripts/` and can
be regenerated with `bash scripts/run_all.sh`. No LLM classified any query. No
upstream repository was modified.

---

## 1. Methods

## 0. Evidence levels

Three kinds of evidence appear in this report. They are not interchangeable, and
no claim mixes them.

**LEVEL 1 — static structure.** A deterministic lexical scan of every released
reference query, over **five** resources: Neo4j-Text2Cypher, SpCQL, Mind the
Query, CypherBench, PIPE-Cypher. Result: **98.9 %–100 %** of governed
`ORDER BY` + `LIMIT` references use a single sort expression. This counts a
property of query text and asserts nothing about any database.

**LEVEL 2 — comparator conformance.** Runnable comparison implementations
executed against controlled synthetic result tables. Only three implementations
exist to run, and they must be named exactly:

| implementation | what it is |
|---|---|
| `cypherbench/.../execution_accuracy.py` | CypherBench's released benchmark evaluator |
| `pipecypher/evaluation.py::answer_set_scores` | PIPE-Cypher's released benchmark evaluator |
| the `neo4j-labs/text2cypher` notebook cell | a **tutorial** Jaro-Winkler/Jaccard comparator in the generation repository. It is **not** the released Neo4j-Text2Cypher (2024) benchmark evaluator — that benchmark publishes none — and it is never described as one here |

SpCQL and Mind the Query publish no evaluator at all, so their comparison
semantics are `UNKNOWN`, not absent. **Not every benchmark released an
evaluator**, and no proxy was substituted for those that did not.

**LEVEL 3 — live execution failure.** A deployed database, the unmodified
upstream evaluator, and a measured failure. **Only CypherBench supplies this**:
3 graphs, 57 governed `ORDER BY` + `LIMIT` references, **12** actual boundary
ties, **12 / 12** valid deterministic alternate resolutions rejected, **45 / 45**
untied controls accepted.

**PIPE-Cypher is Level 1 plus Level 2 only. No PIPE-Cypher database was
deployed** — see `pipecypher/REPORT.md` §12 for why that is a deliberate scope
decision.

---

### 1.1 Scope

Five benchmarks, chosen because they are the execution-oriented Text-to-Cypher
benchmarks with retrievable artifacts:

| benchmark | artifact audited |
|---|---|
| Neo4j-Text2Cypher (2024) | HF dataset `neo4j/text2cypher-2024v1` + repo `neo4j-labs/text2cypher` |
| SpCQL | repo `Guoaibo/Text-to-CQL` (CIKM 2022) |
| Mind the Query | repo `endeavorXx/Mind-the-Query` (EMNLP 2025 Industry) |
| CypherBench | repo `megagonlabs/cypherbench` + HF dataset `megagonlabs/cypherbench` |
| PIPE-Cypher | repo `suraj-ranganath/PIPE-Cypher` + HF dataset `suraj-ranganath/PIPE-Cypher-benchmarks` (arXiv:2606.08481) |

### 1.2 Phase 1 — static ORDER BY / LIMIT audit

One benchmark-independent lexical scanner,
`scripts/cypher_order_limit_detector.py`, applied to every reference query. It
is not a parser; it is a documented five-step lexical procedure, reproduced in
full in the module docstring and pinned by 24 unit tests:

0. **Escape normalisation** — the two-character sequences `\n`, `\r`, `\t` are
   replaced by a space. Necessary: `neo4j/text2cypher-2025v1` stores every query
   with escaped newlines, and without this step the scanner finds zero ORDER BY
   clauses in that release.
1. **Sanitisation** — string literals, backticked identifiers, `//` line
   comments and `/* */` block comments are blanked out, preserving offsets, so
   that keywords inside them cannot match.
2. **Keyword markers** — `ORDER BY`, `SKIP`, `LIMIT` are located with a
   look-behind that rejects `n.limit`, `myLimit` and `$limit`, and a look-ahead
   that rejects `LIMITED`.
3. **Sort-item extraction** — each ORDER BY's item list runs to the next
   clause keyword at bracket depth zero, then splits on top-level commas.
   `ORDER BY coalesce(n.a, n.b)` is one expression, not two.
4. **Governed pairing** — a LIMIT is *governed* by an ORDER BY when the ORDER BY
   is the immediately preceding marker, optionally with one SKIP between, which
   is exactly Cypher's `ORDER BY … SKIP … LIMIT` attachment to a projection
   clause. A `WITH … LIMIT 5` later in the query is not credited to an earlier
   ORDER BY.

An item is counted as **lacking an explicit tiebreak** when a governed pair
exists and its ORDER BY names exactly one sort expression.

**What that does and does not mean.** It is a statement about the query *text*:
the reference query does not by itself pin down a total order over rows. It is
not a claim that ties occur in any database instance, and it is not a claim that
the query is defective. This report never treats a missing tiebreak as a defect.

### 1.3 Phase 2 — evaluator source audit

For each benchmark, every stage of the measurement pipeline was located in
source. Each nontrivial cell of `results/evaluator_source_audit.csv` is backed by
a record in `evidence/evaluator_evidence.json` giving repository, commit, file,
line range, the quoted source, and an explanation. Citations are **verified at
build time**: `scripts/build_evaluator_audit.py` reads each cited line range and
asserts an expected substring is present, so it fails loudly rather than
emitting an unchecked table. 28 evidence records, all verified. Cells with no
evidence are `UNKNOWN`, `NOT_IMPLEMENTED` or `NOT_AVAILABLE` — never a guess.

### 1.4 Phases 3 and 4 — conformance

The comparators and extractors under test are the **original implementations**,
not reimplementations:

- CypherBench's comparator is imported directly from the clone.
- The neo4j-labs comparator lives in a notebook, so the defining cell is
  `exec`-ed verbatim; its source text is retained in
  `upstream_adapters.NOTEBOOK_CELL_SOURCE`.
- CypherBench's two extraction lines are read out of the repository files by
  line number and `exec`-ed, with an assertion that guards against upstream drift.

The only thing replaced is the database execution step: synthetic result tables
stand in for what Neo4j would have returned. Everything downstream is upstream
code. Verdicts recorded in `results/comparator_conformance.csv` and
`results/extractor_conformance.csv` are what the evaluators *answered*, not what
we think they should answer.

---

## 2. Artifact versions and commit hashes

| artifact | revision | status |
|---|---|---|
| `github.com/neo4j-labs/text2cypher` | `9d84a99596018178aaa876253fe5ebd29d69405c` | OK |
| `hf.co/datasets/neo4j/text2cypher-2024v1` | `d9f15541ab2f99a0f54797a0109b50663554f512` | OK |
| `hf.co/datasets/neo4j/text2cypher-2025v1` | `d88b8a7d477c8c1809218f6c566bd31f1ad1e504` | OK (version check only) |
| `github.com/Guoaibo/Text-to-CQL` | `302267dd604ae7a505e5d548bdeda01ba49c4734` | OK |
| SpCQL Neo4j database (Baidu Pan) | — | **NOT_RETRIEVED** |
| `github.com/endeavorXx/Mind-the-Query` | `ec4054a1b7df7e6310efa95c56bb6e7cebc4d161` | OK, **ARTIFACT_VERIFIED** |
| `github.com/megagonlabs/cypherbench` | `94605181d12d9bc837f737a37b9d46471c2f3eff` | OK |
| `hf.co/datasets/megagonlabs/cypherbench` | `efdfde14c04fe174b4960544c1b1001530e2a178` | OK |
| `github.com/suraj-ranganath/PIPE-Cypher` | `0f127208746eb1035d95803348cc5cde36d47d7e` | OK, **ARTIFACT_VERIFIED** |
| `hf.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks` | `a9ecdf6bed7e965b113b30b8b926cb46f2bac507` | OK, **ARTIFACT_VERIFIED** |
| PIPE-Cypher graph snapshots (FinBench, SNB, ICIJ) | — | **NOT_PUBLISHED** (rebuilt from third-party sources; see `pipecypher/REPORT.md` §7) |

**Mind the Query artifact verification.** The brief required proof that the
artifact is genuinely author-provided rather than a third-party mirror. The URL
`https://github.com/endeavorXx/Mind-the-Query` is footnote 1 on page 1 of the
published paper (`external/mindthequery.pdf`, ACL Anthology
2025.emnlp-industry.133), attached to the sentence "We have released our
benchmark dataset and code¹". The repository's item count (27,529 across
`Automated_Validated_Datasets/*/*_all_passed.json`) matches the abstract exactly.
Recorded as **ARTIFACT_VERIFIED**; no substitute dataset was used.

**PIPE-Cypher artifact verification.** The dataset is linked from
`docs/reproducing_paper_experiments.md` on the audited commit and from the
paper's own data-availability statement, and the six main-export file digests
match, byte for byte, the evidence manifest the authors committed at
`develop:experiments/snapshots/20260604_review_remediation/manifest.json`. Every
download is re-verified on every fetch against `scripts/pipecypher_files.sha256`
and against the publisher's manifest; a mismatch aborts the fetch. Recorded as
**ARTIFACT_VERIFIED**. Full evidence: `pipecypher/ARTIFACT_IDENTITY.md`.

An earlier revision of this audit recorded PIPE-Cypher as
*NOT TESTABLE FROM RELEASED ARTIFACT*. That conclusion is **SUPERSEDED**; the
dataset predates it by ten weeks and was linked from the commit it pinned.
`pipecypher/REVISION_NOTE.md` records the old conclusion, why it was wrong, and
what did and did not change as a result. **No previously published number
changed.**

Full environment, dependency versions and result-file checksums:
`results/run_manifest.json`; the PIPE-Cypher sub-audit additionally writes
`results/pipecypher/run_manifest.json` and `results/pipecypher/checksums.sha256`.

---

## 3. Reproduction of the existing tiebreak results

Full analysis in `results/reproduction_notes.md`. Summary:

| benchmark | draft target | reproduced | verdict |
|---|---|---|---|
| Neo4j-Text2Cypher 2024v1 | ~95.6 % | **99.45 %** | **not reproduced** (≈3.9 points) |
| SpCQL | ~98.9 % | **98.90 %** | reproduced |
| Mind the Query | ~99.5 % | **100.00 %** | not reproduced (0.5 points) |
| CypherBench | — | **100.00 %** | new |
| PIPE-Cypher (main 3,000-item export) | — | **100.00 %** | new |

| benchmark | items | ORDER BY | LIMIT | governed pairs | single sort key | % |
|---|---:|---:|---:|---:|---:|---:|
| neo4j_text2cypher_2024v1 | 44,387 | 12,685 | 15,191 | 11,684 | 11,620 | 99.4522 |
| spcql | 10,008 | 1,944 | 4,308 | 1,094 | 1,082 | 98.9031 |
| mind_the_query | 27,529 | 997 | 271 | 266 | 266 | 100.0000 |
| cypherbench | 10,882 | 847 | 429 | 429 | 429 | 100.0000 |
| pipecypher | 3,000 | 375 | 1,849 | 375 | 375 | 100.0000 |

**PIPE-Cypher.** The row above is the 3,000-item `finbench_snb_full_qwen9b`
main export, which is the benchmark the PIPE-Cypher paper headlines. The release
also contains an 800-item ICIJ Offshore Leaks onboarding export; it is scanned
and reported separately in `results/pipecypher/order_limit_summary.csv`
(800 items, 100 governed, 100 single-key, 100.0000 %) and combined
(3,800 / 475 / 475 / 100.0000 %) rather than folded into the headline benchmark
size. All 375 governed items fall in one publisher-defined category,
`ranking_topk`, and the whole release uses six distinct sort expressions, so this
100 % reflects a highly templated generation family rather than 375 independent
query-design decisions. Detail: `pipecypher/REPORT.md`.

**Neo4j-Text2Cypher.** To reach 95.6 %, 514 of the 11,684 governed items would
need an explicit secondary sort key; the detector finds 64. Nine alternative
framings were tried — loose co-occurrence, deduplication, each split, each of
the 23 `data_source` subsets, RETURN- vs WITH-scoped pairs, the four raw
neo4j-labs CSVs, the 2025v1 successor release, and a maximally generous rule
that credits any multi-key ORDER BY anywhere in the query. All land between
99.1 % and 99.8 %. The gap is not a slicing artefact. **Per the brief, no
generalised claim is made from this benchmark until the discrepancy is
understood, and the draft's 95.6 % should not be carried forward.**

**Mind the Query.** 100.00 %, stable across every file set in the repository
(automated 27,529; manual 6,083; all JSON 67,224) and across the repository's
entire history — the `Automated_Validated_Datasets` tree was written by a single
commit and never modified. The dataset has 34 two-key and 3 three-key ORDER BY
queries, but none is paired with a LIMIT. 99.5 % is not reproducible.

**SpCQL** reproduces exactly, which is the strongest available evidence that the
detector itself is sound: an independent implementation lands on the draft's
figure to four significant figures on one benchmark while disagreeing on another.

---

## 4. Comparator behaviour across benchmarks

Two of the five benchmarks release a runnable benchmark evaluator: CypherBench
and PIPE-Cypher. A third implementation is executed alongside them — the
Jaro-Winkler/Jaccard comparator in the `neo4j-labs/text2cypher` notebook — which
is a **tutorial** comparator in the dataset-generation repository, **not** the
released Neo4j-Text2Cypher (2024) benchmark evaluator. That benchmark publishes
no evaluator.

Verdicts below are **executed**, from `results/comparator_conformance.csv`
(CypherBench, neo4j-labs) and `results/pipecypher/comparator_conformance.csv`
(PIPE-Cypher), on identical input; reproduce with `python3 -m pytest tests/ -q`.

| # | input relation | CypherBench `execution_accuracy` | PIPE-Cypher `execution_accuracy` | neo4j-labs Pass@1 (Jaccard) |
|---|---|---|---|---|
| C01 | identical tables | 1.0 | 1 | 1 (1.00) |
| C02 | rows reversed, reference has no ORDER BY | 1.0 | 1 | 1 (1.00) |
| C02b | rows reversed, reference **has** ORDER BY | 0.0 | **1** | 0 (0.00) |
| C03 | duplicate row added on prediction side | 0.0 | **1** | 0 (0.67) |
| C04 | duplicate row added on reference side | 0.0 | **1** | 0 (0.67) |
| C05 | columns emitted in a different order | 1.0 | 1 | 1 (1.00) |
| C06 | same values, different column names | 1.0 | **0** | 1 (1.00) |
| C07 | integer 1 vs float 1.0 | 1.0 | **0** | 1 (1.00) |
| C08 | floats differing by 1e-7 | 0.0 | 0 | 0 (0.33) |
| C09 | NULL vs NULL | 1.0 | 1 | 1 (1.00) |
| C10 | NULL vs 0 | 0.0 | 0 | 0 (0.33) |
| C11 | same distinct set, different multiplicity | 0.0 | **1** | 0 (0.50) |
| C12 | empty vs empty | 1.0 | 1 | 1 (1.00) |
| C13 | empty vs one all-NULL row | 0.0 | 0 | 0 (0.00) |
| C14 | **tied top-k, both orderings valid, reference has ORDER BY** | **0.0** | **1** | **0 (0.50)** |
| C14b | the same two tables, reference without ORDER BY | 1.0 | 1 | 1 (1.00) |

**PIPE-Cypher's comparator is a different definition, not a better or worse
one.** `answer_set_scores` reduces each table to a Python `set` of stringified
row keys, so it is unconditionally order-insensitive: it never sees the reference
query text, and C14 and C14b therefore agree. It is immune by construction to the
false zero the other two produce at a tied LIMIT boundary — and it pays for that
elsewhere, erasing duplicate rows (C03, C04, C11), failing on integer-vs-float
formatting (C07), and treating a RETURN alias as significant on multi-column
results but not on single-column ones (C06). Full semantics, stated without
judgement: `pipecypher/evaluator_semantics.md`.

**No comparator is uniformly safer, and none of these choices is called
incorrect here.** The measured point is that three independently written
implementations encode three different definitions of "the same execution
result", and every disagreement is reported to a user as the model's score.

Both comparators are order-sensitive **conditionally**, and both decide it with
an untokenised substring test on query text:

- CypherBench: `order_matters = 'order by' in target_cypher.lower()`
  (`execution_accuracy.py:87`).
- neo4j-labs: `"order by" in f"{cypher_L} {cypher_R}".lower()` (notebook cell 5,
  line 104) — note it inspects **both** queries, so a prediction that adds an
  ORDER BY the reference does not have flips the reference comparison into
  ordered mode too. Demonstrated in
  `test_neo4j_labs_order_switch_reads_the_predicted_query_too`.

Because the test is a substring match on raw text, it also fires on `order by`
inside a string literal — demonstrated in
`test_cypherbench_order_switch_fires_on_a_string_literal`, where the same two
tables score 1.0 and 0.0 depending only on a WHERE-clause constant.

C14 against C14b is the central measured result: **identical tables, opposite
verdicts, and the only difference is whether the reference query text contains
the characters "order by".** Neither comparator asks whether the ORDER BY
governs a LIMIT, nor whether the sort key determines a total order.

Other properties, all from source (§2 of `evaluator_source_audit.csv`):

- **Column names are discarded.** CypherBench reduces each table to positional
  tuples using its own key order (`to_tuples`, lines 193–197); the notebook uses
  `row.values()`. A model's choice of RETURN alias never affects either score.
- **Column order is also ignored** by CypherBench: it searches column
  permutations. For tables with more than three
  columns it prunes the permutation space using 20 rows drawn from the
  **unseeded** global `random` module (lines 133–141), so the comparator is not
  fully deterministic in that regime.
- **Duplicates are significant** in both, in both ordered and unordered mode.
- **No numeric tolerance** anywhere. Python `==` makes `1 == 1.0` pass (C07) but
  a 1e-7 difference fail (C08).
- **The notebook collapses equal values within a row** into a set, so a row
  `(1, 1)` and a row `(1,)` compare equal —
  `test_neo4j_labs_collapses_equal_values_within_a_row`.
- **Execution errors**: CypherBench scores a failing prediction 0.0, including
  via a catch-all `except Exception`. The notebook catches only `ValueError` and
  substitutes a sentinel row `[{"id": "Cypher syntax error"}]` that then
  participates in the similarity computation; any other driver exception aborts
  the run.
- **Timeouts**: CypherBench applies a 120 s timeout to the *predicted* query
  only; the reference query is executed with no timeout and merely prints a
  warning if it is slow (lines 55–65). The notebook sets no timeout at all.

**SpCQL**, **Mind the Query** and the released **Neo4j-Text2Cypher (2024)**
benchmark publish no evaluator, so all 16 cases are `NOT_AVAILABLE` for them. Mind the Query's paper defines the metric as "Execution
Accuracy, a binary metric indicating whether the generated C produces identical
results to the ground truth C′ when executed against the Neo4j KG" (p. 1897);
"identical" is not further specified and no code exists to disambiguate it, so
every comparison semantic for that benchmark is `UNKNOWN`, not absent.

---

## 5. Extraction behaviour across benchmarks

Two of the five extract Cypher from raw model output: CypherBench and
PIPE-Cypher. CypherBench does it in two lines across two files:

- `baseline/zero_shot_nl2cypher.py:117` —
  `r = r.replace('```cypher', '').replace('```', '').strip()`, applied at
  *inference* time, so it only ever touches predictions produced by that script.
- `evaluate.py:36-37` — strips a trailing `<end_of_turn>`, applied inside the
  evaluator to whatever is in `result.json`.

Executed results (`results/extractor_conformance.csv`), pipeline = both steps:

| # | raw model output | recovers the intended query? |
|---|---|---|
| E01 | raw query only | yes |
| E02 | ` ```cypher ` fenced block | yes |
| E03 | generic ` ``` ` fenced block | yes |
| E04 | `Cypher: <query>` | **no** — the prefix survives |
| E05 | explanation before query | **no** |
| E06 | explanation after query | **no** |
| E07 | explanation before and after | **no** |
| E08 | two fenced blocks | **no** — both blocks are concatenated into one string |
| E09 | multiline query, no fence | yes (passes through untouched) |
| E10 | query ending with `;` | **no** — the semicolon survives |
| E11 | fence tagged ` ```Cypher ` (capitalised) | **no** — only the exact lowercase tag is stripped, so `Cypher` becomes part of the query |
| E12 | surrounding blank lines and spaces | yes |
| E13 | trailing `<end_of_turn>` | yes |
| E14 | fenced block plus `<end_of_turn>` | yes |

The extractor is a literal-substring cleanup, not a parser. It handles exactly
the output shapes CypherBench's own prompt asks for — that prompt explicitly
says *"Output the Cypher query in a single line, without any additional output
or explanation. Do not wrap the query with any formatting like ```"* and binds
`stop='\n```'` — so within CypherBench's own baseline this is adequate. It is
the reuse of these evaluators on models prompted differently, or on models that
narrate, that turns E04–E11 into silent zeros attributed to the model rather
than to the harness.

PIPE-Cypher's `clean_predicted_cypher` (`pipecypher/text2cypher.py:282-303`)
strips code fences, a leading label line, leading prose lines beginning `here` /
`this query` / `explanation`, and a trailing `;`. Executed on the same 14 shapes
(`results/pipecypher/extractor_conformance.csv`) it recovers **11 of 14** where
CypherBench recovers 7: it handles the label prefix (E04), prose before the query
(E05), the trailing semicolon (E10), the capitalised fence (E11) and the second
fenced block (E08), and it misses prose *after* the query (E06, E07) and a bare
`<end_of_turn>` token (E13), which CypherBench does strip.

**The extractors are not ordered by quality either.** Each strips the output
shapes its own prompt tends to produce; E13 against E04/E10/E11 is the clean
demonstration in both directions.

The other three benchmarks are `NOT_APPLICABLE`: no evaluator, therefore no
extractor, and none was invented for them. Mind the Query does contain a
fenced-block extractor (`nl_cypher_pair_generator.py:93-104`) but it extracts
**JSON during dataset construction**, not Cypher during evaluation; it is
recorded in the evidence file so the audit is not misread as saying the artifact
has no extraction code at all.

---

## 6. What can and cannot be concluded

**Can be concluded — from executed evidence:**

1. Two of the three runnable comparators — CypherBench's released evaluator and
   the neo4j-labs tutorial comparator — decide order-sensitivity by a raw
   substring test for `order by` on query text. Neither checks whether the
   ordering governs a LIMIT, and neither checks whether the sort key determines a
   total order. (C02/C02b, C14/C14b, and the string-literal test.) The third,
   PIPE-Cypher's released evaluator, is unconditionally order-insensitive and so
   does not have this failure mode at all.
2. Given two result tables that are both valid orderings of a tied top-k,
   CypherBench and the neo4j-labs comparator return "wrong" when the reference
   query contains ORDER BY and "right" when it does not — with the tables held
   fixed. (C14 vs C14b.) PIPE-Cypher returns "right" in both.
3. CypherBench and the neo4j-labs notebook ignore column names; CypherBench
   additionally ignores column order; both are duplicate-sensitive; neither has
   numeric tolerance. PIPE-Cypher differs on every one of those axes except
   tolerance: it ignores column order, erases duplicates, and treats aliases as
   significant on multi-column rows only. **Three implementations, three
   definitions of "the same result"** — stated as a difference, not as a defect
   in any of them.
4. CypherBench's extractor recovers the intended query from fenced or bare
   output but not from prose-wrapped, prefixed, semicolon-terminated,
   capitalised-fence or multi-block output.
5. **On real CypherBench data, ties at the LIMIT boundary are common and every
   one of them produces a false zero.** Across three deployed graphs, 12 of 57
   ORDER BY + LIMIT reference queries (21.1 %) have a tied sort key at the
   boundary, and for all 12 a semantically correct alternative query — the
   reference plus an explicit secondary sort key — is scored 0.0 by the
   unmodified upstream evaluator. The 45 untied items score 1.0 on every
   variant, so the failure set is exactly the tie set. (Phase 5.)

**Can be concluded — from source inspection only (not executed):**

6. CypherBench's timeout is asymmetric: 120 s on the prediction, none on the
   reference.
7. CypherBench's column-permutation pruning uses the unseeded global `random`
   module, so runs on tables with more than three columns are not guaranteed
   bit-identical.
8. Three of the five benchmarks — SpCQL, Mind the Query and the released
   Neo4j-Text2Cypher (2024) — publish no evaluator at all. Two do: CypherBench
   and PIPE-Cypher.
9. **PIPE-Cypher's released benchmark is scannable, and every governed
   `ORDER BY` + `LIMIT` reference in it uses a single sort expression**: 375 of
   375 in the 3,000-item main export, 475 of 475 across both released exports.
   This is Level 1 evidence only — see the cannot-conclude list below.

**Cannot be concluded from this study:**

10. **Nothing about how much any published accuracy number would move.** The
   Phase 5 candidates are researcher-written probes, not model output. The
   study shows the failure mode is reachable and how often the *data* exposes
   it; it does not measure how often a real model walks into it. That gap is
   the remaining distance between this result and a claim about any leaderboard.
11. Nothing beyond three of CypherBench's eleven graphs, and 57 of its 429
    ORDER BY + LIMIT items. The 21 % tie rate is consistent across the three
    but the sample is small and those are the smallest graphs.
12. Nothing about SpCQL's or Mind the Query's comparison semantics. They are
    `UNKNOWN`, and no proxy was substituted. Neither publishes an evaluator to
    run, so Phase 5 could not be attempted for them at all.
13. Nothing about whether a single-key ORDER BY is a defect. The Phase 1
    percentages count a textual property, nothing more. A benchmark may
    legitimately decide the reference ordering *is* the specification; the
    Phase 5 finding is that the evaluator cannot tell "different answer" from
    "same answer, different tie order".
14. Nothing about the correctness of the reference queries themselves. All 57
    stored answers reproduced exactly, so the Phase 5 zeros are a comparison
    property, not data drift.
15. **Nothing about actual ties, false zeros, or score movement in PIPE-Cypher.**
    Its 100 % is Level 1 structure. No PIPE-Cypher database was deployed, so no
    boundary tie is demonstrated; and because its own comparator is
    order-insensitive, the CypherBench execution failure does **not** propagate
    through it. The two findings must not be blurred.

---

## 7. Threats to validity

- **The detector is lexical, not a Cypher parser.** It is specified,
  sanitises literals and comments, and is covered by 24 unit tests, but it will
  mis-handle constructs those tests do not anticipate — notably subqueries
  (`CALL { … }`) whose internal `ORDER BY … LIMIT` is treated the same as an
  outer one. Derived item-level output is in
  `results/order_limit_items_derived.csv`; publisher query text is read only
  from the locally fetched upstream snapshot and is never written to release
  output.
- **The governed-pairing rule is a choice.** It is reported alongside the loose
  co-occurrence definition in `results/order_limit_audit_variants.csv`; on these
  four datasets the two agree almost exactly, so nothing here depends on it.
- **Phase 3 and 4 replace the database.** Synthetic tables are a fair stand-in
  for `Result.data()` output, but a live Neo4j returns driver-specific types
  (`neo4j.time.Date`, spatial types) that `to_hashable` treats specially and
  these probes do not exercise.
- **Phase 4 tests two lines of upstream code in isolation.** In the real
  pipeline they run at different times, in different processes, and the
  inference-time line only applies to CypherBench's own baseline script. A
  third party plugging their own model into `evaluate.py` gets *only* the
  `<end_of_turn>` strip.
- **Phase 5 candidates are constructed, not sampled.** Adding a secondary sort
  key is a plausible thing for a model to do, but it was chosen because it
  isolates the mechanism, not because it reflects observed model behaviour. The
  tie *rate* (21 %) is a property of the data and is measured; the failure
  *rate under real predictions* is not.
- **Phase 5 covers the three smallest graphs.** They were picked for load cost,
  not representativeness. The three agree closely on the tie rate, which is
  mildly reassuring, but 57 items is a small sample.
- **PIPE-Cypher's 100 % rests on a highly templated generation family.** All
  475 governed items fall in one publisher-defined category, `ranking_topk`, and
  use six distinct sort expressions between them. The governed population (375
  main, 475 combined) is comparable to CypherBench's 429 and larger than Mind the
  Query's 266, so this is a concentration caveat, not a sample-size one: the unit
  of observation is closer to the handful of generator templates than to the item
  count.
- **Commit-pinned.** Every finding is valid for the revisions in §2 and nothing
  else. The tests fail loudly if a re-clone drifts, and the PIPE-Cypher fetch
  additionally verifies every downloaded file against two independent digest
  lists.
- **The Neo4j-Text2Cypher discrepancy is unresolved.** It is possible the draft
  measured something legitimate that this detector does not capture. Until that
  is settled, treat §3's Neo4j row as an open disagreement, not a correction.

---

## 8. Failed and unavailable artifacts

| artifact | status | reason | impact |
|---|---|---|---|
| SpCQL Neo4j database | NOT_RETRIEVED | distributed only through a Baidu Pan share requiring an account | no execution-based evidence for SpCQL is possible |
| SpCQL evaluation code | NOT_AVAILABLE | the repository tracks exactly two files, `README.md` and `dataset.zip` | Phases 2–4 record `NOT_AVAILABLE` |
| Mind the Query evaluation code | NOT_AVAILABLE | artifact contains generation, validation and consolidation code only; no metric implementation | Phases 2–4 record `NOT_AVAILABLE` / `UNKNOWN` |
| Neo4j-Text2Cypher 2024v1 evaluation code | NOT_AVAILABLE | dataset card links none; arXiv:2412.10064 reports Google-BLEU and Exact Match, i.e. the published metric for this benchmark is not execution-based | Phases 2–4 record `NOT_AVAILABLE`; the neo4j-labs notebook is audited separately and labelled as a tutorial, not this benchmark's evaluator |
| PIPE-Cypher graph snapshots (FinBench, SNB, ICIJ Offshore Leaks) | NOT_PUBLISHED / NOT_ATTEMPTED | no frozen author-published snapshot; the graphs are rebuilt from third-party sources whose identity is not pinned end to end (unpinned LDBC clones, regenerated FinBench, a `LATEST` ICIJ CSV URL) | execution validation is PARTIAL and was **deliberately not attempted**; PIPE-Cypher evidence stays at Level 1 + Level 2. See `pipecypher/REPORT.md` §12 |
| PIPE-Cypher generation records (`records.jsonl`, rejected candidates) | NOT_PUBLISHED | the release contains final accepted rows only (`accepted_only: true`) | nothing was excluded from the scan, because no intermediate material is published |
| CypherBench full 7-graph deployment | NOT_ATTEMPTED | upstream asks for 64 GB RAM and 7 containers; the four largest graphs (biology 2.3 GB, politics, movie, art) were judged not worth the load time for this question | Phase 5 ran on the three smallest graphs instead — 57 of 429 ORDER BY + LIMIT items |

A note that matters for the paper's framing: **`neo4j-labs/text2cypher` does not
contain the Neo4j-Text2Cypher (2024) benchmark.** That repository holds the
generation notebooks and raw synthetic CSVs; the benchmark is the HuggingFace
dataset. The repository's only evaluation code is a Jaro-Winkler/Jaccard tutorial
notebook applied to a 27-item hand-written movie set. Both are audited above,
under separate names, and are not conflated.

---

## 9. Phase 5 — execution validation (run)

Approved and executed after disk was freed. Three of CypherBench's eleven graphs
were deployed locally from the official `megagonlabs/neo4j-with-loader:2.4`
image — nba (4,327 nodes), flight_accident (1,683), terrorist_attack (1,556) —
and the **unmodified upstream `execution_accuracy`** was run against them. Full
write-up in `results/execution_validation_summary.md`; the original scoping
document is `results/execution_validation_proposal.md`.

57 items across those graphs have a reference query whose ORDER BY governs a
LIMIT; all 57 are `LIMIT 1` argmax questions.

| finding | value |
|---|---|
| items whose sort key is tied at the LIMIT boundary in the real database | **12 / 57 (21.1 %)** — 1/5 nba, 1/5 flight_accident, 10/47 terrorist_attack |
| items where a semantically correct alternative query scored **0.0** | **12 / 57** — exactly the tied items, no others |
| sanity check: reference reformatted (extra whitespace, executed path) | 57 / 57 scored 1.0 |
| stored `answer_json` still reproducing against the freshly loaded databases | 57 / 57 exact |

The candidate "predictions" are **researcher-written, not model output**: the
reference query with an explicit secondary sort key added, ascending or
descending. Same primary ordering, same k — strictly *more* deterministic than
the reference. For each of the 12 tied items exactly one of the two directions
scores 0.0 and the other 1.0, and which one depends on the order the store
happened to return the tied rows in.

Worked example (nba `7117ce19`, *"Who is the youngest player to have ever played
for the same team as Billy Donovan?"*): two players share the maximum
`date_of_birth` among 591 qualifying rows. The reference keeps `Mike Terpstra`;
`ORDER BY n.date_of_birth DESC, n.name ASC LIMIT 1` returns `Mark Daigneault`.
Both are correct answers. Upstream returns **0.0**.

**This upgrades conformance case C14 from structural risk to demonstrated
evaluation failure on real benchmark data.** It does *not* measure an effect on
any published score — see §6.

**It is a CypherBench result and it stays one.** This is the only Level 3
evidence in the study. It does not transfer to PIPE-Cypher, whose comparator
scores C14 as correct, and no PIPE-Cypher database was deployed. The two
findings are reported separately throughout and must not be merged.

The eight larger graphs were not deployed; they hold a further 372 ORDER BY +
LIMIT items.

---

## 10. Exact commands to reproduce everything

```bash
cd <AIRCYPHER>/bigdata_measurement_audit

# everything, from a clean checkout (network needed for the fetch step only)
bash scripts/run_all.sh
```

Or step by step:

```bash
bash   scripts/fetch_artifacts.sh              # clone/download at the pinned revisions
python3 scripts/run_order_limit_audit.py       # Phase 1 -> order_limit_audit.csv, order_limit_items_derived.csv,
                                               #            order_limit_audit_variants.csv
python3 scripts/run_pipecypher_scan.py         # Phase 1b -> results/pipecypher/ breakdowns
python3 scripts/pipecypher_sanity_sample.py    # Phase 1b -> manual_sanity_sample.md
python3 scripts/build_evaluator_audit.py       # Phase 2 -> evaluator_source_audit.csv,
                                               #            evidence/evaluator_evidence.json (citations verified)
python3 scripts/run_comparator_conformance.py  # Phase 3 -> comparator_conformance.csv
python3 scripts/run_extractor_conformance.py   # Phase 4 -> extractor_conformance.csv
python3 scripts/run_pipecypher_conformance.py  # Phase 4b -> PIPE-Cypher comparator/extractor
python3 -m pytest tests/ -q                    # 92 tests pinning every Phase 1/3/4 result
python3 scripts/build_run_manifest.py          # Phase 0 -> run_manifest.json (+ result checksums)
python3 scripts/build_pipecypher_manifest.py   # Phase 0 -> results/pipecypher/run_manifest.json
```

Phase 5 is separate because it needs Docker and ~10 GB of disk:

```bash
bash scripts/run_execution_validation.sh       # deploys 3 graphs, runs the upstream
                                               # evaluator, writes execution_validation.csv
docker rm -f aircypher-audit-cypherbench-nba \
             aircypher-audit-cypherbench-flight_accident \
             aircypher-audit-cypherbench-terrorist_attack   # cleanup
```

### Files produced

```
REPORT.md                                  this document
results/order_limit_audit.csv              Phase 1, one row per benchmark (five resources)
results/order_limit_items_derived.csv      Phase 1, derived fields per governed ORDER BY+LIMIT item
results/order_limit_audit_variants.csv     Phase 1, per-split and alternative-definition sensitivity
results/evaluator_source_audit.csv         Phase 2, 5 benchmarks x 16 columns
results/comparator_conformance.csv         Phase 3, 4 benchmarks x 16 cases
results/extractor_conformance.csv          Phase 4, 4 benchmarks x 14 cases
results/reproduction_notes.md              Phase 1 discrepancy investigation
results/execution_validation_proposal.md    Phase 5 scoping: requirements and proposal
results/execution_validation_summary.md    Phase 5 results and what they do/don't show
results/execution_validation.csv           Phase 5, 171 executed comparisons over 3 graphs
results/execution_validation_diagnostics.json  Phase 5, per-item tie diagnostic
results/pipecypher/                        Phase 1b/4b, the PIPE-Cypher sub-audit:
                                             order_limit_summary.csv (main / ICIJ / combined / per category)
                                             order_limit_by_split.csv, order_limit_by_graph.csv
                                             order_limit_items_derived.csv (3,800 rows, no publisher text)
                                             detector_warnings.csv (header only)
                                             manual_sanity_sample.md
                                             comparator_conformance.csv, extractor_conformance.csv
                                             run_manifest.json, checksums.sha256
pipecypher/                                REPORT.md, ARTIFACT_IDENTITY.md, BENCHMARK_IDENTITY.md,
                                             REVISION_NOTE.md, evaluator_semantics.md
scripts/pipecypher_files.sha256            expected digests of every fetched PIPE-Cypher file
results/run_manifest.json                  environment, revisions, failures, checksums
evidence/evaluator_evidence.json           28 build-time-verified source citations
scripts/                                   detector, loaders, adapters, runners, fetch, run_all
tests/                                     92 tests (24 detector, 51 conformance,
                                             17 five-resource regression assertions)
external/                                  read-only clones and downloads; never modified
```
