#!/usr/bin/env node
/** Verify the dedicated testing fixtures from canonical or staged source.
 * By default compares every fixture and embedded record with a passive-open
 * LevelDB pack. --source-only is useful before compilation.
 */
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const sourceOnly = process.argv.includes("--source-only");
const pack = "sw-test-adventurers";
const load = async (f) => JSON.parse(await fs.readFile(f, "utf8"));
const manifest = await load(path.join(root,"module.json"));
const moduleID = manifest.id;
const systemID = manifest.relationships.systems[0].id;
const roster = await load(path.join(root,"tools/test-adventurer-roster.json"));
const src = path.join(root,"_source",pack);
const assetRoot = path.join(root,"assets/test-adventurers");
const packMan = manifest.packs.filter(p=>p.name===pack);
assert.equal(packMan.length,1,"Exactly one testing actor pack");
assert.equal(packMan[0].label,"Testing Adventurers");
assert.equal(packMan[0].type,"Actor");
assert.equal(packMan[0].system,systemID);
assert.equal(packMan[0].path,"packs/"+pack);
assert.equal(manifest.packFolders.filter(f=>f.packs.includes(pack)).length,1);

const majorNames = new Set(["Abyss Gazer","Artificer","Battle Dancer","Bibliomancer","Conjurer","Daemonologist","Druid","Fairy Tamer","Fighter","Grappler","Priest","Sorcerer"]);
const minorNames = new Set(["Alchemist","Bard","Dark Hunter","Enhancer","Fencer","Geomancer","Heritor","Marksman","Ranger","Rider","Sage","Scout","Tactician"]);
const targetLevels=[5,10];
const idPattern=/^[A-Za-z0-9]{16}$/;
const expectedSlugs = new Set();
const expectedNames = new Set();
const expectedRaces = new Set();
const roleLevel = new Set();
const minorTier = new Set();
assert.equal(roster.length,24);
for (const row of roster) {
  assert.match(row.slug,/^[a-z0-9-]+$/);
  assert(!expectedSlugs.has(row.slug),row.slug); expectedSlugs.add(row.slug);
  assert(!expectedNames.has(row.name),row.name); expectedNames.add(row.name);
  assert(!expectedRaces.has(row.race),row.race); expectedRaces.add(row.race);
  assert.equal(row.gender,"female",row.slug);
  assert(majorNames.has(row.major),row.major); assert(targetLevels.includes(row.level),row.slug);
  const key=row.major+":"+row.level;
  assert(!roleLevel.has(key),key); roleLevel.add(key);
  assert(Array.isArray(row.minors)&&row.minors.length>0,row.slug);
  for(const minor of row.minors) {
    const key=minor+":"+row.level;
    assert(minorNames.has(minor),minor);
    assert(!minorTier.has(key),key); minorTier.add(key);
  }
}
assert.equal(roleLevel.size,24); assert.equal(minorTier.size,26);

const actorIDs=new Set(), folderDocs=new Map(), bySlug=new Map(), expectedKeys=new Map();
let itemCount=0, effectCount=0;
function addDoc(d,key,children,ctx) {
  assert.match(d._id,idPattern,ctx+" _id");
  assert.equal(d._key,key,ctx+" _key");
  assert(!expectedKeys.has(key),"duplicate packed key "+key);
  const v=structuredClone(d); delete v._key;
  for(const [child, subchildren] of Object.entries(children)) {
    if(!Object.hasOwn(d,child)) continue;
    assert(Array.isArray(d[child]),ctx+" "+child);
    const ids=new Set(); v[child]=[];
    for(const c of d[child]) {
      assert(!ids.has(c._id),ctx+" duplicate embedded id "+c._id); ids.add(c._id);
      const match=key.match(/^!([^!]+)!([^!]+)$/);
      const ckey="!"+match[1]+"."+child+"!"+match[2]+"."+c._id;
      addDoc(c,ckey,subchildren,ctx+"/"+child+"/"+c.name);
      v[child].push(c._id);
      if(child==="items") itemCount++;
      if(child==="effects") effectCount++;
    }
  }
  expectedKeys.set(key,v);
}

for(const f of await fs.readdir(src)) {
  if(!f.endsWith(".json")) continue;
  const d=await load(path.join(src,f));
  assert.match(d._id,idPattern,f);
  if(d._key?.startsWith("!folders!")) {
    assert.equal(d.type,"Actor",f); assert(!folderDocs.has(d._id),f);
    folderDocs.set(d._id,d);
    addDoc(d,"!folders!"+d._id,{},f);
  } else {
    assert.equal(d.type,"character",f+" must be player character");
    assert(!actorIDs.has(d._id),f+" duplicate actor ID"); actorIDs.add(d._id);
    const flag=d.flags?.[systemID]?.testingAdventurer;
    assert(flag,f+" must have testingAdventurer metadata");
    assert(!bySlug.has(flag.slug),flag.slug+" duplicate fixture");
    bySlug.set(flag.slug,d);
    addDoc(d,"!actors!"+d._id,{items:{effects:{}},effects:{}},f);
  }
}
assert.equal(bySlug.size,24);
assert(folderDocs.size>=2,"Fixtures require folders");
function folderAncestors(folderId,ctx) {
  const seen=new Set(), names=[];
  let id=folderId;
  while(id) {
    assert(!seen.has(id),ctx+" cyclic folder references");seen.add(id);
    const folder=folderDocs.get(id);assert(folder,ctx+" missing folder "+id);
    names.push(folder.name);id=folder.folder;
  }
  return names;
}
for(const d of folderDocs.values()) folderAncestors(d._id,d.name);

const allFaceIds=new Set(), expectedAssets=new Set();
function pathFor(row,name) {return "modules/"+moduleID+"/assets/test-adventurers/"+row.slug+"/"+name+".webp";}
const faceNames=["idle","combat","unconscious","dead"];
const expectedAuto={idle:2,combat:1,unconscious:0,dead:0};
function embeddedClassLevels(actor,row) {
  const classes=new Map();
  for (const item of actor.items??[]) if (item.type==="skill") {
    assert(!classes.has(item.name),row.slug+" repeated class "+item.name);
    const level=Number(item.system?.skilllevel);
    assert(Number.isInteger(level)&&level>=1,row.slug+" invalid class level "+item.name);
    classes.set(item.name,level);
  }
  const expected=new Map([row.major,...row.minors].map(name => [name,row.level]));
  assert.deepEqual(classes,expected,row.slug+" embedded class levels");
  const races=(actor.items??[]).filter(i=>i.type==="race");
  assert.equal(races.length,1,row.slug+" race item count");
  assert.equal(races[0].name,row.race,row.slug+" race item");
  assert((actor.items??[]).length>classes.size+1,row.slug+" must have more than race and classes");
  const itemIds=new Set(actor.items.map(i=>i._id));
  const gear = actor.system?.equipSlots ?? {};
  const equippedIds = Object.values(gear).flat().filter(Boolean);
  assert(equippedIds.length>0,row.slug+" no occupied equipment slots");
  for(const id of equippedIds) assert(itemIds.has(id),row.slug+" equipment slot references nonexistent owned Item "+id);
}
for(const row of roster) {
  const d=bySlug.get(row.slug);
  assert(d,"Missing "+row.slug);
  const f=d.flags[systemID].testingAdventurer;
  assert.equal(f.major,row.major,row.slug+" primary class");
  assert.equal(Number(f.level),row.level,row.slug+" level");
  assert.deepEqual(f.minors,row.minors,row.slug+" secondary classes");
  assert.equal(d.name??"",row.name,row.slug+" name");
  assert.equal(String(d.system?.attributes?.gender).toLowerCase(),row.gender,row.slug+" gender");
  embeddedClassLevels(d,row);
  assert(d.folder,row.slug+" actor must be filed");
  folderAncestors(d.folder,row.slug);
  assert.equal(d.img,pathFor(row,"portrait"),row.slug+" portrait");
  const t=d.prototypeToken;
  assert(t?.actorLink,row.slug+" prototype token actorLink (PC)");
  assert.equal(t.texture?.src,pathFor(row,"idle"),row.slug+" default idle token");
  const tf=t.flags?.tokenflip;
  assert(Array.isArray(tf?.tokenfaces)&&tf.tokenfaces.length===4,row.slug+" four faces");
  const marker=t.flags?.[systemID]?.tokenFlipSelf;
  assert.equal(marker?.actorId,d._id,row.slug+" marker actor ID");
  assert.deepEqual(new Set(marker?.faceIds),new Set(tf.tokenfaces.map(face=>face.id)),row.slug+" exactly marked self faces");
  const found=new Set();
  for (const face of tf.tokenfaces) {
    const type=faceNames.find(n=>face.img===pathFor(row,n));
    assert(type,row.slug+" unknown/missing face img");
    assert(!found.has(type),row.slug+" duplicate face "+type);found.add(type);
    assert(typeof face.id==="string"&&face.id.length>0,row.slug+" face ID");
    assert(!allFaceIds.has(face.id),row.slug+" duplicate face ID "+face.id);allFaceIds.add(face.id);
    assert.equal(face.actorId,d._id,row.slug+" face self actor ID");
    assert.equal(Number(face.autoFlip),expectedAuto[type],row.slug+" "+type+" autoFlip");
    if(type==="idle") assert.equal(tf.currentId,face.id,row.slug+" idle currentId");
  }
  for(const name of ["portrait",...faceNames]) expectedAssets.add(row.slug+"/"+name+".webp");
}
assert.equal(allFaceIds.size,96);
assert.equal(expectedAssets.size,120);

async function filesRecursive(dir,prefix="") {
  const out=[];
  for(const ent of await fs.readdir(dir,{withFileTypes:true})) {
    const rel=prefix+ent.name;
    if(ent.isDirectory()) out.push(...await filesRecursive(path.join(dir,ent.name),rel+"/"));
    else if(ent.isFile()) out.push(rel);
    else throw new Error("Unexpected symlink or other file in art assets: "+rel);
  }
  return out;
}
assert.deepEqual(new Set(await filesRecursive(assetRoot)),expectedAssets,"Missing or orphan fixture image assets");

// Read WebP container headers directly: no optional image-library dependency.
// All token assets must carry a real alpha channel (VP8X/ALPH or VP8L alpha bit).
function webpInfo(buf,ctx) {
  assert(buf.length>=20&&buf.toString("ascii",0,4)==="RIFF"&&buf.toString("ascii",8,12)==="WEBP",ctx+" not WebP");
  assert.equal(buf.readUInt32LE(4)+8,buf.length,ctx+" RIFF size");
  let width,height,alpha=false,p=12,hasPixels=false;
  while(p+8<=buf.length) {
    const type=buf.toString("ascii",p,p+4), len=buf.readUInt32LE(p+4), o=p+8;
    assert(o+len<=buf.length,ctx+" truncated "+type);
    if(type==="VP8X") {
      assert(len>=10,ctx+" VP8X");
      alpha ||= (buf[o]&0x10)!==0;
      width=buf.readUIntLE(o+4,3)+1; height=buf.readUIntLE(o+7,3)+1;
    }
    if(type==="VP8 ") {
      assert(len>=10&&buf[o+3]===0x9d&&buf[o+4]===1&&buf[o+5]===0x2a,ctx+" invalid VP8 frame");
      width??=buf.readUInt16LE(o+6)&0x3fff; height??=buf.readUInt16LE(o+8)&0x3fff; hasPixels=true;
    }
    if(type==="VP8L") {
      assert(len>=5&&buf[o]===0x2f,ctx+" invalid VP8L");
      const bits=buf.readUInt32LE(o+1);
      width??=(bits&0x3fff)+1;height??=((bits>>>14)&0x3fff)+1;
      alpha ||= !!(bits&(1<<28));hasPixels=true;
    }
    if(type==="ALPH") alpha=true;
    p=o+len+(len%2);
  }
  assert(p===buf.length&&hasPixels&&width>0&&height>0,ctx+" missing WebP frame");
  return {width,height,alpha};
}
for(const rel of expectedAssets) {
  const info=webpInfo(await fs.readFile(path.join(assetRoot,rel)),rel);
  const port=rel.endsWith("/portrait.webp");
  assert.equal(info.width,port?384:1024,rel+" width");
  assert.equal(info.height,port?384:1024,rel+" height");
  if(!port) assert(info.alpha,rel+" token WebP lacks alpha");
}
if (!sourceOnly) {
  const {ClassicLevel}=await import("classic-level");
  const db=new ClassicLevel(path.join(root,packMan[0].path),{keyEncoding:"utf8",valueEncoding:"json",createIfMissing:false});
  await db.open({passive:true});
  try {
    const seen=new Set();
    for await(const [key,value] of db.iterator()) {
      assert(expectedKeys.has(key),"Unexpected compiled fixture key "+key);
      assert.deepEqual(value,expectedKeys.get(key),"Compiled fixture differs from source at "+key);
      seen.add(key);
    }
    assert.equal(seen.size,expectedKeys.size,"Missing compiled fixture keys");
  } finally { await db.close(); }
}
console.log("PASS — 24 test characters, 12 major pairs, 13 minor classes per tier; "+itemCount+" embedded Items, "+effectCount+" embedded effects, "+folderDocs.size+" Actor folders, 120 valid WebP assets and 96 Token Flip faces"+(sourceOnly?".":"; passive database exactly matches source."));
