// Make every built pack a fully flushed, self-consistent LevelDB.
//
// `fvtt package pack` writes the documents into a table but leaves the MANIFEST without it
// (CURRENT -> MANIFEST-000002; the data sits in 000005.ldb). LevelDB's ordinary open adopts the
// file, so every offline tool reads the pack happily — but Foundry opens packs with
// `open({passive: true})`, which does not replay the write-ahead log and does not adopt orphan
// tables, and it answers any error with LevelDatabase.repair(): the documents land in `lost/`
// and the pack reads 0 in game.
//
// Writing the keys back through a batch and compacting forces the data into a table the
// MANIFEST names, so a passive open finds it.
import { readdir, stat, readFile } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const APP = process.env.FVTT_APP || "/home/echo/Foundry14360/FoundryVTT-Linux-14.360/resources/app";
const { ClassicLevel } = await import(pathToFileURL(join(APP, "node_modules/classic-level/index.js")).href);

const root = process.argv[2] || join(import.meta.dirname, "..", "packs");
let ok = 0, failed = 0;

for (const name of (await readdir(root)).sort()) {
  const dir = join(root, name);
  if (!(await stat(dir)).isDirectory()) continue;
  const db = new ClassicLevel(dir, { keyEncoding: "utf8", valueEncoding: "json" });
  try {
    await db.open();
    const entries = [];
    for await (const [k, v] of db.iterator()) entries.push([k, v]);
    if (entries.length) {
      const batch = db.batch();
      for (const [k, v] of entries) batch.put(k, v);
      await batch.write();
      await db.compactRange(null, null);
    }
    await db.close();

    // prove it: a passive open must see every key without repairing anything
    const check = new ClassicLevel(dir, { keyEncoding: "utf8", valueEncoding: "json", createIfMissing: true });
    await check.open({ passive: true });
    const n = (await check.keys().all()).length;
    await check.close();
    if (n !== entries.length) throw new Error(`passive open sees ${n} of ${entries.length} keys`);
    console.log(`  ${name.padEnd(24)} ${String(n).padStart(5)} keys, passive open OK`);
    ok++;
  } catch (e) {
    try { await db.close(); } catch {}
    console.error(`  ${name.padEnd(24)} FAILED: ${String(e.message ?? e).slice(0, 140)}`);
    failed++;
  }
}

console.log(`\n${ok} pack(s) sealed${failed ? `, ${failed} failed` : ""}`);
process.exit(failed ? 1 : 0);
