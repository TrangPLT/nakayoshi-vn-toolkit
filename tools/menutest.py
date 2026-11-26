"""Test the menu layout changes WITHOUT new lettering: the original Japanese pixels are put into the new layout.

    python tools/menutest.py OUT.gbc        (builds from the sheet, leaving out cakeya/menuart.py)
"""
import sys; sys.path.insert(0, ".")
from cakeya import menus as M, build, cli

orig = bytes(cli.find_rom(None)[1])
rom = build.apply_translation(orig, cli.load_rows(cli.DEF_SHEET), menu_art=False)[0]


def block(tiles, ids, cols):
    """Tiles (stream indexes, row by row) -> picture."""
    out = []
    for y in range(len(ids) // cols):
        px = [M.tile_pixels(tiles[16 * i:16 * i + 16]) for i in ids[y * cols:(y + 1) * cols]]
        out += [sum((p[k] for p in px), []) for k in range(8)]
    return out


title = M.unpack(orig, *M.record(orig, M.TITLE_RES)["tiles"])[0]
pause = M.unpack(orig, *M.record(orig, M.PAUSE_RES)["tiles"])[0]
wide = lambda pic, left, right: [[3] * left + row + [3] * right for row in pic]
old_pause = [i for i in range(24) if i % 6]
art = dict(
    title=block(title, list(range(M.SRC_TILE, M.SRC_TILE + 36)), 6),
    title_back=block(title, list(range(M.SHOW_TILE, M.SHOW_TILE + 36)), 6),
    cursor_x=[orig[M.TITLE_CURSOR_TABLE + 2 * k] + 4 for k in range(4)],
    pause=wide(block(pause, [M.tile_index(M.PAUSE_IDS[i]) for i in old_pause], 5), 8, 0),
    day=block(pause, [M.tile_index(i) for i in M.DAY_IDS], 3),
    sweets=M.sweets_picture(orig))
if "--pattern" in sys.argv:         # a frame around every name row, to see that all 16 columns are drawn
    for y, row in enumerate(art["sweets"]):
        for x in range(128):
            if y % 16 in (0, 15) or x in (0, 127):
                row[x] = 0


fs = build.FreeSpace(rom)
M.apply(rom, fs, art)
if "--layout" in sys.argv:          # oven banner and decoration names in their new layout, original lettering
    from cakeya import labels
    new = labels.layout_test_art(orig)
    labels.oven(rom, fs, new)
    labels.decorations(rom, fs, new)
build.fix_checksum(rom)
open(sys.argv[1], "wb").write(rom)
print("wrote", sys.argv[1])
