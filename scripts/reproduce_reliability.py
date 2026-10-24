#!/usr/bin/env python3
"""Inter-rater reliability for the JAPAQ 7-way test-split gate review.

Design: 799 items x the same 7 annotators x 3 categories = 5,593 judgements,
fully crossed and perfectly balanced (verified at run time).

Computes, from first principles:
  * observed agreement  (mean pairwise agreement, the standard P-bar)
  * Fleiss' kappa
  * Gwet's AC1

Every implementation is validated before use:
  1. against analytic fixtures with known answers, and
  2. against `irrCAC` (Gwet's own coefficients, ported from the R package)
     when it is importable.

If Gwet's AC1 cannot be validated, it is written as null with an explanation
rather than reported unchecked.

    python3 scripts/reproduce_reliability.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / 'annotations/human_judgements.csv'
LABEL_SET = 'test_split_7way'
OUT = ROOT / 'results/annotation_reliability.json'


def counts_matrix(by_item: dict, categories: list) -> list:
    """n_ik: for each item, how many raters chose each category."""
    return [[Counter(v)[c] for c in categories] for v in by_item.values()]


def observed_agreement(n_ik: list) -> float:
    """P-bar: mean over items of the proportion of agreeing rater PAIRS."""
    tot = 0.0
    for row in n_ik:
        n = sum(row)
        tot += (sum(x * (x - 1) for x in row)) / (n * (n - 1))
    return tot / len(n_ik)


def fleiss_kappa(n_ik: list) -> float:
    pa = observed_agreement(n_ik)
    n = sum(n_ik[0])
    N = len(n_ik)
    p_j = [sum(row[j] for row in n_ik) / (N * n) for j in range(len(n_ik[0]))]
    pe = sum(p * p for p in p_j)
    return (pa - pe) / (1 - pe)


def gwet_ac1(n_ik: list) -> float:
    """Gwet's AC1. Chance agreement is 2/(q(q-1)) * sum pi_j (1 - pi_j),
    with pi_j the mean category proportion across raters."""
    pa = observed_agreement(n_ik)
    n = sum(n_ik[0])
    N = len(n_ik)
    q = len(n_ik[0])
    pi_j = [sum(row[j] for row in n_ik) / (N * n) for j in range(q)]
    pe = sum(p * (1 - p) for p in pi_j) / (q - 1)
    return (pa - pe) / (1 - pe)


# ── validation ───────────────────────────────────────────────────────────────
def _close(a, b, tol=1e-9):
    return a is not None and b is not None and abs(a - b) <= tol


def validate() -> dict:
    notes, ok = [], True

    # Fixture 1 — perfect agreement: every coefficient must be exactly 1.
    perfect = [[5, 0, 0]] * 40 + [[0, 5, 0]] * 40
    if not (_close(observed_agreement(perfect), 1.0)
            and _close(fleiss_kappa(perfect), 1.0)
            and _close(gwet_ac1(perfect), 1.0)):
        ok = False
        notes.append('FAIL: perfect-agreement fixture did not give 1.0')
    else:
        notes.append('perfect-agreement fixture: Pa = kappa = AC1 = 1.0 (pass)')

    # Fixture 2 — two raters, two categories. Fleiss' kappa with m = 2 equals
    # Scott's pi, and AC1 has a closed form. Both computed independently here.
    tbl = [[2, 0]] * 30 + [[0, 2]] * 10 + [[1, 1]] * 20
    N = len(tbl)
    pa = observed_agreement(tbl)
    pa_hand = (30 + 10) / N                    # only concordant items agree
    p1 = (30 * 2 + 20) / (N * 2)
    pi_scott = (pa_hand - (p1 ** 2 + (1 - p1) ** 2)) / (1 - (p1 ** 2 + (1 - p1) ** 2))
    ac1_hand = (pa_hand - 2 * p1 * (1 - p1)) / (1 - 2 * p1 * (1 - p1))
    if not (_close(pa, pa_hand, 1e-12) and _close(fleiss_kappa(tbl), pi_scott, 1e-12)
            and _close(gwet_ac1(tbl), ac1_hand, 1e-12)):
        ok = False
        notes.append('FAIL: 2x2 closed-form fixture disagreed')
    else:
        notes.append(f'2-rater/2-category closed form: Pa={pa:.6f}, '
                     f"Fleiss=Scott's pi={pi_scott:.6f}, AC1={ac1_hand:.6f} (pass)")

    # Fixture 3 — the prevalence paradox AC1 exists to expose: near-unanimous
    # agreement on one category must drive kappa toward 0 while AC1 stays high.
    skew = [[7, 0, 0]] * 195 + [[6, 1, 0]] * 5
    k, a = fleiss_kappa(skew), gwet_ac1(skew)
    if not (k < 0.10 and a > 0.90):
        ok = False
        notes.append(f'FAIL: prevalence fixture gave kappa={k:.4f}, AC1={a:.4f}')
    else:
        notes.append(f'prevalence-paradox fixture: kappa={k:.4f} (low) vs '
                     f'AC1={a:.4f} (high), as documented behaviour (pass)')
    return {'validated_analytically': ok, 'notes': notes}


def validate_against_irrcac(ratings: list, categories: list) -> dict:
    """Cross-check against irrCAC, the Python port of Gwet's own R package."""
    try:
        import pandas as pd
        from irrCAC.raw import CAC
    except Exception as exc:
        return {'available': False, 'reason': f'irrCAC not importable: {exc.__class__.__name__}'}
    df = pd.DataFrame(ratings)
    cac = CAC(df, categories=categories)
    return {
        'available': True,
        'irrcac_gwet_ac1': cac.gwet()['est']['coefficient_value'],
        'irrcac_fleiss_kappa': cac.fleiss()['est']['coefficient_value'],
        'irrcac_pa_gwet': cac.gwet()['est']['pa'],
    }


def main() -> int:
    rows = [r for r in csv.DictReader(open(LABELS, newline=''))
            if r['annotation_set'] == LABEL_SET]
    by_item = defaultdict(list)
    for r in rows:
        by_item[r['id']].append(r['verdict'])
    raters = sorted({r['annotator'] for r in rows})
    categories = sorted({r['verdict'] for r in rows})

    sizes = {len(v) for v in by_item.values()}
    if sizes != {len(raters)}:
        print(f'FAIL: unbalanced design, raters per item = {sizes}', file=sys.stderr)
        return 1

    n_ik = counts_matrix(by_item, categories)
    pa = observed_agreement(n_ik)
    kappa = fleiss_kappa(n_ik)

    val = validate()
    # wide format for irrCAC: one row per item, one column per rater
    wide = defaultdict(dict)
    for r in rows:
        wide[r['id']][r['annotator']] = r['verdict']
    ratings = [[wide[i][a] for a in raters] for i in by_item]
    ext = validate_against_irrcac(ratings, categories)

    ac1 = gwet_ac1(n_ik)
    ac1_validated = val['validated_analytically']
    method_notes = list(val['notes'])

    if ext.get('available'):
        agree_ac1 = abs(ext['irrcac_gwet_ac1'] - ac1) < 5e-4
        agree_k = abs(ext['irrcac_fleiss_kappa'] - kappa) < 5e-4
        method_notes.append(
            f"irrCAC 0.4.4 cross-check: AC1 {ext['irrcac_gwet_ac1']:.6f} vs "
            f"{ac1:.6f} ({'agree' if agree_ac1 else 'DISAGREE'}); "
            f"Fleiss {ext['irrcac_fleiss_kappa']:.6f} vs {kappa:.6f} "
            f"({'agree' if agree_k else 'DISAGREE'})")
        ac1_validated = ac1_validated and agree_ac1
    else:
        method_notes.append(f"irrCAC unavailable ({ext['reason']}); AC1 rests on "
                            "the analytic fixtures alone")

    marginals = Counter(r['verdict'] for r in rows)
    out = {
        'n_items': len(by_item),
        'n_annotators': len(raters),
        'n_judgements': len(rows),
        'categories': categories,
        'marginals': dict(marginals),
        'observed_agreement': round(pa, 6),
        'fleiss_kappa': round(kappa, 6),
        'gwet_ac1': (round(ac1, 6) if ac1_validated else None),
        'method_notes': method_notes,
    }
    if not ac1_validated:
        out['gwet_ac1_null_reason'] = (
            'the AC1 implementation did not pass every validation check, so no '
            'value is reported rather than an unchecked one')

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + '\n')
    for k in ('n_items', 'n_annotators', 'n_judgements', 'observed_agreement',
              'fleiss_kappa', 'gwet_ac1'):
        print(f'{k:20s}: {out[k]}')
    for n in method_notes:
        print('  -', n)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
