# Reproduction notes — Phase 1 (ORDER BY + LIMIT static audit)

All numbers below come from `scripts/run_order_limit_audit.py` over the artifact
revisions pinned in `results/run_manifest.json`. No LLM was used at any point.
The detector is specified line by line in the module docstring of
`scripts/cypher_order_limit_detector.py` and pinned by 24 unit tests in
`tests/test_order_limit_detector.py`.

## Headline comparison against the existing draft

| benchmark | draft target | reproduced | verdict |
|---|---|---|---|
| Neo4j-Text2Cypher (2024v1) | ~95.6 % | **99.45 %** | **not reproduced — material discrepancy of ~3.9 points** |
| SpCQL | ~98.9 % | **98.90 %** | reproduced |
| Mind the Query | ~99.5 % | **100.00 %** | not reproduced — small discrepancy (0.5 points) |
| CypherBench | (no target in the draft) | 100.00 % | new measurement |

"Reproduced value" = share of reference queries in which an ORDER BY governs a
LIMIT and that ORDER BY names exactly one sort expression.

Raw counts:

| benchmark | items | ORDER BY | LIMIT | ORDER BY governing a LIMIT | of those, single sort key | % |
|---|---:|---:|---:|---:|---:|---:|
| neo4j_text2cypher_2024v1 | 44,387 | 12,685 | 15,191 | 11,684 | 11,620 | 99.4522 |
| spcql | 10,008 | 1,944 | 4,308 | 1,094 | 1,082 | 98.9031 |
| mind_the_query | 27,529 | 997 | 271 | 266 | 266 | 100.0000 |
| cypherbench | 10,882 | 847 | 429 | 429 | 429 | 100.0000 |

## What the detector does and does not claim

"No explicit tiebreak" is a **property of the query text**: the ORDER BY names a
single sort expression, so the reference query does not itself pin down a total
order over rows. It is *not* a claim that ties actually occur in any database
instance, and it is *not* a claim that the query is defective. Whether a missing
secondary sort key ever changes a score is an empirical question about a
particular database, and this study does not answer it.

## Investigation of the Neo4j-Text2Cypher discrepancy

To hit 95.6 % on the 11,684 governed items, 514 of them would have to carry an
explicit secondary sort key. The detector finds 64. Every alternative framing
tried below stays in the 99.1–99.8 % band, so the gap is not a slicing artefact:

| variation tried | result |
|---|---|
| loose definition (ORDER BY and LIMIT anywhere in the query, not necessarily paired) | 11,684 items, 99.4522 % — identical, because in this dataset every co-occurrence is in fact a governed pair |
| deduplicating identical query strings (44,387 → 41,623 distinct) | 10,532 items, 99.4493 % |
| test split only | 1,209 items, 99.5864 % |
| train split only | 10,475 items, 99.4368 % |
| each of the 23 `data_source` subsets separately | 99.19 % – 100.00 %; the lowest is `neo4jLabs_synthetic_gpt4o` at 99.19 % |
| pair sitting in a `RETURN` clause / in a `WITH` clause | 99.55 % / 99.20 % |
| the four raw synthetic CSVs in the neo4j-labs GitHub repo, before the HF release consolidated them | 99.09 % – 99.78 % |
| the successor release `neo4j/text2cypher-2025v1` (40,384 items) | 10,358 governed items, 99.4690 % |

Distribution of sort-key counts over the governed items: 11,620 with one key,
64 with two, none with three. Over *all* ORDER BY queries in the dataset
(governed or not): 12,572 with one key, 111 with two, 2 with three. Under the
loosest rule tried — credit a governed item as having a tiebreak if *any* ORDER
BY anywhere in the query names two or more keys, whether or not that clause is
the one governing the LIMIT — 68 of the 11,684 items qualify, giving 99.42 %.

**Conclusion.** The 95.6 % figure in the draft cannot be reproduced from the
released Neo4j-Text2Cypher data under any parsing or slicing choice tried here.
Either it was computed on a different item set than the released benchmark, or
under a different definition of "tiebreak" than "the ORDER BY names two or more
sort expressions". Until that is resolved, the draft should not carry 95.6 % and
should not generalise from it. The reproducible statement for this benchmark is
99.45 %.

## Investigation of the Mind the Query discrepancy

Measured 266 governed items, all with a single sort key: 100.00 %. Checks run:

- The 27,529-item figure in the paper abstract is matched exactly by
  `Automated_Validated_Datasets/*/*_all_passed.json` (55 files), so the file set
  is the right one.
- `Train_Test_Splits/Automated/**` contains the same 27,529 items and gives the
  same 266 / 100.00 %.
- `Manually_Validated_Datasets/**` (6,083 items) gives 137 governed items, also
  100.00 %.
- Scanning *every* JSON file in the repository (67,224 records, with items
  repeated across the split and consolidated copies) gives 806 governed items,
  also 100.00 %.
- Repository history: the `Automated_Validated_Datasets` tree was written by a
  single commit (`7687f75`, 2025-07-05) and has never been modified since, so
  there is no earlier release of this item set that could give a different value.

The dataset does contain 34 two-key and 3 three-key ORDER BY queries, but none of
them is paired with a LIMIT, so none enters the denominator.

**Conclusion.** 99.5 % is not reproducible; the reproducible figure is 100.00 %.
The discrepancy is small enough to be a rounding or transcription artefact in the
draft, but it should be corrected rather than carried forward.

## Other notes

- **SpCQL item count.** The CIKM 2022 paper describes 10,000 pairs; the released
  `dataset.zip` holds 10,008 (train 7,001 / dev 1,000 / test 2,007). Only 9
  records are exact duplicate query strings. The audit uses all 10,008 and
  reports the split breakdown in `order_limit_audit_variants.csv`; the
  percentage is stable across splits (98.62 % – 98.98 %).
- **Which artifact is "Neo4j-Text2Cypher".** The GitHub repository
  `neo4j-labs/text2cypher` does *not* contain the released benchmark; it holds
  the generation notebooks and the raw synthetic CSVs. The benchmark is the
  HuggingFace dataset `neo4j/text2cypher-2024v1`. Both were audited and both are
  reported above; neither yields 95.6 %.
- **Encoding difference between releases.** `neo4j/text2cypher-2025v1` stores
  reference queries with newlines encoded as the two-character sequence `\n`
  rather than as real newlines. A detector that does not normalise this finds
  *zero* ORDER BY clauses in that release, because the `n` of the literal `\n`
  blocks a word-boundary look-behind before `ORDER`. Step 0 of the detector
  handles it. This is worth stating in the paper as a concrete reproducibility
  hazard: the same scanner gives 99.47 % or 0 % on the same benchmark depending
  on one line of pre-processing.
