#!/usr/bin/env python3
"""Normalize verified imported spell metadata in the isolated testing stage.

Do not run against a world. The stage source is versioned, not user-edited
Foundry documents. This script repairs only explicit, known placeholders and
copies of the same catalog record. Other fields and IDs remain untouched.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import sys

ALLOWED = frozenset(("level", "rangeshape", "castingTime", "preparationTime", "fairytype", "fairyprop", "cvalue"))
FAIRY_PROPS = {"earth": "fairyearth", "fire": "fairyfire", "water-ice": "fairyice",
               "wind": "fairywind", "light": "fairylight", "dark": "fairydark"}
SCHOOL_TYPES = {"truespeech": "sorcerer", "spiritualism": "conjurer", "divine": "priest",
                "magitech": "magitech", "fairy": "fairy", "nature": "druid",
                "summoning": "daemon", "abyssal": "abyssal"}
# The current catalog has exactly two absolute, non-default critical thresholds.
# Do not interpret the Magitech bullets' relative ±0/-1 as a spell crit value.
ABSOLUTE_CRIT = {"Shining Spot": 9, "Earth Hammer": 12}

def writer(doc, system):
    return doc.get("flags", {}).get(system, {}).get("data", {})

def normalize(doc, canon, stats):
    """Modify only verified empty/default native fields, return precise diff."""
    old = deepcopy(doc)
    s = doc["system"]
    level = canon["level"]
    assert isinstance(level, int) and 1 <= level <= 15, doc["name"]
    # A native value other than the known exporter-wide placeholder 1 is a
    # potentially intentional override. Preserve it; report for manual review.
    if s.get("level") in (None, "") or (s.get("level") == 1 and level != 1):
        s["level"] = level
    elif s.get("level") != level:
        stats["custom level retained"] += 1

    # Native rangeshape is a free-text source field; keep combined printed
    # range/shape exactly. Do not invent a numeric range or touch system.range.
    if not s.get("range") and not s.get("rangeshape") and canon.get("rangeArea"):
        s["rangeshape"] = canon["rangeArea"]
    for key in ("castingTime", "preparationTime"):
        if s.get(key) in (None, "") and canon.get(key):
            s[key] = canon[key]

    # Verified six contract elements from the catalog's explicit element field.
    if canon["school"] == "fairy" and s.get("type") == "fairy":
        e = canon.get("element")
        if e == "basic":
            expected = ("basicfairy", "")
        elif e == "special":
            expected = ("specialfairy", "")
        else:
            assert e in FAIRY_PROPS, doc["name"]
            expected = ("propfairy", FAIRY_PROPS[e])
        # The fixture generator used two invalid aliases; repair only known
        # alias combinations, not a valid custom contract.
        old_type, old_prop = s.get("fairytype") or "", s.get("fairyprop") or ""
        allowed_type = {"", expected[0]}
        allowed_prop = {"", expected[1]}
        if e == "basic": allowed_type.add("basefairy")
        if e == "water-ice": allowed_prop.add("fairywater-ice")
        if old_type in allowed_type and old_prop in allowed_prop:
            s["fairytype"], s["fairyprop"] = expected
        else:
            stats["custom fairy classification retained"] += 1

    crit = ABSOLUTE_CRIT.get(doc["name"])
    if crit and canon.get("powerCrit") == crit and s.get("cvalue") in (None, 10) and s.get("powerCrit") in (None, "", crit):
        s["cvalue"] = crit

    diff = {k for k in set(old["system"])|set(s) if old["system"].get(k) != s.get(k)}
    assert diff <= ALLOWED, (doc["name"], diff)
    # Assert non-system and untouched system data identical (including
    # descriptions, formulas, flags, effect IDs, source references and art).
    check = deepcopy(doc)
    check["system"] = deepcopy(old["system"])
    assert check == old
    for key in diff:
        stats[key] += 1
    return diff

def run(root):
    assert root.name == "sw25-compendium-test" or (root.name=="sw25-compendium" and (root/".ce-stable-build").is_file()), "Release stage only"
    manifest = json.loads((root/"module.json").read_text(encoding="utf-8"))
    module = manifest["id"]
    system = manifest["relationships"]["systems"][0]["id"]
    assert (module,system) in {("sw25-compendium-test","sw25-ce-test"),("sw25-compendium","sw25-ce")} and root.name==module
    catalog, catalog_stats, actor_stats = {}, Counter(), Counter()
    def write(path, doc):
        path.write_text(json.dumps(doc, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")

    for path in sorted((root/"_source/sw-spells").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("type") != "spell": continue
        data = writer(doc,system)
        assert data.get("name") == doc["name"] and data.get("source") and data.get("type") == "spell", path
        assert doc["system"]["type"] == SCHOOL_TYPES[data["school"]], doc["name"]
        assert doc["_id"] not in catalog
        catalog[doc["_id"]] = (doc["name"],data)
        changed = normalize(doc,data,catalog_stats)
        if changed: write(path,doc)
    assert len(catalog)==629, f"Review changed catalog size: {len(catalog)}"
    assert catalog_stats["custom level retained"]==0
    assert catalog_stats["custom fairy classification retained"]==0
    # All original known fields repaired; allows an idempotent second run
    # or future pre-corrected native records without introducing changes.
    assert catalog_stats["level"] in (0,593), catalog_stats
    assert catalog_stats["cvalue"] in (0,2), catalog_stats

    for pack in ("sw-test-adventurers", "sw-monsters"):
        for path in sorted((root/"_source"/pack).glob("*.json")):
            doc=json.loads(path.read_text(encoding="utf-8"))
            before=deepcopy(doc)
            changed=False
            for item in doc.get("items", []):
                if item.get("type")!="spell": continue
                actor_stats["spells"]+=1
                source=item.get("_stats",{}).get("compendiumSource") or ""
                prefix=f"Compendium.{module}.sw-spells.Item."
                ref=source.removeprefix(prefix) if source.startswith(prefix) else ""
                match=catalog.get(ref)
                if not match or item["name"]!=match[0] or writer(item,system)!=match[1]:
                    actor_stats["independent retained"]+=1
                    continue
                actor_stats["exact catalog matches"]+=1
                changed |= bool(normalize(item,match[1],actor_stats))
            check=deepcopy(doc); check["items"]=before.get("items",[])
            if "items" not in before: check.pop("items",None)
            assert check==before
            if changed: write(path,doc)
    assert actor_stats["spells"]==531 and actor_stats["exact catalog matches"]==516 and actor_stats["independent retained"]==15, actor_stats
    print("Spell metadata catalog:",dict(catalog_stats))
    print("Embedded spell metadata:",dict(actor_stats))

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
