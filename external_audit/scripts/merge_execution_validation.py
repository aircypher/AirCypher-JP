#!/usr/bin/env python3
"""Merge the per-graph Phase 5 outputs into the canonical result files."""
import csv, glob, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")

rows, header = [], None
for f in sorted(glob.glob(os.path.join(RES, "execution_validation_*.csv"))):
    with open(f, encoding="utf-8") as fh:
        r = list(csv.reader(fh))
    header = r[0]; rows += r[1:]
with open(os.path.join(RES, "execution_validation.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(header); w.writerows(rows)

diags = []
for f in sorted(glob.glob(os.path.join(RES, "execution_validation_diagnostics_*.json"))):
    diags += json.load(open(f, encoding="utf-8"))
with open(os.path.join(RES, "execution_validation_diagnostics.json"), "w", encoding="utf-8") as fh:
    json.dump(diags, fh, indent=2, ensure_ascii=False, default=str)
print(f"merged {len(rows)} comparison rows, {len(diags)} diagnostics")
