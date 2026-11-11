#!/usr/bin/env python3
"""Verify a regenerated gold cache against manifest.csv in this directory.

Thin entry point kept alongside the manifest for discoverability. The
implementation lives in scripts/build_reference_cache.py so there is exactly
one copy.

    python3 reference_results/verify_reference_cache.py --cache /path/to/gold_cache_v3.json
    python3 reference_results/verify_reference_cache.py --cache ... --split all
"""
import argparse
import runpy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser()
p.add_argument('--cache', required=True)
p.add_argument('--split', default='all', choices=['test', 'dev', 'train', 'all'])
a = p.parse_args()
sys.argv = [str(REPO / 'scripts/build_reference_cache.py'), '--verify', a.cache, '--split', a.split]
runpy.run_path(sys.argv[0], run_name='__main__')
