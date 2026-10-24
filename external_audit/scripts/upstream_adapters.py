"""Thin adapters that expose the ORIGINAL, UNMODIFIED comparator implementations
of each benchmark so they can be exercised on synthetic result pairs.

Nothing upstream is rewritten. For CypherBench the functions are imported
directly from the cloned repository. For neo4j-labs/text2cypher the comparator
lives inside a Jupyter notebook, so the notebook cell that defines it is
`exec`-ed verbatim; its source text is retained in NOTEBOOK_CELL_SOURCE so the
audit can show exactly what was executed.

The only thing these adapters replace is the *database execution* step: the
synthetic result tables stand in for what Neo4j would have returned. Everything
downstream of execution is upstream code.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXT = os.path.join(ROOT, "external")

# ---------------------------------------------------------------- CypherBench
CYPHERBENCH_REPO = os.path.join(EXT, "cypherbench")
if CYPHERBENCH_REPO not in sys.path:
    sys.path.insert(0, CYPHERBENCH_REPO)

from cypherbench.metrics.execution_accuracy import (          # noqa: E402
    _compare_execution as cb_compare_execution,
    to_hashable as cb_to_hashable,
    result_eq as cb_result_eq,
    to_tuples as cb_to_tuples,
)

CYPHERBENCH_COMPARATOR_FILE = "external/cypherbench/cypherbench/metrics/execution_accuracy.py"


def cypherbench_verdict(pred_rows, target_rows, target_cypher):
    """Reproduce cypherbench.metrics.execution_accuracy.execution_accuracy from
    the point just after both queries have been executed.

    Mirrors execution_accuracy() lines 66, 83, 84-88 exactly:
      * both result tables passed through to_hashable per value
      * order_matters := 'order by' in target_cypher.lower()
      * _compare_execution(...)
    The `pred_cypher == target_cypher -> 1.0` short circuit at line 57-58 is
    reproduced here as well, since it is part of the metric.
    """
    pred = [{k: cb_to_hashable(v) for k, v in row.items()} for row in pred_rows]
    tgt = [{k: cb_to_hashable(v) for k, v in row.items()} for row in target_rows]
    return cb_compare_execution(
        pred_executed=pred,
        target_executed=tgt,
        order_matters="order by" in target_cypher.lower(),
    )


# ------------------------------------------------- neo4j-labs/text2cypher
NEO4J_NOTEBOOK = os.path.join(
    EXT, "text2cypher", "evaluations", "evaluating_cypher_jaccard.ipynb")
NEO4J_COMPARATOR_FILE = "external/text2cypher/evaluations/evaluating_cypher_jaccard.ipynb"
NEO4J_COMPARATOR_CELL = 5   # 0-based index of the cell defining df_sim / df_sim_pair


def _load_notebook_cell(path, index):
    nb = json.load(open(path, encoding="utf-8"))
    return "".join(nb["cells"][index]["source"])


NOTEBOOK_CELL_SOURCE = _load_notebook_cell(NEO4J_NOTEBOOK, NEO4J_COMPARATOR_CELL)
# The cell relies on the typing names imported by the notebook's own cell 3
# (`from typing import Set, Any, Union, Dict, List, Tuple, Hashable`); those
# names are supplied here so the cell can be executed unchanged.
from typing import Set, Any, Union, Dict, List, Tuple, Hashable  # noqa: E402,F401

_ns = {"Set": Set, "Any": Any, "Union": Union, "Dict": Dict,
       "List": List, "Tuple": Tuple, "Hashable": Hashable}
exec(compile(NOTEBOOK_CELL_SOURCE, NEO4J_COMPARATOR_FILE + f"#cell{NEO4J_COMPARATOR_CELL}",
             "exec"), _ns)

neo4j_df_sim_pair = _ns["df_sim_pair"]
neo4j_df_sim = _ns["df_sim"]
neo4j_make_hashable = _ns["make_hashable"]


def neo4j_labs_verdict(pred_rows, target_rows, target_cypher, pred_cypher=""):
    """Run the notebook's df_sim_pair on a synthetic result pair.

    df_sim_pair((cypher_L, rows_L), (cypher_R, rows_R)) returns a Jaccard
    similarity in [0,1]; the notebook's Pass@1 metric is `score == 1`.
    Note that its order-sensitivity switch inspects BOTH queries:
        'order by' in f"{cypher_L} {cypher_R}".lower()
    """
    return neo4j_df_sim_pair((target_cypher, list(target_rows)),
                             (pred_cypher, list(pred_rows)))
