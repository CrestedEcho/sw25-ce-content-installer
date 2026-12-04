# Testing checklist

Run `node tools/verify.mjs` first — it checks the manifest, opens every pack and
confirms each image the documents reference exists. It must print `PASS`.

## 1. Make a throwaway world

1. In Foundry, open the game menu → **Return to Setup**.
2. **Create World** → title `Compendium Test`, game system **Sword World 2.5 (CE Edition)**.
3. **Launch World**, then join as **Gamemaster** (a new world has one GM account, no password).

A fresh world holds no compendium packs of its own, so anything you see in the
Compendium tab came from the module.

## 2. Enable the module

**Settings → Manage Modules → Sword World 2.5 Compendium → Save Module Settings**,
then accept the reload. Enabling alone does not load anything — the packs are read
on the reload.

## 3. What you should see

The **Compendium** tab should show one folder group with four folders:

| Folder | Packs | Contents |
|---|---|---|
| Sword World 2.5 | 4 | Classes, Races, Feats, Spells |
| Class Techniques | 8 | one pack per class: Alchemist, Bard, Dark Hunter, Enhancer, Geomancer, Heritor, Rider, Tactician |
| Items & Bestiary | 4 | Items & Equipment, Monster Loot, Resources, Monsters |
| Lore | 2 | Gods, Rules Reference |

Expected document counts:

| Pack | Pack | Pack |
|---|---|---|
| Classes 32 | Races 349 | Feats 121 |
| Spells 781 | Items 1000 | **Monsters 1074** |
| Monster Loot 801 | Resources 70 | Gods 33 |
| Rules Reference 60 | Alchemist Evocations 29 | Bard Songs 38 |
| Dark Hunter 31 | Enhancer 33 | Geomancer 30 |
| Heritor Infusions 102 | Rider 34 | Tactician 57 |

(Counts are pack files, folders included; **Monsters** is 892 creatures in 182 folders.)

## 4. Spot checks that catch real breakage

- Open **Monsters** → a creature opens without an error and its portrait renders.
- Drag a monster onto a scene — its token appears.
- Open **Spells** → pick any spell, check the description and the cast block.
- Drag a race from **Races** onto a blank character sheet.
- Give a character a class that learns techniques (Enhancer, Geomancer, Rider, Tactician,
  Dark Hunter, Heritor, Alchemist, Bard) and level it up — the sheet should prompt for a
  technique and the granted item should appear on the sheet. A technique that silently fails
  to appear is the grant resolver, not the pack: see RELEASING.md.
- Open **Rules Reference** → journal pages render, no "page not found".

## 5. Report back

Anything worth knowing:

- a pack that shows fewer entries than the table above
- an item or journal that fails to open, or a blank page
- a missing/broken image (these should all resolve on this machine)
- anything in the browser console (F12) at the moment it goes wrong

## Rebuilding after changes

```bash
tools/build.sh          # _source -> packs
tools/install.sh        # sync into <Data>/modules/sw25-compendium
node tools/verify.mjs   # re-check
```

Then reload the world. A world that is already open keeps serving the packs it
read at load time, so edits only appear after a reload.

## Not done yet

The documents point at `assets/sw25-content/…` in this machine's data root, which
works here but **not** on anyone else's install. Before publishing, run:

```bash
python3 tools/stage-art.py --apply --resize 512x768 --quality 80
```

which copies the referenced art into `assets/` and rewrites those paths to
`modules/sw25-compendium/assets/…` (~69 MB).
