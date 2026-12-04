#!/usr/bin/env python3
"""One home per class technique, and every class option resolvable.

Why: seven technique packs carried the same documents twice (an aggregate pack plus a
per-class pack), five Barbarous arts shared a slug with a different Heritor infusion, two
classes offered slugs no document has, and Bard's option list was truncated while its level
gates survived. A slug-based class grant can only resolve to one document, so duplicates and
collisions make the wrong technique appear — or none at all.

What this does:
  1. Renames the two documents whose slug a class already refers to (Soul Tethers Hands I).
  2. Gives the Barbarous arts that collide with an infusion of the same name a `-art` slug.
  3. Collapses the technique documents to one copy each, filed in a pack named for its class.
  4. Rebuilds each class item's `autoFeats` options from the refs it offers plus the
     documents that belong to it, with `optionsMinLevel` taken from each document's level.
  5. Removes the aggregate pack once everything has a home.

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
AGGREGATE = "sw25-class-techniques"

TECH_TYPES = {"enhancearts", "magicalsong", "ridingtrick", "alchemytech", "phasearea",
              "tactics", "infusion", "barbarousskill", "essenceweave"}

HOME = {
    "enhancer": "sw25-enhancer",
    "geomancer": "sw25-geomancer",
    "rider": "sw25-rider",
    "tactician": "sw25-tactician",
    "dark-hunter": "sw25-dark-hunter",
    "heritor": "sw25-heritor-infusions",
    "alchemist": "sw25-alchemist-evocation",
    "bard": "sw25-bard-songs",
}
CLASS_ITEM = {
    "enhancer": "Enhancer", "geomancer": "Geomancer", "rider": "Rider",
    "tactician": "Tactician", "dark-hunter": "Dark Hunter", "heritor": "Heritor",
    "alchemist": "Alchemist", "bard": "Bard",
}
# A class whose picks are its own technique family only; its current list offered the
# Barbarous arts instead, which the infusions grant rather than the player choosing them.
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
# Aggregate wrapper folders that a dedicated pack does not need.
STRIP_TOP = {"Barbarous Unique Skills", "Alchemist Evocations", "Bard Songs"}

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

    # ---- 1. renames and art slugs (before grouping) ----------------------
    renamed = 0
    renamed_ids = set()
    for d in tech:
        fix = DOC_RENAMES.get(slug_of(d))
        if fix:
            d["name"] = fix["name"]
            set_slug(d, fix["slug"])
            renamed += 1
            renamed_ids.add(id(d))

    groups = collections.defaultdict(list)
    for d in tech:
        groups[slug_of(d)].append(d)
    reslugged = 0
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
                raise SystemExit(f"cannot resolve slug collision for {slug!r}: "
                                 f"{[(c['name'], c['type']) for c in distinct]}")
            for art in arts:
                set_slug(art, slug + "-art")
                reslugged += 1
                reslugged_ids.add(id(art))

    # ---- 2. one copy per document, filed by class -----------------------
    final = {}
    for d in tech:
        key = slug_of(d)
        if key not in final:
            final[key] = d
            continue
        if not same_document(final[key], d):
            raise SystemExit(f"two different documents still share slug {key!r}")
        # prefer the copy that already lives in the pack its class owns
        home = HOME.get(class_of(d))
        if d["__pack"] == home and final[key]["__pack"] != home:
            final[key] = d
    tech_final = list(final.values())
    keep_paths = {d["__path"] for d in tech_final}
    dropped = [d for d in tech if d["__path"] not in keep_paths]

    moves = collections.Counter()
    plans = []
    for d in tech_final:
        cls = class_of(d)
        if cls not in HOME:
            raise SystemExit(f"technique without a known class: {d['name']} ({cls})")
        home = HOME[cls]
        src = d["__pack"]
        plans.append((d, home, src != home))
        if src != home:
            moves[(src, home)] += 1

    print(f"technique documents {len(tech)} -> {len(tech_final)} "
          f"({len(groups)} slugs, {reslugged} art slug(s) split off)")
    if renamed:
        print(f"renamed {renamed} document(s) so an existing class ref resolves")
    for (src, dst), n in sorted(moves.items()):
        print(f"  move {n:3d}  {src} -> {dst}")
    if not apply:
        print("\n(report only; run with --apply)")
        return

    # ---- 3. write the moves --------------------------------------------
    for d in dropped:
        os.remove(d["__path"])
    print(f"dropped {len(dropped)} duplicate copies")
    for d, home, moving in plans:
        dirty = id(d) in renamed_ids or id(d) in reslugged_ids
        if moving:
            os.makedirs(os.path.join(ROOT, home), exist_ok=True)
            old_folders, _ = load_pack(d["__pack"])
            chain = folder_chain(old_folders, d.get("folder"))
            if chain and chain[0] in STRIP_TOP:
                chain = chain[1:]
            if class_of(d) == "heritor" and d.get("type") == "barbarousskill":
                chain = chain[:1] + ["Level 1"]      # family / Level 1
            elif class_of(d) == "bard" and chain:
                chain = chain[:1]                    # Spellsongs / Finales
            d["folder"] = ensure_folder(home, chain)
            d["sort"] = 100000
            os.remove(d["__path"])
            os.makedirs(os.path.join(ROOT, home), exist_ok=True)
            safe = d["name"].replace(" ", "_").replace("/", "-").replace(":", "")
            d["__path"] = os.path.join(ROOT, home, f"{safe}_{d['_id']}.json")
            d["__pack"] = home
            dump(d)
        elif dirty:
            dump(d)

    if os.path.isdir(os.path.join(ROOT, AGGREGATE)):
        shutil.rmtree(os.path.join(ROOT, AGGREGATE))
        print(f"removed {AGGREGATE}")

    # ---- 4. class option lists -----------------------------------------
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
    for cls_flag, pack in HOME.items():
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
        before = len(current)

        refs = []
        for ref in current:
            ref = REF_FIXES.get((cls_flag, ref), ref)
            if ref and ref in global_by_slug:
                refs.append(ref)
        if cls_flag in FAMILY_ONLY:
            # the class learns infusions; the Barbarous arts are what those infusions grant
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
        note = "family only" if cls_flag in FAMILY_ONLY else f"+{len(added)} newly offered"
        print(f"  {CLASS_ITEM[cls_flag]:14s} {before:3d} -> {len(refs):3d} options  ({note})")

    print("\nnow: tools/build.sh && node tools/verify.mjs")


if __name__ == "__main__":
    main()
