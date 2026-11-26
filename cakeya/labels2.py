"""Second set of picture labels: mini-game time / count / meter labels, Pocket Printer messages, the old Game Boy screen.

Layout and code only (the oven banner and the decoration names are in labels.py).  Every key is optional:
    LABELS keys        rows x columns as in LABELS; cells listed as holes are ignored (the code draws digits there);
                       colour numbers as in the original cells (0 = ink, 3 = background)
    print_error        16 x 24    "error" before the number (sprites: 0 = transparent)
    print_connect      16 x 64    two 8 pixel lines
    print_manual_top   16 x 72    two 8 pixel lines
    print_manual_bottom 16 x 56   two 8 pixel lines
    print_busy         16 x 40    two 8 pixel lines
    cookie_icons       14 x (16 x 24)   the shape icons below the cookie dough (colour 3 = white background)
    warning            144 x 160  whole screen shown on an original Game Boy (0 = white ... 3 = black, as stored)
"""
from . import menus as M, layouts
from .labels import _cells, _tile, layout_test_art, PLACEHOLDER

# name: ([records], column, row, width, height, holes as (column, row) inside the rectangle)
LABELS = {
    "chill": ([0x24], 0, 0, 7, 6, [(1, 4), (2, 4), (1, 5), (2, 5)]),
    "cookie_time": ([0x28], 0, 12, 8, 3, []),
    "cookie_count": ([0x28], 11, 14, 7, 2, []),
    "crush": ([0x2C], 12, 16, 8, 2, [(3, 0), (4, 0), (3, 1), (4, 1)]),
    "bowl_left": ([0x30, 0x38], 1, 0, 9, 2, [(3, 0), (4, 0), (3, 1), (4, 1)]),
    "bowl_right": ([0x30, 0x38], 10, 0, 9, 2, [(4, 0), (5, 0), (4, 1), (5, 1)]),
    "bar_me": ([0x30], 0, 16, 4, 2, []),
    "bars_model": ([0x38], 0, 14, 5, 4, []),   # the model word reaches into the cell of the bar's left edge (row 15)
    "simmer": ([0x3C], 0, 16, 9, 2, [(3, 0), (4, 0), (3, 1), (4, 1)]),
    "fry_time": ([0x48], 11, 0, 9, 2, [(3, 0), (4, 0), (3, 1), (4, 1)]),
    "fry_bars": ([0x48], 0, 14, 3, 4, []),
}
# key: (first sprite tile, number of 8 x 16 sprites); tiles of record 61 start at tile 20 of VRAM bank 1
PRINTER = {"print_error": (0x20, 3), "print_connect": (0x30, 8), "print_manual_top": (0x40, 9),
           "print_manual_bottom": (0x60, 7), "print_busy": (0x52, 5)}
PRINTER_RES = (0x61, 0x69)
WARNING_RES = 0x04


def _screen_records(rom, first):
    """The records loaded with a screen: [(record number, VRAM bank, tile stream)] for those with tiles."""
    out = []
    i = first
    while True:
        r = M.record(rom, i)
        if r["flags"] & 8:
            out.append((i, 1 if r["flags"] & 0x40 else 0, r, bytearray(M.unpack(rom, *r["tiles"])[0])))
        if not r["flags"] & 0x80:
            return out
        i += 1


def _places(streams, bank, number):
    """-> (stream, tile index in it) that VRAM shows for a background tile number: the last record loaded there."""
    address = 0x1000 + 16 * number if number < 128 else 16 * number
    for i, b, r, tiles in reversed(streams):
        at = address - (r["dest"] & 0x1FFF)
        if b == bank and 0 <= at < len(tiles):
            return (i, at // 16)
    return None


def picture(rom, name):
    """The original picture of a label (as shown by its first record); holes show the original digits."""
    records, x, y, w, h, _ = LABELS[name]
    res = records[0]
    streams = _screen_records(rom, res)
    r = M.record(rom, res)
    by_record = {s[0]: s[3] for s in streams}
    out = []
    for row in range(y, y + h):
        px = []
        for col in range(x, x + w):
            k = row * r["w"] + col
            i, t = _places(streams, rom[M.file_off(*r["attr"]) + k] >> 3 & 1, rom[M.file_off(*r["map"]) + k])
            px.append(M.tile_pixels(_tile(by_record[i], t)))
        out += [sum((p[j] for p in px), []) for j in range(8)]
    return out


def screen_labels(rom, fs, art, res):
    """Draw every label of the screen that starts at record `res` (all of them share its free tiles)."""
    names = [n for n, v in LABELS.items() if res in v[0] and n in art]
    if not names:
        return None
    streams = _screen_records(rom, res)
    r = M.record(rom, res)
    maps = [s for s in range(res, res + 6) if s == res or s in [i for i, *_ in streams]]
    wanted = {}                                     # cell index -> new tile
    holes = set()
    for name in names:
        _, x, y, w, h, hole = LABELS[name]
        cut = M.cut(art[name], w, h, name)
        for k, tile in enumerate(cut):
            col, row = k % w, k // w
            cell = (y + row) * r["w"] + x + col
            if (col, row) in hole:
                holes.add(cell)
            else:
                wanted[cell] = tile
    cell_at = M.file_off(*r["map"])
    attr_at = M.file_off(*r["attr"])

    def place(cell):
        return _places(streams, rom[attr_at + cell] >> 3 & 1, rom[cell_at + cell])
    # tiles still shown elsewhere (any map loaded with this screen) and the digit sets must stay
    keep = set()
    for i, _, m, _ in streams:
        if not (m["w"] and m["h"]) or not m["flags"] & 4:
            continue
        for k in range(m["w"] * m["h"]):
            if i == res and k in wanted:
                continue
            number = rom[M.file_off(*m["map"]) + k]
            bank = rom[M.file_off(*m["attr"]) + k] >> 3 & 1 if m["flags"] & 2 else 0
            keep.add(_places(streams, bank, number))
    for cell in holes:
        bank, number = rom[attr_at + cell] >> 3 & 1, rom[cell_at + cell]
        for d in range(10):
            keep.add(_places(streams, bank, (number & 0xF0) + d))
    old = {place(c) for c in wanted}
    info_tiles = {s[0]: s[3] for s in streams}
    # unused places of the loaded streams that the background can address
    unused = set()
    shown = set()
    for i, _, m, _ in streams:
        if m["w"] and m["h"] and m["flags"] & 4:
            for k in range(m["w"] * m["h"]):
                number = rom[M.file_off(*m["map"]) + k]
                bank = rom[M.file_off(*m["attr"]) + k] >> 3 & 1 if m["flags"] & 2 else 0
                shown.add(_places(streams, bank, number))
    for bank in (0, 1):
        for number in range(256):
            p = _places(streams, bank, number)
            if p and p not in shown:
                tile = _tile(info_tiles[p[0]], p[1])
                if tile == PLACEHOLDER or bank == 1 and tile in layouts.PLACEHOLDERS:
                    unused.add(p)
    free = sorted(p for p in (old | unused) - keep if p)
    info = {s[0]: (s[1], (s[2]["dest"] & 0x1FFF) // 16, s[3]) for s in streams}
    # a tile that stays on the screen anyway can be shared when the new lettering needs the same pixels
    known = {_tile(info[i][2], t): (i, t) for i, t in sorted(p for p in keep if p)
             if 128 <= info[i][1] + t < 384}
    for cell, tile in sorted(wanted.items()):
        if tile not in known:
            if not free:
                raise ValueError("not enough free tiles on screen %02X" % res)
            known[tile] = free.pop(0)
            i, t = known[tile]
            M._put(info[i][2], t, tile)
        i, t = known[tile]
        bank, base, _ = info[i]
        rom[cell_at + cell] = (base + t) & 255
        rom[attr_at + cell] = rom[attr_at + cell] & ~0x68 & 255 | bank << 3        # no flips
    for i, _, _, tiles in streams:
        if bytes(tiles) != M.unpack(rom, *M.record(rom, i)["tiles"])[0]:
            M._store(rom, fs, i, bytes(tiles))
    return len(free)


def printer(rom, fs, art):
    names = [n for n in PRINTER if n in art]
    for res in PRINTER_RES:
        tiles = bytearray(M.unpack(rom, *M.record(rom, res)["tiles"])[0])
        for name in names:
            first, n = PRINTER[name]
            cut = M.cut(art[name], n, 2, name)
            for k in range(n):
                M._put(tiles, first - 0x20 + 2 * k, cut[k])
                M._put(tiles, first - 0x20 + 2 * k + 1, cut[n + k])
        M._store(rom, fs, res, bytes(tiles))


def printer_picture(rom, name):
    tiles = M.unpack(rom, *M.record(rom, PRINTER_RES[0])["tiles"])[0]
    first, n = PRINTER[name]
    out = []
    for half in range(2):
        px = [M.tile_pixels(_tile(tiles, first - 0x20 + 2 * k + half)) for k in range(n)]
        out += [sum((p[j] for p in px), []) for j in range(8)]
    return out


def warning_picture(rom):
    r = M.record(rom, WARNING_RES)
    tiles = M.unpack(rom, *r["tiles"])[0]
    out = []
    for row in range(18):
        px = []
        for col in range(20):
            number = rom[M.file_off(*r["map"]) + row * 20 + col]
            px.append(M.tile_pixels(_tile(tiles, number - 128 if number >= 128 else number + 128)))
        out += [sum((p[j] for p in px), []) for j in range(8)]
    return out


def warning(rom, fs, art):
    r = M.record(rom, WARNING_RES)
    tiles = bytearray(M.unpack(rom, *r["tiles"])[0])
    known = {}
    for k, tile in enumerate(M.cut(art["warning"], 20, 18, "warning")):
        if tile not in known:
            if len(known) >= len(tiles) // 16:
                raise ValueError("the warning screen needs more than %d tiles" % (len(tiles) // 16))
            M._put(tiles, len(known), tile)
            known[tile] = len(known)
        rom[M.file_off(*r["map"]) + k] = (known[tile] + 128) & 255
    M._store(rom, fs, WARNING_RES, bytes(tiles))


# label key -> the layout change (cakeya/layouts.py) it is drawn for
LAYOUT_OF = {"chill": layouts.chill, "bars_model": layouts.bowl, "fry_bars": layouts.fry,
             "cookie_time": layouts.cookie, "cookie_count": layouts.cookie, "cookie_icons": layouts.cookie}


def apply_layouts(rom, art):
    done = []
    for name, change in LAYOUT_OF.items():
        if name in art and change not in done:
            change(rom)
            done.append(change)


def originals(orig):
    """The original pictures, as they sit in the new layouts, for the keys that keep part of the original pixels
    (see labelart2.py).  The cookie icons are drawn from nothing, so they have none."""
    moved = bytearray(orig)
    apply_layouts(moved, LAYOUT_OF)
    out = {n: picture(moved, n) for n in LABELS}
    out.update({n: printer_picture(orig, n) for n in PRINTER})
    out["warning"] = warning_picture(orig)
    out.update(layout_test_art(orig))               # oven_banner and decorations
    return out


def apply(rom, fs, art):
    apply_layouts(rom, art)
    if "cookie_icons" in art:
        layouts.cookie_icons(rom, fs, art["cookie_icons"])
    for res in sorted({v for entry in LABELS.values() for v in entry[0]}):
        screen_labels(rom, fs, art, res)
    if any(n in art for n in PRINTER):
        printer(rom, fs, art)
    if "warning" in art:
        warning(rom, fs, art)
