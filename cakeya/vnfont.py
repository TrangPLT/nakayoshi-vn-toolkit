"""Compact proportional Vietnamese font (glyph bitmaps for the 8x8 text engine).

Every glyph is an 8x8 bitmap, left aligned (column 0 is the first ink column).  The variable width text engine
(`vwf.py`) advances by ``advance(ch)`` pixels per character (ink width + 1 pixel gap), a space is 3 pixels.

Cell rows (0..7):  0-1 diacritics | 1-6 ascenders (b d f h k l t) | 2-6 x-height and capitals (5 rows)
                   | 7 descender tail (g j p q y) and the dot-below mark.
Letters are composed with unicodedata (NFD): base letter + combining marks, so every Vietnamese letter comes
from a few bitmaps.  Edit the bitmaps below to restyle the font.
"""
import unicodedata

B = {}


def _d(ch, top, rows):
    B[ch] = (top, rows)


# ---- lower case (x-height rows 2..6; ascenders start at row 1; tails reach row 7)
_d("a", 2, [".##.", "...#", ".###", "#..#", ".###"])
_d("b", 1, ["#...", "#...", "###.", "#..#", "#..#", "###."])
_d("c", 2, [".###", "#...", "#...", "#...", ".###"])
_d("d", 1, ["...#", "...#", ".###", "#..#", "#..#", ".###"])
_d("e", 2, [".##.", "#..#", "####", "#...", ".###"])
_d("g", 2, [".###", "#..#", "#..#", ".###", "...#", ".##."])
_d("h", 1, ["#...", "#...", "###.", "#..#", "#..#", "#..#"])
_d("i", 2, ["#", ".", "#", "#", "#"])           # dotted i (dot at row 2)
_d("ı", 3, ["#", "#", "#", "#"])           # dotless i (used under tone marks)
_d("k", 1, ["#..", "#..", "#.#", "##.", "#.#", "#.#"])
_d("l", 1, ["#", "#", "#", "#", "#", "#"])
_d("m", 2, ["####.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"])
_d("n", 2, ["###.", "#..#", "#..#", "#..#", "#..#"])
_d("o", 2, [".##.", "#..#", "#..#", "#..#", ".##."])
_d("p", 2, ["###.", "#..#", "#..#", "###.", "#...", "#..."])
_d("q", 2, [".###", "#..#", "#..#", ".###", "...#", "...#"])
_d("s", 2, [".###", "#...", ".##.", "...#", "###."])
_d("u", 2, ["#..#", "#..#", "#..#", "#..#", ".###"])
_d("v", 2, ["#..#", "#..#", "#..#", ".##.", ".##."])
_d("w", 2, ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."])
_d("x", 2, ["#..#", "#..#", ".##.", "#..#", "#..#"])
_d("y", 2, ["#..#", "#..#", ".###", "...#", "...#", "###."])
_d("z", 2, ["####", "...#", ".##.", "#...", "####"])
_d("đ", 1, ["..##", "...#", ".###", "#..#", "#..#", ".###"])   # d with stroke

_d("j", 2, [".#", "..", ".#", ".#", ".#", "#."])
_d("t", 1, ["#.", "#.", "##", "#.", "#.", ".#"])
_d("r", 2, ["##", "#.", "#.", "#.", "#."])
_d("f", 1, [".#", "#.", "##", "#.", "#.", "#."])
# ---- capitals (5 rows; plain capitals are stretched to 6 rows, see _bitmap)
_d("A", 2, [".##.", "#..#", "####", "#..#", "#..#"])
_d("B", 2, ["###.", "#..#", "###.", "#..#", "###."])
_d("C", 2, [".###", "#...", "#...", "#...", ".###"])
_d("D", 2, ["###.", "#..#", "#..#", "#..#", "###."])
_d("E", 2, ["####", "#...", "###.", "#...", "####"])
_d("F", 2, ["####", "#...", "###.", "#...", "#..."])
_d("G", 2, [".###", "#...", "#.##", "#..#", ".###"])
_d("H", 2, ["#..#", "#..#", "####", "#..#", "#..#"])
_d("I", 2, ["###", ".#.", ".#.", ".#.", "###"])
_d("J", 2, ["..##", "...#", "...#", "#..#", ".##."])
_d("K", 2, ["#..#", "#.#.", "##..", "#.#.", "#..#"])
_d("L", 2, ["#...", "#...", "#...", "#...", "####"])
_d("M", 2, ["#...#", "##.##", "#.#.#", "#...#", "#...#"])
_d("N", 2, ["#..#", "##.#", "#.##", "#..#", "#..#"])
_d("O", 2, [".##.", "#..#", "#..#", "#..#", ".##."])
_d("P", 2, ["###.", "#..#", "###.", "#...", "#..."])
_d("Q", 2, [".##.", "#..#", "#..#", "#.##", ".###"])
_d("R", 2, ["###.", "#..#", "###.", "#.#.", "#..#"])
_d("S", 2, [".###", "#...", ".##.", "...#", "###."])
_d("T", 2, ["###", ".#.", ".#.", ".#.", ".#."])
_d("U", 2, ["#..#", "#..#", "#..#", "#..#", ".##."])
_d("V", 2, ["#..#", "#..#", "#..#", ".##.", ".##."])
_d("W", 2, ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."])
_d("X", 2, ["#..#", "#..#", ".##.", "#..#", "#..#"])
_d("Y", 2, ["#.#", "#.#", ".#.", ".#.", ".#."])
_d("Z", 2, ["####", "...#", ".##.", "#...", "####"])
_d("Đ", 2, [".###.", ".#..#", "###.#", ".#..#", ".###."])       # D with stroke (bar sticks out left, unlike B)

# ---- digits
_d("0", 2, [".##.", "#.##", "##.#", "#..#", ".##."])
_d("1", 2, [".#", "##", ".#", ".#", ".#"])
_d("2", 2, [".##.", "#..#", "..#.", ".#..", "####"])
_d("3", 2, ["###.", "...#", ".##.", "...#", "###."])
_d("4", 2, ["#..#", "#..#", "####", "...#", "...#"])
_d("5", 2, ["####", "#...", "###.", "...#", "###."])
_d("6", 2, [".##.", "#...", "###.", "#..#", ".##."])
_d("7", 2, ["####", "...#", "..#.", ".#..", ".#.."])
_d("8", 2, [".##.", "#..#", ".##.", "#..#", ".##."])
_d("9", 2, [".##.", "#..#", ".###", "...#", ".##."])

# ---- punctuation & symbols
_d(".", 6, ["#"])
_d(",", 6, ["#", "#"])
_d("!", 2, ["#", "#", "#", ".", "#"])
_d("?", 2, [".##.", "#..#", "..#.", "....", "..#."])
_d("'", 2, ["#", "#"])
_d("’", 2, ["#", "#"])
_d("\"", 2, ["#.#", "#.#"])
_d("-", 4, ["###"])
_d("–", 4, ["####"])
_d("—", 4, ["#####"])
_d(":", 3, ["#", ".", ".", "#"])
_d(";", 3, ["#", ".", ".", "#", "#"])
_d("(", 1, [".#", "#.", "#.", "#.", "#.", ".#"])
_d(")", 1, ["#.", ".#", ".#", ".#", ".#", "#."])
_d("/", 2, ["..#", "..#", ".#.", "#..", "#.."])
_d("%", 2, ["#..#", "..#.", ".#..", "#..#"])
_d("&", 2, [".#..", "#.#.", ".##.", "#.##", ".##."])
_d("+", 3, [".#.", "###", ".#."])
_d("=", 3, ["###", "...", "###"])
_d("*", 2, ["#.#", ".#.", "#.#"])
_d("#", 2, ["#.#", "###", "#.#", "###", "#.#"])
_d("…", 6, ["#.#.#"])
_d("~", 4, [".#.#", "#.#."])
_d("<", 2, ["..#", ".#.", "#..", ".#.", "..#"])
_d(">", 2, ["#..", ".#.", "..#", ".#.", "#.."])
_d("×", 3, ["#.#", ".#.", "#.#"])
_d("@", 2, [".##.", "#..#", "#.##", "#...", ".##."])
_d("♥", 2, [".#.#.", "#####", "#####", ".###.", "..#.."])
_d("♪", 2, ["..##", "..#.", "..#.", "##..", "##.."])
_d("★", 2, ["..#..", "#####", ".###.", ".#.#.", "#...#"])

# ---- combining marks, as (row, column offset from the glyph's anchor column)
# anchor = (ink width - 1) // 2
MARK = {
    "́": [(0, 1), (1, 0)],                      # acute
    "̀": [(0, 0), (1, 1)],                      # grave
    "̉": [(0, 0), (0, 1), (1, 1)],              # hook above
    "̃": [(0, 0), (0, 1), (1, -1), (1, 2)],     # tilde
    "̂": [(0, 0), (1, -1), (1, 1)],             # circumflex
    "̆": [(0, -1), (0, 1), (1, 0)],             # breve
}
SIDE = {  # tone mark placed to the right of a circumflex / breve
    "́": [(0, 3), (1, 2)],
    "̀": [(0, 2), (1, 3)],
    "̉": [(0, 2), (0, 3), (1, 3)],
    "̃": [(0, 2), (0, 3), (1, 2)],
}
HORN = [(2, 0), (3, 0)]  # relative to the right edge + 1
DOT_BELOW = [(7, 0)]
def _bitmap(ch, tall=False):
    top, rows = B[ch]
    if tall and ch.isupper() and len(rows) == 5:
        rows = [rows[0], rows[1], rows[1]] + rows[2:]
        top -= 1
    px = set()
    for r, line in enumerate(rows):
        for c, v in enumerate(line):
            if v == "#":
                px.add((top + r, c))
    return px


def _width(px):
    return max(c for _, c in px) + 1 if px else 0


_MINI = [False]
COMPACT_MINI = True      # recipe pages / ingredient rows use this proportional font (the 3 px vnmini font is the old style)


SMALL = 0xF0000            # chr(SMALL + ord(c)) = the letter c drawn with the small 3 px font (vnmini)


def small(text):
    return "".join(chr(SMALL + ord(c)) if (c.isalpha() or c.isdigit()) else c for c in text)


SPACERS = {" ": 1, " ": 2, " ": 3, " ": 4, " ": 5, " ": 6}     # blank "centring" glyphs of the recipe font (advance in px)


def glyph_pixels(ch, mini=False):
    """Set of (row, col) ink pixels (left aligned) or None when the character is unsupported."""
    if ch in SPACERS:
        return set()
    if ord(ch) >= SMALL:
        from . import vnmini
        return vnmini.pixels(chr(ord(ch) - SMALL))
    if mini and not COMPACT_MINI:
        from . import vnmini
        if ch in B and not (ch.isalpha() or ch.isdigit()) and ch not in vnmini.BM:
            return _bitmap(ch)            # punctuation / symbols are shared with the normal style
        return vnmini.pixels(ch)
    if ch == " ":
        return set()
    if ch in B:
        return _bitmap(ch, tall=True)
    d = unicodedata.normalize("NFD", ch)
    base, marks = d[0], list(d[1:])
    if base not in B or any(m not in "̛̣̀́̂̃̆̉" for m in marks):
        return None
    if base == "i" and marks:
        base = "ı"
    px = _bitmap(base)
    w = _width(px)
    anchor = (w - 1) // 2
    tone = [m for m in marks if m in ("̀", "́", "̉", "̃")]
    shape = [m for m in marks if m in ("̂", "̆")]
    if "̛" in marks:
        if _MINI[0]:
            px.add((1, w - 1))               # tiny horn, no extra width
        else:
            for r, c in HORN:
                px.add((r, w + c))
            w += 1
    if "̣" in marks:
        for r, c in DOT_BELOW:
            px.add((r, anchor + c))
    if tone and shape:
        a = max(anchor, 1)
        for r, c in MARK[shape[0]]:
            px.add((r, a + c))
        for r, c in SIDE[tone[0]]:
            px.add((r, a + c))
    elif tone:
        a = max(anchor, 1) if tone[0] in ("̃",) else anchor
        for r, c in MARK[tone[0]]:
            px.add((r, a + c))
    elif shape:
        a = max(anchor, 1)
        for r, c in MARK[shape[0]]:
            px.add((r, a + c))
    # keep every pixel inside the cell
    px = {(r, c) for r, c in px if 0 <= c < 8 and 0 <= r < 8}
    return px


def _mini_tables(vnmini):
    bm = dict(vnmini.BM)
    for c, v in B.items():          # punctuation / symbols are shared with the normal style
        if not (c.isalpha() or c.isdigit()):
            bm.setdefault(c, v)
    return bm, vnmini.MARKM, vnmini.SIDEM


def advance(ch, mini=False):
    """Pixels the pen moves after ch (ink width + 1 gap; space = 3, mini style: 4 per letter and space)."""
    if mini and not COMPACT_MINI:
        from . import vnmini
        if ch in B and not (ch.isalpha() or ch.isdigit()) and ch not in vnmini.BM:
            return min(8, _width(_bitmap(ch)) + 1)
        return vnmini.advance(ch)
    if ch in SPACERS:
        return SPACERS[ch]
    if ch == " " and mini:
        return 2
    if ord(ch) >= SMALL:
        from . import vnmini
        real = chr(ord(ch) - SMALL)
        if real in B and not (real.isalpha() or real.isdigit()) and real not in vnmini.BM:
            return min(8, _width(_bitmap(real)) + 1)
        return vnmini.advance(real)
    if ch == " ":
        return 3
    px = glyph_pixels(ch, mini)
    if px is None:
        return 8
    return min(8, _width(px) + 1)


def render(ch, mini=False):
    """8 row bytes (bit 7 = leftmost pixel, 1 = ink) or None if the glyph is unknown."""
    px = glyph_pixels(ch, mini)
    if px is None:
        return None
    rows = []
    for r in range(8):
        v = 0
        for c in range(8):
            if (r, c) in px:
                v |= 0x80 >> c
        rows.append(v)
    return rows


def to_tile(rows):
    """Game glyph format used by this ROM: 2bpp tile, plane0 = 0, plane1 = NOT ink (ink is colour 0)."""
    out = bytearray()
    for v in rows:
        out += bytes([0x00, (~v) & 0xFF])
    return bytes(out)


VI_LOWER = "aàáảãạăằắẳẵặâầấẩẫậeèéẻẽẹêềếểễệiìíỉĩịoòóỏõọôồốổỗộơờớởỡợuùúủũụưừứửữựyỳýỷỹỵ"
VI_LOWER_FULL = VI_LOWER + "bcdđfghjklmnpqrstvwxz"
VI_CHARSET = VI_LOWER_FULL + VI_LOWER_FULL.upper().replace("Ð", "Đ")
BASIC_CHARSET = "0123456789.,!?'\"-:;()/%&+=*#~<>@…–—’×♥♪★"


def supported(ch, mini=False):
    return glyph_pixels(ch, mini) is not None
