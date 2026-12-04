# Sword World 2.5 — Crested Echo edition content

Compendium content module for the **sw25-ce** game system: classes, races, feats, spells, class
techniques, items, monsters and rules reference, ready to drag into a world.

## Install

1. **System first** — in Foundry: *Install System → Manifest URL*:

   ```
   https://github.com/CrestedEcho/sw25-ce/releases/latest/download/system.json
   ```

2. **This module** — *Install Module → Manifest URL*:

   ```
   https://github.com/CrestedEcho/sw25-ce-content-installer/releases/latest/download/module.json
   ```

3. Enable **Sword World 2.5 Compendium** in *Manage Modules*, then reload the world. Enabling
   alone does not load the packs — Foundry reads them on the reload.

## What is inside

11 packs, 4,097 entries:

| Pack | Entries |
|---|---:|
| Classes | 25 |
| Races | 305 |
| Feats | 119 |
| Spells | 629 |
| Class Techniques (a folder per class) | 308 |
| Items & Equipment | 875 |
| Monster Loot | 799 |
| Resources | 61 |
| Monsters | 892 |
| Gods | 30 |
| Rules Reference | 54 |

The sidebar groups them as **Sword World 2.5** (classes, races, feats, spells, class techniques),
**Items & Bestiary**, and **Lore**.

Every class technique exists once, filed under its class and level inside the *Class Techniques*
pack, and reaches a character sheet through the class item's own grants — so a character with
Enhancer levels is offered exactly one copy of each technique it may learn.

## Building from source

`_source/` is the source of truth: one JSON document per file, so a change shows up in a diff
instead of hiding inside a LevelDB blob. `packs/` is generated and not committed.

```bash
npm i -g @foundryvtt/foundryvtt-cli
tools/build.sh              # _source/*.json -> packs/<pack>, then seals every pack
node tools/verify.mjs       # manifest, packs, types, image paths — must print PASS
tools/install.sh            # copy into <FoundryData>/modules/sw25-compendium
```

`tools/seal-packs.mjs` is not optional. `fvtt package pack` leaves a database whose MANIFEST does
not name the table it just wrote; Foundry opens packs passively and answers any error with its
repair routine, which moves the documents into `lost/` and leaves the pack empty. Sealing writes
the keys back through a batch and compacts, then proves it with the same passive open Foundry uses.

Three content tools do the same kind of job for the compendium itself:

```bash
tools/relink-techniques.py         # one copy per technique, a folder per class, class grants rebuilt
tools/audit-technique-links.py     # every class option must resolve to exactly one technique
tools/sort-folders.py --apply      # folder order inside every pack
```

## Layout

| Path | Purpose |
|---|---|
| `module.json` | Manifest. `id` must equal the folder name. |
| `_source/<pack>/*.json` | One JSON document per entry — the editable source of truth. |
| `packs/<pack>/` | Built LevelDB packs. Generated; not committed. |
| `tools/` | Build, seal, install, verify and content-repair scripts. |
| `RELEASING.md` | How modules work, how to cut a release. |
| `TESTING.md` | Fresh-world test checklist. |
| `CONTENTS.md` | Generated inventory of every pack. |

Never hand-edit `packs/`. To pull newer content out of a world:

```bash
fvtt package unpack <pack> --in <FoundryData>/modules/sw25-compendium/packs --out _source
```

## Version

Current release: **v0.3.0** — the download and its `module.json` live under
[Releases](https://github.com/CrestedEcho/sw25-ce-content-installer/releases/latest).

## Rights

Content is derived from *Sword World 2.5*, published by Group SNE and KADOKAWA. That material
remains theirs. This is an unofficial fan work, not affiliated with, endorsed by, or licensed by
them; the `sw25-ce` system itself is Crested Echo's own implementation. See `LICENSE.md` for the
full statement.
