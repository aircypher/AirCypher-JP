#!/usr/bin/env python3
"""Verify a regenerated gold cache against manifest.csv in this directory.

Thin entry point kept alongside the manifest for discoverability. The
implementation lives in scripts/verify_gold.py so there is exactly one copy.

    python3 reference_results/verify_reference_cache.py --cache /path/to/gold_cache_v3.json
"""
import runpy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / 'scripts'))
if '--manifest' not in sys.argv:
    sys.argv += ['--manifest', str(Path(__file__).resolve().parent / 'manifest.csv')]
runpy.run_path(str(REPO / 'scripts/verify_gold.py'), run_name='__main__')
