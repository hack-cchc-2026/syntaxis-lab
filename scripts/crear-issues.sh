#!/usr/bin/env bash
# Crea labels e issues en GitHub desde scripts/issues.json usando gh y jq.
# Uso (desde la raíz del repo): bash scripts/crear-issues.sh
# Es idempotente: si ya existe un issue con el mismo título, lo salta.
set -euo pipefail
REPO="hack-cchc-2026/syntaxis-lab"
jq -r '.[].labels[]' scripts/issues.json | sort -u | while read -r l; do gh label create "$l" --repo "$REPO" --force >/dev/null; done
existentes=$(gh issue list --repo "$REPO" --state all --limit 500 --json title --jq '.[].title')
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
n=$(jq length scripts/issues.json)
for ((k=0; k<n; k++)); do
  title=$(jq -r ".[$k].title" scripts/issues.json)
  if grep -qxF -- "$title" <<<"$existentes"; then echo "Ya existe: $title"; continue; fi
  jq -r ".[$k].body" scripts/issues.json > "$tmp"
  mapfile -t labs < <(jq -r ".[$k].labels[]" scripts/issues.json)
  ghargs=(); for l in "${labs[@]}"; do ghargs+=(--label "$l"); done
  gh issue create --repo "$REPO" --title "$title" --body-file "$tmp" "${ghargs[@]}"
done
