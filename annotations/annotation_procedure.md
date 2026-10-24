# Reconstructed AirCypher annotation procedure

> This document reconstructs the procedure from the annotation application and
> its configuration, as inspected by the authors, and from the released judgment
> records; no standalone protocol document was retained. The application itself
> is not part of this release, because no reported result depends on it.

The former `annotation_protocol.md` described a different annotation task and
has been removed. It is not evidence about the AirCypher review.

## What is directly established

The released judgment records use exactly three verdicts: `CORRECT`,
`INCORRECT`, and `UNCERTAIN`. The ordinary `verdict` task declares these labels
in the application configuration and renders “Correct”,
“Incorrect”, and “Uncertain” buttons. A “Skip” control records no verdict. The
records include an optional free-text note; the application also supported an
optional paraphrase field, but no paraphrases are present in this export.

For an ordinary verdict item, the application renders the natural-language
question, reference Cypher query, and the reference query's precomputed result
(or an error/zero-row indication). The separate Query
Console could execute read-only Cypher when graph credentials were configured.
The production configuration is absent, so
console availability during this round cannot be established.

The assignment pattern is reconstructable from `human_judgements.csv`: every
one of 799 test items has one judgment from each of seven pseudonymous annotators
(5,593 total); every one of 3,201 train/dev items has one judgment. Train/dev
workloads are distributed across all seven annotators (457 each for six of them
and 459 for `ANN-JCE79A`).

The ordinary view does not render predictions from the twelve-model experiment.
It can optionally render a separately configured LLM-jury panel. Because the
deployment YAML was not retained, the artifact cannot prove whether that panel
was configured or hidden. The app isolates annotator progress; peer labels are
shown only in the distinct adjudication task and only to an administrator.
This supports independent ordinary
labeling as application behavior, but is not a retained deployment audit.

## Adjudication evidence

`adjudication_test_split.csv` contains 111 non-unanimous test items and records
per-annotator verdicts, majority counts, an adjudicator verdict, resolution
bucket, final decision, and reason. `adjudication_train_dev.csv` contains the 42
train/dev items initially labelled `INCORRECT` or `UNCERTAIN`, with an
adjudicated verdict, root cause, and correction flag.

The retained records do **not** establish an independently blind second review.
The former metadata asserted one, but no second-review labels, instructions,
timestamps, or logs were retained. Likewise, no complete log proves that every
disputed item was re-executed during adjudication. Manuscript wording must be
limited to what these records show.

## Unknown or not retained

No authoritative retained evidence establishes formal AirCypher training or
calibration; AirCypher-specific written examples or verdict definitions beyond
the UI; a formal abstention instruction; the production YAML/screenshots/dates;
whether the jury panel or Query Console was enabled; the identity, independence,
or blinding of a second reviewer; a complete adjudication execution log; or an
AirCypher UI rendering incident. The application's README describes a historical
stale-cache failure, but no event log ties it to these judgments.

## Provenance

The application and records first enter the available research Git history in
commit `9aaec26` (2026-08-20); earlier annotation commits are unavailable. The
evidence is the application source at that commit (kept by the authors, not
released), `human_judgements.csv`, both adjudication CSVs, and
`annotators.json`. The commit identifies the available snapshot; it does
not prove this was the exact production checkout.
