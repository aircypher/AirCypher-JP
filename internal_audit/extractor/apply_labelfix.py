"""Apply extractor defect #6 fix to both forked cypher_extractor.py files.

Two changes, both inside extract_cypher's preprocessing, so every existing
strategy benefits and no strategy's logic is altered:

  1. `_unescape_outside_literals` — decode literal \n / \t in the RAW TEXT
     before line-based parsing, quote-aware so a genuine \n inside a Cypher
     string literal is never touched. Replaces the all-or-nothing guard in
     `_unescape_literal_newlines`, which could not fire whenever surrounding
     reasoning prose supplied real newlines.

  2. `_strip_inline_query_label` — remove a `Cypher:` / `Query:` / `Answer:`
     label that sits on the SAME LINE as the query start. `_trim_to_query`
     anchors on lines whose first token is a Cypher keyword, so such a line
     was skipped entirely and the query discarded.

Idempotent: refuses to patch a file that already contains the marker.
"""
import re
import sys
from pathlib import Path

MARKER = '# --- defect #6 fix (2026-08-04)'

BLOCK = '''

''' + MARKER + ''' --------------------------------------------
# See benchmark_quality_assessment/harness_sensitivity/FINDINGS.md, Step 6.
_INLINE_LABEL_RE = re.compile(
    r'^[ \\t]*(?:cypher|query|answer|final(?:\\s+\\w+)?)[ \\t]*[:\\-][ \\t]*'
    r'(?=(?:MATCH|WITH|CALL|UNWIND|OPTIONAL)\\b)',
    re.IGNORECASE | re.MULTILINE)


def _unescape_outside_literals(text: str) -> str:
    """Decode literal ``\\\\n`` / ``\\\\t`` that are NOT inside a quoted string.

    `_unescape_literal_newlines` only fired when the whole string contained no
    real newline, so a query embedded in reasoning prose (which supplies real
    newlines) kept its literal escapes and never began a line of its own --
    `_trim_to_query` then found no query at all. Being quote-aware, this is
    also strictly safer: a genuine escape inside a string literal is preserved
    rather than rewritten wholesale.
    """
    out = []
    i = 0
    quote = None
    n = len(text)
    while i < n:
        ch = text[i]
        if quote is None:
            if ch in ("'", '"'):
                quote = ch
                out.append(ch)
                i += 1
                continue
            if ch == '\\\\' and i + 1 < n and text[i + 1] in ('n', 't'):
                out.append('\\n' if text[i + 1] == 'n' else '\\t')
                i += 2
                continue
            out.append(ch)
            i += 1
            continue
        if ch == '\\\\' and i + 1 < n:
            out.append(ch)
            out.append(text[i + 1])
            i += 2
            continue
        if ch == quote:
            quote = None
        out.append(ch)
        i += 1
    return ''.join(out)


def _strip_inline_query_label(text: str) -> str:
    """Drop a ``Cypher:`` / ``Query:`` label preceding a query on the same line.

    `_trim_to_query` requires the query keyword to be the FIRST token of a line,
    so ``Cypher: MATCH (n) ...`` was skipped and the query lost. Only fires when
    a start keyword follows immediately, so ordinary prose is untouched.
    """
    return _INLINE_LABEL_RE.sub('', text)
'''

OLD_HEAD = """    if not text or not text.strip():
        return None

    text = _strip_single_backtick_wrap(text)"""

NEW_HEAD = """    if not text or not text.strip():
        return None

    # defect #6 fix (2026-08-04): normalise escapes and inline labels BEFORE any
    # line-based parsing, so `_trim_to_query` can see a query that a model wrote
    # behind a label or with literal escape sequences.
    text = _unescape_outside_literals(text)
    text = _strip_inline_query_label(text)

    text = _strip_single_backtick_wrap(text)"""

TARGETS = [
    Path('<AIRCYPHER>/  (research tree)/v3_eval_system/core/cypher_extractor.py'),
]

for p in TARGETS:
    t = p.read_text()
    if MARKER in t:
        print(f'SKIP already patched: {p}')
        continue
    assert OLD_HEAD in t, f'anchor not found in {p}'
    anchor = "def extract_cypher(text: str) -> str | None:"
    assert anchor in t, f'extract_cypher not found in {p}'
    t = t.replace(anchor, BLOCK.strip() + '\n\n\n' + anchor, 1)
    t = t.replace(OLD_HEAD, NEW_HEAD, 1)
    p.write_text(t)
    print(f'patched {p}')
