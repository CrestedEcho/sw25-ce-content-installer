# Sword World 2.5 testing inventory expansion

The authored catalog consists of original concise summaries, names, published values, and source citations. It does not ship the reference books or extracted book text. Coverage traces the 351 inventory audit rows and 36 Monstrous Lore sacrifice rows, including existing aliases. The existing compendium IDs and art remain intact. This generator is testing-stage only; it writes deterministic new IDs and assets into the staged inventory pack, not the source tree or live world.

Run after the testing manifest and source namespace conversion, before packing:

```sh
python tools/item-expansion/generate.py /path/to/sw25-compendium-test
python tools/item-expansion/verify.py /path/to/sw25-compendium-test
```

The staged report records all additions, artwork paths, and audit dispositions. Native equipment profiles are populated when a verified printed table exists; simple two-grip items support native switching. Special school prerequisites, conditional/dynamic effects, alternate modes beyond a simple grip switch, and campaign/replay procedures are explicit manual-adjudication content, not newly invented automation. Reference-only records are non-equippable; unavailable prices are not presented as normal shop costs. Where a source price is variable, use the cited procedure rather than the blank native price. Campaign and unofficial replay material is separated from ordinary equipment. Summoning offerings specify purchase cost rather than replacing existing monster-loot resale. Existing Mako Stone band references remain for compatibility; the new 1–20 MP consumables work with the spell payment engine. Future extensions should add catalog rows with audited provenance, never overwrite existing IDs.

Art uses existing matching items where available, otherwise original scalable loot/equipment motifs with named subjects, colors, and rank cues. No official artwork is shipped by the generator.
