#!/usr/bin/env python3
"""Build a fresh stable source stage using the same generator inputs as testing.

Never run against a Foundry installation or change checked-in document IDs.
"""
from pathlib import Path
import json, re, shutil, subprocess, sys
SOURCE=Path(__file__).resolve().parents[1]
MINIMUM="3.0.0-ce.45-release"

def stage(dest):
    dest=dest.resolve()
    assert dest.name=="sw25-compendium" and not dest.exists() and dest!=SOURCE
    dest.mkdir(parents=True)
    for folder in ("_source","assets","tools"):
        shutil.copytree(SOURCE/folder,dest/folder)
    for name in ("README.md","LICENSE.md","module.json"):
        shutil.copy2(SOURCE/name,dest/name)
    # Only this fresh, source-shaped stage may run the stable generators.
    (dest/".ce-stable-build").write_text("CE stable source staging\n")
    original=json.loads((dest/"module.json").read_text())
    assert original["id"]=="sw25-compendium" and original["relationships"]["systems"][0]["id"]=="sw25-ce"
    for script in ("item-expansion/generate.py","legacy-items/generate.py","backgrounds/generate.py",
                   "backgrounds/verify.py","spell-metadata/repair.py","ability-art/generate.py",
                   "ability-art/verify.py","loot-art/generate.py"):
        subprocess.run([sys.executable,str(dest/"tools"/script),str(dest)],check=True)
    manifest=json.loads((dest/"module.json").read_text())
    assert manifest["relationships"]["systems"][0]["compatibility"]["minimum"]==MINIMUM
    assert len(manifest["packs"])==14
    assert {p["name"] for p in manifest["packs"]}=={p.name for p in (dest/"_source").iterdir() if p.is_dir()}
    assert all(p.get("system","sw25-ce")=="sw25-ce" for p in manifest["packs"])
    for pack in manifest["packs"]:
        if pack["name"]=="sw-test-adventurers":
            # Fixtures are clearly separated from the actual bestiary and GM-controlled.
            pack["ownership"]["PLAYER"]="NONE"
    (dest/"module.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    for folder in (SOURCE/"_source").iterdir():
        if not folder.is_dir():continue
        before={json.loads(f.read_text()).get("_id") for f in folder.glob("*.json")}
        after={json.loads(f.read_text()).get("_id") for f in (dest/"_source"/folder.name).glob("*.json")}
        assert before<=after, f"Lost original IDs in {folder.name}"
    # No test package references are allowed in production runtime records.
    test_ns=re.compile(r"(?<![\w-])(?:sw25-ce-test|sw25-compendium-test)(?![\w-])")
    for f in (dest/"_source").rglob("*.json"):
        assert not test_ns.search(f.read_text()), f"Testing namespace in {f}"
    print("PASS — stable stage: 14 packs, source IDs retained, stable namespaces")
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Usage: stage-stable.py <fresh-directory>/sw25-compendium")
    stage(Path(sys.argv[1]))
