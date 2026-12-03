# Sword World 2.5 Compendium (Foundry VTT module)

Compendium content for the **sw25-ce** Sword World 2.5 game system.

## Install (development)

```bash
./tools/build.sh                    # _source/*.json -> packs/*.db
ln -s "$PWD" <FoundryData>/modules/sw25-compendium
```

Then reload the world, open **Manage Modules**, enable *Sword World 2.5 Compendium*.

## Layout

| Path | Purpose |
|---|---|
| `module.json` | Manifest. `id` must equal the folder name. |
| `_source/<pack>/*.json` | One JSON document per entry — the editable source of truth. |
| `packs/<pack>/` | Built LevelDB packs. Generated; not committed. |
| `tools/build.sh` | Rebuilds every pack from `_source/`. |

## Editing content

Never hand-edit `packs/`. Edit `_source/`, then rebuild:

```bash
fvtt package unpack <pack> --in <FoundryData>/modules/sw25-compendium/packs --out _source
```

## Licensing

Sword World 2.5 is © Group SNE / KADOKAWA. See `LICENSE.md`.
