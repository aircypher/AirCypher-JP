#!/usr/bin/env python3
"""Install the AirCypher-JP data package from Zenodo into this repository.

The code (this repository) and the data (the Zenodo package) use the same
directory layout. This script copies each data file listed in the package's
SHA256SUMS-DATA.txt to the same path here, after checking its SHA-256. It
never overwrites a file whose content differs, unless --force is given.

Needs only the Python standard library.

    python3 scripts/install_data.py AirCypher-JP-Data-1.0.zip
    python3 scripts/install_data.py path/to/AirCypher-JP-Data-1.0/   # unzipped
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
SUMS = 'SHA256SUMS-DATA.txt'


class Source:
    """A data package, either as the Zenodo zip or as an unzipped folder."""

    def __init__(self, path: Path):
        self.zip = None
        if path.is_file():
            self.zip = zipfile.ZipFile(path)
            tops = {n.split('/', 1)[0] for n in self.zip.namelist()}
            if len(tops) != 1:
                raise SystemExit(f'{path}: expected one top-level folder, found {sorted(tops)}')
            self.prefix = tops.pop() + '/'
        elif path.is_dir():
            self.dir = path
        else:
            raise SystemExit(f'{path}: no such file or folder')

    def read(self, rel: str) -> bytes:
        if self.zip is not None:
            try:
                return self.zip.read(self.prefix + rel)
            except KeyError:
                raise SystemExit(f'the package has no {rel}') from None
        p = self.dir / rel
        if not p.is_file():
            raise SystemExit(f'the package has no {rel}')
        return p.read_bytes()


def safe(rel: str) -> bool:
    p = PurePosixPath(rel)
    return bool(rel) and not p.is_absolute() and '..' not in p.parts and '\\' not in rel


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('package', type=Path, help='the Zenodo zip or its unzipped folder')
    ap.add_argument('--force', action='store_true',
                    help='replace files whose content differs from the package')
    args = ap.parse_args()

    src = Source(args.package)
    sums_bytes = src.read(SUMS)
    entries = []
    for line in sums_bytes.decode('utf-8').splitlines():
        if not line.strip():
            continue
        digest, _, rel = line.partition('  ')
        if len(digest) != 64 or not safe(rel):
            raise SystemExit(f'{SUMS}: malformed entry {line!r}')
        entries.append((rel, digest))

    planned, unchanged, conflicts = [], 0, []
    for rel, digest in entries:
        data = src.read(rel)
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f'{rel} does not match its digest in {SUMS}; '
                             'download the package again')
        dst = ROOT / rel
        if dst.is_file():
            if hashlib.sha256(dst.read_bytes()).hexdigest() == digest:
                unchanged += 1
                continue
            conflicts.append(rel)
        planned.append((rel, data))

    if conflicts and not args.force:
        print(f'{len(conflicts)} files here differ from the package, e.g. '
              f'{conflicts[:3]}', file=sys.stderr)
        print('Nothing was copied. Re-run with --force to replace them '
              '(for example after scripts/reproduce_figures.py rewrote the figure PDFs).',
              file=sys.stderr)
        return 1

    for rel, data in planned:
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
    (ROOT / SUMS).write_bytes(sums_bytes)
    print(f'{len(entries)} data files checked: {len(planned)} installed, '
          f'{unchanged} already present')
    print('Next: python3 scripts/verify_artifact.py')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
