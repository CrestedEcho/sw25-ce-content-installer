# Sword World 2.5 — Crested Echo edition content

[![Latest release](https://img.shields.io/github/v/release/CrestedEcho/sw25-ce-content-installer?label=release&color=7a3b2e)](https://github.com/CrestedEcho/sw25-ce-content-installer/releases/latest)
[![Foundry](https://img.shields.io/badge/Foundry-v14-3b5a7a)](https://foundryvtt.com)
[![System](https://img.shields.io/badge/system-sw25--ce-5a7a3b)](https://github.com/CrestedEcho/sw25-ce)
[![Licence](https://img.shields.io/badge/content-fan%20work-b08d4a)](LICENSE.md)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-buy%20me%20a%20coffee-ff5e5b?logo=kofi&logoColor=white)](https://ko-fi.com/crestedecho72062)

The compendium that fills out the **sw25-ce** — Sword World 2.5, Crested Echo edition — game
system for Foundry VTT. Classes, races, feats, spells, class techniques, items, monsters and
rules reference, with the art, ready to drag onto a sheet.

![Sword World 2.5 — Crested Echo edition compendium for Foundry VTT](docs/img/banner.png)

## Release 0.4.0

Requires CE.45 (Foundry v14). Includes expanded 2.5 items, native birth/background records, reviewed spell metadata, illustrated ability and loot thumbnails, deity portraits, individually linked multi-pose testing adventurers, and the separate optional 2.0 conversion catalog. Testing Adventurers are GM fixtures, not additional player characters; legacy and unverified entries remain optional. Existing package, pack, and document IDs are preserved.

## Install

1. **The system first** — *Install System → Manifest URL*:

   ```
   https://github.com/CrestedEcho/sw25-ce/releases/latest/download/system.json
   ```

2. **This module** — *Install Module → Manifest URL*:

   ```
   https://github.com/CrestedEcho/sw25-ce-content-installer/releases/latest/download/module.json
   ```

3. Enable **Sword World 2.5 Compendium** in *Settings → Manage Modules*, then reload the world.
   Enabling alone does not load anything: Foundry reads the packs on the reload.

## What is inside

**11 packs · 4,097 entries · 586 folders**, grouped in the sidebar as *Sword World 2.5*,
*Items & Bestiary* and *Lore*.

![Pack and folder structure](docs/img/structure.png)

| Pack | Entries | Pack | Entries |
|---|---:|---|---:|
| Classes | 25 | Items & Equipment | 875 |
| Races | 305 | Monster Loot | 799 |
| Feats | 119 | Resources | 61 |
| Spells | 629 | Monsters | 892 |
| Class Techniques | 308 | Gods | 30 |
| | | Rules Reference | 54 |

## Testing-channel deity and effects update

The testing Gods pack includes 41 source-cited journals with original divine portraits and matching thumbnails (11 new entries, including explicitly separate local traditions and legacy references). Existing deity and spell IDs are preserved; the 150 existing specialist spell references link to their matching compendium items. Reference-only traditions are not presented as ordinary Priest options. The testing spell-effect audit also adds verified numeric changes, fixes an unsafe generic damage modifier, and marks special cases requiring GM adjudication.

## How the content works

### One document per technique, sorted into folders

Class techniques used to be one compendium per class, with an aggregate pack duplicating 225 of
the documents. Both are gone. There is **one Class Techniques pack**, and every technique appears
in it **once**, filed under the class that learns it and then by level:

```
Class Techniques
├── Alchemist Evocations   → Level 1 · 5 · 10
├── Bard Songs             → Spellsongs · Finales
├── Dark Hunter Techniques → Level 1 · 5 · 10
├── Enhancer Techniques    → Level 1 · 5 · 10
├── Geomancer Techniques   → Level 1 · 5 · 10
├── Heritor Infusions      → Basilisk / Common / Diablo / Drake / Scissorscorpion → levels
├── Rider Techniques       → Level 1 · 5 · 10
└── Tactician Techniques   → Maneuvers / Stratagems → levels
```

That matters because a class grants techniques by **slug**. Two copies of `beetleskin` meant the
resolver took whichever it found first, and a missing pack meant the pick silently granted
nothing. One document per slug is what makes the next part work.

### Techniques arrive through the class, not by hand

Drop a class on a character and level it; the game asks which technique you learn and puts it on
the sheet, tagged with where it came from. Here is a fresh character with Enhancer 5 and five
picks made — *Beetleskin, Antibody, Meditation, Cat's Eyes, Fire Breath*:

![A character sheet with granted techniques](docs/img/sheet-techniques.png)

Every class item carries its own option list, level-gated from each document's `system.level`, so
a level-1 Enhancer is offered only level-1 techniques and never the same one twice. Heritor offers
its 59 infusions; the 21 Barbarous arts in that pack are reference content, because an infusion is
what grants an art.

### Class Technique automation metadata (CE.44)

The technique pack now carries versioned, data-driven activation and effect metadata on all
308 existing technique documents, without modifying their rule descriptions, IDs, choice
gates or passive rule collections. It is designed for the system's separate **Post → Resolve →
Apply** cards and native ActiveEffects; owning a learned technique never activates a timed buff.
The system includes a canonical type-and-slug fallback so existing character-owned copies can
use the metadata without destructive replacement.

Reviewed arithmetic effects include common enhancements, song modifiers and Finale power
rolls, rank-based Evocations, straightforward stratagems, and selected Aspects. Conditional,
triggered, section-specific and complex effects explicitly retain manual adjudication rather
than being approximated as unconditional actor modifiers. Use the effect/technique's description,
GM verification and editable resource/expiry controls for those. Install a compatible CE.44
system containing the Techniques Engine to activate this functionality; older systems ignore the
extra flags.

### Art, and where it stands

The module bundles monster art (sheet portraits and map cut-outs), spell art, and artwork for many
items, weapons, armour and accessories. The 69 new WebP thumbnails use compact 256–384 px assets,
optimized for Foundry’s directories. Bundled documents point at `modules/sw25-compendium/assets/…`,
so they work on an install that never had the author’s data directory.

All 44 playable ancestry entries have bundled thumbnails cropped from the existing race portraits, and all 25 classes have distinctive emblems. The remaining placeholders include 261 separate racial ability cards, class techniques (308), monster loot (799), feats (72) and a handful of resources. **Filling them in is an ongoing process** — art is drawn and
dropped in as it's finished, so a missing picture is a placeholder rather than a broken link.

![Monsters in the compendium](docs/img/monsters.png)

![Item icons](docs/img/items.png)

## Building from source

`_source/` is the source of truth: one JSON document per file, so a change shows up in a diff
instead of hiding inside a LevelDB blob. `packs/` is generated and not committed.

```bash
npm i -g @foundryvtt/foundryvtt-cli
tools/build.sh              # _source -> packs, then seals every pack
node tools/verify.mjs       # manifest, packs, types, image paths — must print PASS
tools/install.sh            # copy into <FoundryData>/modules/sw25-compendium
```

`tools/seal-packs.mjs` runs inside the build and is not optional. `fvtt package pack` leaves a
database whose MANIFEST does not name the table it just wrote; Foundry opens packs passively and
answers any error with its repair routine, which moves the documents into `lost/` and leaves the
pack empty. Sealing writes the keys back through a batch and compacts, then proves it with the
same passive open Foundry uses.

Content tools:

```bash
tools/relink-techniques.py         # one copy per technique, a folder per class, class grants rebuilt
tools/audit-technique-links.py     # every class option must resolve to exactly one technique
tools/sort-folders.py --apply      # folder order inside every pack
tools/stage-art.py --apply --resize '512x512>' --quality 80   # bundle art, rewrite paths
tools/make-showcase.py             # regenerate the images in this README
```

| Path | Purpose |
|---|---|
| `module.json` | Manifest. `id` must equal the folder name. |
| `_source/<pack>/*.json` | One document per file — the editable source of truth. |
| `packs/<pack>/` | Built LevelDB packs. Generated; not committed. |
| `assets/` | 1,719 images the documents reference (43.6 MB). |
| `tools/` | Build, seal, install, verify and content-repair scripts. |
| `RELEASING.md` | How modules work, how to cut a release. |
| `TESTING.md` | Fresh-world test checklist. |
| `CONTENTS.md` | Inventory of every pack. |

Never hand-edit `packs/`. To pull newer content out of a world:

```bash
fvtt package unpack <pack> --in <FoundryData>/modules/sw25-compendium/packs --out _source
```

## Support the project

The compendium is free, and stays free. If it saves you an evening of typing stat blocks, you can
buy me a coffee — it goes straight back into the art and the data:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/crestedecho72062)

## Version

**[v0.4.0](https://github.com/CrestedEcho/sw25-ce-content-installer/releases/latest)** — the CE.45 companion release. The latest release always provides `module.json` and `module.zip`; use the release manifest rather than the source checkout. The compiled release materializes all 14 packs, including the native Birth & Backgrounds and optional legacy equipment catalogs.


## Rights

Content is derived from *Sword World 2.5*, published by Group SNE and KADOKAWA. That material
remains theirs. This is an unofficial fan work, not affiliated with, endorsed by, or licensed by
them; the `sw25-ce` system itself is Crested Echo's own implementation. See [LICENSE.md](LICENSE.md)
for the full statement.

### Testing-branch fixtures

The stable and separate CE Testing releases contain **Testing Adventurers**, a 24-character
Actor compendium for testing every major class at levels 5 and 10, with the
minor classes represented evenly. Import fixtures in a disposable world using the matching system,
then import the characters. Their portraits and idle tokens work without
Token Flip. If the optional Token Flip module is installed, four prototype
token faces (idle, combat, unconscious, dead) are available. When importing,
keep document IDs if permitted and there are no conflicts. If the imported
ID differs, reassign each face's actor to the new actor in Configure Token
Flip and save the prototype. Place a new token to test the updated prototype.
Do not use the fixture actors in your production campaign.
