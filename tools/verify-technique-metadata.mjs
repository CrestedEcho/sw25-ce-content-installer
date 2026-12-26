import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { ClassicLevel } from "classic-level";

const root=path.resolve(import.meta.dirname,".."), pack="sw25-class-techniques";
const src=path.join(root,"_source",pack), db=new ClassicLevel(path.join(root,"packs",pack),{keyEncoding:"utf8",valueEncoding:"json",createIfMissing:false});
const keys=new Set(), numeric=new Set();
await db.open({passive:true});
try{
 for(const file of await fs.readdir(src)){
  if(!file.endsWith(".json"))continue;
  const doc=JSON.parse(await fs.readFile(path.join(src,file),"utf8"));
  if(!doc.system)continue;
  const fl=doc.flags?.["sw25-ce"],m=fl?.technique,key=doc.type+":"+fl?.slug;
  assert(fl?.slug,key);assert(!keys.has(key),key);keys.add(key);
  assert.equal(m?.version,1,key);assert(["self","selected"].includes(m.target),key);
  const automates=["changes","rankChanges","instant","rankInstant","qiChanges","powerResult"].some(k=>k in m);
  if(automates)numeric.add(key);else assert(m.manual?.length,key+" requires explicit manual note");
  if(m.powerResult){assert.equal(doc.type,"magicalsong",key);assert.equal(doc.system.type,"final",key);assert.equal(m.checkRequired,true,key);assert(m.powerRate>=0,key);}
  assert.equal((doc.system.rules??[]).length,0,key+" learned effects must not add passive rules");
  const built=await db.get("!items!"+doc._id);
  assert.deepEqual(built.flags,doc.flags,key+" flags");
  assert.deepEqual(built.system,doc.system,key+" system");
  assert.equal(built.name,doc.name,key+" name");assert.equal(built._id,doc._id,key+" id");
 }
 assert.equal(keys.size,308);
 assert.equal(numeric.size,70);
}finally{await db.close()}
console.log(`PASS: all ${keys.size} compiled technique entries match source; ${numeric.size} carry numeric/power result metadata; all others have explicit manual guidance.`);
