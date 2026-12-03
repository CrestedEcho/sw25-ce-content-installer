#!/usr/bin/env python3
"""Stage art for the module and rewrite image paths.

Foundry documents store image paths relative to the DATA root. On another
person's install, `assets/sw25-content/...` does not exist. This collects every
image the packs reference, optionally copies/copies-down into the module's own
`assets/` tree, and rewrites the JSON in `_source/` to `modules/<id>/assets/...`.

Default is a REPORT. Nothing is copied or rewritten without --apply.
Commit the repo before --apply: the rewrite is a git diff away from undo.

Usage:
  tools/stage-art.py                          # report what would ship
  tools/stage-art.py --apply                  # copy at original size
  tools/stage-art.py --apply --resize 512x768 --quality 80
"""
import argparse, json, os, shutil, subprocess, sys
from collections import Counter, defaultdict

MODULE_ID = "sw25-compendium"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "_source")
DATA = os.environ.get("FOUNDRY_DATA", "/mnt/storage/FoundryVTT/Data")
DEST_ROOT = os.path.join(ROOT, "assets")

IMAGE_KEYS = {"img", "src", "thumb", "avatar", "texture"}  # texture is a dict; src inside


def iter_refs(node, path=()):
    """Yield (list_of_key_paths, value) for every image-ish string field."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in IMAGE_KEYS and isinstance(v, str) and v.lower().endswith(
                (".webp", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".avif")
            ):
                yield path + (k,), v
            else:
                yield from iter_refs(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from iter_refs(v, path + (i,))


def set_in(node, path, value):
    for p in path[:-1]:
        node = node[p]
    node[path[-1]] = value


def is_remote(v):
    # `icons/` and `systems/` ship with the app / system; `modules/` is already module-relative.
    return v.startswith(("http://", "https://", "data:", "modules/", "systems/", "icons/", "ui/", "fonts/"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="actually copy art and rewrite JSON")
    ap.add_argument("--resize", help="ImageMagick geometry, e.g. 512x768")
    ap.add_argument("--quality", type=int, default=80, help="webp quality (default 80)")
    ap.add_argument("--only", help="only stage refs under this prefix, e.g. sw25-content/items")
    args = ap.parse_args()

    if not os.path.isdir(SOURCE):
        sys.exit(f"no _source/ at {SOURCE}")

    files, refs, groups = [], Counter(), defaultdict(lambda: [0, 0])
    for pack in sorted(os.listdir(SOURCE)):
        pdir = os.path.join(SOURCE, pack)
        if not os.path.isdir(pdir):
            continue
        for fn in sorted(os.listdir(pdir)):
            if not fn.endswith(".json"):
                continue
            path = os.path.join(pdir, fn)
            doc = json.load(open(path, encoding="utf-8"))
            hits = [(kp, v) for kp, v in iter_refs(doc) if not is_remote(v)]
            if hits:
                files.append((path, doc, hits))
                for _, v in hits:
                    refs[v] += 1
                    grp = "/".join(v.split("/")[:2])
                    groups[grp][0] += 1

    total = 0
    missing = []
    for rel in refs:
        abs_ = os.path.join(DATA, rel)
        if os.path.exists(abs_):
            total += os.path.getsize(abs_)
            groups["/".join(rel.split("/")[:2])][1] += os.path.getsize(abs_)
        else:
            missing.append(rel)

    print(f"module        : {MODULE_ID}")
    print(f"documents     : {len(files)} reference {len(refs)} unique images")
    if missing:
        print(f"MISSING       : {len(missing)} referenced files do not exist on disk")
        for m in missing[:5]:
            print("   ", m)
    print(f"total on disk : {total / 1e6:.1f} MB")
    print("\nby group:")
    for g, (n, b) in sorted(groups.items(), key=lambda x: -x[1][1]):
        print(f"  {g:38} {n:5} refs  {b / 1e6:8.1f} MB")

    if not args.apply:
        print("\n(report only — pass --apply to copy and rewrite)")
        return

    allow = args.only
    copied = rewritten = 0
    for path, doc, hits in files:
        changed = False
        for kp, v in hits:
            if allow and not v.startswith("assets/" + allow) and not v.startswith(allow):
                continue
            src = os.path.join(DATA, v)
            if not os.path.exists(src):
                continue
            rel = v[len("assets/"):] if v.startswith("assets/") else v
            dst = os.path.join(DEST_ROOT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
                if args.resize:
                    subprocess.run(
                        ["convert", src, "-resize", args.resize, "-quality", str(args.quality), dst],
                        check=True,
                    )
                else:
                    shutil.copy2(src, dst)
                copied += 1
            set_in(doc, kp, f"modules/{MODULE_ID}/assets/{rel}")
            changed = True
            rewritten += 1
        if changed:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, ensure_ascii=False)
                fh.write("\n")

    size = sum(
        os.path.getsize(os.path.join(dp, f))
        for dp, _, fns in os.walk(DEST_ROOT)
        for f in fns
    )
    print(f"\nstaged {copied} files into assets/ ({size / 1e6:.1f} MB)")
    print(f"rewrote {rewritten} image paths in _source/")
    print("now run tools/build.sh, then tools/install.sh")


if __name__ == "__main__":
    main()
