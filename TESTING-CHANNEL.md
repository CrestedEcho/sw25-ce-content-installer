# CE Testing content channel

This branch contains canonical source data, unchanged on the stable namespace, to
keep future data changes easy to promote. The dedicated testing workflow stages
and verifies a separate module using `tools/stage-testing.py`. It never publishes
to the stable latest release.

- Test module ID: `sw25-compendium-test`
- Required game system: `sw25-ce-test`
- Install/update manifest: https://raw.githubusercontent.com/CrestedEcho/sw25-ce-content-installer/testing-manifest/module.json
- Test system manifest: https://raw.githubusercontent.com/CrestedEcho/sw25-ce/refs/heads/testing-manifest/system.json

After installing the CE Testing system alongside stable, create a disposable
world using CE Testing. Enable only this testing module in that world. Check for
updates normally via Setup; the manifest branch advances only after a verified
prerelease succeeds. Every push to `testing` automatically builds the next
independent test version. The release tag is `testing-v<version>`; the normal
stable release tag sequence and stable latest URL are unaffected.

Namespace substitution occurs in the staging copy of all pack JSON, including
flag keys, UUID links, image paths and system references. Document/pack IDs and
game content stay stable-shaped; no live Foundry data migrations are involved.
Use the standard release workflow only on the stable main branch, never manually
dispatch it on this testing branch. Promote selected canonical content changes,
not generated staging data or manifest branch, to stable only after review.

## Testing Adventurers
The testing branch includes a separate Actor pack, **Testing Adventurers**,
with 24 playable characters: twelve major classes represented at level 5 and
level 10, and each of the thirteen minor classes represented once at each
of those levels. Use these characters in a disposable testing world to
exercise their class sheets, techniques, resources, spells, equipment,
and combat flows at different tiers. The test fixtures are not campaign PCs.

In Foundry, enable CE Testing Compendium and open Compendium Packs > Testing
Adventurers (Testing) > Testing Adventurers. Import the actor(s) into your
world. Preserve document IDs when available and only if no ID conflict exists.
The optional Token Flip integration sets the prototype token's idle and
combat faces and provides manual unconscious and dead faces. All four faces
refer to the same actor. If an import assigns a different actor ID, open
Prototype Token > Configure Token Flip, choose that imported actor for each
face and save the prototype token (do not change intentionally transforming
actors). If needed, drag out a fresh token after changing the prototype.
Token Flip is not required for the compendium: the portrait and idle token
still work without it.

Validation includes a build-time roster, class-level, folder, embedded-item,
image, and passive LevelDB check. Actual rendering and optional Token Flip
behavior must still be checked in Foundry V14.

## Expanded equipment (Testing 6)

- **Items & Equipment → Expanded Sword World 2.5 Items**: 422 added entries with original concise summaries and source citations, 20 usable Mako Stone capacities, specific equipment profiles, and clearly labeled campaign, restricted, and reference sections. Existing items remain intact. For variable/restricted values, the native price is blank and the acquisition information is in the description.
- **Optional Legacy 2.0 (Testing) → 2.0 Legacy Equipment — 2.5 Conversions**: 661 optional records, separately packaged, with GM-only pack visibility by default. Native base equipment profiles are used only when verified; special effects and 86 reference-only entries need GM adjudication. Import selected legacy items to the world only if you choose to allow them.
- No migration is necessary. Update the testing compendium package through Foundry Setup, enable it in your disposable testing world, and open the Compendiums sidebar. Existing actor-owned copies are not silently replaced. The live campaign and stable manifest are unchanged.

Coverage and generation details: [2.5 items](tools/item-expansion/README.md) and [legacy conversions](tools/legacy-items/README.md). Both catalogs are generated before the testing pack build and checked for cross-edition collisions.
