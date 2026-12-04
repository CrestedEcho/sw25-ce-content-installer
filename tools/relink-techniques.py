#!/usr/bin/env python3
"""One Class Techniques pack, sorted into a folder per class, one document per technique.

The shape this enforces:

    Class Techniques
    ├── Alchemist Evocations / Level 1, 5, 10
    ├── Bard Songs / Spellsongs, Finales
    ├── Dark Hunter Techniques / Level 1, 5, 10
    ├── Enhancer Techniques / Level 1, 5, 10
    ├── Geomancer Techniques / Level 1, 5, 10
    ├── Heritor Infusions / <family> / Level 1, 5, 10
    ├── Rider Techniques / Level 1, 5, 10
    └── Tactician Techniques / Level 1, 5, 10

Why one pack and not one pack per class: a compendium per class is noise in the sidebar, and a
technique duplicated across two packs makes a slug-based grant resolve to whichever copy is
found first. One pack, one copy, folders for the sort.

Class option lists are rebuilt from the refs each class offers plus the documents that belong to
it, with `optionsMinLevel` taken from the document's own level.

    tools/relink-techniques.py            # report only
    tools/relink-techniques.py --apply
"""
import collections
import json
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "_source")
PACK = "sw25-class-techniques"

TECH_TYPES = {"enhancearts", "magicalsong", "ridingtrick", "alchemytech", "phasearea",
              "tactics", "infusion", "barbarousskill", "essenceweave"}

# class flag -> folder label inside the pack
CLASS_FOLDER = {
    "alchemist": "Alchemist Evocations",
    "bard": "Bard Songs",
    "dark-hunter": "Dark Hunter Techniques",
    "enhancer": "Enhancer Techniques",
    "geomancer": "Geomancer Techniques",
    "heritor": "Heritor Infusions",
    "rider": "Rider Techniques",
    "tactician": "Tactician Techniques",
}
CLASS_ITEM = {
    "alchemist": "Alchemist", "bard": "Bard", "dark-hunter": "Dark Hunter",
    "enhancer": "Enhancer", "geomancer": "Geomancer", "heritor": "Heritor",
    "rider": "Rider", "tactician": "Tactician",
}
# Heritor learns infusions; the Barbarous arts are what those infusions grant, so they are
# content a player browses, not something the class list offers.
FAMILY_ONLY = {"heritor"}

# Refs a class offers that no document carries.
REF_FIXES = {
    ("tactician", "whirlwind"): "surging-offense-ii-whirlwind",
    ("heritor", "weakness-check"): None,
}
# Document renames so an existing class ref goes on resolving.
DOC_RENAMES = {
    "soul-tethers-hands": {"slug": "soul-tethers-hands-i", "name": "Soul Tethers Hands I"},
}

_STATE = {"ids": set(), "seq": 0}


def slug_of(doc):
    return (doc.get("flags") or {}).get("sw25-ce", {}).get("slug")


def set_slug(doc, value):
    doc.setdefault("flags", {}).setdefault("sw25-ce", {})["slug"] = value


def class_of(doc):
    return (doc.get("flags") or {}).get("sw25-ce", {}).get("class")


def load_pack(pack):
    folders, docs = {}, []
    base = os.path.join(ROOT, pack)
    if not os.path.isdir(base):
        return folders, docs
    for name in sorted(os.listdir(base)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(base, name)
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["__path"] = path
        doc["__pack"] = pack
        if doc.get("_key", "").startswith("!folders!"):
            folders[doc["_id"]] = doc
        else:
            docs.append(doc)
    return folders, docs


def dump(doc):
    payload = {k: v for k, v in doc.items() if not k.startswith("__")}
    with open(doc["__path"], "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def same_document(a, b):
    drop = ("folder", "sort", "_stats", "_key")
    ka = {k: v for k, v in a.items() if not k.startswith("__") and k not in drop}
    kb = {k: v for k, v in b.items() if not k.startswith("__") and k not in drop}
    return json.dumps(ka, sort_keys=True) == json.dumps(kb, sort_keys=True)


def folder_chain(folders, fid):
    parts = []
    while fid and fid in folders:
        parts.append(folders[fid]["name"])
        fid = folders[fid].get("folder")
    return list(reversed(parts))


def new_id():
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    while True:
        _STATE["seq"] += 1
        random.seed(f"sw25-compendium-{_STATE['seq']}")
        cand = "".join(random.choice(alphabet) for _ in range(16))
        if cand not in _STATE["ids"]:
            _STATE["ids"].add(cand)
            return cand


def ensure_folder(pack, chain):
    """Create/find a folder chain inside `pack`; returns the deepest folder id (or None)."""
    if not chain:
        return None
    folders, _ = load_pack(pack)
    parent = None
    for depth, name in enumerate(chain, start=1):
        match = next((fid for fid, f in folders.items()
                      if f["name"] == name and f.get("folder") == parent), None)
        if match:
            parent = match
            continue
        os.makedirs(os.path.join(ROOT, pack), exist_ok=True)
        fid = new_id()
        doc = {"_id": fid, "name": name, "type": "Item", "folder": parent, "sorting": "a",
               "sort": 100000 * depth, "color": None,
               "flags": {"sw25-ce": {"path": "/" + "/".join(chain[:depth])}},
               "description": "", "_key": f"!folders!{fid}",
               "__path": os.path.join(ROOT, pack, f"{name.replace(' ', '_')}_{fid}.json"),
               "__pack": pack}
        dump(doc)
        parent = fid
    return parent


def main():
    apply = "--apply" in sys.argv

    all_docs = []
    for pack in sorted(os.listdir(ROOT)):
        _, docs = load_pack(pack)
        all_docs.extend(docs)
    _STATE["ids"] = {d["_id"] for d in all_docs}

    tech = [d for d in all_docs if d.get("type") in TECH_TYPES]

    # ---- renames and art slugs, before anything is grouped ----------------
    renamed_ids = set()
    for d in tech:
        fix = DOC_RENAMES.get(slug_of(d))
        if fix:
            d["name"] = fix["name"]
            set_slug(d, fix["slug"])
            renamed_ids.add(id(d))

    groups = collections.defaultdict(list)
    for d in tech:
        groups[slug_of(d)].append(d)
    reslugged_ids = set()
    for slug, copies in groups.items():
        distinct = []
        for c in copies:
            if not any(same_document(c, x) for x in distinct):
                distinct.append(c)
        if len(distinct) > 1:
            arts = [c for c in distinct if c.get("type") == "barbarousskill"]
            rest = [c for c in distinct if c.get("type") != "barbarousskill"]
            if not arts or len(rest) != 1:
                raise SystemExit(f"unresolvable slug collision {slug!r}: "
                                 f"{[(c['name'], c['type']) for c in distinct]}")
            for art in arts:
                set_slug(art, slug + "-art")
                reslugged_ids.add(id(art))

    # ---- one copy per document -------------------------------------------
    final = {}
    for d in tech:
        key = slug_of(d)
        if key not in final:
            final[key] = d
            continue
        if not same_document(final[key], d):
            raise SystemExit(f"two different documents still share slug {key!r}")
        if d["__pack"] == PACK and final[key]["__pack"] != PACK:
            final[key] = d
    tech_final = list(final.values())
    keep = {d["__path"] for d in tech_final}
    dropped = [d for d in tech if d["__path"] not in keep]

    placement = []          # (doc, chain, needs_file_move)
    for d in tech_final:
        cls = class_of(d)
        if cls not in CLASS_FOLDER:
            raise SystemExit(f"technique without a known class: {d['name']} ({cls})")
        label = CLASS_FOLDER[cls]
        folders, _ = load_pack(d["__pack"])
        chain = folder_chain(folders, d.get("folder"))
        if chain and chain[0] == label and d["__pack"] == PACK:
            placement.append((d, chain, False, True))     # already in place
            continue
        if chain and chain[0] == label:
            chain = chain[1:]
        placement.append((d, [label] + chain, d["__pack"] != PACK, False))

    sources = sorted({d["__pack"] for d in tech if d["__pack"] != PACK})
    print(f"technique documents {len(tech)} -> {len(tech_final)} "
          f"({len(groups)} slugs, {len(reslugged_ids)} art slug(s) split off)")
    if renamed_ids:
        print(f"renamed {len(renamed_ids)} document(s) so an existing class ref resolves")
    print(f"packs folded into {PACK}: {', '.join(sources) if sources else '(none)'}")
    print(f"documents to drop as duplicates: {len(dropped)}")
    if not apply:
        print("\n(report only; run with --apply)")
        return

    # ---- write ------------------------------------------------------------
    for d in dropped:
        os.remove(d["__path"])

    for d, chain, needs_move, in_place in placement:
        if in_place:
            continue
        d["folder"] = ensure_folder(PACK, chain)
        if needs_move:
            d["sort"] = 100000
            os.remove(d["__path"])
            safe = d["name"].replace(" ", "_").replace("/", "-").replace(":", "")
            d["__path"] = os.path.join(ROOT, PACK, f"{safe}_{d['_id']}.json")
            d["__pack"] = PACK
        dump(d)

    for pack in sources:
        folders, docs = load_pack(pack)
        if docs:
            print(f"!! {pack} still holds {len(docs)} document(s); left in place")
            continue
        shutil.rmtree(os.path.join(ROOT, pack))
        print(f"removed pack directory {pack}")

    # ---- class option lists ----------------------------------------------
    global_by_slug = {slug_of(d): d for d in tech_final}
    by_class = collections.defaultdict(dict)
    for d in tech_final:
        by_class[class_of(d)][slug_of(d)] = d

    classes = {}
    for pack in sorted(os.listdir(ROOT)):
        _, docs = load_pack(pack)
        for d in docs:
            if d.get("type") == "skill":
                classes[d["name"]] = d

    print("\nclass option lists:")
    for cls_flag, label in CLASS_FOLDER.items():
        doc = classes.get(CLASS_ITEM[cls_flag])
        if not doc:
            print(f"  !! class item missing: {CLASS_ITEM[cls_flag]}")
            continue
        grants = doc["system"].get("autoFeats") or []
        proto = next((g for g in grants if g.get("options") or g.get("optionsMinLevel")), None)
        if not proto:
            continue
        current = list(dict.fromkeys(list(proto.get("options") or [])
                                     + list((proto.get("optionsMinLevel") or {}).keys())))
        refs = []
        for ref in current:
            ref = REF_FIXES.get((cls_flag, ref), ref)
            if ref and ref in global_by_slug:
                refs.append(ref)
        if cls_flag in FAMILY_ONLY:
            refs = [s for s, d in by_class[cls_flag].items() if d.get("type") != "barbarousskill"]
            added = []
        else:
            added = [s for s in by_class[cls_flag] if s not in refs]
        refs = list(dict.fromkeys(refs + added))
        gates = {s: (global_by_slug[s]["system"].get("level") or 1) for s in refs}
        for g in grants:
            if not (g.get("options") or g.get("optionsMinLevel")):
                continue
            g["options"] = refs
            g["optionsMinLevel"] = gates
        dump(doc)
        print(f"  {label:24s} {len(current):3d} -> {len(refs):3d} options")

    print("\nnow: tools/sort-folders.py --apply && tools/build.sh && node tools/verify.mjs")


if __name__ == "__main__":
    main()
