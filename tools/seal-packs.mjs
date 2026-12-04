// Seal every built pack so Foundry never has to recover it on open.
//
// `fvtt package pack` leaves a database whose MANIFEST does not reference the table it just
// wrote (e.g. CURRENT -> MANIFEST-000002, data in 000005.ldb). LevelDB's first open therefore
// rewrites the manifest — a write. Two concurrent opens (server and client, or two clients)
// can race that recovery, and Foundry's LevelDatabase.connect() answers any error by running
// LevelDatabase.repair(), which moves an unreferenced table into `lost/` and leaves the pack
// empty. Opening and closing each pack once here makes the manifest authoritative, so every
// later open is a read.
import { readdir, stat } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const APP = process.env.FVTT_APP || "/home/echo/Foundry14360/FoundryVTT-Linux-14.360/resources/app";
const { ClassicLevel } = await import(pathToFileURL(join(APP, "node_modules/classic-level/index.js")).href);

const root = process.argv[2] || join(import.meta.dirname, "..", "packs");
let sealed = 0, failed = 0;

for (const name of (await readdir(root)).sort()) {
  const dir = join(root, name);
  if (!(await stat(dir)).isDirectory()) continue;
  const db = new ClassicLevel(dir, { keyEncoding: "utf8", valueEncoding: "json" });
  try {
    await db.open();
    let n = 0;
    for await (const _ of db.iterator()) n++;
    await db.close();
    console.log(`  sealed ${name.padEnd(24)} ${String(n).padStart(5)} keys`);
    sealed++;
  } catch (e) {
    try { await db.close(); } catch {}
    console.error(`  FAILED ${name}: ${String(e.message ?? e).slice(0, 120)}`);
    failed++;
  }
}

console.log(`\n${sealed} pack(s) sealed${failed ? `, ${failed} failed` : ""}`);
process.exit(failed ? 1 : 0);
