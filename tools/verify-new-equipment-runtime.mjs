#!/usr/bin/env node
/** Exercise imported equipment using the actual current CE rule helpers. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const [rootArg,systemArg]=process.argv.slice(2);
assert(rootArg&&systemArg,'usage: node verify-new-equipment-runtime.mjs <stage> <system-source>');
const root=path.resolve(rootArg), sys=path.resolve(systemArg);
const {makoInfo,payPlan,stoneAfterPay,usableStones}=await import(pathToFileURL(path.join(sys,'module/rules/spell-pay.mjs')));
const {hasAltGrip,gripSwapUpdate}=await import(pathToFileURL(path.join(sys,'module/rules/weapon-grip.mjs')));
const readPack=p=>fs.readdirSync(path.join(root,'_source',p)).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(path.join(root,'_source',p,f))));
const docs=readPack('sw-items');
const stones=docs.filter(d=>d.name.match(/^Mako Stone \(\d+ MP\)$/));
assert.equal(stones.length,20);
for(let n=1;n<=20;n++){
 const d=stones.find(x=>x.name===`Mako Stone (${n} MP)`); assert(d,`missing ${n} MP stone`);
 const m=makoInfo(d);assert(m);assert.equal(m.value,n);assert.equal(m.max,n);assert.equal(d.system.price,Math.ceil(n/5)*100*n);
 const p=payPlan({cost:20,mp:20,stones:[m]});assert.equal(p.fromStones,n);assert.equal(p.fromMP,20-n);assert.equal(p.unpaid,0);
 assert.equal(stoneAfterPay(d,n).delete,true);
 if(n>1)assert.equal(stoneAfterPay(d,1).update['system.makoPoints.value'],n-1);
}
assert.equal(usableStones(stones).length,20);
const s=stones.find(d=>d.name==='Mako Stone (5 MP)');assert.equal(payPlan({cost:20,mp:20,stones:[makoInfo(s),makoInfo(s)],limit:1}).fromStones,5);
assert.equal(payPlan({cost:20,mp:20,stones:[makoInfo(s),makoInfo(s)],limit:2}).fromStones,10);
let grips=0;
for(const d of [...docs,...readPack('sw-legacy-equipment')].filter(d=>d.type==='weapon'&&hasAltGrip(d.system))){
 const u=gripSwapUpdate(d.system);assert(u);assert.equal(u['system.usage'],d.system.altgrip.usage);assert.equal(u['system.power'],d.system.altgrip.power);grips++;
}
console.log(`PASS: 20 Mako capacity records exercised through native payment helpers; ${grips} alternate-grip weapons validated.`);
