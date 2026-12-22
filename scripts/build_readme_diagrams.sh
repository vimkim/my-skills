#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
archify="${ARCHIFY:-$HOME/.agents/skills/archify}"

if [[ ! -f "$archify/bin/archify.mjs" || ! -f "$archify/bin/export-svg.mjs" ]]; then
  echo "error: Archify tools not found under $archify (set ARCHIFY=/path/to/archify)" >&2
  exit 1
fi

tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir:?}"' EXIT

cd "$repo_root"
node "$archify/bin/archify.mjs" finalize workflow \
  assets/readme/source/how-it-works.json \
  "$tmpdir/how-it-works.html" \
  --repo-root . \
  --quality showcase \
  --json

rm -f assets/readme/how-it-works-light.svg assets/readme/how-it-works-dark.svg
node "$archify/bin/export-svg.mjs" "$tmpdir/how-it-works.html" assets/readme/how-it-works-light.svg light
node "$archify/bin/export-svg.mjs" "$tmpdir/how-it-works.html" assets/readme/how-it-works-dark.svg dark
