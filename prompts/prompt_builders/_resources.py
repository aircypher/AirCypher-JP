"""
_resources.py — load the domain-knowledge-base (DKB) data resources.

These YAML files under data_repository/semantic_resource_specifications are
DATA (schema contract, join paths, exemplars, domain rules) shared with the v2
study. Reading them here is fine — the prohibition is on importing the v2
pipeline code, not on reusing the benchmark's own resource specifications.

Everything is read once and cached so repeated prompt builds are cheap.
"""
from functools import lru_cache

import yaml

from config import DKB_DIR


@lru_cache(maxsize=None)
def _read(rel_path: str) -> str:
    return (DKB_DIR / rel_path).read_text()


def schema_contract() -> str:
    return _read('schema/schema_contract.yaml')


# YAML 1.1 (PyYAML's SafeLoader) resolves the bareword `no` (a real property
# name in this schema -- the nitrogen-oxide pollutant field) to the Python
# boolean False, not the string "no" (YAML 1.2 would only do this for
# true/false). Tried overriding SafeLoader's implicit resolver to drop
# yes/no/on/off from bool resolution; verified empirically that
# add_implicit_resolver APPENDS rather than replaces, so the override had no
# effect (PyYAML still tried the inherited resolver first) -- confirmed via
# a direct test before trusting this fix. Explicit post-parse remapping is
# used instead, since the two words this coercion can produce in YAML 1.1
# are fixed and known (True <- yes/on/true, False <- no/off/false); in this
# schema only `no` occurs as a bareword property, so only False needs
# reversing, but both directions are handled for robustness.
_YAML_1_1_BOOL_BAREWORD = {True: 'yes', False: 'no'}


def _prop_str(p):
    return _YAML_1_1_BOOL_BAREWORD[p] if isinstance(p, bool) else str(p)


@lru_cache(maxsize=None)
def minimal_schema() -> str:
    """Bare node labels/properties + relationship types/directions only —
    no descriptions, no join-pattern guidance, no query policy, no stored
    categorical value enumeration, no validity filters. Used ONLY by the
    naive baseline configs (naive_few_shot, naive_cot), which need just
    enough grounding to name real node/relationship/property identifiers
    (a fully schema-free baseline would fail for reasons unrelated to the
    prompting strategy being tested — see PAPER_METHODS.md §8.2)."""
    data = yaml.safe_load(schema_contract())
    lines = ['node_labels:']
    for label, info in data['node_labels'].items():
        props = ', '.join(_prop_str(p) for p in info.get('properties', []))
        lines.append(f"  {label}: {{{props}}}")
    lines.append('relationships:')
    for rel in data['relationships']:
        lines.append(f"  ({rel['from']})-[:{rel['type']}]->({rel['to']})")
    return '\n'.join(lines)


def join_paths() -> str:
    return _read('schema/join_paths.yaml')


def query_policy() -> str:
    return _read('cypher/query_policy.yaml')


def location_resolution() -> str:
    return _read('schema/location_resolution.yaml')


def pollutant_rules() -> str:
    return _read('domain/pollutant_rules.yaml')


def value_rules() -> str:
    return _read('domain/value_rules.yaml')


def time_rules() -> str:
    return _read('domain/time_rules.yaml')


def synonyms() -> str:
    return _read('domain/synonyms.yaml')


@lru_cache(maxsize=None)
def few_shot_examples_block() -> str:
    """Render the curated NL->Cypher exemplars as a plain-text block."""
    raw = yaml.safe_load(_read('cypher/examples.yaml'))
    lines = []
    for ex in raw.get('examples', []):
        if 'cypher' not in ex:      # skip clarification-only entries
            continue
        lines.append(f"Question: {ex['nl']}")
        lines.append(f"Cypher:\n{ex['cypher'].strip()}")
        lines.append('---')
    return '\n'.join(lines)
