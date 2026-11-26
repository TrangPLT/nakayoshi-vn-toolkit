"""Screen layout changes that make room for taller labels: elements are moved, together with the code that draws on them.

    chill    the box gains a second word line; notes, timer and cabinet move down two rows
    bowl     bowl game with a model bar: the two bars move apart (model bar up one row), white panel two rows taller
    fry      frying: the two bars move apart the same way
    cookie   cookie cutting: divider and count move down one row, the time label gets three rows, and the four shape
             icons below become 2 rows high with their own pictures (see cookie_icons)
Each function takes the ROM being built and may be applied once.
"""
from . import menus as M

BANK = M.BANK
PLACEHOLDERS = tuple(bytes.fromhex(h) for h in (        # tiles the game's pictures use for unused places
    "00007e7e424242424242424242424242", "4242424242424242424242427e7e0000",
    "00007e7e46464a4a525262627e7e0000", "ff00ff7eff46ff4aff52ff62ff7eff00"))

# ---------------------------------------------------------------- chilling
CHILL_RES = 0x24
CHILL_ROWS = [0, 1, 0, 1, 2, 3] + list(range(4, 16))    # rows of the old left column shown by the new one
CHILL_COLS = 7
CHILL_CODE = ((0x45C72, 2, 4),          # minutes to chill: row byte of "ld de,row:column"
              (0x45C1B, 9, 11),         # timer, minutes
              (0x45C21, 9, 11))         # timer, seconds
# ---------------------------------------------------------------- bowl with model bar, frying
BOWL_RES, FRY_RES = 0x38, 0x48
BOWL_MODEL_BAR = (0x404F1, 0x405C7, 0x40D8A)    # "ld hl,9A05" (row 16) -> row 15: clear, fill, moving example
FRY_FIRST_BAR = (0x43D01, 0x43D9F)      # "ld hl,9A03" (row 16) -> row 15
BOWL_MARKER_Y = 0x1B988                 # object record of the arrow under the model bar: screen y 124 -> 116
# ---------------------------------------------------------------- cookie cutting
COOKIE_RES = 0x28
COOKIE_NUMBERS = ((0x41EC6, [0x01, 0x0C, 0x08], 0x0D),          # time: row byte of "ld bc,column:row"
                  (0x41ECF, [0x01, 0x0D, 0x12], 0x0E))          # count
COOKIE_ICON_ROWS = (0x41952, 0x4195E, 0x4196A, 0x41976, 0x42108)        # row of the bottom icons: 15 -> 16
# bank 0x10, free from 7ED0: the icon routine draws 3 x 3 cells for the shapes on the dough as well
COOKIE_STUBS = 0x40000 + 0x3ED0
SHAPES = 14                             # cutter shapes; table of 4 orientations each at 10:55D0
SHAPE_TABLE = 0x40000 + 0x15D0


def _map(rom, res):
    r = M.record(rom, res)
    return r, M.file_off(*r["map"]), M.file_off(*r["attr"])


def _rows(rom, res, new_rows, columns, blank=None):
    """Rewrite rows of a map: new_rows = {row: old row or None (blank cell)} for the first `columns` columns."""
    r, cells, attrs = _map(rom, res)
    old = bytes(rom[cells:cells + r["w"] * r["h"]]), bytes(rom[attrs:attrs + r["w"] * r["h"]])
    for row, source in new_rows.items():
        for col in range(columns):
            for base, data, k in ((cells, old[0], 0), (attrs, old[1], 1)):
                rom[base + row * r["w"] + col] = blank(col)[k] if source is None else data[source * r["w"] + col]


def chill(rom):
    _rows(rom, CHILL_RES, dict(enumerate(CHILL_ROWS)), CHILL_COLS)
    for at, old_row, new_row in CHILL_CODE:
        M._patch(rom, at, [old_row], [new_row])


def bowl(rom):
    white = lambda col: (96, 5)                         # a plain tile of this screen; colour 3 of palette 5 is white
    _rows(rom, BOWL_RES, {15: 16, 14: None, 16: None}, 20, white)
    for at in BOWL_MODEL_BAR:
        M._patch(rom, at, [0x21, 0x05, 0x9A], [0x21, 0xE5, 0x99])
    M._patch(rom, BOWL_MARKER_Y - 1, [0x2C, 0x84], [0x2C, 0x7C])


def fry(rom):
    r, cells, attrs = _map(rom, FRY_RES)
    edge = rom[cells + 16 * r["w"] + 14], rom[attrs + 16 * r["w"] + 14]      # right edge of the white panel
    blank = lambda col: edge if col == 14 else (8, 3)
    _rows(rom, FRY_RES, {15: 16, 14: None, 16: None}, 15, blank)
    for at in FRY_FIRST_BAR:
        M._patch(rom, at, [0x21, 0x03, 0x9A], [0x21, 0xE3, 0x99])


def cookie(rom):
    r, cells, attrs = _map(rom, COOKIE_RES)
    white = rom[cells], rom[attrs]          # the left margin beside the dough is plain white
    label = 0xF6, 2                         # plain tile of colour 3 in the palette of the lettering, for the new label row
    _rows(rom, COOKIE_RES, {13: 12, 14: 13, 15: 14, 12: None, 16: None, 17: None}, 20, lambda col: white)
    for col in range(10):
        rom[cells + 12 * r["w"] + col], rom[attrs + 12 * r["w"] + col] = label
    for at, old, row in COOKIE_NUMBERS:
        M._patch(rom, at, old, [old[0], row, old[2]])
    for at in COOKIE_ICON_ROWS:
        M._patch(rom, at, [0x0F], [0x10])


def cookie_icons(rom, fs, pictures):
    """The bottom icons: `pictures` = 14 x (16 x 24) pixels.  Needs cookie() first.  The icons live in VRAM bank 1 and
    the 3 x 3 routine is patched to draw two rows, from a second tile table, when it draws below row 15."""
    from .labels2 import _screen_records, _places
    if len(pictures) != SHAPES:
        raise ValueError("%d cookie shapes" % SHAPES)
    streams = _screen_records(rom, COOKIE_RES)
    info = {i: ((r["dest"] & 0x1FFF) // 16, t) for i, _, r, t in streams}
    used = set()
    for i, _, m, _ in streams:
        if m["w"] and m["h"] and m["flags"] & 4:
            for k in range(m["w"] * m["h"]):
                a = rom[M.file_off(*m["attr"]) + k] if m["flags"] & 2 else 0
                used.add((a >> 3 & 1, rom[M.file_off(*m["map"]) + k]))
    free = []
    for number in range(256):
        place = _places(streams, 1, number)
        if place and (1, number) not in used and number != 0x10:        # 10 means "leave the cell alone"
            tile = bytes(info[place[0]][1][16 * place[1]:16 * place[1] + 16])
            if tile in PLACEHOLDERS:
                free.append((number, place))
    known, entries = {}, []
    for k, picture in enumerate(pictures):
        ids = []
        for tile in M.cut(picture, 3, 2, "cookie shape %d" % k):
            if tile not in known:
                if not free:
                    raise ValueError("not enough free tiles for the cookie icons")
                number, (i, t) = free.pop(0)
                M._put(info[i][1], t, tile)
                known[tile] = number
            ids.append(known[tile])
        entries.append(bytes(ids) + bytes(3))
    for i, (_, tiles) in info.items():
        if bytes(tiles) != M.unpack(rom, *M.record(rom, i)["tiles"])[0]:
            M._store(rom, fs, i, bytes(tiles))
    # code and tables in the free end of bank 10
    stubs = COOKIE_STUBS
    addr = lambda at: 0x4000 + at % BANK
    rows_a = [0x7C, 0xFE, 0x9A, 0xD0, 0x01, 0x1D, 0x00, 0x09, 0xC3, 0xBD, 0x5F]     # third row only above row 16
    rows_b = rows_a[:-2] + [0xD0, 0x5F]
    a_at, b_at = stubs, stubs + len(rows_a)
    c_at = b_at + len(rows_b)
    d_at = c_at + 17
    table_at = d_at + 18
    data_at = table_at + 2 * 4 * SHAPES
    pick = [0xF8, 0x03, 0x7E, 0xFE, 0x9A, 0x21, 0xD0, 0x55, 0x38, 0x03,
            0x21, addr(table_at) & 255, addr(table_at) >> 8, 0xFA, 0x09, 0xD4, 0xC9]
    bank = [0xE5, 0xCD, 0x73, 0x5F, 0x47, 0xF8, 0x05, 0x7E, 0xFE, 0x9A, 0x78, 0x38, 0x02, 0xF6, 0x08, 0xE1, 0xC9, 0x00]
    table = []
    for k in range(4 * SHAPES):
        p = addr(data_at + 9 * (k // 4))
        table += [p & 255, p >> 8]
    blob = bytes(rows_a + rows_b + pick + bank + table) + b"".join(entries)
    M._patch(rom, stubs, [0xFF] * len(blob), list(blob))
    for at, tail, stub in ((0x41F30, [0xBD, 0x5F], a_at), (0x41F47, [0xD0, 0x5F], b_at)):
        M._patch(rom, at, [0x01, 0x1D, 0x00, 0x09, 0xCD] + tail,
                 [0xCD, addr(stub) & 255, addr(stub) >> 8, 0, 0, 0, 0])
    M._patch(rom, 0x41F65, [0x21, 0xD0, 0x55], [0xCD, addr(c_at) & 255, addr(c_at) >> 8])
    M._patch(rom, 0x41FB0, [0xCD, 0x73, 0x5F], [0xCD, addr(d_at) & 255, addr(d_at) >> 8])
    return len(free)


def shape_pictures(orig):
    """The original upright shapes, 14 x (24 x 24) pixels."""
    from .labels2 import _screen_records, _places
    streams = _screen_records(orig, COOKIE_RES)
    tiles = {i: t for i, _, _, t in streams}
    out = []
    for k in range(SHAPES):
        p = orig[SHAPE_TABLE + 8 * k] | orig[SHAPE_TABLE + 8 * k + 1] << 8
        ids = orig[0x40000 + p - 0x4000:0x40000 + p - 0x4000 + 9]
        px = []
        for number in ids:
            place = _places(streams, 0, number)
            data = bytes(tiles[place[0]][16 * place[1]:16 * place[1] + 16])
            px.append(M.tile_pixels(data) if number != 0x10 else [[3] * 8] * 8)
        out.append([sum((px[3 * row + c][y] for c in range(3)), []) for row in range(3) for y in range(8)])
    return out
