"""Menu lettering that is stored as pictures: title options, pause menu, day counter.

Everything around the artwork is here (unpack / pack, tile and map layout, code changes).  The lettering itself comes from an
"art" dict, so the layout can be tested without it; `apply` is only called by the build when `cakeya/menuart.py` exists.

Graphics resources: bank 7:4000, 21 bytes per record: flags, tile destination (u16, from 8000), map x, y, width, height,
layer mask, then [bank, lo, hi] of tiles, tile map, attribute map and palettes.  Tiles: u16 length + raw bytes, or length 0
followed by runs: n < 80: n + 1 literal bytes; 80 <= n < FF: the next byte n - 7E times; FF: end.  Maps are raw.

Art dict (colour numbers 0..3 of the original palette; every picture is a list of pixel rows):
    title        48 x 48   the four options once faded in            (3 = white, 2 = pink stripe, 0 = red letters)
    title_back   48 x 48   the same block before the lettering fades in
    cursor_x     4 ints    screen x of the title cursor for each option
    pause        32 x 48   the two pause menu entries                (3 = cream, 0 = letters)
    day          16 x 24   the word left of the day number
    logo         80 x 160  (optional) the top of the title screen as (r, g, b) pixels, see logo() and tools/logo.py
    sweets       176 x 128 (optional) the names of the sweets list, 16 rows per name, the last one "?????" for locked
                 ones (3 = cream, the other numbers as in the original); see sweets_list()
"""

BANK = 0x4000
REC = 7 * BANK                          # resource records
TITLE_RES, PAUSE_RES = 0x09, 0x60

# ---- title: the 6 x 6 tile block at window columns 7..12 keeps its place (the character art starts right next to it)
TITLE_COLS, TITLE_ROWS = 6, 6
TITLE_N = TITLE_COLS * TITLE_ROWS
SRC_TILE = 340                          # stream index = (VRAM address - 8000) / 16 : 9540, the finished picture
SHOW_TILE = 304                         # 9300: the displayed buffer, which the fade-in fills from SRC_TILE

# ---- pause menu: box one column wider (border 11, cursor 12, text 13..18), VRAM bank 0
PAUSE_COLS, PAUSE_ROWS = 6, 4
PAUSE_IDS = [0x89, 0xE1, 0xE3, 0xE5, 0xE7, 0xE9,        # one new tile in front of every old row of five
             0x8B, 0xEB, 0xED, 0xEF, 0xEC, 0xEE,
             0x8D, 0x0D, 0x0E, 0x0F, 0x1E, 0x1F,
             0x93, 0x9E, 0x9F, 0xBE, 0xBF, 0xDE]
DAY_IDS = [0xC1, 0xC3, 0xC5, 0xE0, 0xE2, 0xE4]          # 3 x 2 tiles at columns 13..15, rows 14..15
BLANK_PILL = 0x0C

# ---- code
TITLE_CURSOR_TABLE = 0x2748             # 4 x (x, y); screen x = value + 4
PAUSE_CURSOR_X = 6 * BANK + 0x37FF      # object start record: x of the pause menu cursor
DAY_CALL = 0x2F95                       # "ld de,0E0D / ld c,FE" in front of the day number
DAY_STUB = 0x3FB0
# The pause list draws 10 cells per name (columns 2..11) and greys out / masks 11 / 10 cells for items not owned yet:
# all three stop short of the wider box, which now starts in column 11.  A name can therefore be 9 cells = 72 px.
LIST_GREY, LIST_MASK, LIST_CELLS = 0x30DC, 0x3102, 0x3026


def file_off(bank, addr):
    return bank * BANK + addr - BANK


def record(rom, i):
    r = bytes(rom[REC + 21 * i:REC + 21 * i + 21])

    def ptr(k):
        return r[k], r[k + 1] | r[k + 2] << 8
    return dict(flags=r[0], dest=r[1] | r[2] << 8, x=r[3], y=r[4], w=r[5], h=r[6], mask=r[7], tiles=ptr(8), map=ptr(11),
                attr=ptr(14), pal=ptr(17))


def unpack(rom, bank, addr):
    """-> (tile bytes, packed size)"""
    p = start = file_off(bank, addr)
    n = rom[p] | rom[p + 1] << 8
    p += 2
    if n:
        return bytes(rom[p:p + n]), n + 2
    out = bytearray()
    while True:
        c = rom[p]
        p += 1
        if c == 0xFF:
            return bytes(out), p - start
        if c < 0x80:
            out += rom[p:p + c + 1]
            p += c + 1
        else:
            out += bytes([rom[p]]) * (c - 0x7E)
            p += 1


def pack(data):
    """Run length form understood by the game (0D9B)."""
    out = bytearray(b"\0\0")
    lit = bytearray()

    def flush():
        while lit:
            part = lit[:128]
            out.append(len(part) - 1)
            out.extend(part)
            del lit[:128]
    i = 0
    while i < len(data):
        n = 1
        while i + n < len(data) and data[i + n] == data[i] and n < 128:     # n - 2 + 80 must stay below FF
            n += 1
        if n >= 3:
            flush()
            out.extend((0x7E + n, data[i]))
        else:
            lit.extend(data[i:i + n])
        i += n
    flush()
    out.append(0xFF)
    return bytes(out)


# ---------------------------------------------------------------- pixels <-> tiles
def tile_pixels(t):
    return [[(t[2 * y] >> (7 - x) & 1) | (t[2 * y + 1] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(8)]


def pixels_tile(px):
    out = bytearray()
    for row in px:
        out.append(sum((v & 1) << (7 - x) for x, v in enumerate(row)))
        out.append(sum((v >> 1 & 1) << (7 - x) for x, v in enumerate(row)))
    return bytes(out)


def cut(picture, cols, rows, name):
    """Picture -> list of tiles, row by row."""
    if len(picture) != rows * 8 or any(len(r) != cols * 8 for r in picture):
        raise ValueError("%s must be %d x %d pixels" % (name, cols * 8, rows * 8))
    return [pixels_tile([picture[y * 8 + k][x * 8:x * 8 + 8] for k in range(8)]) for y in range(rows) for x in range(cols)]


def _put(buf, index, tile):
    buf[16 * index:16 * index + 16] = tile


def _patch(rom, at, old, new):
    if bytes(rom[at:at + len(old)]) != bytes(old):
        raise ValueError("unexpected bytes at %05X" % at)
    rom[at:at + len(new)] = bytes(new)


def _store(rom, fs, res, tiles):
    """Pack a tile stream into free ROM and point the resource record at it."""
    bank, addr = fs.alloc_picture(pack(tiles))
    rom[REC + 21 * res + 8:REC + 21 * res + 11] = bytes([bank, addr & 255, addr >> 8])


# ---------------------------------------------------------------- screens
def title(rom, fs, art):
    r = record(rom, TITLE_RES)
    tiles = bytearray(unpack(rom, *r["tiles"])[0])
    show = cut(art["title_back"], TITLE_COLS, TITLE_ROWS, "title_back")
    done = cut(art["title"], TITLE_COLS, TITLE_ROWS, "title")
    for k in range(TITLE_N):
        _put(tiles, SHOW_TILE + k, show[k])
        _put(tiles, SRC_TILE + k, done[k])
    _store(rom, fs, TITLE_RES, bytes(tiles))
    for k, x in enumerate(art["cursor_x"]):
        rom[TITLE_CURSOR_TABLE + 2 * k] = (x - 4) & 255


def pause(rom, fs, art):
    r = record(rom, PAUSE_RES)
    tiles = bytearray(unpack(rom, *r["tiles"])[0])
    cells, attrs = file_off(*r["map"]), file_off(*r["attr"])
    w = r["w"]
    old_cells = bytes(rom[cells:cells + w * r["h"]])
    old_attrs = bytes(rom[attrs:attrs + w * r["h"]])

    def put(row, col, tile, attr):
        rom[cells + row * w + col] = tile
        rom[attrs + row * w + col] = attr

    # box: left border and cursor column move one to the left; top and bottom edge grow into the freed column
    for row in range(6):
        for col, src in ((11, 12), (12, 13)):
            put(row, col, old_cells[row * w + src], old_attrs[row * w + src])
    for row in (0, 5):
        put(row, 13, old_cells[row * w + 14], old_attrs[row * w + 14])
    for k, tile in enumerate(cut(art["pause"], PAUSE_COLS, PAUSE_ROWS, "pause")):
        row, col = 1 + k // PAUSE_COLS, 13 + k % PAUSE_COLS
        _put(tiles, tile_index(PAUSE_IDS[k]), tile)
        put(row, col, PAUSE_IDS[k], 0x01)
    # day counter: word in columns 13..15, number in 16..17, plain right edge in 18
    for k, tile in enumerate(cut(art["day"], 3, 2, "day")):
        _put(tiles, tile_index(DAY_IDS[k]), tile)
        put(14 + k // 3, 13 + k % 3, DAY_IDS[k], 0x01)
    for row, edge in ((14, 0x21), (15, 0x61)):
        for col in (16, 17):
            put(row, col, BLANK_PILL, 0x01)
        put(row, 18, 0xC0, edge)
    _store(rom, fs, PAUSE_RES, bytes(tiles))
    _patch(rom, PAUSE_CURSOR_X, [0x30], [0x28])
    _patch(rom, LIST_GREY, [0x0E, 0x0B], [0x0E, 0x0A])
    _patch(rom, LIST_MASK, [0x0E, 0x0A], [0x0E, 0x09])
    _patch(rom, LIST_CELLS, [0xFE, 0x0A], [0xFE, 0x09])
    day_number(rom)


def tile_index(tile_id):
    """Position in a tile stream that starts at 8000 of a background tile number (signed addressing)."""
    return tile_id if tile_id >= 0x80 else 256 + tile_id


def day_number(rom):
    """Draw the day number after the word: left aligned in column 16 (one digit) or 16..17 (two digits)."""
    if any(x != 0xFF for x in rom[DAY_STUB:DAY_STUB + 16]):
        raise ValueError("bank 0 area for the day number routine is not empty")
    stub = [0x11, 0x10, 0x0E,       # ld de,0E10      : row 14, column 16
            0x0E, 0xFF,             # ld c,FF         : one digit
            0x7D, 0xFE, 0x0A,       # ld a,l / cp 10  : hl = day number
            0xD8,                   # ret c
            0x0E, 0xFE,             # ld c,FE         : two digits
            0xC9]                   # ret
    rom[DAY_STUB:DAY_STUB + len(stub)] = bytes(stub)
    _patch(rom, DAY_CALL, [0x11, 0x0D, 0x0E, 0x0E, 0xFE], [0xCD, DAY_STUB & 255, DAY_STUB >> 8, 0x00, 0x00])


# ---------------------------------------------------------------- title logo (series line + game name)
LOGO_RES = 0x08                         # 20 x 10 cells = the top 80 lines of the title screen, VRAM bank 0
LOGO_W, LOGO_H = 160, 80
TITLE_MAPS = (0x08, 0x09, 0x0A)         # every tile map shown on the title screen


def palettes(rom, res):
    """8 palettes of 4 (r, g, b) colours."""
    r = record(rom, res)
    p = rom[file_off(*r["pal"]):][:64]
    out = []
    for k in range(32):
        v = p[2 * k] | p[2 * k + 1] << 8
        out.append(tuple(((v >> s) & 31) * 255 // 31 for s in (0, 5, 10)))
    return [out[4 * i:4 * i + 4] for i in range(8)]


def _flip(px, attr):
    if attr & 0x40:
        px = px[::-1]
    if attr & 0x20:
        px = [row[::-1] for row in px]
    return px


def logo_cells(rom):
    """The original logo: {(row, col): (palette number, 8 x 8 colour numbers)}."""
    r = record(rom, LOGO_RES)
    streams = [unpack(rom, *record(rom, n)["tiles"])[0] for n in (LOGO_RES, TITLE_RES)]      # VRAM banks 0 and 1
    cells, attrs = file_off(*r["map"]), file_off(*r["attr"])
    out = {}
    for y in range(r["h"]):
        for x in range(r["w"]):
            i, a = rom[cells + y * r["w"] + x], rom[attrs + y * r["w"] + x]
            t = tile_index(i)
            out[y, x] = (a & 7, _flip(tile_pixels(streams[a >> 3 & 1][16 * t:16 * t + 16]), a))
    return out


def logo_picture(rom):
    pal = palettes(rom, LOGO_RES)
    cells = logo_cells(rom)
    return [[pal[cells[y // 8, x // 8][0]][cells[y // 8, x // 8][1][y % 8][x % 8]] for x in range(LOGO_W)]
            for y in range(LOGO_H)]


def logo_encode(rom, picture, force=()):
    """-> (new tile stream, {(row, col): (tile number, attribute)}, number of unused tile places left).
    Only cells that differ from the original (or are listed in `force`) get new tiles.  Raises ValueError with the cells whose
    colours do not fit one palette, or when there are not enough free tiles."""
    if len(picture) != LOGO_H or any(len(row) != LOGO_W for row in picture):
        raise ValueError("the logo must be %d x %d pixels" % (LOGO_W, LOGO_H))
    r = record(rom, LOGO_RES)
    pal = palettes(rom, LOGO_RES)
    old = logo_cells(rom)
    tiles = bytearray(unpack(rom, *r["tiles"])[0])
    changed, bad = {}, []
    for (y, x), (p0, px0) in old.items():
        want = [[tuple(picture[8 * y + j][8 * x + i]) for i in range(8)] for j in range(8)]
        if (y, x) not in force and want == [[pal[p0][v] for v in row] for row in px0]:
            continue
        used = {c for row in want for c in row}
        fit = [p for p in [p0] + list(range(8)) if used <= set(pal[p])]
        if not fit:
            bad.append((y, x, len(used)))
            continue
        # keep the original colour numbers where a palette holds the same colour twice
        same = fit[0] == p0
        changed[y, x] = (fit[0], [[px0[j][i] if same and pal[p0][px0[j][i]] == c else pal[fit[0]].index(c)
                                   for i, c in enumerate(row)] for j, row in enumerate(want)])
    if bad:
        raise ValueError("cells (row, column, colours) that no single palette can show: %s" % bad)
    # tile places (8800-97FF, bank 0) that nothing which stays on the title screen refers to
    busy = set()
    for n in TITLE_MAPS:
        m = record(rom, n)
        for k in range(m["w"] * m["h"]):
            if n == LOGO_RES and divmod(k, m["w"]) in changed:
                continue
            if not rom[file_off(*m["attr"]) + k] & 8:
                busy.add(tile_index(rom[file_off(*m["map"]) + k]))
    free = [t for t in range(128, len(tiles) // 16) if t not in busy]
    known, cells = {}, {}
    for cell in sorted(changed):
        p, px = changed[cell]
        for flips in (0, 0x20, 0x40, 0x60):
            t = known.get(pixels_tile(_flip(px, flips)))
            if t is not None:
                break
        else:
            if not free:
                raise ValueError("not enough free tiles for the logo (%d cells changed)" % len(changed))
            t, flips = free.pop(0), 0
            known[pixels_tile(px)] = t
            _put(tiles, t, pixels_tile(px))
        cells[cell] = (t & 255, flips | p)          # tile numbers 0-127 live at stream places 256-383
    return bytes(tiles), cells, len(free)


def logo(rom, fs, picture, force=()):
    tiles, cells, left = logo_encode(rom, picture, force)
    r = record(rom, LOGO_RES)
    for (y, x), (tile, attr) in cells.items():
        rom[file_off(*r["map"]) + y * r["w"] + x] = tile
        rom[file_off(*r["attr"]) + y * r["w"] + x] = attr
    _store(rom, fs, LOGO_RES, tiles)
    return len(cells), left


# ---------------------------------------------------------------- sweets list (title option "Làm bánh")
LIST_RES = 0x93                         # the names: 14 x 22 cells at column 3 (two rows per name, the last one "?????")
LIST_TILE_RES = 0x90                    # tile stream of the whole screen (VRAM bank 0)
LIST_STATIC = (0x90, 0x92, 0x94)        # the other maps of the screen: their tiles stay
LIST_W, LIST_H, LIST_X = 16, 22, 2      # new size and column: 128 px between the two cursor arrows
LIST_BLANK = 0x80                       # plain cream tile
LIST_LOCKED = 0x2502                    # code that overwrites the rows of locked sweets with the "?????" row
LIST_ARROWS = 5 * BANK + 0x21E6         # three animation frames (9 bytes apart) of the two arrows: y, x, tile, attribute
LIST_ARROW_X = ((0xE9, 0x5F), (0xE8, 0x60), (0xE7, 0x61))   # x offsets of the left and right arrow in each frame


def sweets_picture(rom):
    """The original names, centred in the wider list: 176 rows of 128 colour numbers."""
    r = record(rom, LIST_RES)
    tiles = unpack(rom, *record(rom, LIST_TILE_RES)["tiles"])[0]
    cells = file_off(*r["map"])
    pad = (LIST_W - r["w"]) // 2
    out = []
    for y in range(r["h"]):
        ids = [LIST_BLANK] * pad + list(rom[cells + y * r["w"]:cells + (y + 1) * r["w"]]) + [LIST_BLANK] * pad
        px = [tile_pixels(tiles[16 * tile_index(i):16 * tile_index(i) + 16]) for i in ids]
        out += [sum((p[k] for p in px), []) for k in range(8)]
    return out


def sweets_list(rom, fs, picture, extra_cells=(), extra_tiles=()):
    """Widen the list to LIST_W cells and draw `picture` (LIST_H * 8 rows of LIST_W * 8 colour numbers) into it.
    `extra_cells` (ROM offsets of other map cells of this screen, i.e. its title) get `extra_tiles` from the same
    tile stream."""
    r = record(rom, LIST_RES)
    if (r["x"], r["w"], r["h"]) != (3, 14, LIST_H):
        raise ValueError("unexpected sweets list record")
    old_attr = bytes(rom[file_off(*r["attr"]):][:r["w"] * r["h"]])
    wanted = cut(picture, LIST_W, LIST_H, "sweets")
    tiles = bytearray(unpack(rom, *record(rom, LIST_TILE_RES)["tiles"])[0])
    busy = {tile_index(LIST_BLANK)}
    for n in LIST_STATIC:
        m = record(rom, n)
        for k in range(m["w"] * m["h"]):
            at = file_off(*m["map"]) + k
            if at not in extra_cells and not rom[file_off(*m["attr"]) + k] & 8:
                busy.add(tile_index(rom[at]))
    free = [t for t in range(128, len(tiles) // 16) if t not in busy]
    known = {bytes(tiles[16 * t:16 * t + 16]): t for t in sorted(busy)}
    cells = bytearray()
    for tile in wanted + list(extra_tiles):
        if tile not in known:
            if not free:
                raise ValueError("not enough free tiles for the sweets list")
            known[tile] = free.pop(0)
            _put(tiles, known[tile], tile)
        cells.append(known[tile] & 255)
    for at, number in zip(extra_cells, cells[len(wanted):]):
        rom[at] = number
    del cells[len(wanted):]
    attrs = bytearray()
    for y in range(LIST_H):                 # one palette per row, as before
        attrs += old_attr[y * r["w"]:y * r["w"] + 1] * LIST_W
    map_bank, map_addr = fs.alloc_picture(bytes(cells))
    attr_bank, attr_addr = fs.alloc_picture(bytes(attrs))
    base = REC + 21 * LIST_RES
    rom[base + 3] = LIST_X
    rom[base + 5] = LIST_W
    rom[base + 11:base + 17] = bytes([map_bank, map_addr & 255, map_addr >> 8, attr_bank, attr_addr & 255, attr_addr >> 8])
    _store(rom, fs, LIST_TILE_RES, bytes(tiles))
    # locked rows: destination column, source (row 20 of the new maps) and width
    last = 20 * LIST_W
    _patch(rom, 0x250C, [0x11, 0xC3, 0x9A], [0x11, 0xC0 + LIST_X, 0x9A])
    _patch(rom, 0x2515, [0x3E, 0x35], [0x3E, attr_bank])
    _patch(rom, 0x251A, [0x21, 0xA8, 0x67, 0x01, 0x0E, 0x02],
           [0x21, (attr_addr + last) & 255, (attr_addr + last) >> 8, 0x01, LIST_W, 0x02])
    _patch(rom, 0x252C, [0x3E, 0x31], [0x3E, map_bank])
    _patch(rom, 0x2531, [0x21, 0xA8, 0x67], [0x21, (map_addr + last) & 255, (map_addr + last) >> 8])
    for k, (left, right) in enumerate(LIST_ARROW_X):        # both arrows 4 px further out: screen x 9 and 139
        at = LIST_ARROWS + 9 * k
        _patch(rom, at, [0x10, left, 0x00, 0x01, 0x10, right, 0x00, 0x21],
               [0x10, left - 4, 0x00, 0x01, 0x10, right + 4, 0x00, 0x21])
    return len(free)


def apply(rom, fs, art):
    title(rom, fs, art)
    pause(rom, fs, art)
    if "logo" in art:
        logo(rom, fs, art["logo"])
    if "sweets" in art:
        sweets_list(rom, fs, art["sweets"])
