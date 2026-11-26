"""Drawing kit for picture lettering: export the originals, preview new art on real screenshots, freeze approved art.

    python tools/artkit.py SPEC.json export            original_<key>.png + original.json in the output folder
    python tools/artkit.py SPEC.json preview ART.py    check ART.py, write preview_<key>.png (add --lcd for a screen
                                                       simulation row)
    python tools/artkit.py SPEC.json freeze ART.py OUT.py
                                                       approved art -> a module without original pixels
    options: --rom PATH (default rom/cakeya.gbc)

Nothing here changes the game.  ART.py defines art() -> {key: picture, or list of pictures}; a picture is a list of pixel
rows of colour numbers 0..3, with the same meaning as in the original of that key.  It may also define
check(art, rom_bytes), called by preview (use it for limits of the game, e.g. free tiles of a screen).

SPEC.json (see tools/examples/artkit_game1.json):
  "out": folder for the files
  "pictures": {key: {
      "original": one of
          {"map": {"tiles": "90", "map": "93", "col": 0, "row": 0, "w": 14, "h": 22}}      cells of a record's map,
                                                          tiles from another record's stream ("pad": N blank cells
                                                          left and right, "blank": tile number of that cell)
          {"table": {"tiles": "20", "offset": "0x413E6", "w": 10, "h": 2, "row_step": 12, "item_step": 24,
                     "count": 10}}                        a list of pictures from a name table in the ROM
          {"sheet": {"tiles": "22", "items": [[first, sprites], ...]}}
                                                          8 x 16 sprite lettering; first = tile place in the stream
          {"dump": {"dir": "...", "below": 60}}           the sprites of an emulator dump (oam.bin, vram.bin, made
                                                          with tools/re/trace.lua MODE="dump") above screen line N
      "size": [rows, columns]            required size of the new art; columns null = a multiple of 8 up to
                                         "max_width"; lists need every item to match
      "shot": screenshot (160 x 144) that shows the ORIGINAL at "at": [x, y]; screen colours are read from it
      "colours_item": which list item the screenshot shows (default 0)
      "transparent": true for sprites (colour 0 not drawn)
      "preview": optional {"shot": other background, "at": [x, y], "window": rows shown at once (a scrolling list),
                           "clear": [x0, x1] columns wiped with colour 3 before drawing the ink, "center": x}
  }}
Paths are relative to the current folder.
"""
import argparse
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from cakeya.menus import record, unpack, file_off, tile_pixels, tile_index


def stream(rom, res):
    return unpack(rom, *record(rom, int(res, 16))["tiles"])[0]


def block(tiles, ids, columns):
    """Background tile numbers, row by row -> picture."""
    out = []
    for y in range(len(ids) // columns):
        px = [tile_pixels(tiles[16 * tile_index(i):16 * tile_index(i) + 16]) for i in ids[y * columns:(y + 1) * columns]]
        out += [sum((p[k] for p in px), []) for k in range(8)]
    return out


def sprites(tile_at, listed):
    """8 x 16 sprites [(x, y, tile, attribute)] -> (picture, left, top)."""
    left, top = min(s[0] for s in listed), min(s[1] for s in listed)
    w, h = max(s[0] for s in listed) + 8 - left, max(s[1] for s in listed) + 16 - top
    out = [[0] * w for _ in range(h)]
    for x, y, t, a in listed:
        px = tile_pixels(tile_at(t, a)) + tile_pixels(tile_at(t + 1, a))
        if a & 0x40:
            px = px[::-1]
        if a & 0x20:
            px = [row[::-1] for row in px]
        for j in range(16):
            for i in range(8):
                if px[j][i]:
                    out[y - top + j][x - left + i] = px[j][i]
    return out, left, top


def original(rom, spec):
    """-> picture or list of pictures"""
    kind, o = next(iter(spec.items()))
    if kind == "map":
        r = record(rom, int(o["map"], 16))
        base = file_off(*r["map"])
        pad = o.get("pad", 0)
        ids = []
        for y in range(o["row"], o["row"] + o["h"]):
            row = list(rom[base + y * r["w"] + o["col"]:base + y * r["w"] + o["col"] + o["w"]])
            ids += [o.get("blank", 0x80)] * pad + row + [o.get("blank", 0x80)] * pad
        return block(stream(rom, o["tiles"]), ids, o["w"] + 2 * pad)
    if kind == "table":
        tiles, start = stream(rom, o["tiles"]), int(o["offset"], 16)
        out = []
        for k in range(o["count"]):
            ids = []
            for y in range(o["h"]):
                a = start + k * o["item_step"] + y * o["row_step"]
                ids += list(rom[a:a + o["w"]])
            out.append(block(tiles, ids, o["w"]))
        return out
    if kind == "sheet":
        tiles = stream(rom, o["tiles"])
        return [sprites(lambda t, a: tiles[16 * t:16 * t + 16],
                        [(8 * i, 0, first + 2 * i, 0) for i in range(n)])[0] for first, n in o["items"]]
    if kind == "dump":
        vram = open(os.path.join(o["dir"], "vram.bin"), "rb").read()
        oam = open(os.path.join(o["dir"], "oam.bin"), "rb").read()
        listed = [(oam[i + 1] - 8, oam[i] - 16, oam[i + 2], oam[i + 3]) for i in range(0, 160, 4)
                  if 0 < oam[i] < 160 and 0 < oam[i + 1] < 168 and oam[i] - 16 < o.get("below", 144)]
        return sprites(lambda t, a: vram[0x2000 * (a >> 3 & 1) + 16 * t:][:16], listed)[0]
    raise ValueError("unknown original " + kind)


def many(value):
    """A picture or a list of pictures -> list of pictures."""
    return value if value and isinstance(value[0][0], list) else [value]


def screen_colours(picture, shot, at, transparent):
    """colour number -> screen colour, read where the screenshot shows the original picture."""
    votes = {}
    for j, row in enumerate(picture):
        for i, v in enumerate(row):
            x, y = at[0] + i, at[1] + j
            if (transparent and v == 0) or not (0 <= x < shot.width and 0 <= y < shot.height):
                continue
            c = shot.getpixel((x, y))
            votes.setdefault(v, {}).setdefault(c, 0)
            votes[v][c] += 1
    palette = [(255, 0, 255)] * 4
    for v, found in votes.items():
        palette[v] = max(found, key=found.get)
    return palette


def paint(im, picture, x, y, palette, skip=None):
    for j, row in enumerate(picture):
        for i, v in enumerate(row):
            if v != skip and 0 <= x + i < im.width and 0 <= y + j < im.height:
                im.putpixel((x + i, y + j), palette[v])


def lcd(im):
    """Rough look of the unlit Game Boy Color screen: colours mix and lose contrast."""
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b = (c >> 3 for c in px[x, y])
            px[x, y] = (min(960, r * 26 + g * 4 + b * 2) >> 2, min(960, g * 24 + b * 8) >> 2,
                        min(960, r * 6 + g * 4 + b * 22) >> 2)
    return out


def save_rows(rows, path, scale=3):
    """Rows of pictures -> one scaled picture."""
    cell = max(i.width for r in rows for i in r) * scale + 16
    out = Image.new("RGB", (max(len(r) for r in rows) * cell, sum(max(i.height for i in r) * scale + 16 for r in rows)),
                    (60, 60, 70))
    y = 8
    for r in rows:
        for k, i in enumerate(r):
            out.paste(i.resize((i.width * scale, i.height * scale), Image.NEAREST), (k * cell + 8, y))
        y += max(i.height for i in r) * scale + 16
    out.save(path)
    print("wrote", path)


def palette_of(spec, orig):
    shot = Image.open(spec["shot"]).convert("RGB")
    return screen_colours(many(orig)[spec.get("colours_item", 0)], shot, spec["at"], spec.get("transparent", False))


def check_sizes(spec, art):
    for key, s in spec["pictures"].items():
        if key not in art:
            raise SystemExit("art has no key " + key)
        rows, columns = s["size"]
        for n, p in enumerate(many(art[key])):
            w = len(p[0])
            if len(p) != rows or any(len(r) != w for r in p):
                raise SystemExit("%s %d must be %d rows of equal length" % (key, n, rows))
            if columns is not None and w != columns:
                raise SystemExit("%s %d must be %d wide, is %d" % (key, n, columns, w))
            if columns is None and (w % 8 or w > s.get("max_width", 160)):
                raise SystemExit("%s %d: width %d must be a multiple of 8, at most %d" % (key, n, w, s.get("max_width", 160)))
            if any(c not in (0, 1, 2, 3) for r in p for c in r):
                raise SystemExit("%s %d: colour numbers are 0..3" % (key, n))
            tiles = {tuple(tuple(p[y + j][x:x + 8]) for j in range(8)) for y in range(0, rows - 7, 8)
                     for x in range(0, w - 7, 8)}
            print("%s %d: %d x %d, %d distinct tiles" % (key, n, w, rows, len(tiles)))


def preview(spec, rom, art, out, with_lcd):
    for key, s in spec["pictures"].items():
        orig = original(rom, s["original"])
        palette = palette_of(s, orig)
        p = s.get("preview", {})
        transparent = s.get("transparent", False)
        background = Image.open(p.get("shot", s["shot"])).convert("RGB")
        x, y = p.get("at", s["at"])
        pictures = [Image.open(s["shot"]).convert("RGB")]
        for picture in many(art[key]):
            window = p.get("window", len(picture))
            for start in range(0, len(picture), window):
                start = min(start, max(0, len(picture) - window))
                part = picture[start:start + window]
                im = background.copy()
                left = p["center"] - len(part[0]) // 2 if "center" in p else x
                if "clear" in p:
                    x0, x1 = p["clear"]
                    ImageDraw.Draw(im).rectangle((x0, y, x1 - 1, y + len(part) - 1), fill=palette[3])
                    paint(im, part, left, y, palette, skip=3)
                else:
                    paint(im, part, left, y, palette, skip=0 if transparent else None)
                pictures.append(im)
        rows = [pictures[i:i + 5] for i in range(0, len(pictures), 5)]
        if with_lcd:
            rows += [[lcd(i) for i in r] for r in rows]
        save_rows(rows, os.path.join(out, "preview_%s.png" % key))


def freeze(spec, rom, art, path):
    """Pixels equal to the original are written as '.', and read from the ROM again when the module is used."""
    lines = ['"""Approved picture lettering.  One string per pixel row: colour number 0..3, or "." = the original pixel',
             '(read from the ROM, so no original artwork is stored here).  art(originals) takes {key: original}."""', ""]
    lines.append("DATA = {")
    for key, s in spec["pictures"].items():
        orig = many(original(rom, s["original"]))
        value = many(art[key])
        listed = value is art[key]
        lines.append("    %r: (%r, [" % (key, listed))
        for n, p in enumerate(value):
            base = orig[n] if n < len(orig) else None
            if base and (len(base), len(base[0])) != (len(p), len(p[0])):
                base = None
            lines.append("        [")
            for y, row in enumerate(p):
                lines.append('            "%s",' % "".join("." if base and c == base[y][x] else str(c)
                                                           for x, c in enumerate(row)))
            lines.append("        ],")
        lines.append("    ]),")
    lines += ["}", "", "", "def art(originals):", "    out = {}", "    for key, (listed, pictures) in DATA.items():",
              "        o = originals[key]",
              "        base = o if o and isinstance(o[0][0], list) else [o]",
              "        done = [[[base[n][y][x] if c == '.' else int(c) for x, c in enumerate(row)]",
              "                 for y, row in enumerate(p)] for n, p in enumerate(pictures)]",
              "        out[key] = done if listed else done[0]", "    return out", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    module = load(path)
    again = module.art({k: original(rom, s["original"]) for k, s in spec["pictures"].items()})
    if any(again[k] != art[k] for k in spec["pictures"]):
        raise SystemExit("the frozen module does not reproduce the art")
    print("wrote", path, "(checked: reproduces the art)")


def load(path):
    sp = importlib.util.spec_from_file_location("art_module_" + str(abs(hash(path))), path)
    module = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(module)
    return module


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("command", choices=("export", "preview", "freeze"))
    ap.add_argument("files", nargs="*", help="ART.py [OUT.py]")
    ap.add_argument("--rom", default=os.path.join("rom", "cakeya.gbc"))
    ap.add_argument("--lcd", action="store_true")
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    rom = open(a.rom, "rb").read()
    out = spec.get("out", os.path.join("work", "art"))
    os.makedirs(out, exist_ok=True)
    if a.command == "export":
        data = {}
        for key, s in spec["pictures"].items():
            orig = original(rom, s["original"])
            palette = palette_of(s, orig)
            data[key] = dict(picture=orig, colours=palette)
            pictures = []
            for p in many(orig):
                im = Image.new("RGB", (len(p[0]), len(p)), (0, 150, 0))
                paint(im, p, 0, 0, palette, skip=0 if s.get("transparent") else None)
                pictures.append([im])
            save_rows(pictures, os.path.join(out, "original_%s.png" % key), 4)
        with open(os.path.join(out, "original.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
        return
    if len(a.files) != (1 if a.command == "preview" else 2):
        ap.error("preview needs ART.py; freeze needs ART.py OUT.py")
    module = load(a.files[0])
    art = module.art()
    check_sizes(spec, art)
    if a.command == "preview":
        if hasattr(module, "check"):
            module.check(art, rom)
        preview(spec, rom, art, out, a.lcd)
    else:
        freeze(spec, rom, art, a.files[1])


if __name__ == "__main__":
    main()
