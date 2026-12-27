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
