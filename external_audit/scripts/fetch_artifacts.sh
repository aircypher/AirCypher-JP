#!/usr/bin/env bash
# Fetch every upstream artifact at the exact revision this study used.
# Nothing upstream is modified; repositories are cloned read-only and left alone.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p external results evidence
cd external

clone_at () {  # url dir commit
  if [ ! -d "$2/.git" ]; then git clone --quiet "$1" "$2"; fi
  git -C "$2" fetch --quiet origin
  git -C "$2" checkout --quiet "$3"
  echo "  $2 @ $(git -C "$2" rev-parse HEAD)"
}

echo "-- git repositories --"
clone_at https://github.com/neo4j-labs/text2cypher.git   text2cypher     9d84a99596018178aaa876253fe5ebd29d69405c
clone_at https://github.com/Guoaibo/Text-to-CQL.git      Text-to-CQL     302267dd604ae7a505e5d548bdeda01ba49c4734
clone_at https://github.com/megagonlabs/cypherbench.git  cypherbench     94605181d12d9bc837f737a37b9d46471c2f3eff
clone_at https://github.com/endeavorXx/Mind-the-Query.git Mind-the-Query ec4054a1b7df7e6310efa95c56bb6e7cebc4d161
clone_at https://github.com/suraj-ranganath/PIPE-Cypher.git PIPE-Cypher   0f127208746eb1035d95803348cc5cde36d47d7e

echo "-- SpCQL dataset.zip (unpacked to a separate directory; the repo is untouched) --"
mkdir -p Text-to-CQL_dataset
unzip -q -o Text-to-CQL/dataset.zip -d Text-to-CQL_dataset

echo "-- Mind the Query paper (source of the artifact URL) --"
[ -f mindthequery.pdf ] || curl -sSL -o mindthequery.pdf https://aclanthology.org/2025.emnlp-industry.133.pdf

echo "-- HuggingFace datasets --"
python3 - <<'PY'
from huggingface_hub import snapshot_download
PINS = {
    "neo4j/text2cypher-2024v1":   ("hf_text2cypher-2024v1", "d9f15541ab2f99a0f54797a0109b50663554f512"),
    "neo4j/text2cypher-2025v1":   ("hf_text2cypher-2025v1", "d88b8a7d477c8c1809218f6c566bd31f1ad1e504"),
    "megagonlabs/cypherbench":    ("hf_cypherbench",        "efdfde14c04fe174b4960544c1b1001530e2a178"),
}
for repo, (d, rev) in PINS.items():
    p = snapshot_download(repo_id=repo, repo_type="dataset", revision=rev, local_dir=d)
    print(f"  {d} @ {rev}")
PY
echo "-- PIPE-Cypher benchmark release (pinned dataset revision, never main) --"
PIPE_REV=a9ecdf6bed7e965b113b30b8b926cb46f2bac507
PIPE_DIR=hf_pipecypher-benchmarks
PIPE_BASE=https://huggingface.co/datasets/suraj-ranganath/PIPE-Cypher-benchmarks/resolve/${PIPE_REV}
for f in PIPE_CYPHER_HF_MANIFEST.json README.md \
         finbench_snb_full_qwen9b/all.jsonl finbench_snb_full_qwen9b/train.jsonl \
         finbench_snb_full_qwen9b/dev.jsonl finbench_snb_full_qwen9b/test.jsonl \
         finbench_snb_full_qwen9b/manifest.json finbench_snb_full_qwen9b/stats.json \
         icij_offshoreleaks_target100/all.jsonl icij_offshoreleaks_target100/train.jsonl \
         icij_offshoreleaks_target100/dev.jsonl icij_offshoreleaks_target100/test.jsonl \
         icij_offshoreleaks_target100/manifest.json icij_offshoreleaks_target100/stats.json; do
  mkdir -p "${PIPE_DIR}/$(dirname "$f")"
  curl -sSLf --retry 3 -o "${PIPE_DIR}/${f}" "${PIPE_BASE}/${f}"
done
echo "  ${PIPE_DIR} @ ${PIPE_REV}"

# Fail loudly rather than scanning a drifted release. Two independent checks:
# our recorded digests, then the publisher's own manifest shipped in the same
# revision.
echo "-- verifying PIPE-Cypher checksums --"
sha256sum -c ../scripts/pipecypher_files.sha256 --quiet || {
  echo "FATAL: PIPE-Cypher file digests do not match scripts/pipecypher_files.sha256." >&2
  echo "       The pinned revision is immutable, so a mismatch means a corrupt or" >&2
  echo "       substituted download. Refusing to continue." >&2
  exit 1
}
python3 - <<'PY'
import hashlib, json, pathlib, sys
d = pathlib.Path("hf_pipecypher-benchmarks")
man = json.loads((d / "PIPE_CYPHER_HF_MANIFEST.json").read_text())
bad = []
for entry in man["files"]:
    p = d / entry["path"]
    if not p.is_file():
        continue                      # files this audit does not read
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != entry["sha256"] and entry["path"] != "README.md":
        bad.append(f'  {entry["path"]}: got {got}, publisher manifest says {entry["sha256"]}')
if bad:
    print("FATAL: files disagree with the publisher manifest:", *bad, sep="\n", file=sys.stderr)
    raise SystemExit(1)
print("  12 data files match the publisher manifest "
      "(README.md excluded: HF adds the dataset-card front matter)")
PY
echo "-- done --"
