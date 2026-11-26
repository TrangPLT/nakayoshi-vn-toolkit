"""Character encoding / glyph allocation for the Vietnamese text.

Two glyph styles are used:
  normal : dialogue box, proportional 11-row font (code 85 nn = index in the tall glyph table, see vwf.py)
  mini   : signs, ingredient rows, recipe pages.  One tile cell (2 bytes) holds *two* 3 px letters: the code is
           (3 + id of the first letter, id of the second letter); the game builds the cell graphic on demand.
"""
from .rom import *
from . import vnfont, vntall

SPACE = (0x81, 0x40)
SPACE_PX = 3
FIRST_MAX_ID = 156          # a letter that starts a pair needs id <= 124 (the lead byte is 3 + id <= 0x7F)


class BuildError(Exception):
    pass


def lead_byte(letter_id):
    """First letter of a packed pair: lead byte 03..7F for ids 0..124, A0..BF for ids 125..156."""
    return 3 + letter_id if letter_id <= 124 else 0xA0 + (letter_id - 125)


SPACER_OF = {1: "\u2002", 2: "\u2003", 3: "\u2004", 4: "\u2005", 5: "\u2006", 6: "\u2007"}


def pack_text(text, adv, can_lead=lambda c: True):
    """Split `text` into cells of two glyphs; two glyphs share a cell when their advances add up to 8 px or less.

    Wide recipe font: every word is packed on its own.  A letter that is alone in its cell is centred with a blank
    "spacer" glyph in front of it; the first letter of a word is pushed to the right edge of its cell and the last letter to
    the left edge, which makes the gap between two words 8 px wide and costs no extra cell for the space.
    Small font (private-use letters): plain greedy pairing, spaces are ordinary glyphs.
    """
    small = any(ord(c) >= 0xF0000 for c in text)
    cells = []
    if small:
        i, n = 0, len(text)
        while i < n:
            a = text[i]
            b = text[i + 1] if i + 1 < n else None
            if b is not None and can_lead(a) and adv(a) + adv(b) <= 8:
                cells.append((a, b))
                i += 2
            else:
                cells.append((a, " ") if can_lead(a) else (" ", a))
                i += 1
        return cells
    words = text.split(" ")
    nwords = len(words)
    for wi, word in enumerate(words):
        if word == "":
            if wi not in (0, nwords - 1):
                cells.append((" ", " "))        # a second space in a row: one blank cell
            continue
        has_before = wi > 0
        has_after = wi < nwords - 1
        wc = []
        i, n = 0, len(word)
        while i < n:
            a = word[i]
            b = word[i + 1] if i + 1 < n else None
            if b is not None and can_lead(a) and adv(a) + adv(b) <= 8:
                wc.append([a, b])
                i += 2
            else:
                wc.append([a, None])
                i += 1
        for k, (a, b) in enumerate(wc):
            if b is not None:
                cells.append((a, b))
                continue
            ink = adv(a) - 1
            first = k == 0 and has_before
            last = k == len(wc) - 1 and has_after
            if first and not last:
                off = 8 - ink
            elif last and not first:
                off = 0
            else:
                off = (8 - ink) // 2
            off = max(0, min(off, 6, 8 - ink))
            cells.append((SPACER_OF[off], a) if off > 0 else (a, " "))
    return cells


class Encoder:
    def __init__(self, rom):
        self.rom = rom
        self.table = [(rom[CODE_TABLE + 2 * i], rom[CODE_TABLE + 2 * i + 1]) for i in range(NGLYPHS)]
        self.jp_index = {}
        for i, c in enumerate(self.table):
            self.jp_index.setdefault(c, i)
        self.free = [i for i in range(NGLYPHS) if i > 6 and self.table[i] == SPACE]
        self.slot = {}         # char -> glyph slot (normal style)
        self.mslot = {}        # char -> glyph slot (mini style)
        self.mid = {" ": 0}    # char -> pair id
        self.jp_chars = {}     # char -> JP code kept from the original font (e.g. the choice arrow)
        self.jp_used = set()
        self.tall = {}
        self.tiles = None
        self.mspace_slot = None

    # -------------------------------------------------------------- planning
    def need(self, normal_chars, mini_freq):
        """normal_chars: set of chars used by dialogue; mini_freq: Counter of chars used by the other rows."""
        missing = []
        want_n, want_m = [], []
        for ch in sorted(set(normal_chars)):
            if ch in ("\n", " "):
                continue
            if vntall.supported(ch):
                want_n.append(ch)
            else:
                missing.append(ch)
        for ch in mini_freq:
            if ch in ("\n", " "):
                continue
            if vnfont.supported(ch, True):
                want_m.append(ch)
            else:
                missing.append(ch)
        if missing:
            raise BuildError("characters not in the font: " + " ".join("%s(U+%04X)" % (c, ord(c)) for c in sorted(set(missing))))
        # pair ids: most frequent letters first so that rare ones (which can only be 2nd of a pair) get high ids
        order = sorted(want_m, key=lambda c: (-mini_freq[c], c))
        if len(order) > 255:
            raise BuildError("too many different characters in the recipe / sign rows")
        for i, ch in enumerate(order, start=1):
            self.mid[ch] = i
        return want_n, want_m

    def allocate(self, want_n, want_m, reclaimable):
        slots = list(self.free)
        extra = [i for i in reclaimable if i not in slots]
        need = len(want_m) + 1
        if need > len(slots) + len(extra):
            raise BuildError("need %d glyph slots but only %d are available (translate more rows so unused Japanese "
                             "glyphs can be reused, or use fewer different characters)" % (need, len(slots) + len(extra)))
        if len(want_n) > 250:
            raise BuildError("too many different characters in the dialogue (%d, max 250)" % len(want_n))
        slots += extra
        self.mspace_slot = slots.pop(0)
        self.tall = {" ": 0}
        for i, ch in enumerate(sorted(want_n), start=1):
            self.tall[ch] = i
            self.slot[ch] = i              # (kept for the statistics)
        for ch in sorted(want_m, key=lambda c: self.mid[c]):
            self.mslot[ch] = slots.pop(0)

    # -------------------------------------------------------------- proportional dialogue text
    def px(self, ch):
        return vntall.advance(ch)

    def pxw(self, text):
        return sum(self.px(c) for c in text)

    def vline(self, text):
        out = bytearray()
        for c in text:
            out += bytes([0x85, self.tall[c]])
        return bytes(out)

    def tall_tables(self):
        """(width table, glyph data) for the tall font: 256 entries of 1 byte / 16 bytes."""
        w = bytearray(256)
        d = bytearray(256 * 16)
        for ch, i in self.tall.items():
            w[i] = vntall.advance(ch)
            d[16 * i:16 * i + vntall.ROWS] = vntall.rows_bytes(ch)
        return bytes(w), bytes(d)

    # -------------------------------------------------------------- packed (two letters per cell) text
    def madv(self, ch):
        return vnfont.advance(ch, True)

    def pack(self, text):
        """List of (first, second) character pairs that fill whole 8x8 cells (see pack_text)."""
        return pack_text(text, self.madv, lambda c: self.mid[c] <= FIRST_MAX_ID)

    def cells(self, text):
        return len(self.pack(text))

    def pline(self, text):
        out = bytearray()
        for a, b in self.pack(text):
            out += bytes([lead_byte(self.mid[a]), self.mid[b]])
        return bytes(out)

    # -------------------------------------------------------------- ROM patching
    def widths(self):
        w = {self.mspace_slot: vnfont.advance(" ", True)}
        for ch, slot in self.mslot.items():
            w[slot] = vnfont.advance(ch, True)
        return w

    def ids(self):
        t = {0: self.mspace_slot}
        for ch, slot in self.mslot.items():
            t[self.mid[ch]] = slot
        return t

    def patch_font(self, rom):
        blank = vnfont.to_tile([0] * 8)
        rom[FONT_BASE + 16 * self.mspace_slot:FONT_BASE + 16 * self.mspace_slot + 16] = blank
        for ch, slot in self.mslot.items():
            rom[FONT_BASE + 16 * slot:FONT_BASE + 16 * slot + 16] = vnfont.to_tile(vnfont.render(ch, True))
