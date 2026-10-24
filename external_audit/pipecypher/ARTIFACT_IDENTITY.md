# PIPE-Cypher — artifact identity

Audit date: 2026-08-20. All retrievals below were made on that date from
first-party surfaces only. No third-party mirror was used.

## 1. Official code repository

| field | value |
|---|---|
| URL | `https://github.com/suraj-ranganath/PIPE-Cypher` |
| default branch | `main` |
| HEAD (`main`) | `0f127208746eb1035d95803348cc5cde36d47d7e` — 2026-06-08 22:18:01 -0700, *"Update README.md to enhance PIPE-Cypher description"* |
| repo created | 2026-06-01T18:49:30Z |
| last push | 2026-06-09T05:18:01Z |
| other public branches | `develop` = `c2bdb71781a4bfa64604385d2ec2e078e209d103` (2026-06-06 23:42:18 -0700); `anonymous-acl-submission` = `bd8ba76ffa08ab507cc6d594589f5c5155d1efef` (2026-06-07 00:04:26 -0700) |
| tags | **none** (`GET /repos/.../tags` → `[]`) |
| releases | **none** (`GET /repos/.../releases` → `[]`) |
| release assets / Git LFS | none |
| archived / private / fork | no / no / no |
| licence | `pyproject.toml` declares `license = {text = "MIT"}`; **no `LICENSE` file exists at this commit** |
| `CITATION.cff` | version `0.1.0`, `date-released: 2026-06-06`, authors *Ranganath, Suraj* and *Raghavendra, Anish*, `url` → this repository |

The clone fetched by `scripts/fetch_artifacts.sh` into `external/PIPE-Cypher/` reports `git status --porcelain` empty:
nothing upstream was modified.

## 2. Paper

| field | value |
|---|---|
| title | *PIPE-Cypher: Automatic Enterprise Benchmark Generation for Text-to-Cypher Systems* |
| arXiv id | `2606.08481` |
| version | **v1** (`http://arxiv.org/abs/2606.08481v1`) |
| published | 2026-06-07T06:53:09Z (no later version listed) |
| frozen source | `origin/develop:paper_arxiv/` (`main_arxiv.tex`, `main_arxiv.pdf`, 40 table/figure includes) |

## 3. Official benchmark dataset

| field | value |
|---|---|
| URL | `https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks` |
| repo type | dataset, public, not gated, not disabled |
| **pinned revision** | **`a9ecdf6bed7e965b113b30b8b926cb46f2bac507`** (`refs/heads/main`; the only branch, no tags) |
| created | 2026-06-06T10:27:00Z |
| last modified | 2026-06-09T11:13:56.000Z |
| licence (card) | `mit` |
| card tags | `text2cypher`, `cypher`, `property-graphs`, `benchmark`, `arxiv:2606.08481` |
| downloads at retrieval | 47 |
| exports | `finbench_snb_full_qwen9b` (3,000), `icij_offshoreleaks_target100` (800) |

All files were downloaded through
`.../resolve/a9ecdf6bed7e965b113b30b8b926cb46f2bac507/<path>`, i.e. by immutable
commit, not by the mutable `main` snapshot.

## 4. Why this is the official, author-published artifact

Five independent links, each on a first-party surface:

1. **Repository → dataset.** `docs/reproducing_paper_experiments.md:9` on `main`
   at the audited HEAD: *"The public benchmark exports used in the paper are
   available at [suraj-ranganath/PIPE-Cypher-benchmarks](https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks)."*
   Introduced by commit `5898dc434019c50ed1c47ce8ac03e4e488329e82` (2026-06-06),
   present continuously since.
2. **Paper → dataset.** `origin/develop:paper_arxiv/main_arxiv.tex:410`:
   *"The public code repository is available at …/PIPE-Cypher. The public-proxy
   benchmark exports for FinBench/SNB and ICIJ Offshore Leaks are available at
   …/datasets/suraj-ranganath/PIPE-Cypher-benchmarks."*
3. **Dataset → paper and repository.** The HF card names arXiv 2606.08481 and
   the GitHub repository, and carries the `arxiv:2606.08481` tag.
4. **Same author account.** The GitHub owner and the HF namespace are both
   `suraj-ranganath`; `CITATION.cff` names Suraj Ranganath as first author.
5. **Byte-level cross-verification.** The repo-side evidence manifest
   `origin/develop:experiments/snapshots/20260604_review_remediation/manifest.json`
   records SHA-256 and byte sizes for the six FinBench/SNB export files. Every
   one matches the file downloaded from Hugging Face at the pinned revision
   (see §5). The paper's own export table caption
   (`origin/develop:paper_arxiv/tables_benchmark_export.tex`) cites manifest hash
   `cf274344be2abe7e`, which is the 16-character prefix of the export checksum
   `cf274344be2abe7e4bb15ed9b838044edcb954c3d0f38e25a930b402ee9c12f8` recorded in
   both the HF manifest and the export's own `manifest.json`.

## 5. Downloaded-file checksums (verified)

Verified against `PIPE_CYPHER_HF_MANIFEST.json` published in the same dataset
revision. Local paths are relative to `external/hf_pipecypher-benchmarks/`. They are re-verified on every fetch by `scripts/fetch_artifacts.sh` against `scripts/pipecypher_files.sha256`, which fails loudly on any mismatch.

| file | bytes | sha256 | manifest match | repo-side (`develop`) match |
|---|---:|---|---|---|
| `finbench_snb_full_qwen9b/all.jsonl` | 6,195,993 | `2d745a970b3c2f8d647fff75e7144fcad5ad60d01c0df5e4795363d8490ac0cf` | OK | OK |
| `finbench_snb_full_qwen9b/train.jsonl` | 4,976,723 | `6e3958d87ea544495d025841d05b0e34795361336b7fab1f59bfc6caea80883c` | OK | OK |
| `finbench_snb_full_qwen9b/dev.jsonl` | 610,524 | `89a8973e5918f4c8a9a654675c6382dcbf8f25401f4272ea6b317a66fc3b6a9a` | OK | OK |
| `finbench_snb_full_qwen9b/test.jsonl` | 608,746 | `46ee19ef069ece7dd287a7eb2f06781ecd6711f6a2f5afb437d37a3494407f61` | OK | OK |
| `finbench_snb_full_qwen9b/stats.json` | 2,555 | `35e35eb27a902662f4c1421a5466a2a71ab7a7f257e52ddb313e2a2b45ff0dc6` | OK | OK |
| `finbench_snb_full_qwen9b/manifest.json` | 1,084 | `e87a9f6da4e56c3e397d5f97fd056aa350bda1ad4316ea1a4edaac28d4dd1285` | OK | OK |
| `icij_offshoreleaks_target100/all.jsonl` | 2,224,999 | `cb51a61f7dbe9c9512e0298bf36b826cf4a59b9182c26cf0c3c7b6a1f6cb9cb0` | OK | not present in repo |
| `icij_offshoreleaks_target100/train.jsonl` | 1,780,304 | `f2b8622874fb71fca9cd883bbb09dbd84bb21f9c5da8fd69d75e6a11c415d0ac` | OK | not present in repo |
| `icij_offshoreleaks_target100/dev.jsonl` | 223,318 | `bb2a516e74235ad8e1b40b61f659e66cc4c31323e23452560b6bca68023d60b2` | OK | not present in repo |
| `icij_offshoreleaks_target100/test.jsonl` | 221,377 | `da3a29558c2f6805c0ca47ea5010a47dc613c22b61e9b5168360501f50343abd` | OK | not present in repo |
| `icij_offshoreleaks_target100/stats.json` | 1,546 | `bf11da486241b2c4cae9a89764e49464c5dd16cfcc69887c06309e82d587e1f8` | OK | not present in repo |
| `icij_offshoreleaks_target100/manifest.json` | 633 | `bc373f7766a5201ad2087beaf0ba3abdf1be71c982c15b17d9a52635fc5d650d` | OK | not present in repo |

### One recorded discrepancy

`README.md` is the only file whose hash differs from the publisher manifest:
manifest says 1,710 bytes / `f035e35d…`, the served file is 1,751 bytes /
`30baf140…`. The served copy is the same text with a 41-byte YAML front-matter
block (`license`, `task_categories`, `language`, `pretty_name`, `tags`) added —
the dataset-card header Hugging Face requires. **No benchmark data file is
affected.** Reported here rather than resolved silently.

## 6. Is the benchmark author-published, and does it correspond to the paper?

**Author-published: yes.** Same account as the repository and the first author,
linked from both the repository at HEAD and the frozen paper source.

**Corresponds to the paper experiments: yes for the FinBench/SNB export**, by
byte-identical checksums to the repository's own review-remediation evidence
manifest and by the manifest-hash prefix printed in the paper's export table.

**For the ICIJ export: yes, by content rather than by checksum.** Its file
hashes appear only in the HF manifest, but its `stats.json` reproduces the
repository snapshot `origin/develop:experiments/snapshots/20260602_icij_target100_schema_templates_v3/onboarding_summary.json`
exactly — 800 accepted, 100 per category across all eight categories, 500 easy /
300 medium, all six gates at 1.000 — and its `manifest.json` names that same run
directory (`artifacts/runs/20260602_192926_20260602_icij_target100_schema_templates_v3`)
as its source. That is the run the paper reports as the third-graph onboarding
experiment.
