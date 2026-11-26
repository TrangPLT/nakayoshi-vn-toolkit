"""Render graphics resources of the game (see cakeya/menus.py):   python tools/gfxres.py OUT.png IDX [IDX ...]"""
import sys; sys.path.insert(0, ".")
from PIL import Image
from cakeya.menus import record, unpack, file_off, tile_pixels

ROM = open("rom/cakeya.gbc", "rb").read()


def render(i):
    r = record(ROM, i)
    tiles, packed = unpack(ROM, *r["tiles"])
    n = r["w"] * r["h"]
    m = ROM[file_off(*r["map"]):][:n]
    at = ROM[file_off(*r["attr"]):][:n]
    pal = ROM[file_off(*r["pal"]):][:64]
    cols = []
    for k in range(32):
        v = pal[2 * k] | pal[2 * k + 1] << 8
        cols.append(tuple(((v >> s) & 31) * 255 // 31 for s in (0, 5, 10)))
    first = (r["dest"] // 16) & 255
    im = Image.new("RGB", (r["w"] * 8, r["h"] * 8), (255, 0, 255))
    for c in range(n):
        t = (m[c] - first) & 255
        d = tiles[16 * t:16 * t + 16]
        if len(d) < 16:
            continue
        a, px = at[c], tile_pixels(d)
        for y in range(8):
            for x in range(8):
                v = px[7 - y if a & 0x40 else y][7 - x if a & 0x20 else x]
                im.putpixel(((c % r["w"]) * 8 + x, (c // r["w"]) * 8 + y), cols[(a & 7) * 4 + v])
    info = "res %02X: flags %02X dest %04X pos %d,%d size %dx%d tiles %02X:%04X (%d tiles, %d bytes packed) map %02X:%04X" % (
        i, r["flags"], r["dest"], r["x"], r["y"], r["w"], r["h"], *r["tiles"], len(tiles) // 16, packed, *r["map"])
    return im, info


if __name__ == "__main__":
    ims = []
    for a in sys.argv[2:]:
        im, info = render(int(a, 16))
        print(info)
        ims.append(im)
    out = Image.new("RGB", (sum(i.width + 8 for i in ims), max(i.height for i in ims)), (0, 160, 0))
    x = 0
    for im in ims:
        out.paste(im, (x, 0))
        x += im.width + 8
    out.resize((out.width * 3, out.height * 3), Image.NEAREST).save(sys.argv[1])
