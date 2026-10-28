# Data availability

## JAPAQ-KG

AirCypher is evaluated over JAPAQ-KG, a separately developed Japanese
air-quality knowledge graph. The construction, curation, schema design and
technical validation of JAPAQ-KG are reported separately in a data descriptor
currently under peer review.

A persistent DOI has been reserved for the JAPAQ-KG dataset:
[10.5281/zenodo.21458239](https://doi.org/10.5281/zenodo.21458239). The dataset
record is private during peer review and is not publicly released at the time
of this artifact version.
Consequently, JAPAQ-KG itself is not redistributed with AirCypher.
Its private-view URL is not exposed by this artifact.

**Status recorded in provenance:**
`JAPAQ_PUBLIC_DOI_STATUS = RESERVED_PRIVATE_PEER_REVIEW`. Only the persistent
DOI is given here; no secret or tokenized preview URL is included. Current access
information for JAPAQ-KG is kept up to date in the AirCypher repository,
https://github.com/arjunpogaku/AirCypher-JP.

The AirCypher artifact and the JAPAQ-KG dataset are **distinct scholarly
objects with distinct identifiers.** AirCypher uses DOI
`10.5281/zenodo.22033779`; JAPAQ-KG uses DOI
`10.5281/zenodo.21458239`. Neither substitutes for the other.

## What this means for reproduction

Nothing in Level A depends on access to JAPAQ-KG or on re-executing the
reference queries. Level A recomputes reported aggregate statistics and audit
quantities from frozen model outputs and released item-level evaluation
records; it does not regenerate graph execution or comparator verdicts. The artifact also
contains a per-item manifest of reference-result row counts and digests, plus a
50-item sample, while the complete reference-result cache is not redistributed.

| artifact | size | in this release | needed for |
|---|---|---|---|
| the 4,000-item benchmark, splits, corrections | ~3 MB | **yes** | Level A |
| all 57,528 stored model predictions with raw output | ~100 MB | **yes** | Level A |
| per-item reference-result manifest: 4,000 row counts and digests | ~300 KB | **yes** | Level A, and verifying a regenerated cache |
| a 50-item sample of the reference result cache | ~45 KB | **yes** | inspection |
| the full reference result cache | 513.5 MiB | no | regenerating reference results |
| the JAPAQ-KG graph | 220.7 M nodes, 110 M+ hourly observations | no | re-executing any query |

The graph schema, join paths and domain rules that the prompts actually
consume **are** included, in `benchmark/schema/`.
That is what a reader needs to understand what the queries mean.

`reference_results/verify_reference_cache.py` checks a regenerated cache
against the released manifest item by item, so anyone who later obtains the
graph can confirm they have reconstructed the same reference results without
this artifact having to carry half a gigabyte of derived data.

## Underlying measurements

The air-quality measurements behind JAPAQ-KG are third-party government data.
They appear in this artifact only in derived, aggregated form — as reference
query result digests and as row counts — never as a redistributed measurement
series. Their original terms govern the source measurements; see
`LICENSE-DATA.txt` and `THIRD_PARTY_NOTICES.md`.

## External benchmarks

No upstream text-to-Cypher dataset or repository is redistributed here. Each is
pinned by commit or dataset revision and fetched from its original public
location; see `THIRD_PARTY_NOTICES.md` and
`external_audit/source_versions.csv`.

## Human annotations

The 8,794 human judgements are released **de-identified**. Each of the seven
annotators appears only under an assigned pseudonymous ID of the form
`ANN-XXXXXX` (listed in `annotations/annotators.json`); the adjudicator appears
as `adjudicator`. No annotator name, institutional identifier, credential or
contact detail is in this artifact. The mapping from IDs to people is held only
by the authors and is not part of any release. The review copy (internal build 1.0.0) used the role codes
`annotator_1` … `annotator_7` for the same seven people; no verdict changed.
