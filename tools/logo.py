"""Work files for redrawing the title logo (series line + game name; see menus.logo).

    python tools/logo.py extract DIR     original picture, colour table and a guide picture
    python tools/logo.py check PNG       can this 160 x 80 picture be put into the game?  (colours, tile budget)
    python tools/logo.py test PNG OUT    test ROM: the current build with this picture
    python tools/logo.py selftest OUT    test ROM that re-encodes every cell of the original (must look unchanged)

`test` and `selftest` start from build/Oishii_Cake-ya-san_VI.gbc and replace its logo; the `selftest` ROM therefore shows
the original Japanese logo, which must look exactly like the unmodified game.
"""
import os
import sys

sys.path.insert(0, ".")
from PIL import Image, ImageDraw
from cakeya import menus as M, build

ORIG = open("rom/cakeya.gbc", "rb").read()
EVERY = [(y, x) for y in range(10) for x in range(20)]
CAKE = (40, 52, 72, 68)             # the drawn cake
CANDLES = (47, 47, 66, 63)          # three flame sprites the game puts on it


def image(picture):
    im = Image.new("RGB", (M.LOGO_W, M.LOGO_H))
    im.putdata([c for row in picture for c in row])
    return im


def read(path):
    im = Image.open(path).convert("RGB")
    if im.size != (M.LOGO_W, M.LOGO_H):
        sys.exit("the picture must be 160 x 80 pixels, this one is %d x %d" % im.size)
    px = list(im.getdata())
    return [px[y * M.LOGO_W:(y + 1) * M.LOGO_W] for y in range(M.LOGO_H)]


def extract(out):
    os.makedirs(out, exist_ok=True)
    image(M.logo_picture(ORIG)).save(out + "/logo_original.png")
    pal = M.palettes(ORIG, M.LOGO_RES)
    table = Image.new("RGB", (240, 8 * 32), (40, 40, 40))
    d = ImageDraw.Draw(table)
    for p in range(8):
        d.text((6, p * 32 + 10), "palette %d" % p, fill=(255, 255, 255))
        for k in range(4):
            d.rectangle([80 + 40 * k, p * 32 + 4, 112 + 40 * k, p * 32 + 27], fill=pal[p][k])
    table.save(out + "/logo_palettes.png")
    s = 6
    big = image(M.logo_picture(ORIG)).resize((160 * s, 80 * s), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for x in range(0, 161, 8):
        d.line([(x * s, 0), (x * s, 80 * s)], fill=(120, 150, 255))
    for y in range(0, 81, 8):
        d.line([(0, y * s), (160 * s, y * s)], fill=(120, 150, 255))
    for (y, x), (p, _) in M.logo_cells(ORIG).items():
        d.text((x * 8 * s + 2, y * 8 * s + 1), str(p), fill=(0, 0, 160))
    for box, colour in ((CAKE, (0, 170, 0)), (CANDLES, (255, 150, 0))):
        d.rectangle([v * s for v in box], outline=colour, width=3)
    big.save(out + "/logo_guide.png")
    print("wrote logo_original.png, logo_palettes.png, logo_guide.png to", out)


def test_rom(picture, out, force=()):
    rom = bytearray(open("build/Oishii_Cake-ya-san_VI.gbc", "rb").read())
    # start from the original logo even if the build already carries a new one
    rom[M.REC + 21 * M.LOGO_RES:M.REC + 21 * M.LOGO_RES + 21] = ORIG[M.REC + 21 * M.LOGO_RES:M.REC + 21 * M.LOGO_RES + 21]
    r = M.record(ORIG, M.LOGO_RES)
    for key in ("map", "attr"):
        at = M.file_off(*r[key])
        rom[at:at + r["w"] * r["h"]] = ORIG[at:at + r["w"] * r["h"]]
    n, left = M.logo(rom, build.FreeSpace(rom), picture, force)
    build.fix_checksum(rom)
    open(out, "wb").write(rom)
    print("wrote %s: %d cells re-encoded, %d free tiles left" % (out, n, left))


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "extract":
        extract(args[0])
    elif cmd == "check":
        try:
            _, cells, left = M.logo_encode(ORIG, read(args[0]))
        except ValueError as e:
            sys.exit(str(e))
        print("OK: %d cells changed, %d free tiles left" % (len(cells), left))
    elif cmd == "test":
        test_rom(read(args[0]), args[1])
    elif cmd == "selftest":
        test_rom(M.logo_picture(ORIG), args[0], force=set(EVERY))
    else:
        sys.exit(__doc__)
