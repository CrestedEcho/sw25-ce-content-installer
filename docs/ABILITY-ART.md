# Testing-only ability artwork

The testing release stage runs `tools/ability-art/generate.py` after namespace conversion and before packing. The staged compendium includes 1,332 independent SVG assets: 629 spells, 119 combat feats, 308 class techniques, 261 racial abilities, and 15 local Arcane fixture copies. All 871 embedded ability records in Testing Adventurers resolve to matching illustrations, including actor-local prepared Arcane records whose source spells are not yet in the compendium.

The original vector enamel artwork uses hand-authored SVG motifs, class/school-specific frame palettes, spell-effect colors, secondary effect emblems, and tier diamonds. `classify.py` contains exact art directions for figurative names and a concrete semantic vocabulary for the remaining titles. Bard and Geomancer art uses the effect as the large subject and the class-specific motif as a seal. `motifs.py` provides the original vector primitives. No external images, font, script, sprite slicing, or network dependencies are required. This is stylized RPG iconography, not 1,332 individually painted scenes. Identical ability names reused by different races or fixtures may intentionally share a visual design. Distinct ability names are verified not to produce identical visual definitions, ignoring accessibility title text.

Stable-shaped source IDs and records are preserved. The build generates individual SVG files and revises only the `img` reference for each relevant document in the testing copy, before LevelDB packaging. The stable installer workflow does not invoke the generator. Portraits, items, tokens, descriptions and rule text stay intact. Generated `assets/icons/abilities/catalog.json` lists exact source, motif composition, family and path per icon for future hand refinement and review. `verify.py` checks valid standalone SVG XML, unique assets, no executable/external references, no placeholder paths for covered records, embedded correspondence, and exact Token Flip markers.

## Small separately approved rule/link fixes included in source

- Test adventurer prototype tokens now explicitly mark all four existing self-referencing faces using `flags.sw25-ce.tokenFlipSelf` with `actorId` and `faceIds`, so the testing system can recognize them after import or actor duplication. No pose or existing face ID changes.
- Targeting Sight's existing prose (+1 Accuracy for one round, caster) is reflected in `system.status` on the canonical spell and its two fixture copies.
- Aimed Attack I has a named `attack.accuracy +1` declaration rule alongside the existing critical threshold rule; canonical and four fixture copies updated. Lethal Strike I has a named `attack.powerRoll +1` (declared melee) rule alongside existing risk; canonical and one fixture copy updated. Natural 2 and critical handling remains system responsibility.
- Tenacity's canonical and embedded prerequisites already correctly name Fighter, Grappler or Fencer level 5+, verified with no changes needed.

## Verify locally

```sh
python3 tools/stage-testing.py /new/stage/sw25-compendium-test 0.3.9-testing.4 testing-v0.3.9-testing.4
# The staging script executes and validates the generator automatically.
python3 /new/stage/sw25-compendium-test/tools/ability-art/verify.py /new/stage/sw25-compendium-test
```

The normal testing workflow then builds/seals all 12 packs and opens each passively, verifies image paths and actor records. A live Foundry UI smoke test still needs to be done in the user's testing world.
