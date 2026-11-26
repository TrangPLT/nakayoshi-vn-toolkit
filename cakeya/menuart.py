"""The Vietnamese menu lettering (see menus.py for the layout): dialogue font drawn into the picture tiles.

The title options use 4 px wide h, n and c so that "Thành tích" fits the 48 px block; "Ngày" uses 4 px wide g, a and y so that
a gap is left in front of the day number.
"""
import unicodedata

from . import menus as M, vntall as T, logoart

NARROW = {  # letter: (top row, bitmap)
    "h": (1, ["#...", "#...", "###.", "#..#", "#..#", "#..#", "#..#", "#..#"]),
    "n": (3, ["###.", "#..#", "#..#", "#..#", "#..#", "#..#"]),
    "c": (3, [".##.", "#..#", "#...", "#...", "#..#", ".##."]),
    "g": (3, [".###", "#..#", "#..#", "#..#", "#..#", ".###", "...#", ".##."]),
    "y": (3, ["#..#", "#..#", "#..#", "#..#", "#..#", ".###", "...#", ".##."]),
    "a": (3, [".##.", "...#", ".###", "#..#", "#..#", ".###"]),
}

TITLE_LINES = [("Bắt đầu", -1), ("Chơi tiếp", 10), ("Làm bánh", 21), ("Thành tích", 32)]     # text, top row


def glyph(ch, narrow=""):
    d = unicodedata.normalize("NFD", ch)
    if d[0] not in narrow:
        return T.glyph_pixels(ch) or set()
    top, rows = NARROW[d[0]]
    top += T.SHIFT
    px = {(top + r, c) for r, line in enumerate(rows) for c, v in enumerate(line) if v == "#"}
    centre = (max(c for _, c in px)) // 2
    for mark in d[1:]:
        px |= {(top - 2 + r, centre + c) for r, c in T.SINGLE.get(mark, [])}
    return {(r, c) for r, c in px if 0 <= r < T.ROWS and c >= 0}


def advance(ch, space=3, narrow=""):
    if ch == " ":
        return space
    px = glyph(ch, narrow)
    return (max(c for _, c in px) + 1 if px else 0) + 1


def width(text, space=3, narrow=""):
    x, xs = 0, []
    for ch in text:
        xs += [x + c for _, c in glyph(ch, narrow)]
        x += advance(ch, space, narrow)
    return max(xs) - min(xs) + 1 if xs else 0


def draw(picture, text, x, y, colour, space=3, narrow=""):
    for ch in text:
        for r, c in glyph(ch, narrow):
            if 0 <= y + r < len(picture) and 0 <= x + c < len(picture[0]):
                picture[y + r][x + c] = colour
        x += advance(ch, space, narrow)


def block(tiles, first, cols, rows):
    """Tiles of a stream (row by row from `first`) -> picture."""
    out = []
    for y in range(rows):
        px = [M.tile_pixels(tiles[16 * i:16 * i + 16]) for i in range(first + y * cols, first + (y + 1) * cols)]
        out += [sum((p[k] for p in px), []) for k in range(8)]
    return out


def title(orig):
    tiles = M.unpack(orig, *M.record(orig, M.TITLE_RES)["tiles"])[0]
    back = block(tiles, M.SHOW_TILE, M.TITLE_COLS, M.TITLE_ROWS)
    pic = [row[:] for row in back]
    stripes = [(base + k, x1, x2) for base in (7, 18, 29) for k, x1, x2 in ((0, 2, 46), (1, 1, 47), (2, 2, 46))]
    for y, x1, x2 in stripes + [(40, 6, 42), (41, 5, 43)]:
        pic[y][x1:x2] = [2] * (x2 - x1)
    pic[42][6:42] = [2 if v == 3 else v for v in pic[42][6:42]]
    cursor = []
    for text, y in TITLE_LINES:
        x = (48 - width(text, narrow="hnc")) // 2
        draw(pic, text, x, y, 0, narrow="hnc")
        cursor.append(max(48, 56 + x - 8))          # the block starts at screen x 56, the cursor goes left of the text
    return pic, back, cursor


def art(orig):
    pic, back, cursor = title(orig)
    pause = [[3] * 48 for _ in range(32)]
    draw(pause, "Công thức", 0, 3, 0, space=1)
    draw(pause, "Lưu", 0, 19, 0)
    day = [[1] * 24 for _ in range(16)]
    draw(day, "Ngày", 0, 1, 3, narrow="gay")
    return dict(title=pic, title_back=back, cursor_x=cursor, pause=pause, day=day, logo=logoart.logo(orig))
