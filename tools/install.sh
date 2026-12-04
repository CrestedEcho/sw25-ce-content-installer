#!/usr/bin/env bash
# Sync the built module into the local Foundry data directory.
# Foundry only rescans packages on a world reload / setup screen refresh.
set -euo pipefail
cd "$(dirname "$0")/.."
DATA="${FOUNDRY_DATA:-/mnt/storage/FoundryVTT/Data}"
DEST="$DATA/modules/$(basename "$PWD")"
mkdir -p "$DEST"
# Never let rsync write into an existing pack directory: it deletes files but keeps the
# directory, so a stale CURRENT/MANIFEST survives beside the new table and LevelDB then
# truncates the pack. Move the whole packs/ tree aside first and copy a clean one in.
if [ -d "$DEST/packs" ]; then
  OLD="$DEST/.packs-old-$(date +%H%M%S)"
  mv "$DEST/packs" "$OLD" 2>/dev/null && echo "old packs moved to $OLD"
fi
rsync -a --delete --delete-excluded --exclude 'node_modules' --exclude '.git' --exclude '_source' ./ "$DEST/"
rm -rf "$DEST"/.packs-old-* 2>/dev/null || true
echo "installed -> $DEST"
