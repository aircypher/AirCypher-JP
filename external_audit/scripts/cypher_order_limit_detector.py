r"""
Deterministic, benchmark-independent static detector for ORDER BY / LIMIT
structure in Cypher reference queries.

No LLM is used. No network access. Pure lexical analysis.

DETECTOR SPECIFICATION
======================

Step 0 -- Escape normalisation (`normalize_escapes`)
    Some releases store the reference query with newlines/tabs encoded as the
    two-character sequences \\n, \\r, \\t rather than as real control
    characters (neo4j/text2cypher-2025v1 does this for every row; 2024v1,
    Mind the Query and SpCQL do it for a handful of rows). Without this step
    a clause such as `...DESC\\nLIMIT 5` is unreachable, because the `n` of
    the literal `\\n` is a word character and blocks the keyword look-behind.
    Each such two-character sequence is therefore replaced by a single space
    before any other processing. Inside string literals this is harmless: the
    literal is blanked in Step 1 regardless.

Step 1 -- Sanitisation (`sanitize`)
    The query text is scanned character by character and every region that
    cannot contain a Cypher clause keyword is replaced by an equal number of
    space characters, so that all character offsets are preserved:
      * single-quoted string literals   '...'   (with \\ escapes)
      * double-quoted string literals   "..."   (with \\ escapes)
      * backtick-quoted identifiers     `...`
      * line comments                   // ... end-of-line
      * block comments                  /* ... */
    Nothing else is altered; case is preserved for reporting but all keyword
    matching below is case-insensitive.

Step 2 -- Keyword markers (`markers`)
    On the sanitised text we find, case-insensitively:
      ORDER  := r'(?<![\w.$`])ORDER\s+BY(?![\w])'
      SKIP   := r'(?<![\w.$`])SKIP(?![\w])'
      LIMIT  := r'(?<![\w.$`])LIMIT(?![\w])'
    The negative look-behind `(?<![\w.$`])` prevents matching property
    accesses (`n.limit`), identifiers ending in the keyword (`myLimit`), and
    parameters (`$limit`). The look-ahead prevents `LIMITED`.

Step 3 -- Sort-item extraction (`sort_items`)
    For an ORDER BY at offset i, its sort-item list runs from the end of the
    matched `ORDER BY` up to the first following occurrence, at bracket depth
    zero, of any of:
        SKIP LIMIT RETURN WITH MATCH OPTIONAL WHERE UNWIND CALL MERGE CREATE
        DELETE DETACH SET REMOVE FOREACH UNION USE LOAD ORDER YIELD
    or a `}` / `)` that closes a bracket opened before the ORDER BY, or the
    end of the query. Bracket depth counts ( ) [ ] { }.
    The extracted region is split on commas at bracket depth zero.
    Empty fragments (trailing commas) are discarded.
    `n_expressions` for that ORDER BY = number of surviving fragments.
    A fragment's trailing ASC/ASCENDING/DESC/DESCENDING direction keyword is
    part of the fragment and does not affect the count.

Step 4 -- Governed pairing (`analyze`)
    Cypher attaches ORDER BY / SKIP / LIMIT to the projection clause
    (RETURN or WITH) that precedes them, in the fixed order
    `ORDER BY ... SKIP ... LIMIT ...`. A LIMIT is therefore *governed* by an
    ORDER BY iff, walking backwards through the marker sequence from that
    LIMIT, the immediately preceding marker is an ORDER BY, optionally with a
    single SKIP in between. Any other intervening marker means the LIMIT
    stands alone (e.g. `WITH ... LIMIT 5` further down the query).

    A query is classified:
      has_order_by        := at least one ORDER marker
      has_limit           := at least one LIMIT marker
      cooccur             := has_order_by AND has_limit            (loose)
      governed            := at least one governed (ORDER,LIMIT) pair (strict)
      n_expressions       := for the FIRST governed pair, the number of sort
                             items in its ORDER BY; if no governed pair, the
                             number of sort items in the first ORDER BY; if no
                             ORDER BY at all, 0.
      has_tiebreak        := n_expressions >= 2 for the pair used above.
                             i.e. the ordering names an explicit secondary
                             expression. This is a purely structural property
                             of the query text: it does NOT assert that the
                             primary key has ties in any database instance,
                             and a single-expression ORDER BY is not in itself
                             an error.

    Queries with more than one governed pair are recorded with
    `n_governed_pairs > 1` and are classified on the FIRST such pair; the
    per-item CSV also carries `all_pair_expr_counts` so that the choice can be
    re-examined without re-running the scan.
"""

import re

_KEYWORD_BOUNDARY = r'(?<![\w.$`])'

RE_ORDER = re.compile(_KEYWORD_BOUNDARY + r'ORDER\s+BY(?![\w])', re.IGNORECASE)
RE_SKIP  = re.compile(_KEYWORD_BOUNDARY + r'SKIP(?![\w])', re.IGNORECASE)
RE_LIMIT = re.compile(_KEYWORD_BOUNDARY + r'LIMIT(?![\w])', re.IGNORECASE)

_STOP_WORDS = ["SKIP", "LIMIT", "RETURN", "WITH", "MATCH", "OPTIONAL", "WHERE",
               "UNWIND", "CALL", "MERGE", "CREATE", "DELETE", "DETACH", "SET",
               "REMOVE", "FOREACH", "UNION", "USE", "LOAD", "ORDER", "YIELD"]
RE_STOP = re.compile(_KEYWORD_BOUNDARY + r'(?:' + "|".join(_STOP_WORDS) + r')(?![\w])',
                     re.IGNORECASE)

_OPEN = "([{"
_CLOSE = ")]}"


RE_ESCAPES = re.compile(r'\\[nrt]')


def normalize_escapes(q: str) -> str:
    """Replace the two-character sequences \\n, \\r, \\t with a single space."""
    return RE_ESCAPES.sub(" ", q)


def sanitize(q: str) -> str:
    """Blank out string literals, backticked identifiers and comments,
    preserving length and therefore all offsets."""
    out = list(q)
    i, n = 0, len(q)
    while i < n:
        c = q[i]
        if c in ("'", '"', "`"):
            quote = c
            out[i] = " "
            i += 1
            while i < n:
                if q[i] == "\\" and quote != "`" and i + 1 < n:
                    out[i] = " "
                    out[i + 1] = " "
                    i += 2
                    continue
                if q[i] == quote:
                    out[i] = " "
                    i += 1
                    break
                if q[i] != "\n":
                    out[i] = " "
                i += 1
            continue
        if c == "/" and i + 1 < n and q[i + 1] == "/":
            while i < n and q[i] != "\n":
                out[i] = " "
                i += 1
            continue
        if c == "/" and i + 1 < n and q[i + 1] == "*":
            while i < n and not (q[i] == "*" and i + 1 < n and q[i + 1] == "/"):
                if q[i] != "\n":
                    out[i] = " "
                i += 1
            for j in range(i, min(i + 2, n)):
                out[j] = " "
            i += 2
            continue
        i += 1
    return "".join(out)


def markers(s: str):
    """Ordered list of (position, kind, end) for ORDER/SKIP/LIMIT in sanitised text."""
    m = []
    for r, kind in ((RE_ORDER, "ORDER"), (RE_SKIP, "SKIP"), (RE_LIMIT, "LIMIT")):
        for hit in r.finditer(s):
            m.append((hit.start(), kind, hit.end()))
    m.sort()
    return m


def sort_items(s: str, start: int):
    """Split the sort-item list beginning at offset `start` of sanitised text."""
    depth = 0
    i, n = start, len(s)
    end = n
    while i < n:
        c = s[i]
        if c in _OPEN:
            depth += 1
            i += 1
            continue
        if c in _CLOSE:
            if depth == 0:
                end = i
                break
            depth -= 1
            i += 1
            continue
        if depth == 0 and (c.isalpha() or c == "_"):
            hit = RE_STOP.match(s, i)
            if hit:
                end = hit.start()
                break
            # skip the whole identifier so `SKIPPY` cannot re-trigger mid-word
            j = i
            while j < n and (s[j].isalnum() or s[j] in "_.$"):
                j += 1
            i = j
            continue
        i += 1
    region = s[start:end]

    parts, depth, cur = [], 0, []
    for c in region:
        if c in _OPEN:
            depth += 1
        elif c in _CLOSE:
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


def analyze(query: str) -> dict:
    """Return the full structural classification of one Cypher query."""
    if query is None:
        query = ""
    q = normalize_escapes(str(query))
    s = sanitize(q)
    mk = markers(s)

    orders = [m for m in mk if m[1] == "ORDER"]
    limits = [m for m in mk if m[1] == "LIMIT"]

    # sort items per ORDER BY, keyed by marker position
    order_items = {m[0]: sort_items(s, m[2]) for m in orders}

    # governed pairs: LIMIT whose preceding marker chain is ORDER [SKIP]
    pairs = []
    for idx, m in enumerate(mk):
        if m[1] != "LIMIT":
            continue
        j = idx - 1
        if j >= 0 and mk[j][1] == "SKIP":
            j -= 1
        if j >= 0 and mk[j][1] == "ORDER":
            pairs.append((mk[j][0], m[0]))

    has_order = bool(orders)
    has_limit = bool(limits)
    governed = bool(pairs)

    if pairs:
        ref_order_pos = pairs[0][0]
    elif orders:
        ref_order_pos = orders[0][0]
    else:
        ref_order_pos = None

    if ref_order_pos is None:
        n_expr = 0
        exprs = []
    else:
        exprs = order_items[ref_order_pos]
        n_expr = len(exprs)

    return {
        "has_order_by": has_order,
        "has_limit": has_limit,
        "cooccur": has_order and has_limit,
        "governed": governed,
        "n_governed_pairs": len(pairs),
        "n_order_by_clauses": len(orders),
        "n_limit_clauses": len(limits),
        "n_expressions": n_expr,
        "has_tiebreak": n_expr >= 2,
        "order_by_expressions": " | ".join(exprs),
        "all_pair_expr_counts": ";".join(str(len(order_items[p[0]])) for p in pairs),
    }
