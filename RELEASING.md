# Releasing this module

Everything here was verified against Foundry **14.360** and system **sw25-ce 3.0.0-ce.38**.

## 1. How a module is recognised

- Folder name **must equal** `id` in `module.json`. Foundry logs *"Invalid module … detected in directory"* and drops it otherwise.
- Required manifest keys: `id`, `title`, `description`, `version`.
- `compatibility.minimum` / `verified` gate whether Foundry will load it at all.
- Unknown manifest keys are not fatal — they produce a warning in the Setup screen.
- `readme` and `license` are asset fields: the files **must exist**, or the manifest fails validation.

## 2. Build

```bash
npm i -g @foundryvtt/foundryvtt-cli     # provides `fvtt`
tools/build.sh                          # _source/*.json -> packs/<pack> (LevelDB)
tools/sort-folders.py --apply            # renumber folder order inside every pack
tools/install.sh                        # rsync into <Data>/modules/sw25-compendium
```

`packs/` is generated and git-ignored. `_source/` is the source of truth: one JSON file
per document, so changes are reviewable in a diff instead of hidden in a LevelDB blob.

To pull newer content out of the live world first:

```bash
fvtt package unpack <pack> --in <Data>/worlds/<world>/packs --out _source
```

`--in` is the **parent** directory; the CLI appends the pack name. Copy the pack out of the
world and delete the copied `LOCK` first — Foundry holds the live one open.

## 3. Verify before shipping

```bash
node ../../scripts/fvtt-pack-census.mjs packs/<pack>   # document counts by type
python3 tools/stage-art.py                             # art report: refs, size, missing files
```

A round-trip check: unpack the built pack and confirm the document count equals `_source/`.
Note that raw LevelDB key counts exceed file counts — embedded items and journal pages live
inside their parent document, so `sw-monsters` is 1,076 files / 3,151 keys.

## 4. Art

`tools/stage-art.py` reports what documents point at. With `--apply` it copies the referenced
files into `assets/` (optionally resampled) and rewrites the JSON paths to
`modules/sw25-compendium/assets/…`, which is the only form that resolves on someone else's
install. Commit before running `--apply` so the rewrite is a `git diff` away from undone.

Core icons (`icons/` prefix) and anything under `systems/` are **not** shipped — they belong
to the app and the game system.

## 5. Package it

A release attaches exactly two files:

| File | Purpose |
|---|---|
| `module.json` | The manifest users' installers poll for updates. Must carry the final `version`. |
| `module.zip` | The module folder contents (with `module.json` at the zip root). |

```bash
zip -r module.zip module.json packs assets README.md LICENSE.md
```

Then the manifest's own pointers must resolve:

```json
"url":      "https://github.com/<you>/sw25-compendium",
"manifest": "https://github.com/<you>/sw25-compendium/releases/latest/download/module.json",
"download": "https://github.com/<you>/sw25-compendium/releases/latest/download/module.zip"
```

`releases/latest/download/<file>` is the stable URL — never link a tag-specific URL in the
manifest, or update checks silently stop working.

## 6. Installation for end users

**Install System → Manifest URL:**
`https://github.com/CrestedEcho/sw25-ce/releases/latest/download/system.json`

**Install Module → Manifest URL:**
`https://github.com/CrestedEcho/sw25-compendium/releases/latest/download/module.json`

Or a public listing at `https://foundryvtt.com/packages/sw25-compendium` once submitted
(package listing form on foundryvtt.com; needs a public repo with a stable manifest URL).

## 7. Behaviour to remember when testing

- A module folder is **instance-wide**; enablement is **per world**. Dropping it in changes
  nothing until it is enabled in *Manage Modules*.
- Enabling writes the flag immediately, but the module's code and packs are only read on the
  next **world reload**. "Enabled" ≠ "loaded".
- After changing the pack set, verify the registry rather than the folder on disk:
  `game.packs.filter(p => p.metadata.packageName === "sw25-compendium").length` should equal the
  number of packs in `module.json`, and no registered pack should report an index size of 0.
- Compendium packs must declare `system` whenever their type is Actor, Item or Adventure.
- **A module's pack list is read at Setup, not at world load.** Ship a release that adds,
  removes or renames a pack and a world that is already running keeps advertising the old
  list: a removed pack opens as an empty sidebar entry, and Foundry quietly creates an empty
  LevelDB directory for it (5.5 KB of `CURRENT`, `LOCK`, `LOG`). Nothing is corrupt — the
  registry is simply stale. Returning to Setup and launching again re-reads every
  `module.json`; only then do the new packs appear and the ghost ones vanish.
- Module JavaScript only runs in the game view — never on Setup or Join screens.

## 8. Class technique grants

A class item grants techniques through `system.autoFeats`, and each pick is stored as a **slug**
(`beetleskin`) unless the entry carries a UUID. The system resolves that slug in
`systems/sw25-ce/module/rules/grants.mjs` → `resolveRef()`.

The resolver shipped in ce.38 searched only packs owned by the system
(`p.metadata.packageName === "sw25-ce"`), and the system ships no item packs — so every technique
grant in every module failed with `console.warn("grant not found")` and nothing reached the sheet.
The fix searches the most local copy first: the world's Items sidebar, then world packs, then
module packs, then system packs:

```js
const packs = game.packs
  .filter((p) => p.documentName === "Item" && (p.metadata.system === SYS || p.metadata.packageName === SYS))
  .sort((a, b) => rank(a) - rank(b));   // world 0, module 1, system 2
```

Ship that before advertising technique packs, or classes will appear to grant nothing.

Content rules that keep grants resolvable:

- **One document per technique slug, in one pack.** Two packs carrying the same slug make the
  resolution order decide which one a player receives.
- **`optionsMinLevel` must match the document's own `system.level`.** Run
  `tools/audit-technique-links.py`; it fails on a phantom ref, an ambiguous slug or a wrong gate.
- **Barbarous arts are not picks.** An infusion grants the art, so the class offers infusions and
  the arts stay browsable content. Where an art shares a name with an infusion, the art takes a
  `-art` slug.

## 9. Rights

Content is derived from *Sword World 2.5* (© Group SNE / KADOKAWA). See `LICENSE.md`.
