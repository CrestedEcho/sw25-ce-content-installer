#!/usr/bin/env python3
"""Independent staged-source verification. Existing documents are never edited."""
import sys
from pathlib import Path
from generate import materialize, read, PACK, HERE

root=Path(sys.argv[1]).resolve()
manifest,system,entries,folders,counts,nopts=materialize(root,read(HERE/"catalog.json"))
pack=root/"_source"/PACK
assert pack.is_dir()
actual={d["_id"]:d for p in pack.glob("*.json") if (d:=read(p)).get("type")=="background"}
actual_folders={d["_id"]:d for p in pack.glob("*.json") if (d:=read(p)).get("type")=="Item"}
assert actual=={d["_id"]:d for d in entries}
assert actual_folders=={d["_id"]:d for d in folders.values()}
assert len([d for d in manifest["packs"] if d["name"]==PACK and d["type"]=="Item" and d["system"]==system])==1
assert len([d for d in manifest["relationships"]["systems"] if d["id"]==system and d["compatibility"]["minimum"]==("3.0.0-testing.15" if system.endswith("-test") else "3.0.0-ce.45-release")])==1
print("PASS staged background field, provenance, source class UUID, folder and dependency verification.")
