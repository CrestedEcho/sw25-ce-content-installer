// Compare the actual packed native Items and folders against generated source documents.
// Run on an isolated compiled testing stage; never open a live world's database.
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import assert from "node:assert/strict";
import {createRequire} from "node:module";
const root=path.resolve(process.argv[2]??".");
const read=p=>JSON.parse(fs.readFileSync(p,"utf8"));
const manifest=read(path.join(root,"module.json"));
const pack=manifest.packs.find(p=>p.name==="sw-backgrounds");
assert.ok((manifest.id.endsWith("-test")||(manifest.id==="sw25-compendium"&&fs.existsSync(path.join(root,".ce-stable-build"))))&&pack?.type==="Item","Use a built CE release stage");
const localRequire=createRequire(path.join(root,"module.json"));
const {ClassicLevel}=localRequire("classic-level");
const sourceDir=path.join(root,"_source",pack.name);
const src=fs.readdirSync(sourceDir).filter(f=>f.endsWith(".json")).map(f=>read(path.join(sourceDir,f)));
const items=new Map(src.filter(d=>d.type==="background").map(d=>[d._id,d]));
const folders=new Map(src.filter(d=>d.type==="Item").map(d=>[d._id,d]));
assert.equal(items.size,570);assert.equal(folders.size,43);
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),"sw25-background-pack-"));
const db=new ClassicLevel(tmp,{keyEncoding:"utf8",valueEncoding:"json"});
try{
  const pdir=path.join(root,pack.path);
  for(const f of fs.readdirSync(pdir))if(f!=="LOCK")fs.cpSync(path.join(pdir,f),path.join(tmp,f),{recursive:true});
  for await(const [key,doc] of db.iterator()){
    const m=/^!(items|folders)!([^!]+)$/.exec(key);
    if(!m)continue;
    const expected=(m[1]==="items"?items:folders).get(m[2]);
    assert.ok(expected,"Unexpected or duplicate "+key);
    // Foundry CLI may normalize or omit _key / _stats; the native content and references must not change.
    for(const field of m[1]==="items"?["_id","name","type","img","folder","sort","system","flags","effects","ownership"]:["_id","name","type","folder","sorting","sort","color"]){
      assert.deepEqual(doc[field],expected[field],key+" "+field);
    }
    (m[1]==="items"?items:folders).delete(m[2]);
  }
  assert.equal(items.size,0);assert.equal(folders.size,0);
  console.log("PASS native packed backgrounds: 570 Items and 43 folders, all source fields unchanged.");
}finally{await db.close();fs.rmSync(tmp,{recursive:true,force:true});}
