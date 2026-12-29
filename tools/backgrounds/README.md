# Native Birth & Backgrounds (CE Testing only)

The factual catalog is the existing character-builder `data/backgrounds-data.mjs` data, converted to JSON without modifying the rows. It covers 570 source rows across 41 ancestral tables, with 583 class alternatives. The generator materializes these as native `background` Items with stable SHA-derived document IDs and stable `birthId` values (`race-slug-zero-based-source-row-index`). Table and roll qualifiers disambiguate same-named births.

The source abbreviations were checked against the owner's reference-library book editions: **505 Sword World 2.5 rows** are tagged `2.5`, and **65 Sword World 2.0 rows** from Cardia Grace, Ignis Blaze, Raxia God Book, Lumiere Legacy, Barbarous Book and Barbarous Tales are tagged `legacy/reference`, in separate race folders under a distinct edition group. The source signature only asserts the builder dataset/table and edition, not a new page-by-page transcription of all published tables. Warlock is retained as an unresolved legacy class reference (empty UUID), not guessed to be a 2.5 class. User-supplied homebrew ancestries do not receive an inferred birth table from prefix matching. Exact base names, source race names/slugs and explicit native baseRace metadata identify valid variants (including the three Sentian sword variants).

All original values survive: 11 rows containing a zero base, one Human Adventurer row with three 2d bases, each starting-class AND/OR relationship, XP and source roll field. Unspent XP plus 1st-level class cost equals 3,000 for every resolved class alternative. Existing race/class documents are read for exact name/UUID and portrait reuse; absent local art falls back to Foundry's core book icon. No compendium art is generated.

The pack is only added to the isolated testing-stage manifest after namespace transformation. It requires System Testing 15 so the native Item type is available. Existing pack IDs and stable source manifest are unchanged. The generator uses namespace-qualified class UUIDs derived from the staged manifest, not hardcoded testing UUIDs. To promote in the future, deliberately change the stage-only guard and dependency/folder policy as part of the native system release, keeping these document IDs unchanged.

Commands:
- `python tools/backgrounds/generate.py <isolated CE Testing stage>`
- `python tools/backgrounds/verify.py <isolated CE Testing stage>`
- normal `tools/build.sh` levelDB pack compilation and manifest verification
