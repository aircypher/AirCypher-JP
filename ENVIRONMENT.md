# Environment

## Level A runs on a normal CPU machine

**No GPU is required to reproduce any reported score.** Every result the paper
reports is recomputed from frozen model predictions and frozen reference
results, both of which are in this artifact. The GPUs listed further down were
used to *produce* the model outputs in the first place; that is Level C, it is
optional, and it is not needed to check a single number.

| Level A requirement | value |
|---|---|
| Python | 3.10 or newer (3.12.11 used for the released run) |
| operating system | any; developed and run on Linux, no platform-specific code |
| RAM | about 4 GB is comfortable; peak use stays under about 2 GB |
| free disk beyond the extracted artifact | about 1.5 GB |
| network | none |
| GPU | none |
| database | none |
| model API | none |
| expected runtime | about 6-12 minutes |

The one step that takes real time is the extractor provenance replay, which
re-extracts a query from each of 57,528 stored raw model outputs. No step loads
all predictions into memory at once.

## Python dependencies

`environment/requirements.txt` is the compatible set; every Level A step runs
with these alone. `environment/requirements-lock.txt` pins the exact versions
the released analysis ran under.

| package | version used | needed for |
|---|---|---|
| numpy | 1.26.4 | paired bootstrap |
| scipy | 1.12.0 | exact McNemar (binomial test) |
| pandas | 2.2.2 | metric aggregation; the reliability cross-check |
| matplotlib | 3.9.2 | figures only — `--skip-figures` drops the dependency |
| pyyaml | 6.0.2 | reading the schema and domain resources |
| irrCAC | 0.4.4 | optional independent cross-check of Fleiss kappa and Gwet AC1; without it the reliability script still runs and records that it could not cross-check |
| pytest | 8.4.2 | the offline external-audit regression suite |

Level B additionally needs `git`, `huggingface_hub` 0.36.2, `datasets` 3.6.0
and `pyarrow` 20.0.0; the live CypherBench execution step needs Docker.

`environment/system_reference.txt` records the exact interpreter, OS, glibc and
package versions of the machine the released analysis ran on.

## Version note

The released analysis ran under scipy 1.12.0. That is what
`requirements-lock.txt` pins and what every released number was computed with.
The exact McNemar test used is the two-sided binomial test on discordant pairs,
which is stable across scipy versions; the paired bootstrap uses numpy's
`default_rng` with a fixed seed, whose stream is stable for a given numpy major
version. If you install a newer numpy and see a bootstrap interval move in the
third decimal place, that is the generator, not the data — the point estimates,
the discordant counts and the exact p-values are unaffected.

## Original inference hardware — Level C only

The model outputs stored in `predictions/` were produced on:

| | |
|---|---|
| open-weight models | served locally through Ollama on NVIDIA GPUs, one 48 GB device per model for most cells |
| context window | 131,072 tokens, with a documented VRAM-driven override to 16,384 for `llama31_70b`, `phi3_mini` and `deepseek_coder_v2`; the largest real request in the pipeline measures about 7,718 tokens, so neither value is ever the binding constraint |
| closed model | Anthropic API, model identifier `claude-sonnet-5`, no sampling parameters passed |
| graph | Neo4j, single instance, 120 s server-side query timeout |

The full reasoning behind each per-model setting, including the measured GPU
offload behaviour that motivated the context overrides, is preserved verbatim
in the comments of `evaluation/config.py`.

## Neo4j

Neo4j is relevant only where a predicted query is executed. That happened once,
when the predictions were produced, and once more for the CypherBench execution
validation, which uses the upstream `megagonlabs/neo4j-with-loader:2.4` image
rather than this project's database. **No Neo4j deployment is needed for Level
A or for the offline part of Level B.**
