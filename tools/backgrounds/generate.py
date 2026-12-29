#!/usr/bin/env python3
"""Materialize native Birth & Background items in the CE testing stage only."""
from pathlib import Path
from collections import Counter
from itertools import product
import hashlib
import html
import json
import re
import sys

HERE=Path(__file__).resolve().parent
PACK="sw-backgrounds"
LABEL="Birth & Backgrounds"
BOOKS={
    "CR I":("Core Rulebook I","2.5"),"CR II":("Core Rulebook II","2.5"),
    "CR III":("Core Rulebook III","2.5"),"ML":("Monstrous Lore","2.5"),
    "BM":("Battle Mastery","2.5"),"AR":("Arcane Relic","2.5"),
    "OPB":("Outlaw Profile Book","2.5"),"BR":("Barbarous Rage","2.5"),
    "BS":("Barbarous Saga","2.5"),
    "CG":("Cardia Grace","legacy/reference"),"IB":("Ignis Blaze","legacy/reference"),
    "RGB":("Raxia God Book","legacy/reference"),"LL":("Lumiere Legacy","legacy/reference"),
    "BB":("Barbarous Book","legacy/reference"),"BT":("Barbarous Tales","legacy/reference"),
}
SECTIONS={"2.5":"Sword World 2.5", "legacy/reference":"2.0 Legacy / Reference (GM review)", "review":"Unverified / Review"}
CORE_ICON="icons/svg/book.svg"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def norm(s):return re.sub(r"[^a-z0-9]+","-",str(s).strip().lower()).strip("-")
def ident(s):return hashlib.sha256(("sw25-birth:"+s).encode()).hexdigest()[:16]
def docs(root,pack,kind):
    return [d for p in sorted((root/"_source"/pack).glob("*.json")) if (d:=read(p)).get("type")==kind]
def folder(name,key,parent,sort,color):
    fid=ident("folder:"+key)
    return {"_id":fid,"name":name,"type":"Item","folder":parent,"sorting":"m","sort":sort,"color":color,"_key":"!folders!"+fid}
def options(row):
    # AND between entries; OR within an entry. Exactly the builder semantics.
    raw=row["startingClassesRaw"]
    assert [c.strip() for c in raw.split("&")] == row["startingClasses"] or (raw=="None" and row["startingClasses"]==[]),row
    return list(product(*(re.split(r"\s+or\s+",c,flags=re.I) for c in row["startingClasses"])))
def source(row):
    match=re.fullmatch(r"Table \d+ \(([^)]+)\)",row["table"])
    code=match[1] if match else ""
    book,status=BOOKS.get(code,("Unverified reference","review"))
    return code,book,status
def ancestry_data(races,system,race):
    # Exact native names and explicit ancestry relationship metadata only.
    # No prefix/substring matching (e.g. Broken Drake != Drake).
    base=norm(race);keys={base};exact=None
    for d in races:
        flags=d.get("flags",{}).get(system,{})
        data=flags.get("data",{})
        if norm(d["name"])==base or norm(data.get("baseRace",""))==base:
            keys.add(norm(d["name"]))
            if flags.get("slug"):keys.add(norm(flags["slug"]))
            if norm(d["name"])==base:exact=d
    if exact is None:
        exact=next((d for d in races if norm(d.get("flags",{}).get(system,{}).get("data",{}).get("baseRace",""))==base),None)
    return sorted(keys),exact
def icon(root,module,doc):
    image=(doc or {}).get("img","")
    if image.startswith("icons/"):return image
    if image.startswith("modules/"+module+"/") and (root/image.removeprefix("modules/"+module+"/")).is_file():return image
    return CORE_ICON
def materialize(root, catalog):
    manifest=read(root/"module.json");module=manifest["id"];system=manifest["relationships"]["systems"][0]["id"]
    assert root.name==module and ((module.endswith("-test") and system.endswith("-test")) or (module=="sw25-compendium" and system=="sw25-ce" and (root/".ce-stable-build").is_file())), "Release stage only"
    classes=docs(root,"sw-classes","skill")
    class_by_name={d["name"]:d for d in classes}
    assert len(classes)==len(class_by_name)
    races=docs(root,"sw-races","race")
    assert catalog["raceCount"]==len(catalog["races"])==41
    assert sum(map(len,catalog["races"].values()))==570
    entries=[];folders={};counts=Counter();unresolved=Counter();zero_rows=0;dice_rows=0;option_count=0
    for race,rows in catalog["races"].items():
        rkeys,racedoc=ancestry_data(races,system,race)
        assert racedoc is not None,("No exact source race or explicit variant",race)
        for i,row in enumerate(rows):
            bid=norm(race)+"-"+str(i)
            assert set(row["base"])=={"skill","body","mind"}
            assert all(type(v)==int and 0<=v<=40 or v=="2d" for v in row["base"].values()),row
            assert type(row["startingXp"])==int and row["startingXp"]>=0,row
            zero_rows+=int(0 in row["base"].values())
            dice_rows+=int("2d" in row["base"].values())
            code,book,status=source(row);opts=[]
            for opt in options(row):
                out=[];cost=0;missing=[]
                for c in opt:
                    doc=class_by_name.get(c)
                    if doc:
                        table=doc["system"].get("exptable")
                        assert table in ("A","B"),(c,table)
                        cost+=1000 if table=="A" else 500
                        uid=f"Compendium.{module}.sw-classes.Item.{doc['_id']}"
                    else:
                        assert c=="Warlock" and status=="legacy/reference",(race,row,c)
                        uid="";missing.append(c);unresolved[c]+=1
                    out.append({"name":c,"uuid":uid,"level":1})
                if not missing:assert cost+row["startingXp"]==3000,(race,row,opt,cost)
                opts.append(out);option_count+=1
            assert opts
            category=SECTIONS[status]
            root_key=status
            if root_key not in folders:folders[root_key]=folder(category,root_key,None,(list(SECTIONS).index(status)+1)*100000,"#705541")
            rk=status+":"+norm(race)
            if rk not in folders:folders[rk]=folder(race,rk,folders[root_key]["_id"],100000*(len(folders)+1),"#807350")
            folder_id=folders[rk]["_id"]
            source_edition="Sword World 2.5" if status=="2.5" else "Sword World 2.0 (reference only)" if status=="legacy/reference" else "Edition unverified"
            cite=f"{source_edition} — {book} ({code}), {row['table']}; {race} birth/background table."
            rolled=f"Roll {row['roll']}" if row["roll"] else "No numbered roll supplied"
            alternatives=" or ".join(" + ".join(c["name"]+" Lv. 1" for c in o) or "No starting class" for o in opts)
            summary=f"{race} character-creation background: {row['name']}. {alternatives}; unspent XP {row['startingXp']:,}."
            if status!="2.5":summary+=" Reference only; a GM must review edition differences before applying."
            if any(not c["uuid"] for o in opts for c in o):summary+=" Warlock is a legacy class not available as a verified native class; adjudicate manually."
            description=f"<p>{html.escape(summary)}</p><p>{html.escape(cite)} {html.escape(rolled)}.</p>"
            data={"title":row["name"],"raceName":race,"raceKeys":rkeys,"birthId":bid,"table":row["table"],"roll":row["roll"],"source":cite,"status":status,"base":row["base"],"unspentXp":row["startingXp"],"classOptions":opts,"description":description}
            uid=ident(bid)
            # The table/roll qualifier makes identical birth names distinguishable in the Compendium Browser.
            display=f"{race} — {row['name']} ({code}, {row['table'].split(' (')[0]}"+(f", {row['roll']}" if row["roll"] else "")+")"
            if status!="2.5":display+=" [Reference]"
            entries.append({"_id":uid,"_key":"!items!"+uid,"name":display,"type":"background","img":icon(root,module,racedoc),"folder":folder_id,"sort":(i+1)*100000,"system":data,"flags":{system:{"slug":bid,"backgroundSource":{"dataset":"Character Builder backgrounds-data.mjs","source":"sw25_wiki.txt","race":race,"index":i,"table":row["table"],"roll":row["roll"],"startingClassesRaw":row["startingClassesRaw"],"edition":source_edition}}},"effects":[],"ownership":{"default":0},"_stats":{"coreVersion":"14.360","systemId":system}})
            counts[status]+=1
    assert len(entries)==len({d["_id"] for d in entries})==570
    assert len({d["system"]["birthId"] for d in entries})==570
    assert len({d["name"] for d in entries})==570
    assert len({f["_id"] for f in folders.values()})==len(folders)
    assert not ({d["_id"] for d in entries}&{f["_id"] for f in folders.values()})
    assert counts=={"2.5":505,"legacy/reference":65} and option_count==583
    assert unresolved=={"Warlock":1}
    assert zero_rows==11 and dice_rows==1
    return manifest,system,entries,folders,counts,option_count
def run(root):
    root=root.resolve();catalog=read(HERE/"catalog.json")
    manifest,system,entries,folders,counts,nopts=materialize(root,catalog)
    pack=root/"_source"/PACK;pack.mkdir(exist_ok=True)
    expected=set()
    for f in folders.values():
        name="_folder-"+f["_id"]+".json";expected.add(name);write(pack/name,f)
    for d in entries:
        name=d["system"]["birthId"]+"-"+d["_id"]+".json";expected.add(name);write(pack/name,d)
    assert {p.name for p in pack.glob("*.json")}==expected
    # Older testing systems have no native background Item type.
    for dep in manifest["relationships"]["systems"]:
        if dep["id"]==system:dep.setdefault("compatibility",{})["minimum"]="3.0.0-testing.15" if system.endswith("-test") else "3.0.0-ce.45-release"
    declarations=[p for p in manifest["packs"] if p["name"]==PACK]
    if not declarations:
        manifest["packs"].append({"name":PACK,"label":LABEL,"path":"packs/"+PACK,"type":"Item","ownership":{"PLAYER":"OBSERVER","ASSISTANT":"OWNER"},"system":system})
        group=next((f for f in manifest.get("packFolders",[]) if "sw-races" in f.get("packs",[])),None)
        assert group is not None
        group["packs"].append(PACK);write(root/"module.json",manifest)
    else:
        assert len(declarations)==1 and declarations[0]["system"]==system
    write(root/"module.json",manifest)
    assert {p.name for p in (root/"_source").iterdir() if p.is_dir()}=={p["name"] for p in manifest["packs"]}
    print(f"PASS {PACK}: {len(entries)} backgrounds across 41 ancestries; {dict(counts)}; {nopts} class alternatives; {len(folders)} folders; 11 zero-base rows, 1 variable-base row, Warlock reference only.")
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Usage: generate.py <isolated-testing-stage>")
    run(Path(sys.argv[1]))
