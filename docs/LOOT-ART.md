# Loot artwork (CE Testing)

The testing package stage executes `tools/loot-art/generate.py` after namespace conversion and before building the LevelDB packs. It creates original, item-specific SVG inventory icon files under `assets/icons/loot/<family>/` and reuses exact matching item portraits where available (plus explicit Mako Stone, Unicorn Horn and Material Card variants). The icon family uses enamel framing consistent with ability artwork, large tangible silhouettes for the harvested object, colors from named material/effect characteristics and small visual accents for condition, species and provenance. A rare/fine horn for example is a horn, not an abstract bag or unrelated monster portrait. Shared item names and semantically equivalent variants can share the same visual. Artwork is vector iconography, not individually painted full scenes. All illustrations are authored here without external art or network dependencies.

Coverage: 799 loot Items; 776 new original item SVGs, 1 explicit neutral no-loot illustration, and 23 references to existing meaningful inventory art. All 2,588 monster loot table rows (2,138 linked items and 450 Nothing outcomes) receive `system.sb.loot.<row>.img` path; 2,075 source-linked embedded loot copies receive the same image as their source. `img` is optional for world/custom rows, allowing the sheet's normal linked-item/no-image fallbacks. “Nothing” remains a non-item outcome; no document or value is added. `assets/icons/loot/catalog.json` records each source key, icon path, type, color, semantic design direction and whether art was reused. No unresolved generic-review classifications remain.

Only the stage's image fields change; all source records, roll ranges, price, material card, ownership, item ID, source UUID, and embedded IDs stay intact. Existing portraits/tokens are untouched. The original stable release workflow does not run the generator. The optional path is an independently namespaced testing module reference (`modules/sw25-compendium-test/assets/icons/loot/...` or existing item art path in that module).

## Verification

```sh
python3 tools/stage-testing.py /new/stage/sw25-compendium-test 0.3.9-testing.5 testing-v0.3.9-testing.5
python3 /new/stage/sw25-compendium-test/tools/loot-art/generate.py /new/stage/sw25-compendium-test --verify-only
```

The staging hook automatically validates all image paths, independent SVG XMLs, every source item link, every loot table outcome, and each embedded copy. Foundry's live NPC/monster sheet and chat cards still need an in-game smoke test, including custom manually authored rows and granted inventory items.
