# JAPAQ-KG Domain Knowledge Base (DKB) — Semantic Resources

## What is the DKB?

The Domain Knowledge Base (DKB) is a modular set of YAML files that encodes
structured domain expertise for the JAPAQ-KG system: a Japan Air Pollution
Knowledge Graph built on Neo4j covering 1,806 monitoring stations and over 110
million hourly observations spanning five pollutants (PM2.5, SO2, NO, SPM, OX).

The DKB serves as the semantic backbone for natural-language-to-Cypher (NL→Cypher)
query generation. An LLM loaded with these files can correctly resolve pollutant
names, apply physically valid filters, enforce read-only query policy, resolve
ambiguous location tokens, and apply MOE-grounded threshold categories — without
hallucinating graph labels, properties, or relationships.

---

## File Listing

### Top-level

| File | Description |
|------|-------------|
| `registry.yaml` | Master manifest listing all DKB components with database-level statistics (node/edge counts, pollutant non-null counts, negative-value sentinel counts). |

### `schema/`

| File | Description |
|------|-------------|
| `schema/schema_contract.yaml` | Authoritative list of all node labels, relationship types, and properties present in the Neo4j graph. |
| `schema/join_paths.yaml` | Canonical Cypher MATCH patterns for all query shapes (full context, pollutant-time, station-location, etc.). |
| `schema/location_resolution.yaml` | Rules for resolving ambiguous user location tokens against `prefecture_en` and `city_en`; includes known ambiguous place names. |

### `domain/`

| File | Description |
|------|-------------|
| `domain/pollutant_rules.yaml` | Per-pollutant threshold definitions (MOE EQS), validity filters, and threshold-policy assignments. |
| `domain/value_rules.yaml` | Sparse-row rules, missing-value patterns, aggregation filters, and post-query diagnostic policy. |
| `domain/time_rules.yaml` | Temporal property list, stored categorical values (dayType, timeCategory, season), and usage rules. |
| `domain/synonyms.yaml` | Term-to-property mapping for all user-facing vocabulary, including threshold-category shorthand expressions. |

### `cypher/`

| File | Description |
|------|-------------|
| `cypher/query_policy.yaml` | Read-only enforcement; allowed labels, relationships, and properties; hard Cypher generation rules. |
| `cypher/templates.yaml` | Parameterised Cypher templates for the most common query patterns. |
| `cypher/examples.yaml` | Annotated NL→Cypher few-shot examples including a location-ambiguity clarification case. |

---

## How Thresholds Were Determined

### MOE Environmental Quality Standards (EQS) — direct citation
Applies to: **PM2.5, SO2, SPM, OX**

Boundaries follow Japan's Ministry of the Environment Environmental Quality
Standards for Air Pollution, published at:
> https://www.env.go.jp/en/air/aq/aq.html

| Pollutant | Unit | Safe | Moderate | Slightly Unhealthy | Unhealthy | Very Unhealthy |
|-----------|------|------|----------|--------------------|-----------|----------------|
| PM2.5 | µg/m³ | 0–15 | 15–35 | 35–70 | 70–150 | >150 |
| SO2 | ppm | 0–0.04 | 0.04–0.10 | 0.10–0.20 | 0.20–0.50 | >0.50 |
| SPM | mg/m³ | 0–0.10 | 0.10–0.20 | 0.20–0.30 | 0.30–0.50 | >0.50 |
| OX | ppm | 0–0.06 | 0.06–0.10 | 0.10–0.15 | 0.15–0.20 | >0.20 |

### MOE EQS proxy — NO via NO2 zone boundaries
Applies to: **NO**

Nitrogen oxide (NO) is not independently regulated by an hourly EQS, but its
atmospheric behaviour tracks closely with NO2. The thresholds for NO use the MOE
NO2 zone boundary framework as a proxy:

| Pollutant | Unit | Safe | Moderate | Slightly Unhealthy | Unhealthy | Very Unhealthy |
|-----------|------|------|----------|--------------------|-----------|----------------|
| NO | ppm | 0–0.04 | 0.04–0.06 | 0.06–0.12 | 0.12–0.20 | >0.20 |

### Research-based / additional pollutants (not present in this graph)
The JAPAQ-KG graph covers exactly five pollutants: PM2.5, SO2, NO, SPM, OX.
Pollutants such as NO2, NOx, NMHC, CH4, THC, and CO are **not stored** as
properties in ObservedPollutant and do not appear in schema_contract.yaml. If a
future version of the graph adds these pollutants, the following research-based
MOE-aligned thresholds are recommended:

| Pollutant | Unit | Safe | Moderate | Slightly Unhealthy | Unhealthy | Very Unhealthy |
|-----------|------|------|----------|--------------------|-----------|----------------|
| NO2 | ppm | 0–0.04 | 0.04–0.06 | 0.06–0.10 | 0.10–0.20 | >0.20 |
| NOx | ppm | 0–0.06 | 0.06–0.10 | 0.10–0.15 | 0.15–0.30 | >0.30 |
| CO | ppm | 0–10 | 10–20 | 20–35 | 35–50 | >50 |
| NMHC | ppm | 0–0.10 | 0.10–0.20 | 0.20–0.40 | 0.40–0.80 | >0.80 |
| CH4 | ppm | 0–2.0 | 2.0–3.0 | 3.0–5.0 | 5.0–10.0 | >10.0 |
| THC | ppm | 0–2.0 | 2.0–3.5 | 3.5–5.0 | 5.0–10.0 | >10.0 |

---

## How to Use the DKB with the Interactive Loader

The DKB was designed for use with JAPAQ-KG's `DKBLoader`. That graph-side
loader is not redistributed in AirCypher; the released prompt builders read
these YAML resources directly.

```python
from dkb_loader import DKBLoader

loader = DKBLoader("/path/to/semantic/registry.yaml")
dkb = loader.load_all()

# Access threshold expressions
pm25_thresholds = dkb["domain"]["pollutant_rules"]["pollutants"]["pm25"]["thresholds"]

# Build system prompt for an LLM
system_prompt = loader.build_system_prompt()
```

The registry (`registry.yaml`) is the entry point. It lists all component files
relative to itself. The loader reads each component in order and merges them into
a single structured context that is injected into an LLM system prompt before
NL→Cypher generation begins.

---

## Citation Guidance for Journal Submission

When referencing the DKB or its threshold values in a manuscript:

**For MOE EQS thresholds (PM2.5, SO2, SPM, OX):**
> Ministry of the Environment, Japan. (2024). *Environmental Quality Standards
> for Air Pollution*. Retrieved from https://www.env.go.jp/en/air/aq/aq.html

**For the NO proxy thresholds:**
> Ministry of the Environment, Japan. (2024). *Environmental Quality Standards
> for Nitrogen Dioxide*. Retrieved from https://www.env.go.jp/en/air/aq/aq.html
> (Applied as a proxy framework for NO categorisation in this work.)

**For the JAPAQ-KG system and DKB design:**
> Cite the JAPAQ-KG dataset descriptor and dataset DOI
> [10.5281/zenodo.21458239](https://doi.org/10.5281/zenodo.21458239). The dataset
> record remains private during peer review; see `../../DATA_AVAILABILITY.md`.

---

*DKB version: pm25_japan_dkb_v2.0_five_pollutant — last audited 2026-06-16*
