"""Pre-rendered proportional text for the recipe screen (and other screens that draw one 8x8 tile per cell).

The recipe viewer draws text one cell (2 script bytes) at a time.  Instead of two font glyphs per cell, every cell is now an
arbitrary 8x8 strip of a proportionally spaced line of text that is rendered here, at build time.  Identical strips are stored
once in the tile table (spare ROM banks, `TABLE_BANK..`); a cell is the 2 byte code (3 + index // 256, index % 256).
`vwf.py` loads the strips on demand and keeps up to 224 of them on screen (see the "vc" routines there).
"""
from . import vnfont, vnmini

TABLE_BANK_LAST = 62          # the table fills the spare banks 62, 61, ... downwards
TILES_PER_BANK = 2048
BLANK = (0x81, 0x40)          # the game's own blank cell


def glyph(ch, style):
    """(set of (row, col) ink pixels, advance in px) of one character in the "wide" or the "small" recipe font."""
    if style == "small":
        if ch == " ":
            return set(), 2
        px = vnmini.pixels(ch)
        if px is None:
            px = vnfont.glyph_pixels(ch, True)
            return (px or set()), (vnfont.advance(ch, True) if px is not None else 4)
        return px, vnmini.advance(ch)
    if ch == " ":
        return set(), 3
    px = vnfont.glyph_pixels(ch, True)
    return (px or set()), vnfont.advance(ch, True)


def supported(ch, style):
    if ch == " ":
        return True
    if style == "small":
        return vnmini.pixels(ch) is not None or vnfont.glyph_pixels(ch, True) is not None
    return vnfont.glyph_pixels(ch, True) is not None


def width(text, style):
    return sum(glyph(c, style)[1] for c in text)


def wrap(text, style, max_px):
    """Greedy word wrap by pixel width (no indent)."""
    lines, cur = [], ""
    for w in text.split(" "):
        while width(w, style) > max_px:
            k = len(w)
            while k > 1 and width(w[:k], style) > max_px:
                k -= 1
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:k])
            w = w[k:]
        if not cur:
            cur = w
        elif width(cur + " " + w, style) <= max_px:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


class Canvas:
    def __init__(self, cells):
        self.w = cells * 8
        self.rows = [[0] * self.w for _ in range(8)]

    def put(self, text, x, style):
        for ch in text:
            px, adv = glyph(ch, style)
            for r, c in px:
                if 0 <= r < 8 and 0 <= x + c < self.w:
                    self.rows[r][x + c] = 1
            x += adv
        return x

    def cells(self):
        out = []
        for k in range(self.w // 8):
            out.append(tuple(sum(self.rows[r][k * 8 + b] << (7 - b) for b in range(8)) for r in range(8)))
        return out


class TileTable:
    def __init__(self):
        self.index = {}
        self.tiles = []

    def code(self, cell):
        """2 script bytes of one rendered cell."""
        if not any(cell):
            return bytes(BLANK)
        i = self.index.get(cell)
        if i is None:
            if len(self.tiles) & 255 == 255:
                self.tiles.append((0,) * 8)     # never use FF as the second byte: it is the script's end marker
            i = len(self.tiles)
            self.index[cell] = i
            self.tiles.append(cell)
        if i > (0x7F - 3) * 256 + 255:
            raise OverflowError("too many different tiles")
        return bytes([3 + (i >> 8), i & 255])

    def encode(self, canvas):
        return b"".join(self.code(c) for c in canvas.cells())

    def banks_needed(self):
        return -(-len(self.tiles) // TILES_PER_BANK)

    def first_bank(self):
        return TABLE_BANK_LAST - max(1, self.banks_needed()) + 1

    def write(self, rom, bank0, bank_size=0x4000):
        for i, cell in enumerate(self.tiles):
            b = bank0 + (i >> 11)
            off = b * bank_size + (i & 0x7FF) * 8
            assert all(x == 0xFF for x in rom[off:off + 8]), "tile table bank is not empty"
            rom[off:off + 8] = bytes(cell)


def line_cells(text, style, cells, tiles, align="left"):
    """One line of text in exactly `cells` cells."""
    cv = Canvas(cells)
    w = width(text, style)
    if w > cv.w:
        raise ValueError("%d px, only %d fit" % (w, cv.w))
    x = {"left": 0, "right": cv.w - w, "centre": (cv.w - w) // 2}[align]
    cv.put(text, x, style)
    return tiles.encode(cv)


def split_row(left, right, cells, style, tiles):
    """`left` at the left edge and `right` flush with the right edge of a `cells` wide line."""
    cv = Canvas(cells)
    wl, wr = width(left, style), width(right, style)
    gap = 6 if style == "wide" else 4
    if wl + gap + wr > cv.w:
        raise ValueError("%d px, only %d fit" % (wl + gap + wr, cv.w))
    cv.put(left, 0, style)
    cv.put(right, cv.w - wr, style)
    return tiles.encode(cv)


def trim_cells(text, style, tiles, cells_max):
    """Strip lines of text (any length up to cells_max cells) -> bytes."""
    cv = Canvas(max(1, -(-width(text, style) // 8)))
    cv.put(text, 0, style)
    return tiles.encode(cv)
