"""
Ladder stage L1 — few_shot = L0 (schema_grounded) + curated exemplars.

Adds ONE labeled component to the baseline: a block of worked NL->Cypher
examples. It imports the previous stage's build() explicitly so the additive
nesting is intentional and visible, never accidental (contrast v2, where the
nesting was hidden and two "configs" ended up byte-identical).
"""
from prompt_builders import _resources
from prompt_builders.schema_grounded import build as _base_build


def build() -> str:
    base = _base_build()
    examples = _resources.few_shot_examples_block()
    return base + f"""

## Worked Examples (NL question -> Cypher)
Study these before answering.

{examples}

Now generate the Cypher for the question below.
Output ONLY the Cypher query."""
