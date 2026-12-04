#!/usr/bin/env python3
"""Audit class technique links against the built module source.

Checks, per class:
  * every option ref resolves to exactly one technique document (no duplicates, no phantoms)
  * the resolved document's type belongs to the technique kinds the system grants
  * optionsMinLevel matches the document's own level
and globally:
  * no two technique documents share a slug
  * every technique document is offered by some class, unless it is a Barbarous art
"""
import collections
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_source")

TECH_TYPES = {"enhancearts", "magicalsong", "ridingtrick", "alchemytech", "phasearea",
              "tactics", "infusion", "barbarousskill", "essenceweave"}
CLASSES = ["Enhancer", "Geomancer", "Rider", "Tactician", "Dark Hunter", "Heritor",
           "Alchemist", "Bard"]


def docs(pack):
    out = []
    base = os.path.join(ROOT, pack)
    if not os.path.isdir(base):
        return out
    for name in os.listdir(base):
        if name.endswith(".json"):
            d = json.load(open(os.path.join(base, name)))
            if not d.get("_key", "").startswith("!folders!"):
                out.append(d)
    return out


def slug(d):
    return (d.get("flags") or {}).get("sw25-ce", {}).get("slug")


all_docs = []
for pack in os.listdir(ROOT):
    all_docs.extend(docs(pack))

tech = [d for d in all_docs if d.get("type") in TECH_TYPES]
by_slug = collections.defaultdict(list)
for d in tech:
    by_slug[slug(d)].append(d)

problems = []

dupes = {k: v for k, v in by_slug.items() if len(v) > 1}
for k, v in dupes.items():
    problems.append(f"slug {k!r} carried by {len(v)} documents")

classes = {d["name"]: d for d in all_docs if d.get("type") == "skill"}
offered = set()
for name in CLASSES:
    doc = classes.get(name)
    if not doc:
        problems.append(f"class item missing: {name}")
        continue
    grants = doc["system"].get("autoFeats") or []
    proto = next((g for g in grants if g.get("options")), None)
    if not proto:
        continue
    opts = proto["options"]
    gates = proto.get("optionsMinLevel") or {}
    for ref in opts:
        hits = by_slug.get(ref, [])
        if not hits:
            problems.append(f"{name}: option {ref!r} resolves to nothing")
            continue
        if len(hits) > 1:
            problems.append(f"{name}: option {ref!r} is ambiguous")
        d = hits[0]
        offered.add(ref)
        if d.get("type") not in TECH_TYPES:
            problems.append(f"{name}: option {ref!r} is type {d.get('type')}")
        want = d["system"].get("level") or 1
        got = gates.get(ref)
        if got is None:
            problems.append(f"{name}: option {ref!r} has no level gate")
        elif int(got) != int(want):
            problems.append(f"{name}: option {ref!r} gate {got} != document level {want}")
    print(f"{name:14s} {len(opts):3d} options, {len(set(opts)):3d} distinct")

arts = [d for d in tech if d.get("type") == "barbarousskill"]
unoffered = [d for d in tech if slug(d) not in offered and d.get("type") != "barbarousskill"]
for d in unoffered:
    problems.append(f"{d['name']!r} ({slug(d)}) is offered by no class")

print(f"\ntechnique documents: {len(tech)}  slugs: {len(by_slug)}  "
      f"offered: {len(offered)}  barbarous arts (not picked): {len(arts)}")
if problems:
    print(f"\n{len(problems)} problem(s):")
    for p in problems[:40]:
        print("  -", p)
    sys.exit(1)
print("\nPASS — every class option resolves to exactly one technique, gates match, no duplicates")
