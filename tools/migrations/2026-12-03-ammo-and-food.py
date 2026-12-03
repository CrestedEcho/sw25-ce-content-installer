#!/usr/bin/env python3
"""One-off content fix for the Items & Equipment pack.

1. Ammunition is duplicated: every ammo entry exists in the Resources pack as a
   proper `resource` document (verified: identical name, price, description text
   and icon; only the `_id` differs). The `item`-typed copies here are the wrong
   type, so they are removed and the Resources copies become the single source.

2. Adds food and drink as `consumable` items under Consumables/Food.

Prices: SW2.5 Character Building Book p154 (the same table is reprinted at
Outlaw Profile Book p172). Descriptions are original wording, not book text.

Run from the module root: python3 tools/migrations/2026-12-03-ammo-and-food.py
"""
import glob
import json
import os
import random
import re
import string
import time

BASE = "_source/sw-items"
CONSUMABLES_FOLDER = "4BYSJNb2BblEL6rP"   # Consumables
AMMO_FOLDER_NAME = "Ammunition"
TEMPLATE_NAME = "Seven-colored Honey"      # a real consumable to clone the shape from
NOW = int(time.time() * 1000)

ALPHABET = string.ascii_letters + string.digits


def new_id(taken):
    while True:
        i = "".join(random.choice(ALPHABET) for _ in range(16))
        if i not in taken:
            taken.add(i)
            return i


def fname(name, id_):
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_") + "_" + id_ + ".json"


def load():
    docs = []
    for f in glob.glob(f"{BASE}/*.json"):
        d = json.load(open(f))
        d["__file"] = f
        docs.append(d)
    return docs


FOOD = [
    # name, price, icon, overview, description
    ("Ale", 1,
     "icons/consumables/drinks/alcohol-beer-stein-wooden-brown.webp",
     "A cup of ordinary ale.",
     "A cup of ordinary ale, the usual drink at any tavern. A full barrel costs 300 G."),
    ("Wine", 2,
     "icons/consumables/drinks/alcohol-spirits-bottle-green.webp",
     "A cup of wine.",
     "A cup of wine, served at inns and by merchants who can afford to keep a cellar. A bottle costs 20 G."),
    ("Snack", 3,
     "icons/consumables/food/bread-toast-tan.webp",
     "A light bite between meals.",
     "Bread, cheese or fruit taken between meals. The cheapest way to eat on the road or in town."),
    ("Lunch Set", 8,
     "icons/consumables/food/bowl-stew-brown.webp",
     "A midday meal.",
     "A midday meal at an inn or stall: a hot dish, bread and something to drink."),
    ("Dinner", 15,
     "icons/consumables/food/bowl-ribs-meat-rice-mash-brown-white.webp",
     "An evening meal.",
     "A full evening meal, usually with a drink alongside it. The standard rate for a decent inn."),
    ("Preserved Food (1 Day)", 10,
     "icons/consumables/food/dried-meat-jerky-fish-red.webp",
     "Dried meat and fruit: one day's rations.",
     "Dried meat and fruit packed for travel. Enough for one day away from a kitchen."),
    ("Preserved Food (1 Week)", 50,
     "icons/consumables/grains/sack-grain-open-white.webp",
     "A week's preserved rations.",
     "A bulk pack of dried meat and fruit, enough for a week on the road."),
    ("Nutrition Capsule", 100,
     "icons/consumables/potions/bottle-bulb-corked-green.webp",
     "Runefolk only. One capsule lasts a week.",
     "A compact nutrient capsule made for runefolk. One is enough to sustain a runefolk for a week; it does nothing for other races."),
]


def main():
    docs = load()
    taken = {d["_id"] for d in docs}
    folders = [d for d in docs if d.get("type") == "Item"]
    ammo_folder = next((f for f in folders if f["name"] == AMMO_FOLDER_NAME), None)
    if not ammo_folder:
        raise SystemExit("Ammunition folder not found — already migrated?")

    # ---- 1. remove the item-typed ammunition -------------------------------
    ammo = [d for d in docs if d.get("type") == "item" and d.get("folder") == ammo_folder["_id"]]
    if not ammo:
        raise SystemExit("Ammunition folder holds no items — already migrated?")
    for d in ammo:
        os.remove(d["__file"])
    os.remove(ammo_folder["__file"])
    print(f"removed {len(ammo)} ammo items (type 'item') and the '{AMMO_FOLDER_NAME}' folder")
    for d in sorted(ammo, key=lambda x: x["name"]):
        print("   -", d["name"])

    # ---- 2. food folder ----------------------------------------------------
    food_folder = next((f for f in folders if f["name"] == "Food" and f.get("folder") == CONSUMABLES_FOLDER), None)
    if not food_folder:
        fid = new_id(taken)
        food_folder = {
            "_id": fid,
            "name": "Food",
            "type": "Item",
            "folder": CONSUMABLES_FOLDER,
            "sorting": "m",
            "sort": 600000,
            "color": "#b5752e",
            "description": "",
            "flags": {"sw25-ce": {"path": "/Consumables/Food", "bundle": "items-v1"}},
            "_stats": {
                "coreVersion": "14.360", "systemId": "sw25-ce", "systemVersion": "3.0.0-ce.38",
                "createdTime": NOW, "modifiedTime": NOW, "lastModifiedBy": None,
                "compendiumSource": None, "duplicateSource": None, "exportSource": None,
            },
            "_key": f"!folders!{fid}",
        }
        json.dump(food_folder, open(f"{BASE}/{fname('Food', fid)}", "w"), indent=2, ensure_ascii=False)
        print(f"created folder Consumables/Food  ({fid})")

    # ---- 3. food items -----------------------------------------------------
    base = json.load(open(next(d["__file"] for d in docs if d["name"] == TEMPLATE_NAME)))
    created = []
    sort = 100000
    for name, price, img, overview, desc in FOOD:
        d = json.loads(json.dumps(base))
        i = new_id(taken)
        d["_id"] = i
        d["_key"] = f"!items!{i}"
        d["name"] = name
        d["img"] = img
        d["folder"] = food_folder["_id"]
        d["sort"] = sort
        sort += 100
        d.pop("effects", None)
        d["ownership"] = {"default": 0}
        d["flags"] = {"sw25-ce": {"path": "/Consumables/Food", "bundle": "items-v1"}}
        d["_stats"] = {
            "coreVersion": "14.360", "systemId": "sw25-ce", "systemVersion": "3.0.0-ce.38",
            "createdTime": NOW, "modifiedTime": NOW, "lastModifiedBy": None,
            "compendiumSource": None, "duplicateSource": None, "exportSource": None,
        }
        s = d["system"]
        s["type"] = ""                 # general consumable, not potion/herb/repair
        s["price"] = price
        s["quantity"] = 1
        s["uses"] = {"value": 1, "max": 1}
        s["limitedUses"] = True
        s["usepower"] = False          # no dice effect on food
        s["usedice"] = False
        s["formula"] = ""
        s["customformula"] = ""
        s["power"] = 0
        s["overview"] = overview
        s["description"] = (
            f"<p><strong>Summary:</strong> {overview}</p>"
            f"<p><strong>Price:</strong> {price}</p>"
            f"<p>{desc}</p>"
            f"<p><small>Source: SW2.5 Character Building Book p.154 (food and drink table).</small></p>"
        )
        s["info"] = {"category": "Food/Drink", "popularity": "", "shape": "", "create": "Current"}
        json.dump(d, open(f"{BASE}/{fname(name, i)}", "w"), indent=2, ensure_ascii=False)
        created.append((name, price))
    print(f"created {len(created)} food consumables:")
    for n, p in created:
        print(f"   + {n:26} {p:>4} G")


if __name__ == "__main__":
    main()
