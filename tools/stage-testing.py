#!/usr/bin/env python3
"""Create an isolated build-stage copy for the CE Testing content channel.

The canonical sources remain stable-shaped on the testing branch, so feature
changes can be promoted to main without carrying a second copy of every document.
This script never modifies its input tree or stable package.
"""
from pathlib import Path
import json
import re
import shutil
import sys

SOURCE = Path(__file__).resolve().parents[1]
SYSTEM, MODULE = "sw25-ce", "sw25-compendium"
TEST_SYSTEM, TEST_MODULE = SYSTEM + "-test", MODULE + "-test"
REPO = "CrestedEcho/sw25-ce-content-installer"
CHANNEL_MANIFEST = f"https://raw.githubusercontent.com/{REPO}/testing-manifest/module.json"
SYSTEM_MANIFEST = "https://raw.githubusercontent.com/CrestedEcho/sw25-ce/refs/heads/testing-manifest/system.json"
STABLE_SYSTEM_MANIFEST = "https://github.com/CrestedEcho/sw25-ce/releases/latest/download/system.json"
STABLE_MODULE_MANIFEST = f"https://github.com/{REPO}/releases/latest/download/module.json"

# Bound these replacements so repository names, slug strings and already
# namespaced testing values do not acquire accidental suffixes.
OLD = re.compile(r"(?<![\w-])(sw25-ce|sw25-compendium)(?![\w-])")
NEW = re.compile(r"(?<![\w-])(sw25-ce-test|sw25-compendium-test)(?![\w-])")
def namespaced(value):
    return OLD.sub(lambda m: m.group(0) + "-test", value)
def reverse(value):
    return NEW.sub(lambda m: m.group(0)[:-5], value)
def map_strings(node, mapper):
    if isinstance(node, str):
        return mapper(node)
    if isinstance(node, list):
        return [map_strings(v, mapper) for v in node]
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            k2 = mapper(k)
            assert k2 not in out, f"Namespace key collision: {k2}"
            out[k2] = map_strings(v, mapper)
        return out
    return node

def stage(dest, version, tag):
    dest = dest.resolve()
    assert dest.name == TEST_MODULE, "The staging directory must be named exactly as the testing module ID"
    assert dest != SOURCE.resolve() and not dest.exists(), "Use a fresh isolated staging directory"
    assert re.fullmatch(r"\d+\.\d+\.\d+-testing\.\d+", version), version
    assert tag == f"testing-v{version}", tag
    dest.mkdir(parents=True)
    for folder in ("_source", "assets", "tools"):
        shutil.copytree(SOURCE / folder, dest / folder)
    for name in ("README.md", "LICENSE.md"):
        shutil.copy2(SOURCE / name, dest / name)

    ids = {}
    documents = 0
    changed = 0
    for packdir in sorted((dest / "_source").iterdir()):
        if not packdir.is_dir():
            continue
        ids[packdir.name] = set()
        for f in sorted(packdir.glob("*.json")):
            before = json.loads(f.read_text(encoding="utf-8"))
            after = map_strings(before, namespaced)
            # Assert all numbers, IDs, document content and relationships are
            # exactly preserved apart from the two namespace substitutions.
            assert map_strings(after, reverse) == before, f"Non-reversible change: {f}"
            if "_id" in before:
                assert after["_id"] == before["_id"]
                assert before["_id"] not in ids[packdir.name], f"Duplicate document ID: {f}"
                ids[packdir.name].add(before["_id"])
            documents += 1
            if before != after:
                changed += 1
                f.write_text(json.dumps(after, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            assert map_strings(after, namespaced) == after, f"Stable namespace leaked: {f}"

    # Transform verification utilities in the staged copy so all original
    # release assertions are exercised in the testing namespace.
    for f in (dest / "tools").rglob("*"):
        if f.is_file() and f.suffix in {".py", ".mjs", ".sh"}:
            txt = f.read_text(encoding="utf-8")
            transformed = namespaced(txt)
            if transformed != txt:
                f.write_text(transformed, encoding="utf-8")

    stable = json.loads((SOURCE / "module.json").read_text(encoding="utf-8"))
    manifest = map_strings(stable, namespaced)
    assert manifest["id"] == TEST_MODULE
    manifest["title"] = stable["title"] + " (CE Testing)"
    manifest["description"] = (
        "<p><strong>TESTING ONLY.</strong> Enable only in a new disposable "
        "Sword World 2.5 CE Testing world. Stable package IDs remain separate.</p>"
        + re.sub(r"<p>[\d,]+ of the [\d,]+ entries carry their own artwork;[^<]*</p>", "<p>Includes illustrated abilities, equipment, monsters, and optional 2.0-to-2.5 conversions.</p>", manifest["description"])
    )
    manifest["version"] = version
    manifest["url"] = f"https://github.com/{REPO}/tree/testing"
    manifest["manifest"] = CHANNEL_MANIFEST
    manifest["download"] = f"https://github.com/{REPO}/releases/download/{tag}/module.zip"
    for sysdep in manifest["relationships"]["systems"]:
        if sysdep["id"] == TEST_SYSTEM:
            sysdep["manifest"] = SYSTEM_MANIFEST
            sysdep["compatibility"] = {"minimum": "3.0.0-testing.1"}
    assert [x["id"] for x in manifest["relationships"]["systems"]] == [TEST_SYSTEM]
    assert [x["name"] for x in manifest["packs"]] == [x["name"] for x in stable["packs"]]
    assert set(ids) == {x["name"] for x in manifest["packs"]}, "Missing or extra source pack"
    for pack in manifest["packs"]:
        if pack["type"] in {"Actor", "Item", "Adventure"}:
            assert pack["system"] == TEST_SYSTEM
    for folder in manifest.get("packFolders", []):
        folder["name"] += " (Testing)"
    (dest / "module.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Source-cited new equipment is materialized before the legacy catalogue so
    # the latter can exclude all canonical 2.5 names. The legacy generator adds
    # its own pack to this testing manifest, never to the original stable file.
    import subprocess
    subprocess.run([sys.executable, str(dest / "tools/item-expansion/generate.py"), str(dest)], check=True)
    subprocess.run([sys.executable, str(dest / "tools/legacy-items/generate.py"), str(dest)], check=True)
    # Native birth backgrounds are testing-only, sourced from the existing character builder.
    subprocess.run([sys.executable, str(dest / "tools/backgrounds/generate.py"), str(dest)], check=True)
    subprocess.run([sys.executable, str(dest / "tools/backgrounds/verify.py"), str(dest)], check=True)
    manifest = json.loads((dest / "module.json").read_text(encoding="utf-8"))
    assert {p["name"] for p in manifest["packs"]} == {p.name for p in (dest / "_source").iterdir() if p.is_dir()}
    assert all(p.get("system", TEST_SYSTEM) == TEST_SYSTEM for p in manifest["packs"])

    # Repair known imported spell placeholders in this isolated channel only.
    subprocess.run([sys.executable, str(dest / "tools/spell-metadata/repair.py"), str(dest)], check=True)

    # Build testing-only authored ability illustrations after namespace conversion.
    # Their generated files and data references are present before LevelDB packaging.
    subprocess.run([sys.executable, str(dest / "tools/ability-art/generate.py"), str(dest)], check=True)
    subprocess.run([sys.executable, str(dest / "tools/ability-art/verify.py"), str(dest)], check=True)
    subprocess.run([sys.executable, str(dest / "tools/loot-art/generate.py"), str(dest)], check=True)

    readme = (dest / "README.md").read_text(encoding="utf-8")
    readme = namespaced(readme).replace(namespaced(STABLE_SYSTEM_MANIFEST), SYSTEM_MANIFEST).replace(namespaced(STABLE_MODULE_MANIFEST), CHANNEL_MANIFEST)
    (dest / "README.md").write_text(
        "# CE Testing companion content\n\n"
        "Use this separately installed module only in disposable CE Testing worlds. "
        "Do not change the system of your live campaign. All pack and document IDs are retained; "
        "the package and system namespaces are separate from stable.\n\n"
        f"Testing module manifest: {CHANNEL_MANIFEST}\n\n"
        f"Required CE Testing system manifest: {SYSTEM_MANIFEST}\n\n"
        + readme,
        encoding="utf-8",
    )
    print(f"Prepared {documents} source documents across {len(ids)} packs; {changed} namespace rewrites, IDs intact.")
    print(f"Module ID: {TEST_MODULE}; system ID: {TEST_SYSTEM}; version: {version}")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: stage-testing.py <new-stage-directory> <version> <tag>")
    stage(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
