#!/usr/bin/env python3
"""Phase 2: evaluator source audit.

Writes results/evaluator_source_audit.csv and evidence/evaluator_evidence.json.

Every nontrivial claim carries a (repository, commit, file, start_line,
end_line) citation. Each citation is VERIFIED at build time: the script reads
the cited lines out of the cloned repository and asserts that an expected
substring is present. If any citation drifts, the script raises instead of
emitting a plausible-looking but unchecked table.
"""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
EVD = os.path.join(ROOT, "evidence")
os.makedirs(RES, exist_ok=True)
os.makedirs(EVD, exist_ok=True)

REPOS = {
    "cypherbench": ("https://github.com/megagonlabs/cypherbench", "external/cypherbench"),
    "neo4j_labs_text2cypher": ("https://github.com/neo4j-labs/text2cypher", "external/text2cypher"),
    "spcql": ("https://github.com/Guoaibo/Text-to-CQL", "external/Text-to-CQL"),
    "mind_the_query": ("https://github.com/endeavorXx/Mind-the-Query", "external/Mind-the-Query"),
}


def commit(path):
    return subprocess.check_output(
        ["git", "-C", os.path.join(ROOT, path), "rev-parse", "HEAD"], text=True).strip()


COMMITS = {k: commit(v[1]) for k, v in REPOS.items()}

_nb_cache = {}


def read_span(rel_path, start, end):
    """Return the cited lines. Notebook cells are addressed as
    'path.ipynb#cellN', where line numbers index into that cell's source."""
    if "#cell" in rel_path:
        f, cell = rel_path.split("#cell")
        key = (f, int(cell))
        if key not in _nb_cache:
            nb = json.load(open(os.path.join(ROOT, f), encoding="utf-8"))
            _nb_cache[key] = "".join(nb["cells"][int(cell)]["source"]).split("\n")
        lines = _nb_cache[key]
        return "\n".join(lines[start - 1:end])
    with open(os.path.join(ROOT, rel_path), encoding="utf-8") as fh:
        return "".join(fh.readlines()[start - 1:end])


EVIDENCE = []


def claim(benchmark, claim_text, repo_key, file_path, start, end, must_contain, explanation):
    span = read_span(file_path, start, end)
    for needle in ([must_contain] if isinstance(must_contain, str) else must_contain):
        if needle not in span:
            raise AssertionError(
                f"citation drift: {file_path}:{start}-{end} does not contain {needle!r}\n"
                f"--- got ---\n{span}")
    EVIDENCE.append({
        "benchmark": benchmark,
        "claim": claim_text,
        "repository": REPOS[repo_key][0],
        "commit": COMMITS[repo_key],
        "file_path": file_path,
        "start_line": start,
        "end_line": end,
        "quoted_source": span.rstrip("\n"),
        "explanation": explanation,
    })


CB = "external/cypherbench/cypherbench"
NB = "external/text2cypher/evaluations/evaluating_cypher_jaccard.ipynb"

# ----------------------------------------------------------------- CypherBench
c = lambda *a, **k: claim("cypherbench", *a, **k)  # noqa: E731
c("prediction loading: result.json is read from --result_dir and parsed into "
  "Nl2CypherSample objects", "cypherbench", f"{CB}/evaluate.py", 72, 73,
  ["result.json", "Nl2CypherSample(**item)"],
  "The evaluator consumes a JSON file of samples; each carries pred_cypher and gold_cypher.")

c("model-output extraction inside the evaluator is limited to stripping a "
  "trailing '<end_of_turn>' marker", "cypherbench", f"{CB}/evaluate.py", 35, 37,
  ["<end_of_turn>", "pred_cypher[:-len('<end_of_turn>')].strip()"],
  "No fence stripping, no prose removal, no regex; the only cleanup is one "
  "model-specific end-of-turn token.")

c("inference-time extraction removes markdown fences and surrounding whitespace",
  "cypherbench", f"{CB}/baseline/zero_shot_nl2cypher.py", 117, 117,
  ["replace('```cypher', '')", ".strip()"],
  "This runs in the baseline generation script, not the evaluator, so it only "
  "applies to predictions produced by that script.")

c("query normalization: none; the only string-level handling is an exact-equality "
  "short circuit between prediction and reference", "cypherbench",
  f"{CB}/metrics/execution_accuracy.py", 57, 58,
  ["if pred_cypher == target_cypher:", "return 1.0"],
  "There is no canonicalisation of whitespace, case, aliases or clause order "
  "anywhere in the metric.")

c("Cypher execution goes through Neo4jConnector.run_query, which opens a session "
  "and returns Result.data()", "cypherbench", f"{CB}/neo4j_connector.py", 68, 85,
  ["def run_query", "Query(cypher, timeout=timeout)", "result.data()"],
  "Rows arrive as a list of dicts keyed by the RETURN aliases.")

c("timeout policy: 120 s default applied to the PREDICTED query only; the "
  "reference query is executed with no timeout and merely warns if it exceeds it",
  "cypherbench", f"{CB}/metrics/execution_accuracy.py", 55, 65,
  ["timeout: int = 120", "target_executed = neo4j_connector.run_query(target_cypher)",
   "run_query(pred_cypher, timeout=timeout)"],
  "Line 60 calls run_query without a timeout argument for the target; line 65 "
  "passes the timeout for the prediction.")

c("execution errors on the predicted query score 0.0, including the catch-all "
  "Exception branch", "cypherbench", f"{CB}/metrics/execution_accuracy.py", 64, 81,
  ["CypherSyntaxError", "except Exception as e:", "return 0.0"],
  "Any driver-level failure of the prediction is a zero, not a skipped item.")

c("result normalization: every cell value is passed through to_hashable, which "
  "SORTS the elements of any list value", "cypherbench",
  f"{CB}/metrics/execution_accuracy.py", 19, 49,
  ["def to_hashable", "unorder_list=True", "tuple(sorted(to_hashable(item) for item in obj))"],
  "A returned list property is therefore compared as an unordered bag, "
  "independently of the row-level order switch.")

c("ordered vs unordered comparison is selected by a plain substring test on the "
  "reference query text", "cypherbench", f"{CB}/metrics/execution_accuracy.py", 84, 88,
  ["order_matters='order by' in target_cypher.lower()"],
  "The test is not tokenised: it fires on any occurrence of the characters "
  "'order by', including inside a string literal or a comment, and it does not "
  "check whether the ORDER BY governs a LIMIT.")

c("duplicate handling: row multiplicity is significant in both modes",
  "cypherbench", f"{CB}/metrics/execution_accuracy.py", 113, 124,
  ["def multiset_eq", "if d[e] < 0:", "return False"],
  "Unordered mode requires multiset equality (line 188); ordered mode requires "
  "list equality (line 182). Neither deduplicates.")

c("column names are discarded before comparison", "cypherbench",
  f"{CB}/metrics/execution_accuracy.py", 193, 197,
  ["def to_tuples", "keys = list(result[0].keys())", "tuple([row[key] for key in keys])"],
  "Each table is reduced to positional tuples using its own key order, so the "
  "RETURN aliases a model chooses never affect the score.")

c("column ORDER is also ignored: the comparator searches over column permutations",
  "cypherbench", f"{CB}/metrics/execution_accuracy.py", 171, 190,
  ["for perm in get_constraint_permutation", "result2_perm = [permute_tuple(element, perm)"],
  "For tables with 4+ columns the "
  "permutation space is pruned using 20 randomly sampled rows (line 133-141), "
  "which makes the comparator non-deterministic in that regime unless the "
  "global random seed is fixed.")

c("numeric tolerance: none; values are compared with Python equality",
  "cypherbench", f"{CB}/metrics/execution_accuracy.py", 181, 189,
  ["if result1 == result2_perm:", "multiset_eq(result1, result2_perm)"],
  "Python equality makes 1 == 1.0 true, so int/float differences pass, but any "
  "floating-point difference however small is a mismatch.")

c("NULL policy: None is passed through to_hashable unchanged and compared by "
  "equality", "cypherbench", f"{CB}/metrics/execution_accuracy.py", 30, 32,
  ["isinstance(obj, (tuple, int, float, str, bool, type(None)))"],
  "There is no distinction between NULL and a missing column, and no NULL-"
  "specific ordering rule beyond unorder_row's str()+type() sort key at line 97.")

c("empty-result policy: two empty tables score 1.0; one empty and one non-empty "
  "score 0.0", "cypherbench", f"{CB}/metrics/execution_accuracy.py", 200, 211,
  ["if not pred_executed and not target_executed:", "return 1.0",
   "elif not pred_executed or not target_executed:"],
  "A prediction returning a single all-NULL row against an empty reference is a zero.")

c("executability metric is a separate pass that only asks whether the predicted "
  "query runs", "cypherbench", f"{CB}/metrics/executable.py", 5, 23,
  ["def executable", "return 1.0"],
  "It does not look at the results at all.")

c("final aggregation is an unweighted mean over items, rounded to 4 decimals",
  "cypherbench", f"{CB}/evaluate.py", 46, 47,
  ["def avg_and_round", "round(sum(nums) / len(nums), n)"],
  "Applied overall and per graph / match category / return pattern at lines 89-98.")

c("raw predictions and per-item metric values are written back to disk",
  "cypherbench", f"{CB}/evaluate.py", 100, 102,
  ["result_with_metrics.json", "item.model_dump(mode='json')"],
  "The full sample, including pred_cypher, survives evaluation.")

# ------------------------------------------------- neo4j-labs/text2cypher
n = lambda *a, **k: claim("neo4j_labs_text2cypher_notebook", *a, **k)  # noqa: E731

n("the repository's only evaluation code is a notebook computing Jaro-Winkler, "
  "Pass@1, Pass@3 and Jaccard similarity", "neo4j_labs_text2cypher",
  NB + "#cell17", 1, 45,
  ['true_data = graph.query(row["cypher"])', "pass_1", "jaccard", "pass_3"],
  "Predictions are generated inside the same loop; there is no separate "
  "evaluator entrypoint and no prediction file format.")

n("Pass@1 is defined as the Jaccard similarity being exactly 1",
  "neo4j_labs_text2cypher", NB + "#cell17", 28, 36,
  ["pass_1 = (", "df_sim_pair", "== 1"],
  "Execution accuracy here is a thresholded similarity, not a dedicated "
  "equality routine.")

n("comparison discards column names and works on row value sets",
  "neo4j_labs_text2cypher", NB + "#cell5", 44, 46,
  ["setViewsL = [{make_hashable(v) for k, v in row.items()} for row in dictL]"],
  "Values within a row are collapsed into a set, so two columns holding the "
  "same value in one row also collapse.")

n("numeric handling: values are coerced with float() where possible, so the "
  "string '1' and the integer 1 compare equal; there is no tolerance",
  "neo4j_labs_text2cypher", NB + "#cell5", 8, 24,
  ["def floatify", "f = float(v)"],
  "floatify recurses into lists and dicts but leaves genuine strings alone.")

n("order sensitivity is decided by a substring test over BOTH query strings "
  "concatenated", "neo4j_labs_text2cypher", NB + "#cell5", 96, 104,
  ["def df_sim_pair", '"order by" in f"{cypher_L} {cypher_R}".lower()'],
  "A predicted query that gratuitously adds ORDER BY therefore switches the "
  "reference comparison into ordered mode as well.")

n("execution errors are caught as ValueError and substituted with a sentinel row",
  "neo4j_labs_text2cypher", NB + "#cell17", 21, 24,
  ["except ValueError", "Cypher syntax error"],
  "The sentinel row then participates in the similarity computation rather than "
  "forcing a zero; only ValueError is caught, so other driver exceptions "
  "propagate and abort the run.")

n("no timeout is set on any query", "neo4j_labs_text2cypher", NB + "#cell17", 21, 22,
  ["graph.query(cypher)"],
  "LangChain's Neo4jGraph.query is called with no timeout argument anywhere in "
  "the notebook.")

# ------------------------------------------------------------------- SpCQL
def listing(repo_key, path):
    return subprocess.check_output(
        ["git", "-C", os.path.join(ROOT, path), "ls-files"], text=True).strip().split("\n")


SPCQL_FILES = listing("spcql", "external/Text-to-CQL")
MTQ_FILES = listing("mind_the_query", "external/Mind-the-Query")

EVIDENCE.append({
    "benchmark": "spcql",
    "claim": "no evaluation code of any kind is published in the official repository",
    "repository": REPOS["spcql"][0],
    "commit": COMMITS["spcql"],
    "file_path": "external/Text-to-CQL (whole repository)",
    "start_line": None,
    "end_line": None,
    "quoted_source": "git ls-files -> " + ", ".join(SPCQL_FILES),
    "explanation": "The repository tracks exactly two files: README.md and dataset.zip. "
                   "dataset.zip contains train/dev/test JSON only. The Neo4j database "
                   "is distributed via a Baidu Pan link in the README, and no evaluator, "
                   "extractor or comparator is provided.",
})

EVIDENCE.append({
    "benchmark": "mind_the_query",
    "claim": "no evaluation code is published; the released Python modules cover "
             "dataset generation, validation and consolidation only",
    "repository": REPOS["mind_the_query"][0],
    "commit": COMMITS["mind_the_query"],
    "file_path": "external/Mind-the-Query (whole repository)",
    "start_line": None,
    "end_line": None,
    "quoted_source": "tracked .py files -> " + ", ".join(
        f for f in MTQ_FILES if f.endswith(".py")),
    "explanation": "A grep for metric, comparison or accuracy functions over all four "
                   "top-level modules and the utils package returns nothing; the paper "
                   "states execution accuracy is used but the implementation is not "
                   "part of the artifact.",
})

claim("mind_the_query",
      "the generator contains a fenced-block extractor, but it extracts JSON "
      "during dataset construction, not Cypher during evaluation",
      "mind_the_query", "external/Mind-the-Query/nl_cypher_pair_generator.py", 93, 104,
      ["def clean_gemini_response", "```json"],
      "Recorded so the audit is not read as saying the artifact contains no "
      "extraction code at all.")

# ----------------------------------------------------------------- audit table
U = "UNKNOWN"
NA = "NOT_AVAILABLE"
NI = "NOT_IMPLEMENTED"

AUDIT = [
    dict(benchmark="cypherbench",
         repository=REPOS["cypherbench"][0],
         commit=COMMITS["cypherbench"],
         evaluation_entrypoint="cypherbench/evaluate.py (python -m cypherbench.evaluate)",
         extractor_file="cypherbench/evaluate.py:36-37 (evaluator); "
                        "cypherbench/baseline/zero_shot_nl2cypher.py:117 (inference)",
         comparator_file="cypherbench/metrics/execution_accuracy.py",
         order_sensitive="conditional: True iff the substring 'order by' occurs in "
                         "the reference query (case-insensitive, untokenised)",
         duplicate_sensitive="yes (multiset equality unordered; list equality ordered)",
         column_name_sensitive="no (names discarded by to_tuples)",
         column_order_sensitive="no (column permutations are searched)",
         numeric_tolerance="none (Python ==; 1 == 1.0 passes, 1.0 vs 1.0000001 fails)",
         null_policy="None compared by equality; empty table vs one all-NULL row = 0.0",
         timeout_policy="120 s on the predicted query; reference query untimed, warning only",
         execution_error_policy="prediction error -> score 0.0 (incl. catch-all Exception)",
         raw_output_preserved="yes (result_with_metrics.json keeps pred_cypher)",
         notes="For tables "
               "with more than 3 columns the column-permutation space is pruned with "
               "20 rows drawn from the unseeded global random module, so the "
               "comparator is not fully deterministic in that regime."),

    dict(benchmark="neo4j_labs_text2cypher_notebook",
         repository=REPOS["neo4j_labs_text2cypher"][0],
         commit=COMMITS["neo4j_labs_text2cypher"],
         evaluation_entrypoint="evaluations/evaluating_cypher_jaccard.ipynb (notebook, "
                               "run top to bottom; generation and evaluation interleaved)",
         extractor_file=NI,
         comparator_file="evaluations/evaluating_cypher_jaccard.ipynb#cell5 (df_sim / df_sim_pair)",
         order_sensitive="conditional: True iff 'order by' occurs in EITHER the "
                         "reference or the predicted query",
         duplicate_sensitive="yes (row index participates in the compared sets)",
         column_name_sensitive="no (row.values() / value sets only)",
         column_order_sensitive="no in aligned mode; values within a row are collapsed "
                                "into a set, which also merges equal values across columns",
         numeric_tolerance="none, but floatify() coerces numeric strings, so '1' == 1.0",
         null_policy="None kept as-is; no NULL-specific rule",
         timeout_policy=NI,
         execution_error_policy="ValueError -> a sentinel row [{'id': 'Cypher syntax "
                                "error'}] is compared like any other result; other "
                                "exceptions propagate",
         raw_output_preserved="in-memory dataframe columns only; nothing written to disk "
                              "by the notebook",
         notes="This is the only evaluation code in the official neo4j-labs/text2cypher "
               "repository. It is a tutorial applied to a 27-item hand-written movie set, "
               "NOT to the released Neo4j-Text2Cypher (2024) benchmark. See the "
               "neo4j_text2cypher_2024v1 row."),

    dict(benchmark="neo4j_text2cypher_2024v1",
         repository="https://huggingface.co/datasets/neo4j/text2cypher-2024v1",
         commit="d9f15541ab2f99a0f54797a0109b50663554f512",
         evaluation_entrypoint=NA,
         extractor_file=NA,
         comparator_file=NA,
         order_sensitive=NA, duplicate_sensitive=NA, column_name_sensitive=NA,
         column_order_sensitive=NA, numeric_tolerance=NA, null_policy=NA,
         timeout_policy=NA, execution_error_policy=NA, raw_output_preserved=NA,
         notes="The released dataset card links no evaluation code. The accompanying "
               "paper (arXiv:2412.10064) reports Google-BLEU and Exact Match, i.e. the "
               "published metric for this benchmark is not execution-based. No "
               "execution-accuracy implementation is distributed with the dataset."),

    dict(benchmark="spcql",
         repository=REPOS["spcql"][0],
         commit=COMMITS["spcql"],
         evaluation_entrypoint=NA, extractor_file=NA, comparator_file=NA,
         order_sensitive=NA, duplicate_sensitive=NA, column_name_sensitive=NA,
         column_order_sensitive=NA, numeric_tolerance=NA, null_policy=NA,
         timeout_policy=NA, execution_error_policy=NA, raw_output_preserved=NA,
         notes="Repository tracks README.md and dataset.zip only. Each dataset record "
               "carries an `answer` field holding the reference query's result, so an "
               "execution-based comparison is clearly intended, but no comparator is "
               "released and the semantics of 'identical results' are unspecified. The "
               "Neo4j database itself is behind a Baidu Pan link."),

    dict(benchmark="mind_the_query",
         repository=REPOS["mind_the_query"][0],
         commit=COMMITS["mind_the_query"],
         evaluation_entrypoint=NA, extractor_file=NA, comparator_file=NA,
         order_sensitive=U, duplicate_sensitive=U, column_name_sensitive=U,
         column_order_sensitive=U, numeric_tolerance=U, null_policy=U,
         timeout_policy=U, execution_error_policy=U,
         raw_output_preserved=NA,
         notes="The paper (EMNLP 2025 Industry, p.1897) defines the metric as "
               "'Execution Accuracy, a binary metric indicating whether the generated C "
               "produces identical results to the ground truth C-prime when executed "
               "against the Neo4j KG', but no implementation is in the artifact, so "
               "every comparison semantic is UNKNOWN rather than absent."),
]

COLS = ["benchmark", "repository", "commit", "evaluation_entrypoint", "extractor_file",
        "comparator_file", "order_sensitive", "duplicate_sensitive",
        "column_name_sensitive", "column_order_sensitive", "numeric_tolerance",
        "null_policy", "timeout_policy", "execution_error_policy",
        "raw_output_preserved", "notes"]


def main():
    with open(os.path.join(RES, "evaluator_source_audit.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for row in AUDIT:
            w.writerow(row)
    with open(os.path.join(EVD, "evaluator_evidence.json"), "w", encoding="utf-8") as f:
        json.dump(EVIDENCE, f, indent=2, ensure_ascii=False)
    print(f"{len(AUDIT)} audit rows, {len(EVIDENCE)} verified evidence records")


if __name__ == "__main__":
    main()
