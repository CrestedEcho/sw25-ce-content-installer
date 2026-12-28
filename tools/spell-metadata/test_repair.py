#!/usr/bin/env python3
"""Small deterministic unit tests for metadata repair's mutation boundary."""
from collections import Counter
from copy import deepcopy
from repair import normalize

def item(name, **fields):
    return {"_id":"preserved-id","name":name,"type":"spell",
            "system":{"level":1,"type":"fairy","description":"preserved", **fields},
            "flags":{"test":{"source":"preserved"}},"effects":[{"_id":"effect-id"}]}
def canon(**data):
    return {"level":7,"school":"fairy","element":"water-ice","rangeArea":"2 (30m) / Target",
            "castingTime":"1 Major Action","preparationTime":"None", **data}

a = item("Original", fairytype="", fairyprop="")
original = deepcopy(a)
diff = normalize(a, canon(), Counter())
assert diff == {"level","fairytype","fairyprop","rangeshape","castingTime","preparationTime"}
assert a["system"]["level"] == 7
assert a["system"]["fairyprop"] == "fairyice"
assert a["_id"] == original["_id"] and a["flags"] == original["flags"] and a["effects"] == original["effects"]
assert normalize(a,canon(),Counter()) == set()
# Valid homebrew metadata is not overwritten, and alternate native range wins.
b = item("Custom", level=3, fairytype="propfairy", fairyprop="fairyfire", range="Touch", castingTime="1 Minor Action", preparationTime="5 minutes", cvalue=8)
before = deepcopy(b); stats=Counter()
assert normalize(b,canon(),stats)==set()
assert b==before
assert stats["custom level retained"]==1 and stats["custom fairy classification retained"]==1
# Specific invalid generated aliases are corrected where canonical metadata confirms.
b = item("Fixture", level=7, fairytype="propfairy", fairyprop="fairywater-ice")
normalize(b,canon(),Counter())
assert b["system"]["fairyprop"]=="fairyice"
b = item("Fixture", level=7, fairytype="basefairy", fairyprop="")
normalize(b,canon(element="basic"),Counter())
assert b["system"]["fairytype"]=="basicfairy"
# Absolute crit is native and agrees with source. Relative bullets untouched.
c=item("Earth Hammer",level=7,cvalue=10,powerCrit=12)
normalize(c,canon(powerCrit=12),Counter())
assert c["system"]["cvalue"]==12
d=item("Laser Bullet",level=7,cvalue=10,powerCrit=-1)
normalize(d,canon(powerCrit="-1"),Counter())
assert d["system"]["cvalue"]==10
print("PASS metadata repair: known defaults, aliases, user edits, absolute crit and idempotence")
