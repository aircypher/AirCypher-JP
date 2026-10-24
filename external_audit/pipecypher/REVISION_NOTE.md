# Revision note — the superseded PIPE-Cypher conclusion

**Status of the earlier conclusion: SUPERSEDED.**

> The earlier audit missed the author-published Hugging Face dataset. The
> dataset predates that audit and was linked from the pinned repository's
> reproduction documentation. The corrected audit uses dataset revision
> `a9ecdf6bed7e965b113b30b8b926cb46f2bac507`.

The earlier text is not erased from the repository's history; it is marked
superseded here, in `../REPORT.md`, and in
`../../../external_audit/source_versions.md`, so the correction is auditable
rather than silent.

---

## 1. The old conclusion

The first PIPE-Cypher sub-audit recorded, for the structural
ORDER BY / LIMIT scan:

> **NOT TESTABLE FROM RELEASED ARTIFACT** — no benchmark records are released.

and, in the external artifact-versions table, a PIPE-Cypher row reading
`— | — | — | — | — | NOT TESTABLE`. Its comparator/extractor sub-audit ran
normally and is unaffected.

## 2. Why it was wrong

The reasons the earlier report gave were accurate about the surfaces it looked
at, and wrong about the artifact as a whole.

Accurate: `main`'s code tree really does contain no NL–Cypher records; `develop`
really does hold aggregate summaries and paper sources rather than an export;
and the README really does say that *"paper source, experiment snapshots, and
submission packages are intentionally kept on the research branch rather than on
`main`"*.

Wrong: the README is not the only documentation surface on `main`. On the same
branch, at the same commit the earlier audit pinned, the second paragraph of
`docs/reproducing_paper_experiments.md` reads:

> The public benchmark exports used in the paper are available at
> [suraj-ranganath/PIPE-Cypher-benchmarks](https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks).

The earlier report also stated that "the arXiv page carries no data-availability
statement". The abstract page does not; the paper body does. The frozen paper
source on `develop`, `paper_arxiv/main_arxiv.tex:410`, reads:

> The public code repository is available at …/PIPE-Cypher. The public-proxy
> benchmark exports for FinBench/SNB and ICIJ Offshore Leaks are available at
> …/datasets/suraj-ranganath/PIPE-Cypher-benchmarks.

Two documentation surfaces, both first-party, both present at the audited
revision, were not read.

## 3. Evidence that the dataset existed at the time

| event | date | source |
|---|---|---|
| Hugging Face dataset repository created | 2026-06-06T10:27:00Z | HF dataset API `createdAt` |
| commit `5898dc43…` adds `docs/reproducing_paper_experiments.md` carrying the dataset link | 2026-06-06 | `git log -S` on the pinned clone |
| arXiv v1 published (single version; data-availability statement in the frozen source) | 2026-06-07T06:53:09Z | arXiv API |
| repository `main` HEAD `0f12720…`, the commit the earlier audit pinned and still current | 2026-06-08 | `git log -1 main` |
| Hugging Face dataset last modified | 2026-06-09T11:13:56Z | HF dataset API `lastModified` |
| **earlier AirCypher audit retrieved** | **2026-08-20** | its own report header |
| corrected audit | 2026-08-20 | `run_manifest.json` |

The dataset predates the earlier audit by **more than ten weeks**, and the link
to it was reachable from the exact commit that audit pinned.

## 4. Which explanation the dates support

Four explanations were considered. Only one survives.

| | explanation | supported? |
|---|---|---|
| A | the conclusion was correct then and has merely gone stale through upstream drift | **No.** Nothing was published afterwards: the repository has not been pushed since 2026-06-09 and the dataset has not been modified since. |
| **B** | **the public artifact existed and the earlier audit missed it** | **Yes.** Dataset created 2026-06-06; linked from the pinned commit; audit ran 2026-08-20. |
| C | a new dataset or release appeared after the earlier audit | **No.** The repository still has no tags and no releases, and the dataset's only revision predates the audit. |
| D | the dataset is not actually the paper benchmark | **No.** The six main-export file digests match, byte for byte, the upstream evidence manifest committed at `develop:experiments/snapshots/20260604_review_remediation/manifest.json`, and the paper's export-table caption cites the same manifest hash prefix, `cf274344be2abe7e`. |

## 5. The corrected conclusion

PIPE-Cypher's benchmark **is** publicly released, author-published, and
scannable. Applying the unmodified AirCypher detector to the main 3,000-item
export: **375 governed `ORDER BY` + `LIMIT` references, 375 of them with a
single sort expression, structural exposure 100.0000 %.** Across both released
exports: 475 of 475, also 100.0000 %.

Dataset pin: **`a9ecdf6bed7e965b113b30b8b926cb46f2bac507`**
(`suraj-ranganath/PIPE-Cypher-benchmarks`; `refs/heads/main`, no tags — pinned by
commit, never by the mutable branch).

## 6. Does any previous AirCypher scientific claim change?

**No published AirCypher number changes, and no claim is withdrawn.**

| | before | after |
|---|---|---|
| static structural range | 98.9 %–100 % | **98.9 %–100 %** (unchanged) |
| resources in the static analysis | **4** | **5** |
| Neo4j-Text2Cypher | 99.4522 % | 99.4522 % |
| SpCQL | 98.9031 % | 98.9031 % |
| Mind the Query | 100.0000 % | 100.0000 % |
| CypherBench | 100.0000 % | 100.0000 % |
| PIPE-Cypher | NOT TESTABLE | **100.0000 %** (3,000 items, 375 governed, 375 single-key) |
| CypherBench live execution result | 12 / 57 boundary ties | 12 / 57 (unchanged) |
| comparator conformance verdicts, all benchmarks | as recorded | byte-identical |

The numeric range does **not** change. What changes is the count of resources
behind it, from four to five, and the removal of a `NOT TESTABLE` cell.

Nothing about PIPE-Cypher's own reported model scores is affected: its comparator
is order-insensitive, so the structural exposure measured here does not
propagate through it.
