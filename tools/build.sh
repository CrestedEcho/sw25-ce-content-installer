#!/usr/bin/env bash
# Build every compendium pack in _source/ into packs/ (LevelDB).
# Requires: npm i -g @foundryvtt/foundryvtt-cli   (or set FVTT to its path)
set -euo pipefail
cd "$(dirname "$0")/.."

FVTT="${FVTT:-fvtt}"
[ -x "$FVTT" ] || FVTT="$(command -v fvtt || echo "")"
if [ -z "$FVTT" ]; then echo "fvtt CLI not found. npm i -g @foundryvtt/foundryvtt-cli" >&2; exit 1; fi

for src in _source/*/; do
  pack="$(basename "$src")"
  echo "== packing $pack"
  rm -rf "packs/$pack"
  mkdir -p packs
  "$FVTT" package pack "$pack" --in "_source/$pack" --out packs
done
echo "done. packs/ = $(ls -1 packs | wc -l) pack(s)"
