#!/usr/bin/env python3
"""Level B, step 1: retrieve the five external resources at their pinned revisions.

Nothing from these sources is redistributed in this artifact. This script
fetches each one from its original public location at an immutable revision,
and refuses to continue on any digest mismatch: the pinned revisions cannot
change, so a disagreement means a corrupt or substituted download, never an
upstream update.

Needs network access, `git`, and — for the Hugging Face datasets —
`huggingface_hub`. Nothing here is required for Level A.

    python3 scripts/fetch_external_resources.py
    python3 scripts/fetch_external_resources.py --dest external_audit/external
    python3 scripts/fetch_external_resources.py --list   # print the pins, fetch nothing

Two resources cannot be fetched non-interactively and no substitute is used;
`--list` prints them too.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REPOS = [
    ('neo4j-labs/text2cypher', 'https://github.com/neo4j-labs/text2cypher',
     'text2cypher', '9d84a99596018178aaa876253fe5ebd29d69405c'),
    ('Guoaibo/Text-to-CQL', 'https://github.com/Guoaibo/Text-to-CQL',
     'Text-to-CQL', '302267dd604ae7a505e5d548bdeda01ba49c4734'),
    ('endeavorXx/Mind-the-Query', 'https://github.com/endeavorXx/Mind-the-Query',
     'Mind-the-Query', 'ec4054a1b7df7e6310efa95c56bb6e7cebc4d161'),
    ('megagonlabs/cypherbench', 'https://github.com/megagonlabs/cypherbench',
     'cypherbench', '94605181d12d9bc837f737a37b9d46471c2f3eff'),
    ('suraj-ranganath/PIPE-Cypher', 'https://github.com/suraj-ranganath/PIPE-Cypher',
     'PIPE-Cypher', '0f127208746eb1035d95803348cc5cde36d47d7e'),
]

HF_SNAPSHOTS = [
    ('neo4j/text2cypher-2024v1', 'd9f15541ab2f99a0f54797a0109b50663554f512',
     'hf_text2cypher-2024v1'),
    ('neo4j/text2cypher-2025v1', 'd88b8a7d477c8c1809218f6c566bd31f1ad1e504',
     'hf_text2cypher-2025v1'),
    ('megagonlabs/cypherbench', 'efdfde14c04fe174b4960544c1b1001530e2a178',
     'hf_cypherbench'),
]

PIPE_REPO = 'suraj-ranganath/PIPE-Cypher-benchmarks'
PIPE_REV = 'a9ecdf6bed7e965b113b30b8b926cb46f2bac507'
PIPE_DIR = 'hf_pipecypher-benchmarks'
PIPE_FILES = [
    'PIPE_CYPHER_HF_MANIFEST.json', 'README.md',
    *[f'{export}/{name}'
      for export in ('finbench_snb_full_qwen9b', 'icij_offshoreleaks_target100')
      for name in ('all.jsonl', 'train.jsonl', 'dev.jsonl', 'test.jsonl',
                   'manifest.json', 'stats.json')],
]

UNAVAILABLE = [
    ('SpCQL Neo4j database', 'NOT_RETRIEVED',
     'distributed only through a Baidu Pan share that requires an account; '
     'the link is recorded in external_audit/scripts/fetch_artifacts.sh. '
     'No execution-based evidence for SpCQL is possible, and no substitute '
     'database was used.'),
    ('PIPE-Cypher graph snapshots', 'NOT_PUBLISHED',
     'no frozen author-published database exists, and the third-party sources '
     'its loaders rebuild from are not pinned end to end. No PIPE-Cypher '
     'database was deployed; that is a deliberate scope decision, recorded in '
     'external_audit/pipecypher/REPORT.md section 12.'),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def print_pins() -> None:
    print('git repositories, pinned by commit:')
    for name, url, _, commit in REPOS:
        print(f'  {name:32s} {url}@{commit}')
    print('\nHugging Face datasets, pinned by revision:')
    for repo, rev, _ in HF_SNAPSHOTS:
        print(f'  {repo:32s} @{rev}')
    print(f'  {PIPE_REPO:32s} @{PIPE_REV}  ({len(PIPE_FILES)} files)')
    print('\nnot fetchable non-interactively, and never substituted:')
    for name, status, why in UNAVAILABLE:
        print(f'  {name} — {status}\n      {why}')


def clone_pinned(url: str, dest: Path, commit: str) -> None:
    if not (dest / '.git').is_dir():
        subprocess.run(['git', 'clone', '--quiet', url, str(dest)], check=True)
    r = subprocess.run(['git', '-C', str(dest), 'fetch', '--quiet', 'origin', commit],
                       capture_output=True, text=True)
    if r.returncode:
        subprocess.run(['git', '-C', str(dest), 'fetch', '--quiet', 'origin'], check=True)
    subprocess.run(['git', '-C', str(dest), 'checkout', '--quiet', commit], check=True)
    head = subprocess.run(['git', '-C', str(dest), 'rev-parse', 'HEAD'],
                          capture_output=True, text=True, check=True).stdout.strip()
    if head != commit:
        raise SystemExit(f'FATAL: {dest} is at {head}, expected {commit}')
    print(f'  {dest.name} @ {head}')


def extract_spcql(base: Path) -> None:
    """Extract the pinned SpCQL archive to the path consumed by the loader."""
    archive = base / 'Text-to-CQL' / 'dataset.zip'
    target = base / 'Text-to-CQL_dataset'
    if not archive.is_file():
        raise SystemExit(f'FATAL: pinned SpCQL archive is missing: {archive}')
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        root = target.resolve()
        for member in zf.infolist():
            destination = (target / member.filename).resolve()
            if destination != root and root not in destination.parents:
                raise SystemExit('FATAL: unsafe path in SpCQL dataset.zip')
        zf.extractall(target)
    expected = [target / 'dataset' / f'{s}.json'
                for s in ('train', 'dev', 'test')]
    if not all(p.is_file() for p in expected):
        raise SystemExit('FATAL: SpCQL archive layout is not dataset/{train,dev,test}.json')
    print('  SpCQL dataset.zip extracted to Text-to-CQL_dataset/dataset')


def fetch_pipecypher(base: Path) -> None:
    d = base / PIPE_DIR
    url_base = (f'https://huggingface.co/datasets/{PIPE_REPO}/resolve/{PIPE_REV}')
    for rel in PIPE_FILES:
        out = d / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f'{url_base}/{rel}') as r, open(out, 'wb') as fh:
            shutil.copyfileobj(r, fh)
    print(f'  {PIPE_DIR} @ {PIPE_REV}')

    # First verification: this artifact's own recorded digests.
    pins = ROOT / 'external_audit/scripts/pipecypher_files.sha256'
    expected = {}
    for line in pins.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^([0-9a-f]{64})\s+(\S.*)$', line.strip())
        if m:                      # comment and continuation lines are skipped
            expected[m.group(2).strip()] = m.group(1)
    if not expected:
        raise SystemExit(f'FATAL: no digests parsed from {pins}')
    bad = []
    for rel, digest in expected.items():
        p = (base / rel) if (base / rel).is_file() else (d / rel)
        if not p.is_file():
            bad.append(f'{rel}: missing')
        elif sha256(p) != digest:
            bad.append(f'{rel}: digest mismatch')
    if bad:
        raise SystemExit('FATAL: PIPE-Cypher digests disagree with the recorded '
                         'pins; refusing to continue on unverified bytes:\n  '
                         + '\n  '.join(bad))
    print(f'  {len(expected)} files match external_audit/scripts/pipecypher_files.sha256')

    # Second verification: the publisher's own manifest, shipped in the same
    # revision. README.md is excluded — Hugging Face prepends a dataset-card
    # header to it, a difference recorded in external_audit/source_versions.md.
    man = json.loads((d / 'PIPE_CYPHER_HF_MANIFEST.json').read_text(encoding='utf-8'))
    bad, checked = [], 0
    for entry in man['files']:
        if entry['path'] == 'README.md':
            continue
        p = d / entry['path']
        if not p.is_file():
            continue
        checked += 1
        if sha256(p) != entry['sha256']:
            bad.append(entry['path'])
    if bad:
        raise SystemExit('FATAL: files disagree with the publisher manifest: '
                         + ', '.join(bad))
    print(f'  {checked} data files match the publisher manifest')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dest', default='external_audit/external')
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()

    if args.list:
        print_pins()
        return 0

    base = (ROOT / args.dest).resolve()
    if not str(base).startswith(str(ROOT.resolve())):
        raise SystemExit('--dest must stay inside the artifact')
    base.mkdir(parents=True, exist_ok=True)

    print('git repositories:')
    for _, url, name, commit in REPOS:
        clone_pinned(url, base / name, commit)
    extract_spcql(base)

    print('\nPIPE-Cypher benchmark release (pinned dataset revision, never a branch):')
    fetch_pipecypher(base)

    print('\nHugging Face dataset snapshots:')
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print('  huggingface_hub is not installed; install it with\n'
              '    pip install -r environment/requirements-external.txt',
              file=sys.stderr)
        return 1
    for repo, rev, out in HF_SNAPSHOTS:
        p = snapshot_download(repo_id=repo, revision=rev, repo_type='dataset',
                              local_dir=str(base / out))
        print(f'  {repo} @ {rev} -> {p}')

    print('\nnot fetchable non-interactively, and never substituted:')
    for name, status, why in UNAVAILABLE:
        print(f'  {name} — {status}')
        print(f'      {why}')

    print(f'\nfetched into {base}')
    print('next: python3 scripts/reproduce_external_audit.py --with-upstream')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
