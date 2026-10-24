# External artifact versions

Every external resource the audit touched, with the exact revision analysed and
what could not be obtained. **No external dataset or repository is committed to
this artifact** — see `LICENSE-DATA.txt` and §"Redistribution" below.
`scripts/fetch_external_resources.py` retrieves all of them at the pinned revisions.

Five resources. Retrieval date: **2026-08-19** (Neo4j-Text2Cypher, SpCQL, Mind
the Query, CypherBench) and **2026-08-20** (PIPE-Cypher). Machine-readable: `external_audit/run_manifest.json`, which also
records the OS, Python version and dependency versions of the audit run and the
SHA-256 of every result file it produced.

---

## Neo4j-Text2Cypher

| field | value |
|---|---|
| paper | Ozsoy et al., *Text2Cypher: Bridging Natural Language and Graph Databases*, arXiv:2412.10064 |
| official repository | `https://github.com/neo4j-labs/text2cypher` |
| commit | `9d84a99596018178aaa876253fe5ebd29d69405c` |
| dataset source | `https://huggingface.co/datasets/neo4j/text2cypher-2024v1` |
| dataset revision | `d9f15541ab2f99a0f54797a0109b50663554f512` |
| successor checked | `neo4j/text2cypher-2025v1` @ `d88b8a7d477c8c1809218f6c566bd31f1ad1e504` |
| licence | repository **CC0 1.0** (`LICENSE`); dataset card **apache-2.0** |
| analysed | ORDER BY / LIMIT structural scan of all **44,387** reference queries; the Jaro-Winkler/Jaccard comparator in the repository's notebook, audited under its own name |
| unavailable | **no evaluation code for the benchmark.** The dataset card links none, and the paper's reported metrics are Google-BLEU and Exact Match — the published metric for this benchmark is not execution-based |

**Do not conflate the two.** `neo4j-labs/text2cypher` holds generation notebooks
and raw synthetic CSVs; it does **not** contain the Neo4j-Text2Cypher (2024)
benchmark, which is the HuggingFace dataset. The repository's only evaluation
code is a tutorial notebook applied to a 27-item hand-written movie set. Both
are audited, under separate names.

**Open disagreement.** The scanner finds **99.45 %** of governed ORDER BY + LIMIT
items lacking an explicit tiebreak, against a draft figure of ~95.6 %. Nine
alternative framings were tried and all land between 99.1 % and 99.8 %.
Unresolved; see `external_audit/reproduction_notes.md`. No generalised claim is
made from this benchmark.

## SpCQL

| field | value |
|---|---|
| paper | Guo et al., *SpCQL: A Semantic Parsing Dataset for Converting Natural Language into Cypher*, CIKM 2022, pp. 3973–3977 |
| official repository | `https://github.com/Guoaibo/Text-to-CQL` |
| commit | `302267dd604ae7a505e5d548bdeda01ba49c4734` |
| dataset source | `dataset.zip` in that repository |
| licence | **none stated.** No `LICENSE` file; the repository tracks exactly two files, `README.md` and `dataset.zip` |
| analysed | structural scan of all **10,008** reference queries — **1,094** governed ORDER BY + LIMIT pairs, **1,082** without an explicit tiebreak (**98.90 %**) |
| unavailable | **the Neo4j database** (`NOT_RETRIEVED`; distributed only through a Baidu Pan share requiring an account) and **all evaluation code** (`NOT_AVAILABLE`) |

Under default copyright, absence of a licence means no redistribution right.
Only the commit hash, the upstream Baidu Pan URL and our derived counts are
carried here.

**SpCQL is the detector's control.** Its 98.9031 % reproduces the draft figure
to four significant figures — an independent implementation landing on the same
number for one benchmark while disagreeing on another is the strongest
available evidence that the scanner itself is sound.

## Mind the Query

| field | value |
|---|---|
| paper | *Mind the Query*, EMNLP 2025 Industry Track, ACL Anthology `2025.emnlp-industry.133`, p. 1897 |
| official repository | `https://github.com/endeavorXx/Mind-the-Query` |
| commit | `ec4054a1b7df7e6310efa95c56bb6e7cebc4d161` |
| licence | **Apache-2.0** (`LICENSE` in repository) |
| provenance | **ARTIFACT_VERIFIED** — the URL is footnote 1 on page 1 of the published paper, attached to "We have released our benchmark dataset and code"; the repository's item count (27,529 across `Automated_Validated_Datasets/*/*_all_passed.json`) matches the abstract exactly |
| analysed | structural scan of all **27,529** automated-validated items — **266** governed pairs, **266** without an explicit tiebreak (**100.00 %**), stable across every file set (manual 6,083; all JSON 67,224) and across the repository's entire history |
| unavailable | **evaluation code** (`NOT_AVAILABLE`). The artifact holds generation, validation and consolidation code only; the paper defines the metric as "identical results" without further specification, so every comparison semantic is `UNKNOWN`, not absent |

The dataset contains third-party personal data — roughly 350 email addresses in
the `pole` and `er` synthetic graphs. A further reason not to redistribute it.

## CypherBench

| field | value |
|---|---|
| paper | Feng et al., *CypherBench: Towards Precise Retrieval over Full-scale Modern Knowledge Graphs in the LLM Era*, arXiv:2412.18702 |
| official repository | `https://github.com/megagonlabs/cypherbench` |
| commit | `94605181d12d9bc837f737a37b9d46471c2f3eff` |
| dataset source | `https://huggingface.co/datasets/megagonlabs/cypherbench` |
| dataset revision | `efdfde14c04fe174b4960544c1b1001530e2a178` |
| container image | `megagonlabs/neo4j-with-loader:2.4` |
| licence | **Apache-2.0** (repository `LICENSE` and dataset card) |
| analysed | structural scan of all **10,882** items (**429** governed pairs, **429** single-sort-key, 100.00 %); evaluator source audit; comparator and extractor conformance using the upstream implementations; **execution validation** on three deployed graphs |
| unavailable | the full 11-graph deployment (`NOT_ATTEMPTED`; upstream asks for 64 GB RAM and 7 containers) |

Execution validation covered `nba`, `flight_accident` and `terrorist_attack` —
**57 of the 429** ORDER BY + LIMIT items. **12** are tied at the LIMIT boundary,
and those 12 are exactly the items the unmodified upstream evaluator scores
`0.0` on a semantically correct variant. The remaining **45** score 1.0 on every
variant. All 57 stored `answer_json` values reproduced byte-for-byte against
freshly loaded databases, so the zeros are a comparison property, not data
drift.

## PIPE-Cypher

| field | value |
|---|---|
| paper | Ranganath and Raghavendra, *PIPE-Cypher: Automatic Enterprise Benchmark Generation for Text-to-Cypher Systems*, **arXiv:2606.08481 v1** (published 2026-06-07; no later version) |
| official repository | `https://github.com/suraj-ranganath/PIPE-Cypher` |
| commit | `0f127208746eb1035d95803348cc5cde36d47d7e` (`main`, 2026-06-08) |
| tags / releases | **none** — the pin is a branch commit |
| other branches | `develop` `c2bdb71781a4bfa64604385d2ec2e078e209d103`; `anonymous-acl-submission` `bd8ba76ffa08ab507cc6d594589f5c5155d1efef` |
| dataset source | `https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks` |
| **dataset revision** | **`a9ecdf6bed7e965b113b30b8b926cb46f2bac507`** (`refs/heads/main`; the dataset has no tags, so every file is fetched by immutable commit, never by the mutable branch) |
| main benchmark | `finbench_snb_full_qwen9b` — **3,000 items** (FinBench 2,000, SNB 1,000; 2,408 / 296 / 296 train/dev/test) |
| secondary export | `icij_offshoreleaks_target100` — **800 items** (640 / 80 / 80), the third-graph enterprise-onboarding benchmark |
| licence | **Recorded exactly as the sources state it.** The dataset card declares `license: mit`. The repository's `pyproject.toml` declares `license = {text = "MIT"}`, but **no `LICENSE` file is present at the audited commit**, so the repository carries a licence *declaration* rather than a licence *text*. Nothing here is redistributed in any case — see §"Redistribution" |
| provenance | **ARTIFACT_VERIFIED** — see below |
| analysed | structural scan of all **3,000** main-export reference queries (**375** governed ORDER BY + LIMIT pairs, **375** single-sort-key, **100.00 %**), plus the 800-item ICIJ export and the 3,800-item combined release reported separately; comparator conformance (16 cases) and extractor conformance (14 cases) against the released `answer_set_scores` and `clean_predicted_cypher`, both called unmodified |
| unavailable | **the graph snapshots.** No frozen author-published database exists; FinBench is regenerated by the datagen script, the LDBC source clones carry no commit pin, and the ICIJ CSV URL resolves to `full-oldb.LATEST.zip`. Execution validation is therefore **PARTIAL** and was **deliberately not attempted** |

**Provenance — why this is the official, author-published artifact.** Five
first-party links, each independently checkable:

1. `docs/reproducing_paper_experiments.md` on `main` at the audited commit names
   the Hugging Face dataset as "the public benchmark exports used in the paper".
2. The frozen paper source, `develop:paper_arxiv/main_arxiv.tex:410`, carries a
   data-availability statement naming the same dataset.
3. The dataset card links back to both the repository and arXiv:2606.08481.
4. The GitHub owner and the Hugging Face namespace are the first author's;
   `CITATION.cff` names both paper authors.
5. **Byte-level.** The six `finbench_snb_full_qwen9b` file digests match the
   evidence manifest committed upstream at
   `develop:experiments/snapshots/20260604_review_remediation/manifest.json`, and
   the paper's export-table caption cites manifest hash `cf274344be2abe7e`, the
   prefix of the export checksum recorded in the release.

`scripts/fetch_external_resources.py` re-verifies every downloaded file twice on every
fetch — against `external_audit/scripts/pipecypher_files.sha256` and against the
publisher's own manifest shipped in the same revision — and aborts on any
mismatch.

**One recorded discrepancy.** The dataset `README.md` differs from its own
publisher manifest by the 41-byte YAML dataset-card header Hugging Face adds. No
data file is affected; recorded rather than resolved silently.

**SUPERSEDED — the earlier PIPE-Cypher row.** A previous revision of this table
recorded PIPE-Cypher as `NOT TESTABLE` with the note *"the benchmark itself: no
NL–Cypher records are released on any branch"*. That conclusion is wrong and is
marked superseded rather than deleted:

> The earlier audit missed the author-published Hugging Face dataset. The
> dataset predates that audit and was linked from the pinned repository's
> reproduction documentation. The corrected audit uses dataset revision
> `a9ecdf6bed7e965b113b30b8b926cb46f2bac507`.

The dataset was created 2026-06-06, ten weeks before that audit ran on
2026-08-20, and the link to it was present at the exact commit the audit pinned.
**No previously published AirCypher number changed**: the static range stays
98.9 %–100 %, and the four other rates are unchanged. Full record:
`external_audit/pipecypher/REVISION_NOTE.md`.

Full detail: `external_audit/pipecypher/REPORT.md`,
`external_audit/pipecypher/ARTIFACT_IDENTITY.md`,
`external_audit/pipecypher/BENCHMARK_IDENTITY.md`.

---

## Structural scan coverage, all benchmarks

| benchmark | items | ORDER BY | LIMIT | governed pairs | single sort key | % |
|---|---:|---:|---:|---:|---:|---:|
| neo4j_text2cypher_2024v1 | 44,387 | 12,685 | 15,191 | 11,684 | 11,620 | 99.4522 |
| spcql | 10,008 | 1,944 | 4,308 | 1,094 | 1,082 | 98.9031 |
| mind_the_query | 27,529 | 997 | 271 | 266 | 266 | 100.0000 |
| cypherbench | 10,882 | 847 | 429 | 429 | 429 | 100.0000 |
| **pipecypher** (main 3,000-item export) | **3,000** | **375** | **1,849** | **375** | **375** | **100.0000** |

Five resources, **98.9 %–100 %**. Source:
`external_audit/order_limit_scan/order_limit_audit.csv`.

PIPE-Cypher's row is the 3,000-item `finbench_snb_full_qwen9b` main export — the
benchmark its paper headlines. Its second released export, the 800-item ICIJ
Offshore Leaks onboarding benchmark, is reported separately rather than folded
into the headline size: 800 items, 100 governed, 100 single-key, 100.0000 %;
combined release 3,800 / 475 / 475 / 100.0000 %. See
`external_audit/pipecypher/order_limit_summary.csv`.

These count a property of the **query text**: the reference query does not by itself pin down
a total order over rows. That is not a claim that ties occur in any database
instance, and not a claim that the query is defective.

## Evaluator availability, all benchmarks

| benchmark | comparator released? | extractor released? |
|---|---|---|
| Neo4j-Text2Cypher (2024) | no (a tutorial notebook exists in the repo, audited separately) | no |
| SpCQL | **no** | no |
| Mind the Query | **no** | no (its fenced-block extractor parses JSON during dataset construction, not Cypher during evaluation) |
| CypherBench | **yes** | **yes** (two lines across two files) |
| PIPE-Cypher | **yes** | **yes** |

**Three of five publish no evaluator at all** — SpCQL, Mind the Query, and the
released Neo4j-Text2Cypher (2024) benchmark — so their comparison semantics are
`UNKNOWN` rather than absent, and no proxy was substituted for any of them. The
neo4j-labs notebook comparator is a **tutorial** implementation in the
generation repository and is audited under that name; it is not that benchmark's
evaluator.

## Redistribution

Nothing above is vendored. Apache-2.0 and CC0 would permit redistribution with
attribution, but pinned revisions plus a fetch script are better evidence than a
copy — a copy proves only what we chose to copy, and diverges silently when
upstream moves. The five clones plus the HuggingFace downloads are
about 5.4 GB, of which the CypherBench graph data alone is 5.0 GB. SpCQL carries
no licence and therefore no redistribution right at all, and PIPE-Cypher's
repository declares MIT without shipping a licence text.

**PIPE-Cypher in particular is fetched, never vendored.** Its per-item
classifications are published in
`external_audit/pipecypher/order_limit_items_derived.csv` under the publisher's
own stable ids, carrying the detector's output and **no `question`, `cypher`,
`normalized_cypher` or any other publisher text field**. The shared table
`external_audit/order_limit_scan/order_limit_items_derived.csv` applies that
same derived-only policy to all five resources. Anyone
who fetches the release at the pinned revision can regenerate the full table,
and the full text of the sanity sample, from the released scripts.

What this repository does contain is **our own derived outputs**: per-item
classifications, conformance verdicts, execution-validation results, and the
evidence file quoting short cited line ranges of upstream source with
repository, commit and line numbers, verified at build time by
`external_audit/scripts/build_evaluator_audit.py`.
