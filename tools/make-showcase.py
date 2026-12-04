#!/usr/bin/env python3
"""Build the README showcase images from the module's own art and folder data.

  docs/img/monsters.png   contact sheet of monster portraits (files from assets/)
  docs/img/items.png      grid of item icons
  docs/img/structure.png  how the packs and folders are arranged
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = "/home/echo/workspace/sw25-compendium"
ASSETS = os.path.join(ROOT, "assets")
SOURCE = os.path.join(ROOT, "_source")
OUT = os.path.join(ROOT, "docs", "img")
os.makedirs(OUT, exist_ok=True)

PAPER = (243, 236, 218)
INK = (52, 40, 29)
MUTED = (120, 101, 78)
GOLD = (176, 141, 74)
RED = (122, 59, 46)
BLUE = (59, 90, 122)
GREEN = (90, 122, 59)


def font(size, bold=True):
    for path in (("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold
                  else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def contact_sheet(files, cols, img_size, caption_h, path, pad=12, bg=PAPER):
    rows = (len(files) + cols - 1) // cols
    cell_h = img_size + caption_h
    W = cols * img_size + (cols + 1) * pad
    H = rows * cell_h + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(sheet)
    cap_font = font(15, bold=False)
    for i, f in enumerate(files):
        r, c = divmod(i, cols)
        x = pad + c * (img_size + pad)
        y = pad + r * (cell_h + pad)
        try:
            im = Image.open(f).convert("RGBA")
        except Exception:
            continue
        im.thumbnail((img_size - 8, img_size - 8), Image.LANCZOS)
        tile = Image.new("RGBA", (img_size - 8, img_size - 8), (0, 0, 0, 0))
        tile.paste(im, ((tile.width - im.width) // 2, (tile.height - im.height) // 2), im)
        sheet.paste(tile, (x + 4, y + 4), tile)
        d.rectangle([x, y, x + img_size, y + img_size], outline=GOLD, width=2)
        if caption_h:
            name = os.path.basename(f).split("-portrait")[0].replace("-", " ").title()
            while d.textlength(name, font=cap_font) > img_size - 6 and len(name) > 4:
                name = name[:-2]
            tw = d.textlength(name, font=cap_font)
            d.text((x + (img_size - tw) / 2, y + img_size + 4), name, font=cap_font, fill=MUTED)
    sheet.save(path, optimize=True)
    print(f"{os.path.basename(path):16s} {sheet.size[0]}x{sheet.size[1]}  {os.path.getsize(path)/1024:.0f} KB  {len(files)} tiles")


def structure(path):
    """Draw the pack/folder arrangement from the module's own manifest and _source."""
    manifest = json.load(open(os.path.join(ROOT, "module.json")))
    packs = {p["name"]: p for p in manifest["packs"]}
    folders = manifest["packFolders"]

    rows = []
    for group in folders:
        rows.append(("group", group["name"], group.get("color", GOLD)))
        for pid in group["packs"]:
            p = packs.get(pid, {})
            rows.append(("pack", f"{p.get('label', pid)}  ·  {pid}", None))
            if pid == "sw25-class-techniques":
                base = os.path.join(SOURCE, pid)
                docs = []
                folders = {}
                for fn in sorted(os.listdir(base)):
                    if not fn.endswith(".json"):
                        continue
                    doc = json.load(open(os.path.join(base, fn)))
                    (folders.__setitem__(doc["_id"], doc) if doc.get("_key", "").startswith("!folders!")
                     else docs.append(doc))

                def top_of(fid):
                    seen = set()
                    while fid in folders and fid not in seen:
                        seen.add(fid)
                        if not folders[fid].get("folder"):
                            return folders[fid]["name"]
                        fid = folders[fid].get("folder")
                    return None

                per_class = {}
                for doc in docs:
                    name = top_of(doc.get("folder"))
                    if name:
                        per_class[name] = per_class.get(name, 0) + 1
                for name in sorted(per_class):
                    rows.append(("sub", name, None, per_class[name]))

    pad = 26
    line_h = 30
    H = pad * 2 + len(rows) * line_h + 60
    W = 980
    sheet = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(sheet)
    d.text((pad, pad), "Sword World 2.5 Compendium", font=font(26), fill=INK)
    d.text((pad, pad + 36), "11 packs · 4,097 entries · 586 folders", font=font(15, bold=False), fill=MUTED)
    y = pad + 78
    for row in rows:
        kind, text = row[0], row[1]
        if kind == "group":
            d.rectangle([pad, y + 4, pad + 12, y + 16], fill=row[2])
            d.text((pad + 22, y + 1), text.upper(), font=font(17), fill=INK)
            y += line_h + 4
        elif kind == "pack":
            d.text((pad + 34, y + 2), "▸ " + text, font=font(15, bold=False), fill=INK)
            y += line_h
        else:
            count = row[3]
            d.text((pad + 70, y + 2), text, font=font(14, bold=False), fill=MUTED)
            label = str(count)
            d.text((W - pad - d.textlength(label, font=font(13, bold=False)) - 6, y + 3), label,
                   font=font(13, bold=False), fill=MUTED)
            y += int(line_h * 0.82)
    d.text((pad, H - pad - 18), "one document per technique · filed by class, then by level",
           font=font(14, bold=False), fill=MUTED)
    sheet.save(path, optimize=True)
    print(f"{os.path.basename(path):16s} {sheet.size[0]}x{sheet.size[1]}  {os.path.getsize(path)/1024:.0f} KB")


def main():
    mon = os.path.join(ASSETS, "sw25-content/actors/monsters")
    monsters = sorted(f for f in os.listdir(mon) if f.endswith("-portrait.webp"))
    picks = [monsters[i] for i in range(0, len(monsters), max(1, len(monsters) // 18))][:18]
    contact_sheet([os.path.join(mon, p) for p in picks], cols=6, img_size=176, caption_h=22,
                  path=os.path.join(OUT, "monsters.png"))

    icons = []
    for d in (os.path.join(ASSETS, "sw25-content/items"), os.path.join(ASSETS, "icons")):
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            icons.extend(os.path.join(root, f) for f in sorted(files) if f.endswith(".webp"))
    contact_sheet(icons[:30], cols=10, img_size=100, caption_h=0,
                  path=os.path.join(OUT, "items.png"), pad=8)

    structure(os.path.join(OUT, "structure.png"))


if __name__ == "__main__":
    main()
