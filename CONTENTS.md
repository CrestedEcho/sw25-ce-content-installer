# Module contents

`sw25-compendium` version **0.1.3** — Sword World 2.5 Compendium
Foundry 14+, requires system `sw25-ce`.

**17 packs · 4322 entries · 629 in-pack folders**

| Pack | id | Type | Entries | Contents | Folders |
|---|---|---|---:|---|---:|
| Classes | `sw-classes` | Item | 25 | 25 classes | 7 |
| Races | `sw-races` | Item | 305 | 261 race abilities, 44 races | 44 |
| Feats | `sw-feats` | Item | 119 | 119 feats | 2 |
| Spells | `sw-spells` | Item | 629 | 629 spells | 152 |
| Class Techniques | `sw25-class-techniques` | Item | 308 | 59 heritor infusions, 50 stratagems, 36 spell songs, 31 rider stunts, 30 enhancer arts, 28 essence weavings, 27 geomancer aspects, 26 alchemy techniques, 21 barbarous skills | 58 |
| Dark Hunter Techniques | `sw25-dark-hunter` | Item | 28 | 28 essence weavings | 3 |
| Enhancer Techniques | `sw25-enhancer` | Item | 30 | 30 enhancer arts | 3 |
| Geomancer Techniques | `sw25-geomancer` | Item | 27 | 27 geomancer aspects | 3 |
| Heritor Infusions | `sw25-heritor-infusions` | Item | 59 | 59 heritor infusions | 20 |
| Rider Techniques | `sw25-rider` | Item | 31 | 31 rider stunts | 3 |
| Tactician Techniques | `sw25-tactician` | Item | 50 | 50 stratagems | 7 |
| Items & Equipment | `sw-items` | Item | 875 | 274 misc items, 301 weapons, 167 accessories, 74 armour & shields, 54 consumables, 5 resources (Mako stones, charge crystal) | 125 |
| Monster Loot | `sw-monster-loot` | Item | 799 | 799 misc items | 2 |
| Resources | `sw-resources` | Item | 61 | 61 resources | 9 |
| Monsters | `sw-monsters` | Actor | 892 | 892 monsters | 182 |
| Gods | `sw-gods` | JournalEntry | 30 | 30 journal entries | 3 |
| Rules Reference | `sw25-rules` | JournalEntry | 54 | 54 journal entries | 6 |

- **Classes** — e.g. Rider, Conjurer, Fighter
- **Races** — e.g. Black Flame Master, Cat Transformation (Lv6), Darkvision
- **Feats** — e.g. Twin Strike, Enhanced Evocations II, Additional Songs III
- **Spells** — e.g. Extended Healing, Control Train, Another's Knowledge
- **Class Techniques** — e.g. Surging Offense III: True Aim, Beetleskin, Earthly Domain: Quicksand
- **Dark Hunter Techniques** — e.g. Soul Protection Seal, Type Infusion: Tear, Mind Binding Technique I
- **Enhancer Techniques** — e.g. Beetleskin, Sphinx Knowledge, Animal Shape
- **Geomancer Techniques** — e.g. Earthly Domain: Quicksand, Earthly Domain: Sand Shield, Heavenly Domain: Invisible Pavilion
- **Heritor Infusions** — e.g. Mana Release, Section Quick Reaction I, Tenacious Infusion II
- **Rider Techniques** — e.g. Trample, Improved Attack Obstruction, Balance
- **Tactician Techniques** — e.g. Surging Offense III: True Aim, Ironclad Defense IV: Castle Armor, Concentration II
- **Items & Equipment** — e.g. Balzer's Magic Sword, Piercing Drill, Scavenger Hat
- **Monster Loot** — e.g. Premium Magical Wood, 500G, Aromatic Bear Paws, 1200G, Bag of Silver, 30G
- **Resources** — e.g. Silver Bullet, Piercing Arrow/Quarrel (12), Mana Cartridge (XXI)
- **Monsters** — e.g. Talos Juggernaut, Cutting Torches, Knocker
- **Gods** — e.g. Eiryak, Asteria, Gurvazo
- **Rules Reference** — e.g. Area - Line, Spell Duration and Removal, Natural Environment

## Overlap between packs

**225 entries appear in two packs at once.** `Class Techniques` contains the contents of the six
per-class packs above it. The copies differ only in which folder they sit in and in `_stats`
timestamps — the game data (name, type, system, image) is identical, so a user browsing the
compendium sees each of those 225 twice.

| Aggregate pack | also in |
|---|---|
| Class Techniques | Heritor Infusions (59), Tactician (50), Rider (31), Enhancer (30), Dark Hunter (28), Geomancer (27) |

The aggregate holds three technique types that exist **nowhere else** — Alchemy Techniques (26),
Barbarous Skills (21), Spell Songs (36), 83 entries in total — so it cannot simply be dropped.

## Repository files

| Path | Contents |
|---|---|
| `module.json` | manifest: id, version, compatibility, 17 packs, 4 packFolders, system dependency |
| `packs/` | 17 built LevelDB packs, 8.9 MB |
| `_source/` | 4,973 JSON files, one per document (source of truth) |
| `tools/build.sh` | `_source` → `packs` |
| `tools/install.sh` | sync into `<Data>/modules/sw25-compendium` |
| `tools/verify.mjs` | manifest, packs, types, image paths — must print PASS |
| `tools/stage-art.py` | art report / bundle + path rewrite for public release |
| `README.md` | install and layout |
| `RELEASING.md` | how modules work, how to cut a release |
| `TESTING.md` | fresh-world test checklist |
| `LICENSE.md` | rights statement |
