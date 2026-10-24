"""
Ladder stage L2 — dkb = L1 (few_shot) + domain knowledge base.

Adds ONE labeled component to the few-shot stage: the domain rulebook
(pollutant thresholds, value/aggregation rules, temporal rules, location
resolution, synonyms). Imports the previous stage's build() explicitly.
"""
from prompt_builders import _resources
from prompt_builders.few_shot import build as _base_build


def build() -> str:
    base = _base_build()
    return base + f"""

## Pollutant Threshold Rules (MOE Environmental Quality Standards)
{_resources.pollutant_rules()}

## Value and Aggregation Rules
{_resources.value_rules()}

## Temporal Rules
{_resources.time_rules()}

## Location Resolution Rules
{_resources.location_resolution()}

## Synonyms and Aliases
{_resources.synonyms()}

Apply ALL domain knowledge above when generating Cypher.
Pay special attention to:
- Pollutant threshold ranges for semantic category queries
- Exact stored values for season, dayType, timeCategory, and *_level
- Location ambiguity cases listed in the location resolution rules
Output ONLY the Cypher query."""
