"""
naive_few_shot.py — naive/standard few-shot baseline (NOT part of the
cumulative CONFIG_LADDER; see PAPER_METHODS.md §8 for the full literature
justification and citations behind every choice below).

Spec (fixed by design, not tunable per-run):
  - Minimal schema only (bare node labels/properties + relationship
    types/directions) -- no join-pattern guidance, no query policy, no
    stored categorical value enumeration, no validity filters. A fully
    schema-free baseline would fail for reasons unrelated to few-shot
    prompting itself (the model can't name identifiers it's never seen),
    so this is not a strawman -- following the text-to-SQL few-shot
    tradition (Rajkumar et al., 2022), not the schema-free general-ICL
    tradition (Brown et al., 2020).
  - K = 6 FIXED, hand-picked-once exemplars, identical for every test
    question. No similarity/retrieval-based selection -- that would be a
    distinct sophistication (studied in DAIL-SQL, Gao et al., 2023), not a
    naive baseline.
  - Bare `Question:` / `Cypher:` pairs, no per-example schema repetition
    (Gao et al., 2023 found this more token-efficient and effective than
    repeating the schema per example).
"""
from prompt_builders import _resources

# Fixed, hand-picked-once, covering diverse query shapes: temporal
# aggregation, null/missing-value lookup, categorical+temporal filter,
# top-k ranking, cross-entity comparison, plain multi-hop lookup.
_EXAMPLES = """\
Question: What is the average PM2.5 in Aizuwakamatsu in November 2024?
Cypher:
MATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime),
      (t)-[:AT_LOCATION]->(l:Location)
WHERE l.city_en = 'Aizuwakamatsu'
  AND t.year = 2024
  AND t.month = 11
  AND p.pm25 IS NOT NULL
  AND p.pm25 >= 0
RETURN avg(p.pm25) AS avg_pm25

Question: Show all missing PM2.5 observations for station 45206080 in January 2018.
Cypher:
MATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime),
      (p)-[:RECORDED_BY]->(s:Station)
WHERE s.sid = '45206080'
  AND t.year = 2018
  AND t.month = 1
  AND p.pm25 IS NULL
RETURN t.obsdate, s.sid, p.pm25
ORDER BY t.obsdate

Question: Which stations recorded unhealthy PM2.5 during winter evenings?
Cypher:
MATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime),
      (p)-[:RECORDED_BY]->(s:Station)
WHERE p.pm25 IS NOT NULL
  AND p.pm25 >= 51
  AND p.pm25 <= 70
  AND t.season = 'Winter'
  AND t.timeCategory = 'Evening'
RETURN DISTINCT s.sid, s.stationname_en
ORDER BY s.sid

Question: Find the top 10 highest PM2.5 records in Fukushima Prefecture.
Cypher:
MATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime),
      (p)-[:RECORDED_BY]->(s:Station),
      (t)-[:AT_LOCATION]->(l:Location)
WHERE l.prefecture_en = 'Fukushima'
  AND p.pm25 IS NOT NULL
  AND p.pm25 >= 0
RETURN s.sid, s.stationname_en, l.city_en, t.obsdate, p.pm25
ORDER BY p.pm25 DESC
LIMIT 10

Question: How does PM2.5 in Kyoto compare to Nara in 2022?
Cypher:
MATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime),
      (t)-[:AT_LOCATION]->(l:Location)
WHERE l.city_en IN ['Kyoto', 'Nara']
  AND t.year = 2022
  AND p.pm25 IS NOT NULL
  AND p.pm25 >= 0
RETURN l.city_en AS city, avg(p.pm25) AS avg_pm25
ORDER BY avg_pm25 DESC

Question: Which cities in Kanagawa have monitoring stations?
Cypher:
MATCH (s:Station)-[:LOCATED_AT]->(l:Location)
WHERE l.prefecture_en = 'Kanagawa'
RETURN DISTINCT l.city_en AS city
ORDER BY city"""


def build() -> str:
    return f"""You are an expert Neo4j Cypher query generator for a Japanese air quality knowledge graph.

## Graph Schema
{_resources.minimal_schema()}

## Examples

{_EXAMPLES}

Now generate the Cypher for the question below.
Output ONLY the Cypher query."""
