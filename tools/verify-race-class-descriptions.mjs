import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { ClassicLevel } from "classic-level";

const root = path.resolve(import.meta.dirname, "..");
const types = {"sw-races":"race","sw-feats":"combatability","sw-classes":"skill"};
const docs = {};
for(const [pack,type] of Object.entries(types)){
  docs[pack] = new Map();
  const dir=path.join(root,"_source",pack);
  for(const file of await fs.readdir(dir)){
    if(!file.endsWith(".json"))continue;
    const doc=JSON.parse(await fs.readFile(path.join(dir,file),"utf8"));
    if(doc.type===type || (pack==="sw-races" && doc.type==="raceability")){
      assert(!docs[pack].has(doc._id), "Duplicate ID "+doc._id);
      docs[pack].set(doc._id,doc);
    }
  }
}
let verified=0,links=0;
for(const [pack,count] of [["sw-races",44],["sw-classes",25]]){
 const db=new ClassicLevel(path.join(root,"packs",pack),{keyEncoding:"utf8",valueEncoding:"json",createIfMissing:false});
 await db.open({passive:true});
 try {
   const entries=[...docs[pack].values()].filter(d=>d.type===types[pack]);
   assert.equal(entries.length,count,pack);
   for(const doc of entries){
     const built=await db.get("!items!"+doc._id);
     assert.equal(built.name,doc.name);
     assert.equal(built.img,doc.img);
     assert(doc.img.startsWith("modules/sw25-compendium/assets/icons/") && !doc.img.includes("_placeholder"), doc.name+" missing thumbnail");
     await fs.access(path.join(root,doc.img.replace("modules/sw25-compendium/","")));
     for(const portrait of Object.values(doc.system.portraits??{})){
       if(typeof portrait==="string" && portrait.startsWith("modules/sw25-compendium/")){
         await fs.access(path.join(root,portrait.replace("modules/sw25-compendium/","")));
       }
     }
     assert.deepEqual(built.system,doc.system,doc.name+" system");
     assert.deepEqual(built.flags,doc.flags,doc.name+" flags");
     const description=doc.system.description;
     assert(description.length>200 && description.includes("Advancement:"),doc.name);
     assert(!description.includes("@UUID[Compendium.world."),doc.name+" world-only UUID");
     for(const match of description.matchAll(/@UUID\[Compendium\.sw25-compendium\.([^.]+)\.Item\.([^\]]+)\]/g)){
       assert(docs[match[1]]?.has(match[2]),"Invalid link in "+doc.name+": "+match[0]);
       links++;
     }
     verified++;
   }
 }finally{await db.close();}
}
console.log(`PASS: ${verified} race/class items, ${links} verified reference links; built system fields and flags equal source.`);
