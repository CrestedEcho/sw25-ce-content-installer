#!/usr/bin/env node
/**
 * Verify the module the way Foundry will consume it.
 *
 *   node tools/verify.mjs [--data <FoundryDataDir>]
 *
 * Checks: manifest validity and id/folder match, every declared pack exists and
 * opens, each pack's declared type matches the documents inside, and every image
 * path the documents reference resolves on this install (core app icons excluded).
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const DATA =
  process.argv.includes("--data")
    ? process.argv[process.argv.indexOf("--data") + 1]
    : process.env.FOUNDRY_DATA || "/mnt/storage/FoundryVTT/Data";

// classic-level ships with Foundry; also try a local install
const CANDIDATES = [
  path.join(ROOT, "node_modules/classic-level/index.js"),
  "/home/echo/Foundry14360/FoundryVTT-Linux-14.360/resources/app/node_modules/classic-level/index.js",
  "classic-level",
];
let ClassicLevel = null;
for (const c of CANDIDATES) {
  try {
    ({ ClassicLevel } = await import(c));
    break;
  } catch {}
}
if (!ClassicLevel) {
  console.error("classic-level not found. Install it: npm i classic-level");
  process.exit(2);
}

const COLL = {
  Actor: "actors", Item: "items", JournalEntry: "journal", Macro: "macros",
  Scene: "scenes", RollTable: "tables", Playlist: "playlists", Adventure: "adventures",
  Cards: "cards", ChatMessage: "messages",
};
const CORE_PREFIXES = ["icons/", "ui/", "systems/", "fonts/", "modules/", "http://", "https://"];
const problems = [];
const note = (s) => console.log(s);

// ---- manifest -------------------------------------------------------------
const manifestPath = path.join(ROOT, "module.json");
let man;
try {
  man = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
} catch (e) {
  console.error(`FATAL: module.json is not valid JSON — ${e.message}`);
  process.exit(1);
}
const folder = path.basename(ROOT);
note(`module      : ${man.id ?? "(no id)"}  v${man.version ?? "?"}`);
if (man.id !== folder) problems.push(`id "${man.id}" does not match folder "${folder}" — Foundry will reject it`);
for (const k of ["id", "title", "description", "version"]) {
  if (!man[k]) problems.push(`manifest missing required key "${k}"`);
}
if (!man.compatibility?.minimum) problems.push("manifest has no compatibility.minimum");
if (man.readme && !fs.existsSync(path.join(ROOT, man.readme))) problems.push(`readme file "${man.readme}" does not exist`);
if (man.license && !fs.existsSync(path.join(ROOT, man.license))) problems.push(`license file "${man.license}" does not exist`);
const sysIds = (man.relationships?.systems ?? []).map((s) => s.id);
note(`system dep  : ${sysIds.join(", ") || "(none)"}`);
for (const s of sysIds) {
  if (!fs.existsSync(path.join(DATA, "systems", s, "system.json")))
    problems.push(`required system "${s}" is not installed in ${DATA}/systems`);
}
note(`foundry     : min ${man.compatibility?.minimum} / verified ${man.compatibility?.verified}`);
note("");

// ---- packs ----------------------------------------------------------------
const seen = new Set();
let imgRefs = new Set();
let totalDocs = 0;
const rows = [];
for (const pack of man.packs ?? []) {
  if (seen.has(pack.name)) problems.push(`duplicate pack name "${pack.name}"`);
  seen.add(pack.name);
  const pdir = path.join(ROOT, pack.path ?? `packs/${pack.name}`);
  if (!fs.existsSync(pdir)) {
    problems.push(`pack "${pack.name}" path missing: ${pack.path}`);
    rows.push([pack.name, pack.type, "-", 0, "MISSING"]);
    continue;
  }
  // work on a copy: Foundry may hold a LOCK on the installed packs
  const tmp = fs.mkdtempSync("/tmp/fvttverify-");
  for (const f of fs.readdirSync(pdir)) {
    if (f === "LOCK") continue;
    fs.cpSync(path.join(pdir, f), path.join(tmp, f), { recursive: true });
  }
  const db = new ClassicLevel(tmp, { keyEncoding: "utf8", valueEncoding: "json" });
  const byColl = {};
  let n = 0;
  try {
    for await (const [k, v] of db.iterator()) {
      // Embedded Items and Active Effects have hierarchical LevelDB keys.
      // Check their image paths too, while reporting only top-level documents.
      if (v && typeof v.img === "string" && v.img) imgRefs.add(v.img);
      const tok = v?.prototypeToken?.texture?.src;
      if (typeof tok === "string" && tok) imgRefs.add(tok);
      for (const face of v?.prototypeToken?.flags?.tokenflip?.tokenfaces ?? []) {
        if (typeof face?.img === "string" && face.img) imgRefs.add(face.img);
      }
      if (typeof v?.texture?.src === "string" && v.texture.src) imgRefs.add(v.texture.src);
      const m = k.match(/^!([a-zA-Z]+)!([^!]+)$/);
      if (!m) continue;
      n++;
      byColl[m[1]] = (byColl[m[1]] || 0) + 1;
    }
  } catch (e) {
    problems.push(`pack "${pack.name}" could not be read: ${e.message}`);
    rows.push([pack.name, pack.type, "-", 0, "UNREADABLE"]);
    await db.close().catch(() => {});
    fs.rmSync(tmp, { recursive: true, force: true });
    continue;
  }
  await db.close();
  fs.rmSync(tmp, { recursive: true, force: true });
  totalDocs += n;
  const want = COLL[pack.type];
  const found = Object.keys(byColl);
  const bad = want && !byColl[want];
  if (bad) problems.push(`pack "${pack.name}" declares type ${pack.type} but contains ${found.join("/") || "nothing"}`);
  if (pack.type === "Item" || pack.type === "Actor" || pack.type === "Adventure") {
    if (!pack.system) problems.push(`pack "${pack.name}" is type ${pack.type} but declares no system`);
  }
  rows.push([pack.name, pack.type, found.join("/"), n, bad ? "TYPE MISMATCH" : "ok"]);
}

note("pack                     declared    contents        docs  status");
for (const [a, b, c, d, e] of rows) {
  note(`${(a ?? "").padEnd(24)} ${(b ?? "").padEnd(11)} ${(c ?? "").padEnd(15)} ${String(d).padStart(4)}  ${e}`);
}
note(`\n${rows.length} packs, ${totalDocs} documents`);

// ---- images ---------------------------------------------------------------
const missing = [];
for (const ref of imgRefs) {
  if (CORE_PREFIXES.some((p) => ref.startsWith(p))) {
    if (ref.startsWith("modules/") && !fs.existsSync(path.join(DATA, ref))) missing.push(ref);
    continue;
  }
  if (!fs.existsSync(path.join(DATA, ref))) missing.push(ref);
}
note(`image refs   : ${imgRefs.size} distinct, ${missing.length} unresolved`);
if (missing.length) {
  const sample = missing.slice(0, 8);
  note(`  e.g. ${sample.join(", ")}`);
  if (missing.length > 8) note(`  ... and ${missing.length - 8} more`);
  problems.push(`${missing.length} image paths do not resolve on this install`);
}

// ---- verdict --------------------------------------------------------------
note("");
if (problems.length) {
  note(`FAIL — ${problems.length} problem(s):`);
  for (const p of problems) note(`  • ${p}`);
  process.exit(1);
}
note("PASS — manifest valid, all packs open, types match, images resolve.");
note("Enable it in Manage Modules, then reload the world.");
