"""Extractor defect #6 and its fix.

THE DEFECT
----------
`core/cypher_extractor.py` unescapes literal ``\\n`` / ``\\t`` sequences only in
`_finalize`, i.e. AFTER `_trim_to_query` has already done its line-based parsing,
and only under this guard:

    if '\\n' not in q and '\\\\n' in q:

Both facts together produce the failure. When a model emits reasoning prose with
real newlines and then a query whose internal line breaks are *literal* ``\\n``
two-character sequences, the query never begins a line of its own, so
`_trim_to_query` finds no line starting with a Cypher keyword and returns None --
and the guard would have refused to unescape anyway, because the surrounding
prose supplied real newlines. The complete, valid query is discarded and the item
is scored as an extraction failure.

This penalises a model precisely for having reasoned before answering.

THE FIX
-------
Unescape the literal sequences in the RAW TEXT, before line-based parsing, and do
it quote-aware so a genuine ``\\n`` inside a Cypher string literal is never
touched. That is strictly safer than the existing all-or-nothing guard, which
either rewrites every occurrence in the query (including inside literals) or none.

`extract_cypher_v2` is a preprocessing wrapper: it does not fork the extractor,
so any behaviour difference is attributable to this one change.
"""
import sys
from pathlib import Path

V3_EVAL = Path('<AIRCYPHER>/  (research tree)/v3_eval_system')


def unescape_outside_literals(text: str) -> str:
    """Turn literal backslash-n / backslash-t into real whitespace, but only
    where they are NOT inside a single- or double-quoted Cypher string literal.

    A backslash-escaped quote inside a literal (\\' or \\") does not close it.
    """
    out = []
    i = 0
    quote = None          # None, "'" or '"'
    n = len(text)
    while i < n:
        ch = text[i]

        if quote is None:
            if ch in ("'", '"'):
                quote = ch
                out.append(ch)
                i += 1
                continue
            if ch == '\\' and i + 1 < n and text[i + 1] in ('n', 't'):
                out.append('\n' if text[i + 1] == 'n' else '\t')
                i += 2
                continue
            out.append(ch)
            i += 1
            continue

        # inside a string literal: copy verbatim, honouring backslash escapes
        if ch == '\\' and i + 1 < n:
            out.append(ch)
            out.append(text[i + 1])
            i += 2
            continue
        if ch == quote:
            quote = None
        out.append(ch)
        i += 1

    return ''.join(out)


def make_extractors(normalize_literals: bool = False):
    """Return (extract_v1, extract_v2) bound to the v3 extractor module.

    `normalize_literals` composes JAPAQ's `normalize_predicted_literals` onto the
    output of BOTH extractors. It must be enabled when comparing against JAPAQ's
    stored `extracted_cypher` column, because the 2026-08-02 literal-normalisation
    rescore wrote normalised text back into that column. Without it, every row the
    normaliser touched would register as an extraction change and the measurement
    would confound two corrections.
    """
    if str(V3_EVAL) not in sys.path:
        sys.path.insert(0, str(V3_EVAL))
    from core.cypher_extractor import extract_cypher as _raw_v1

    if normalize_literals:
        from core.literal_normalizer import normalize_predicted_literals

        def _post(q):
            return normalize_predicted_literals(q) if q else q
    else:
        def _post(q):
            return q

    def v1(text):
        return _post(_raw_v1(text))

    def v2(text):
        if not text or not text.strip():
            return None
        return _post(_raw_v1(unescape_outside_literals(text)))

    return v1, v2


if __name__ == '__main__':
    v1, v2 = make_extractors()

    # a genuine \n inside a string literal must survive untouched
    lit = "MATCH (n) WHERE n.s = 'a\\nb' RETURN n.s"
    assert unescape_outside_literals(lit) == lit, unescape_outside_literals(lit)

    # a \n between clauses must become a real newline
    esc = "MATCH (n)\\nWHERE n.x = 1\\nRETURN n"
    assert unescape_outside_literals(esc) == "MATCH (n)\nWHERE n.x = 1\nRETURN n"

    # escaped quote inside a literal does not terminate it
    tricky = "MATCH (n) WHERE n.s = 'it\\'s a\\nb' RETURN n"
    assert unescape_outside_literals(tricky) == tricky

    # the real failing case: prose with real newlines, query with literal ones
    raw = ("Step 1: [intent]\nThe question asks for a count.\n\n"
           "Step 5: [query]\\nMATCH (p:ObservedPollutant)-[:OBSERVED_AT]->(t:ObservationTime)"
           "\\nWHERE t.season = 'Summer'\\nRETURN count(*) AS c")
    assert v1(raw) is None, 'v1 should still fail on the defect case'
    assert v2(raw) is not None, 'v2 must recover it'
    assert v2(raw).startswith('MATCH ('), v2(raw)

    print('all self-tests pass')
    print('recovered:', repr(v2(raw)))
