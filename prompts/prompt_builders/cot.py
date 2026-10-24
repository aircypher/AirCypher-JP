"""
Ladder stage L3 — cot = L2 (dkb) + chain-of-thought reasoning protocol.

The top of the ladder. Adds ONE labeled component to the dkb stage: an explicit
step-by-step reasoning scaffold, with an output format that ends in a
`Cypher:` label followed by the query (which cypher_extractor handles). Imports
the previous stage's build() explicitly.

This is the stage that fixes the v2 duplication bug: in v2, `dkb_cot` was
byte-identical to `chain_of_thought`. Here there is exactly one CoT stage, and
the ladder-distinctness assertion (prompt_builders.ladder) guarantees it differs
from every other stage.
"""
from prompt_builders.dkb import build as _base_build

_COT_SUFFIX = """

## Reasoning Protocol
Before writing the Cypher query, reason explicitly:

Step 1 - INTENT: What entity, metric, or comparison does the question ask for?
Step 2 - NODES: Which node labels are needed (Station, Location, ObservationTime, ObservedPollutant)?
Step 3 - FILTERS: What WHERE conditions apply — location, time, pollutant, threshold, level?
Step 4 - AGGREGATION: Is avg/count/max/min needed? Any grouping implied by the RETURN?
Step 5 - ORDER/LIMIT: Does the question ask for a ranking or top-k (needs ORDER BY / LIMIT)?
Step 6 - OUTPUT: What should be returned — single value, ranked list, grouped table?

Format your response EXACTLY as:
Step 1: [intent]
Step 2: [nodes]
Step 3: [filters]
Step 4: [aggregation]
Step 5: [order/limit]
Step 6: [output]
Cypher:
[your Cypher query here]

Do not add any text after the Cypher query."""


def build() -> str:
    return _base_build() + _COT_SUFFIX
