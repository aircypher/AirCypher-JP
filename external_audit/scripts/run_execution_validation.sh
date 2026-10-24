#!/usr/bin/env bash
# Phase 5: deploy three small CypherBench graphs and run the upstream evaluator
# against tie-broken but semantically correct candidate queries.
# Requires Docker and ~10 GB free disk. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
IMG=megagonlabs/neo4j-with-loader:2.4
docker pull -q "$IMG"

declare -A PORTS=( [nba]=15095 [flight_accident]=15096 [terrorist_attack]=15097 )

for g in "${!PORTS[@]}"; do
  name="aircypher-audit-cypherbench-$g"
  if ! docker ps --format '{{.Names}}' | grep -qx "$name"; then
    docker rm -f "$name" >/dev/null 2>&1 || true
    docker run -d --name "$name" -p "${PORTS[$g]}:7687" \
      -v "$(pwd)/external/hf_cypherbench/graphs/simplekg/${g}_simplekg.json:/init/graph.json:ro" \
      -e NEO4J_AUTH="neo4j/cypherbench" \
      -e NEO4J_PLUGINS='["apoc", "graph-data-science"]' "$IMG" >/dev/null
    echo "started $name on ${PORTS[$g]}"
  fi
done

echo "waiting for the graphs to finish loading (counts must stop changing)..."
python3 - <<'PY'
import sys, time
sys.path.insert(0, 'external/cypherbench')
from cypherbench.neo4j_connector import Neo4jConnector
targets = {'nba': 15095, 'flight_accident': 15096, 'terrorist_attack': 15097}
seen = {}
for _ in range(240):
    for g, p in list(targets.items()):
        try:
            c = Neo4jConnector(name=g, host='localhost', port=p,
                               username='neo4j', password='cypherbench')
            cur = (c.run_query("MATCH (n) RETURN count(n) AS n")[0]['n'],
                   c.run_query("MATCH ()-[r]->() RETURN count(r) AS n")[0]['n'])
            if cur[0] > 0 and seen.get(g) == cur:
                print(f"  {g}: nodes={cur[0]} rels={cur[1]}"); del targets[g]; continue
            seen[g] = cur
        except Exception:
            pass
    if not targets:
        break
    time.sleep(15)
assert not targets, f"graphs never stabilised: {list(targets)}"
PY

for g in nba flight_accident terrorist_attack; do
  python3 scripts/run_execution_validation.py --graph "$g" --port "${PORTS[$g]}" \
    --out-suffix "_$g" --splits test train
done
python3 scripts/merge_execution_validation.py
echo "See results/execution_validation_summary.md"
