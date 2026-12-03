#!/usr/bin/env bash
# Sync the built module into the local Foundry data directory.
# Foundry only rescans packages on a world reload / setup screen refresh.
set -euo pipefail
cd "$(dirname "$0")/.."
DATA="${FOUNDRY_DATA:-/mnt/storage/FoundryVTT/Data}"
DEST="$DATA/modules/$(basename "$PWD")"
mkdir -p "$DEST"
rsync -a --delete --delete-excluded --exclude 'node_modules' --exclude '.git' --exclude '_source' ./ "$DEST/"
echo "installed -> $DEST"
