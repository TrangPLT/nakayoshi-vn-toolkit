"""Picture labels of the sweets list, results screen, weighing game, mini-game pop-ups and recipe badge.

Code and layout only; the lettering comes from `cakeya/labelart.py` as an art dict of pictures (rows of colour numbers
0..3 of the original palette):
    sweets        176 x 128   names of the sweets list, 16 rows each, the last one "?????" (menus.sweets_list)
    header_make    24 x  96   title of the sweets list (columns 4..15, rows 0..2)
    header_score   24 x  96   title of the results screen
    activities    208 x  96   13 activity names of the results screen
    ingredients    10 x (16 x 80)   names of the weighing game, without their icon
    tadaima        16 x  56   "current weight" of the weighing game
    popups          4 x (16 x W)    ready, start, stop, time up; W = a multiple of 8, at most 80; 0 = transparent
    badge          32 x  48   recipe screen badge, 0 = transparent: line 1 (A), line 2 (START)
Optional (applied only when the art has them):
    oven_banner    16 x 160   the banner above the oven; the columns in OVEN_DIGITS are ignored (the digits go there)
    decorations    11 x (8 x 56)   decoration names of the decorating game, colours of its name box (0 box, 3 letters)
"""
from . import menus as M

BANK = M.BANK
# ---- results screen: record 98 (frame and title), 9B (activity names); the stars are drawn by code from a map table
SCORE_RES, ACT_RES = 0x98, 0x9B
SCORE_STATIC = (0x9A, 0x9C, 0x9D)
STARS_MAP = (0x31, 0x6BF4, 60)          # six levels of 5 x 2 cells
STARS_ATTR = (0x35, 0x6BF4)
HEADER_AT = (4, 0, 12, 3)               # column, row, width, height of the title cells
# ---- weighing game: record 20; names = 10 x (2 rows x 12 cells), cells 0..1 are the icon
WEIGH_RES = 0x20
NAME_TABLE = 0x10 * BANK + 0x13E4
NAME_BLANK = 0x4D
TADAIMA_AT = (3, 2, 7, 2)
PLACEHOLDER = bytes.fromhex("00007e7e46464a4a525262627e7e0000")      # crossed box = unused tile
# ---- pop-ups: the same 62 sprite tiles (VRAM bank 1, C0..FD) sit in several tile streams
POPUP_SHEET_RES = 0x22                  # its stream is shared by the records in POPUP_SHARED
POPUP_SHARED = (0x22, 0x2A, 0x32, 0x3A, 0x3D, 0x43, 0x45, 0x4C)
POPUP_COPIES = (0x25, 0x2D, 0x35, 0x49, 0x51, 0x55)
POPUP_FIRST, POPUP_TILES = 0xC0, 62
POPUP_FRAMES = 6 * BANK                 # 4 pointers, then the frames: count, count x (y, x, tile, attribute)
POPUP_END = 6 * BANK + 0x88
# ---- badge: sprite tiles in the streams of records 60 / 68, one frame per line
BADGE_RES = (0x60, 0x68)
BADGE_LINES = (                         # frame address, tiles used, frame x of column 0, frame y
    (4 * BANK + 0x0251, (0xD0, 0xD2, 0xD4, 0xD6, 0xD8, 0xF0), 112 - 64, 0 + 29),       # "A": screen = frame + (64, -29)
    (4 * BANK + 0x0094, (0x06, 0x08, 0x0A, 0x0C, 0x0E, 0x10), 112 - 56, 16 - 20))      # "START": screen = frame + (56, 20)


# ---- oven: record 50; the code draws the temperature (3 digits) and the minutes (2 digits) into the banner
OVEN_RES, OVEN_BANK1_RES = 0x50, 0x51
OVEN_DIGITS = (6, 7, 8, 14, 15)         # columns in the new banner ...
OVEN_OLD_DIGITS = (2, 3, 4, 8, 9)       # ... and in the original one
OVEN_CALLS = (0x42785, 0x4278E, 0x42796, 0x427C5, 0x427CD)      # "ld bc,column:row" in front of each digit
# ---- decorating game: records 4D / 4E / 4F; names from a table of 5 cells per entry, drawn at row 17
DECO_RES = (0x4D, 0x4E, 0x4F)
DECO_BANK1_RES = 0x4C                   # tile stream at 8800 of VRAM bank 1; places 128.. are background tiles 0..127
DECO_TABLE = 0x11 * BANK + 0x1754       # 12 entries (the first is blank)
DECO_CODE = 0x11 * BANK + 0x10BC        # computes the entry and copies it to the screen
DECO_NEW_TABLE = 0x11 * BANK + 0x1D80   # free end of the bank: 12 entries of 8 bytes (7 used)
DECO_COL, DECO_W = 13, 7
DECO_ATTR = 0x0F                        # palette 7, VRAM bank 1


def _cells(rom, res, col, row, w, h):
    """ROM offsets of a rectangle of a record's tile map."""
    r = M.record(rom, res)
    base = M.file_off(*r["map"])
    return [base + y * r["w"] + x for y in range(row, row + h) for x in range(col, col + w)]


def _tile(tiles, i):
    return bytes(tiles[16 * i:16 * i + 16])


def _draw(rom, tiles, free, cells, pictures):
    """Give every map cell its new tile, taking places from `free` and sharing identical tiles."""
    known = {}
    for at, tile in zip(cells, pictures):
        if tile not in known:
            if not free:
                raise ValueError("not enough free tiles for a picture label")
            known[tile] = free.pop(0)
            M._put(tiles, known[tile], tile)
        rom[at] = known[tile] & 255


def originals(rom):
    """The original pictures of the keys that keep part of the original pixels (see labelart.py)."""
    def picture(res, ids, cols):
        tiles = M.unpack(rom, *M.record(rom, res)["tiles"])[0]
        out = []
        for y in range(len(ids) // cols):
            px = [M.tile_pixels(_tile(tiles, M.tile_index(i))) for i in ids[y * cols:(y + 1) * cols]]
            out += [sum((p[k] for p in px), []) for k in range(8)]
        return out

    def ids(res, col, row, w, h):
        return [rom[a] for a in _cells(rom, res, col, row, w, h)]

    names = []
    for k in range(10):
        a = NAME_TABLE + 24 * k
        names.append(picture(WEIGH_RES, list(rom[a + 2:a + 12]) + list(rom[a + 14:a + 24]), 10))
    return dict(sweets=M.sweets_picture(rom),
                header_make=picture(M.LIST_TILE_RES, ids(M.LIST_TILE_RES, *HEADER_AT), 12),
                header_score=picture(SCORE_RES, ids(SCORE_RES, *HEADER_AT), 12),
                activities=picture(SCORE_RES, ids(ACT_RES, 0, 0, 12, 26), 12),
                tadaima=picture(WEIGH_RES, ids(WEIGH_RES, *TADAIMA_AT), 7),
                ingredients=names)


def sweets_screen(rom, fs, art):
    """Wider sweets list and its title (both live in the tile stream of record 90)."""
    header = _cells(rom, M.LIST_TILE_RES, *HEADER_AT)
    return M.sweets_list(rom, fs, art["sweets"], header, M.cut(art["header_make"], 12, 3, "header_make"))


def score_screen(rom, fs, art):
    tiles = bytearray(M.unpack(rom, *M.record(rom, SCORE_RES)["tiles"])[0])
    cells = _cells(rom, SCORE_RES, *HEADER_AT) + _cells(rom, ACT_RES, 0, 0, 12, 26)
    wanted = M.cut(art["header_score"], 12, 3, "header_score") + M.cut(art["activities"], 12, 26, "activities")
    replaced = set(cells)
    busy = set()
    for n in (SCORE_RES,) + SCORE_STATIC:
        m = M.record(rom, n)
        for k, at in enumerate(_cells(rom, n, 0, 0, m["w"], m["h"])):
            if at not in replaced and not rom[M.file_off(*m["attr"]) + k] & 8:
                busy.add(M.tile_index(rom[at]))
    for k in range(STARS_MAP[2]):
        if not rom[M.file_off(*STARS_ATTR) + k] & 8:
            busy.add(M.tile_index(rom[M.file_off(*STARS_MAP[:2]) + k]))
    free = [t for t in range(128, len(tiles) // 16) if t not in busy]
    _draw(rom, tiles, free, cells, wanted)
    M._store(rom, fs, SCORE_RES, bytes(tiles))
    return len(free)


def weighing(rom, fs, art):
    tiles = bytearray(M.unpack(rom, *M.record(rom, WEIGH_RES)["tiles"])[0])
    cells, wanted = [], []
    for k, picture in enumerate(art["ingredients"]):
        cut = M.cut(picture, 10, 2, "ingredient %d" % k)
        for row in range(2):
            cells += [NAME_TABLE + 24 * k + 12 * row + c for c in range(2, 12)]
        wanted += cut
    cells += _cells(rom, WEIGH_RES, *TADAIMA_AT)
    wanted += M.cut(art["tadaima"], 7, 2, "tadaima")
    # reuse only tiles that held the old lettering (the digits are drawn by code) and unused places
    replaced = set(cells)
    old = {M.tile_index(rom[a]) for a in cells}
    r = M.record(rom, WEIGH_RES)
    keep = {M.tile_index(NAME_BLANK)}
    for k, at in enumerate(_cells(rom, WEIGH_RES, 0, 0, r["w"], r["h"])):
        if at not in replaced and not rom[M.file_off(*r["attr"]) + k] & 8:
            keep.add(M.tile_index(rom[at]))
    for k in range(10):
        keep |= {M.tile_index(rom[NAME_TABLE + 24 * k + c]) for c in (0, 1, 12, 13)}
    unused = {t for t in range(128, len(tiles) // 16) if _tile(tiles, t) == PLACEHOLDER}
    free = sorted((old | unused) - keep)
    blank = _tile(tiles, M.tile_index(NAME_BLANK))
    todo = [(a, t) for a, t in zip(cells, wanted) if t != blank]
    for a, t in zip(cells, wanted):
        if t == blank:
            rom[a] = NAME_BLANK
    _draw(rom, tiles, free, [a for a, _ in todo], [t for _, t in todo])
    M._store(rom, fs, WEIGH_RES, bytes(tiles))
    return len(free)


def _sprite_tiles(picture, name):
    """8 x 16 sprites of a 16 row picture, left to right: [(top tile, bottom tile)]."""
    if len(picture) != 16 or len(picture[0]) % 8:
        raise ValueError("%s must be 16 rows high and a multiple of 8 wide" % name)
    cut = M.cut(picture, len(picture[0]) // 8, 2, name)
    half = len(cut) // 2
    return list(zip(cut[:half], cut[half:]))


def popups(rom, fs, art):
    messages = [_sprite_tiles(p, "pop-up %d" % k) for k, p in enumerate(art["popups"])]
    if len(messages) != 4 or any(len(m) > 10 for m in messages) or sum(len(m) for m in messages) > POPUP_TILES // 2:
        raise ValueError("four pop-ups of at most 10 sprites each and %d together" % (POPUP_TILES // 2))
    M._patch(rom, POPUP_FRAMES, [0x08, 0x40, 0x21, 0x40, 0x3E, 0x40, 0x5F, 0x40], [])
    sheet = bytearray()
    pointers, frames = [], bytearray()
    for m in messages:
        addr = 0x4008 + len(frames)
        pointers += [addr & 255, addr >> 8]
        frames.append(len(m))
        for k, (top, bottom) in enumerate(m):
            frames += bytes([0x10, 0x30 - 4 * len(m) + 8 * k, POPUP_FIRST + len(sheet) // 16, 0x0F])
            sheet += top + bottom
    data = bytes(pointers) + bytes(frames)
    if POPUP_FRAMES + len(data) > POPUP_END:
        raise ValueError("pop-up frames do not fit their old place")
    rom[POPUP_FRAMES:POPUP_FRAMES + len(data)] = data
    # every stream that holds the original sheet gets the new one at the same place
    shared = M.record(rom, POPUP_SHEET_RES)
    old = M.unpack(rom, *shared["tiles"])[0]
    start = 16 * (POPUP_FIRST - 0x80)
    original = old[start:start + 16 * POPUP_TILES]
    for res in (POPUP_SHEET_RES,) + POPUP_COPIES:
        tiles = bytearray(M.unpack(rom, *M.record(rom, res)["tiles"])[0])
        at = tiles.find(original)
        if at < 0 or at % 16:
            raise ValueError("record %02X does not hold the pop-up sheet" % res)
        tiles[at:at + len(sheet)] = sheet
        M._store(rom, fs, res, bytes(tiles))
    new = bytes(rom[M.REC + 21 * POPUP_SHEET_RES + 8:M.REC + 21 * POPUP_SHEET_RES + 11])
    for res in POPUP_SHARED:
        if M.record(rom, res)["tiles"] not in (shared["tiles"], M.record(rom, POPUP_SHEET_RES)["tiles"]):
            raise ValueError("record %02X does not share the pop-up sheet" % res)
        rom[M.REC + 21 * res + 8:M.REC + 21 * res + 11] = new


def badge(rom, fs, art):
    picture = art["badge"]
    if len(picture) != 32 or any(len(r) != 48 for r in picture):
        raise ValueError("the badge must be 48 x 32 pixels")
    lines = [_sprite_tiles(picture[:16], "badge line 1"), _sprite_tiles(picture[16:], "badge line 2")]
    for res in BADGE_RES:
        tiles = bytearray(M.unpack(rom, *M.record(rom, res)["tiles"])[0])
        for sprites, (_, ids, _, _) in zip(lines, BADGE_LINES):
            for (top, bottom), t in zip(sprites, ids):
                M._put(tiles, t, top)
                M._put(tiles, t + 1, bottom)
        M._store(rom, fs, res, bytes(tiles))
    for sprites, (frame, ids, x, y) in zip(lines, BADGE_LINES):
        if rom[frame] != 10:
            raise ValueError("unexpected badge frame at %05X" % frame)
        data = bytearray([len(sprites)])
        for k, t in enumerate(ids):
            data += bytes([y & 255, x + 8 * k, t, 0x03])
        rom[frame:frame + len(data)] = data


def oven(rom, fs, art):
    wanted = M.cut(art["oven_banner"], 20, 2, "oven_banner")
    r = M.record(rom, OVEN_RES)
    streams = [bytearray(M.unpack(rom, *M.record(rom, n)["tiles"])[0]) for n in (OVEN_RES, OVEN_BANK1_RES)]
    cells = _cells(rom, OVEN_RES, 0, 0, 20, 2)
    attrs = [M.file_off(*r["attr"]) + k for k in range(40)]
    digit_tiles = {M.tile_index(row + d) for row in (0x40, 0x50) for d in range(10)}
    # places: the old banner's own tiles of both banks (nothing else shows them) and unused places of bank 1
    rest = set()
    for n in (OVEN_RES, OVEN_BANK1_RES):
        m = M.record(rom, n)
        for k, at in enumerate(_cells(rom, n, 0, 0, m["w"], m["h"])):
            if at not in cells:
                rest.add((rom[M.file_off(*m["attr"]) + k] >> 3 & 1, M.tile_index(rom[at])))
    old = {(rom[a] >> 3 & 1, M.tile_index(rom[c])) for c, a in zip(cells, attrs)}
    from .layouts import PLACEHOLDERS
    unused = {(1, t) for t in range(128, len(streams[1]) // 16) if _tile(streams[1], t) in PLACEHOLDERS}
    free = sorted(p for p in (old | unused) - rest if not (p[0] == 0 and p[1] in digit_tiles))
    known = {}
    for k, tile in enumerate(wanted):
        col, row = k % 20, k // 20
        if col in OVEN_DIGITS:
            rom[cells[k]], rom[attrs[k]] = 0x50 if row else 0x40, 0x02
            continue
        if tile not in known:
            if not free:
                raise ValueError("not enough free tiles for the oven banner")
            known[tile] = free.pop(0)
            M._put(streams[known[tile][0]], known[tile][1], tile)
        bank, place = known[tile]
        rom[cells[k]], rom[attrs[k]] = place & 255, 0x02 | bank << 3
    for n, stream in zip((OVEN_RES, OVEN_BANK1_RES), streams):
        M._store(rom, fs, n, bytes(stream))
    for at, old_col, new_col in zip(OVEN_CALLS, OVEN_OLD_DIGITS, OVEN_DIGITS):
        M._patch(rom, at, [0x01, 0x00, old_col], [0x01, 0x00, new_col])
    return len(free)


def decorations(rom, fs, art):
    names = art["decorations"]
    if len(names) != 11:
        raise ValueError("11 decoration names")
    tiles = bytearray(M.unpack(rom, *M.record(rom, DECO_BANK1_RES)["tiles"])[0])
    blank = bytes(16)                   # solid box colour
    known, free, rows = {}, list(range(128, 256)), []
    for k, picture in enumerate([None] + list(names)):
        cut = [blank] * DECO_W if picture is None else M.cut(picture, DECO_W, 1, "decoration %d" % (k - 1))
        ids = []
        for tile in cut:
            if tile not in known:
                known[tile] = free.pop(0)
                M._put(tiles, known[tile], tile)
            ids.append(known[tile] - 128)
        rows.append(ids)
    M._store(rom, fs, DECO_BANK1_RES, bytes(tiles))
    table = b"".join(bytes(ids) + bytes(1) for ids in rows)
    M._patch(rom, DECO_NEW_TABLE, [0xFF] * len(table), table)
    for res in DECO_RES:
        r = M.record(rom, res)
        for k, at in enumerate(_cells(rom, res, DECO_COL, 17, DECO_W, 1)):
            rom[at] = rows[1][k]
            rom[M.file_off(*r["attr"]) + 17 * r["w"] + DECO_COL + k] = DECO_ATTR
    # ld a,(D356) / c = a / entry = 5 c / hl = 5754 + entry / ld de,9A2F / ld c,5 / jp 085D
    old = [0xFA, 0x56, 0xD3, 0x4F, 0x87, 0x87, 0x81, 0x16, 0x00, 0x5F, 0x21, 0x54, 0x57, 0x19, 0x11, 0x2F, 0x9A,
           0x0E, 0x05, 0xC3, 0x5D, 0x08]
    addr = 0x4000 + DECO_NEW_TABLE % BANK
    new = [0xFA, 0x56, 0xD3, 0x87, 0x87, 0x87, 0x16, 0x00, 0x5F, 0x21, addr & 255, addr >> 8, 0x19,
           0x11, 0x20 + DECO_COL, 0x9A, 0x0E, DECO_W, 0xC3, 0x5D, 0x08, 0x00]
    M._patch(rom, DECO_CODE, old, new)


def layout_test_art(orig):
    """The ORIGINAL lettering arranged in the new layouts, to test the code patches (tools/menutest.py --layout)."""
    streams = [M.unpack(orig, *M.record(orig, n)["tiles"])[0] for n in (OVEN_RES, OVEN_BANK1_RES)]
    r = M.record(orig, OVEN_RES)
    # new column -> old column (None = white), so that "degrees C" follows the temperature and "minutes!" the minutes
    order = [1] + [None] * 5 + [2, 3, 4, 5, 6, 7, None, None, 8, 9, 10, 11, 12, 13]
    banner = []
    for y in range(2):
        px = []
        for col in order:
            if col is None:
                px.append([[3] * 8] * 8)
                continue
            number = orig[M.file_off(*r["map"]) + y * 20 + col]
            bank = orig[M.file_off(*r["attr"]) + y * 20 + col] >> 3 & 1
            px.append(M.tile_pixels(_tile(streams[bank], M.tile_index(number))))
        banner += [sum((p[k] for p in px), []) for k in range(8)]
    names = []
    tiles = M.unpack(orig, *M.record(orig, DECO_RES[0])["tiles"])[0]
    for k in range(1, 12):
        ids = orig[DECO_TABLE + 5 * k:DECO_TABLE + 5 * k + 5]
        px = [M.tile_pixels(_tile(tiles, M.tile_index(i))) for i in ids]
        names.append([[0] * 8 + sum((p[y] for p in px), []) + [0] * 8 for y in range(8)])
    return dict(oven_banner=banner, decorations=names)


def apply(rom, fs, art):
    sweets_screen(rom, fs, art)
    score_screen(rom, fs, art)
    weighing(rom, fs, art)
    popups(rom, fs, art)
    badge(rom, fs, art)
    for key, step in (("oven_banner", oven), ("decorations", decorations)):
        if key in art:
            step(rom, fs, art)
