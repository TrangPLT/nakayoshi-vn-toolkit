"""Render whole screens the way the game's picture loader (00:0EDE) builds them, to find picture text and measure room.

    python tools/screens.py OUT.png 90 98             screens that start at these records (hex)
    python tools/screens.py OUT.png --all             every screen record, on numbered contact sheets OUT_00.png ...
    python tools/screens.py OUT.png 20 --grid         with an 8 pixel grid and cell numbers
    python tools/screens.py OUT.png --tiles 22 61     the tile streams of records instead (--tall = 8 x 16 sprite order)
    options: --rom PATH (default rom/cakeya.gbc)  --scale N  --signed-from ROW

A record whose flag 0x80 is set continues with the next record.  Per record: flag 01 palettes, 02 attribute map,
04 tile map, 08 tiles, 40 tiles go to VRAM bank 1.  Background tile numbers use signed addressing (8800-97FF), which
holds for every screen seen in game 1; --signed-from ROW treats the rows above ROW as unsigned.
Sprite lettering and text that code assembles from tiles do not show on a screen: look at the tile streams (--tiles).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from cakeya.menus import record, unpack, file_off, tile_pixels

GREYS = [(255, 255, 255), (170, 170, 170), (85, 85, 85), (0, 0, 0)]


def chain(rom, first):
    """-> (the two VRAM banks after loading, [(record number, record)])"""
    vram = [bytearray(0x2000), bytearray(0x2000)]
    records = []
    i = first
    while i < 256:
        r = record(rom, i)
        records.append((i, r))
        if r["flags"] & 8:
            tiles = unpack(rom, *r["tiles"])[0]
            bank, at = 1 if r["flags"] & 0x40 else 0, r["dest"] & 0x1FFF
            tiles = tiles[:0x2000 - at]
            vram[bank][at:at + len(tiles)] = tiles
        if not r["flags"] & 0x80:
            break
        i += 1
    return vram, records


def colours(rom, records):
    for _, r in records:
        if r["flags"] & 1:
            p = rom[file_off(*r["pal"]):][:64]
            return [tuple(((p[2 * k] | p[2 * k + 1] << 8) >> s & 31) * 255 // 31 for s in (0, 5, 10)) for k in range(32)]
    return GREYS * 8


def layer(rom, vram, r, palette, signed_from=0):
    n = r["w"] * r["h"]
    cells = rom[file_off(*r["map"]):][:n]
    attrs = rom[file_off(*r["attr"]):][:n] if r["flags"] & 2 else bytes(n)
    im = Image.new("RGB", (r["w"] * 8, r["h"] * 8), (255, 0, 255))
    for c in range(len(cells)):
        row, col = c // r["w"], c % r["w"]
        t, a = cells[c], attrs[c]
        at = 16 * t + (0x1000 if row >= signed_from and t < 128 else 0)
        px = tile_pixels(vram[a >> 3 & 1][at:at + 16])
        for y in range(8):
            for x in range(8):
                v = px[7 - y if a & 0x40 else y][7 - x if a & 0x20 else x]
                im.putpixel((col * 8 + x, row * 8 + y), palette[(a & 7) * 4 + v])
    return im


def screen(rom, first, signed_from=0):
    """-> [(record number, record, picture)] for every map layer of the screen that starts at `first`."""
    vram, records = chain(rom, first)
    palette = colours(rom, records)
    return [(i, r, layer(rom, vram, r, palette, signed_from)) for i, r in records
            if r["flags"] & 4 and 0 < r["w"] <= 32 and 0 < r["h"] <= 32]


def screen_starts(rom):
    """Records that start a screen (not the continuation of a chain) and draw a map of a sensible size."""
    out, skip = [], set()
    for i in range(256):
        if i in skip:
            continue
        try:
            _, records = chain(rom, i)
            if screen(rom, i):
                out.append(i)
                skip.update(n for n, _ in records[1:])
        except IndexError:
            pass
    return out


def tile_sheet(tiles, tall=False, columns=16):
    """Tile stream -> grey picture, `columns` tiles per row; tall = pairs of tiles on top of each other."""
    n = len(tiles) // 16
    per = columns * (2 if tall else 1)
    im = Image.new("RGB", (columns * 8, max(1, (n + per - 1) // per) * (16 if tall else 8)), (0, 120, 0))
    for k in range(n):
        px = tile_pixels(tiles[16 * k:16 * k + 16])
        if tall:
            x, y = (k // 2 % columns) * 8, (k // per) * 16 + (k % 2) * 8
        else:
            x, y = (k % columns) * 8, (k // columns) * 8
        for j in range(8):
            for i in range(8):
                im.putpixel((x + i, y + j), GREYS[px[j][i]])
    return im


def with_grid(im, scale):
    big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGB", (big.width + 24, big.height + 24), (40, 40, 48))
    out.paste(big, (24, 24))
    d = ImageDraw.Draw(out)
    for x in range(im.width // 8 + 1):
        d.line([(24 + x * 8 * scale, 24), (24 + x * 8 * scale, out.height)], fill=(0, 0, 0))
        if x < im.width // 8:
            d.text((24 + x * 8 * scale + 3, 8), str(x), fill=(255, 255, 255))
    for y in range(im.height // 8 + 1):
        d.line([(24, 24 + y * 8 * scale), (out.width, 24 + y * 8 * scale)], fill=(0, 0, 0))
        if y < im.height // 8:
            d.text((4, 24 + y * 8 * scale + 3), str(y), fill=(255, 255, 255))
    return out


def sheet(items, width=1400):
    """[(label, picture)] -> one picture, filled left to right."""
    places, x, y, row = [], 8, 8, 0
    for label, im in items:
        if x + im.width + 8 > width and x > 8:
            x, y, row = 8, y + row + 22, 0
        places.append((label, im, x, y))
        x += max(im.width, 6 * len(label)) + 10
        row = max(row, im.height)
    out = Image.new("RGB", (max(width, max(p[2] + p[1].width for p in places) + 8), y + row + 22), (0, 110, 0))
    d = ImageDraw.Draw(out)
    for label, im, x, y in places:
        d.text((x, y), label, fill=(255, 255, 255))
        out.paste(im, (x, y + 12))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("records", nargs="*", help="record numbers in hex")
    ap.add_argument("--rom", default=os.path.join("rom", "cakeya.gbc"))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--tiles", action="store_true")
    ap.add_argument("--tall", action="store_true")
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--signed-from", type=int, default=0)
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    ids = [int(x, 16) for x in a.records]
    if a.all:
        ids = list(range(256)) if a.tiles else screen_starts(rom)
    if not ids:
        ap.error("give record numbers or --all")
    items, seen = [], set()
    for i in ids:
        if a.tiles:
            r = record(rom, i)
            if not r["flags"] & 8 or r["tiles"] in seen:
                continue
            seen.add(r["tiles"])
            try:
                tiles = unpack(rom, *r["tiles"])[0]
            except IndexError:
                continue
            if not tiles or len(tiles) > 0x2000:
                continue
            found = [("%02X" % i, tile_sheet(tiles, a.tall))]
        else:
            found = [("%02X/%02X" % (i, n), im) for n, _, im in screen(rom, i, a.signed_from)]
        for label, im in found:
            if a.grid:
                items.append((label, with_grid(im, a.scale)))
            else:
                items.append((label, im.resize((im.width * a.scale, im.height * a.scale), Image.NEAREST)))
    if not items:
        sys.exit("nothing to draw")
    width = max(1400, max(im.width for _, im in items) + 16)
    if not a.all:
        sheet(items, width).save(a.out)
        print("wrote", a.out)
        return
    stem, ext = os.path.splitext(a.out)
    page, number = [], 0
    for item in items:
        if page and sheet(page + [item], width).height > 2200:
            sheet(page, width).save("%s_%02d%s" % (stem, number, ext))
            page, number = [], number + 1
        page.append(item)
    sheet(page, width).save("%s_%02d%s" % (stem, number, ext))
    print("wrote %d sheets %s_NN%s" % (number + 1, stem, ext))


if __name__ == "__main__":
    main()
