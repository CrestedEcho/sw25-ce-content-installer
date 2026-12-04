#!/usr/bin/env python3
"""Put the in-pack folder trees of _source/ into a deliberate reading order.

Foundry sorts a folder's children by `sort`, then by name. A pack whose folders all
carry `sort: 0` therefore falls back to alphabetical order, which reads "Level 1,
Level 10, Level 5". This tool rewrites those `sort` values.

    tools/sort-folders.py            # report what would change
    tools/sort-folders.py --apply    # write the new sort values
    tools/sort-folders.py --apply --prune-empty   # also drop folders with no documents

Rules
  * A folder set whose `sort` values are all distinct is left alone unless its names
    spell out levels in the wrong order (the "Level 10 before Level 5" case).
  * Tied sets are ordered by: level number, SW item rank (B, A, S, SS), "Common"
    first, then name.
  * Top-level folders of a pack listed in TOP_ORDER use that order.
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_source")
STEP = 100000

RANKS = {"B": 1, "A": 2, "S": 3, "SS": 4, "Unranked": 5}

# Deliberate top-level order for packs where alphabetical grouping is wrong.
TOP_ORDER = {
    "sw-items": [
        "Weapons: One-Handed",
        "Weapons: One- or Two-Handed",
        "Weapons: Two-Handed",
        "Weapons: Innate and Wrestling",
        "Armor",
        "Shields",
        "Accessories: Head",
        "Accessories: Face",
        "Accessories: Ear",
        "Accessories: Neck",
        "Accessories: Back",
        "Accessories: Hand and Arm",
        "Accessories: Waist",
        "Accessories: Legs and Feet",
        "Accessories: Any Slot",
        "Gear",
        "Consumables",
        "Mounts",
        "Mount Barding and Armaments",
    ],
}

# Names that should lead their set regardless of alphabet.
FIRST = {"Common", "Basic", "Any Class"}


def level_of(name):
    m = re.match(r"^Level (\d+)", name)
    if m:
        return int(m.group(1))
    return None


def order_key(name):
    """Sort key for children of one folder."""
    lvl = level_of(name)
    if lvl is not None:
        return (0, lvl, 0, "")
    if name in FIRST:
        return (0, -1, 0, name)
    if name in RANKS:
        return (1, RANKS[name], 0, "")
    return (2, 0, 0, name)


def load_pack(pack):
    folders, docs = {}, []
    base = os.path.join(ROOT, pack)
    for entry in sorted(os.listdir(base)):
        if not entry.endswith(".json"):
            continue
        path = os.path.join(base, entry)
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("_key", "").startswith("!folders!"):
            doc["__path"] = path
            folders[doc["_id"]] = doc
        else:
            docs.append(doc)
    return folders, docs


def save(doc):
    """Rewrite only the `sort` value, leaving the file's formatting untouched."""
    path = doc.pop("__path")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    new_text, count = re.subn(r'("sort":\s*)-?\d+', rf"\g<1>{doc['sort']}", text, count=1)
    if count != 1:
        raise SystemExit(f"no sort key to rewrite in {path}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new_text)
    doc["__path"] = path


def main():
    apply = "--apply" in sys.argv
    prune = "--prune-empty" in sys.argv
    changed_total = pruned_total = 0

    for pack in sorted(os.listdir(ROOT)):
        if not os.path.isdir(os.path.join(ROOT, pack)):
            continue
        folders, docs = load_pack(pack)
        if not folders:
            continue
        kids, has_docs = {}, {}
        for i, d in folders.items():
            kids.setdefault(d.get("folder"), []).append(i)
        for d in docs:
            has_docs[d.get("folder")] = True

        # --- prune subtrees that hold no documents -------------------------
        def subtree_docs(fid):
            if has_docs.get(fid):
                return True
            return any(subtree_docs(c) for c in kids.get(fid, []))

        if prune:
            doomed = [i for i in folders if not subtree_docs(i)]
            for i in doomed:
                os.remove(folders[i]["__path"])
                print(f"  prune  {pack}: empty folder {folders[i]['name']!r}")
                del folders[i]
            pruned_total += len(doomed)
            if doomed:
                kids = {}
                for i, d in folders.items():
                    kids.setdefault(d.get("folder"), []).append(i)

        # --- reorder each folder set ---------------------------------------
        for parent, children in kids.items():
            children = [c for c in children if c in folders]
            if len(children) < 2:
                continue
            current = [(folders[c].get("sort") or 0, folders[c]["name"], c) for c in children]
            current.sort()
            names = [n for _, n, _ in current]

            if parent is None and pack in TOP_ORDER:
                wanted = TOP_ORDER[pack]
                ranked = [n for n in wanted if n in names]
                rest = [n for n in names if n not in wanted]
                desired = ranked + rest
            else:
                levels = [lv for lv in map(level_of, names) if lv is not None]
                distinct = len({s for s, _, _ in current}) == len(current)
                if distinct and (len(levels) != len(names) or levels == sorted(levels)):
                    continue
                desired = sorted(names, key=order_key)

            if desired == names:
                continue
            by_name = {folders[c]["name"]: c for c in children}
            for idx, name in enumerate(desired, start=1):
                fid = by_name[name]
                new_sort = idx * STEP
                if (folders[fid].get("sort") or 0) != new_sort:
                    folders[fid]["sort"] = new_sort
                    changed_total += 1
                    if apply:
                        save(folders[fid])
            pname = folders[parent]["name"] if parent else "<pack root>"
            print(f"  order  {pack}: {pname!r} -> {desired}")

    verb = "wrote" if apply else "would change"
    print(f"\n{verb} {changed_total} folder sort value(s); pruned {pruned_total} empty folder(s)")
    if not apply:
        print("run again with --apply")


if __name__ == "__main__":
    main()
