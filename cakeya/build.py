"""Insert the Vietnamese translation into the ROM.

Strategies (see segments.py for how rows are classified):

TRAMP  - script dialogue.  If the new text fits it is written in place (padded with NOP = C0).  Otherwise the
         `C5 <text>` is replaced by `E1 <bank> <addr>` (CALL) and the text moves, together with its C5 and a
         trailing E2 (RET), to a free ROM bank.  No script pointer has to be rewritten.
RELOC  - data blocks addressed through [bank][lo][hi] pointers (recipe steps, recipe names): the text moves to a
         free bank and every pointer is rewritten.
FIXED  - must fit the original number of cells; padded with spaces (signs are centred).
"""
import os, re, unicodedata
from collections import Counter
from .rom import *
from . import vnfont, vwf, vncell, menus, labels
from .encoder import Encoder, BuildError
from .segments import collect, ingredient_blocks, INGR_CELLS, TRAMP, RELOC, FIXED
from .scan import scan_bank

PLACED = {}            # id -> (bank, address) of moved dialogue (for the test tools)
LINE_W = 18            # cells per fixed-width text line
STEP_GAP_ROWS = 1        # blank rows between two recipe steps (a row is 8 px high; 0 = steps follow each other)
MENU_CELLS = 13        # recipe title in the header of the recipe viewer
STEPS_CELLS = 17       # cells per line on the recipe page (two mini letters per cell)
LINE_PX = vwf.LINE_PX  # pixels per proportional dialogue line (18 tiles)
SPACE_PX = 3
CHOICE_A_PX = 40       # option 1 of a Yes/No line: cells 1-5
CHOICE_B_X = 56        # option 2 starts at cell 7 (the second cursor arrow is at cell 6, see vwf.install)
VN_LEAD = (0x84, 0x85, 0x86, 0x87)
SPACE = (0x81, 0x40)
CHOICE_COL2 = 6        # second option of a Yes/No line starts at cell 6 (cursor logic is in the ROM code)
CHOICE_ARROW2 = 5


def sign_fits(text):
    """True when a sign can be drawn with the dialogue font (one line of at most LINE_PX pixels)."""
    from . import vntall
    line = " ".join(norm(text).strip("\n").split("\n")).strip()
    return sum(vntall.advance(c) for c in line) <= LINE_PX and all(vntall.supported(c) for c in line)


def wide_cells(text):
    """Cells a text line needs in the recipe font (ignores the glyph-id limit)."""
    from .encoder import pack_text
    return len(pack_text(text, lambda c: vnfont.advance(c, True)))


def fits_wide(seg, text):
    """Does a fixed-size recipe row fit its Japanese cell budget with the wide recipe font?"""
    jp_lines = seg["jp"].split("\n")
    new_lines = text.split("\n")
    if len(new_lines) != len(jp_lines):
        return True                      # reported later
    for jl, nl in zip(jp_lines, new_lines):
        cap = len(jl)
        if "|" in nl:
            l, r = [x.strip() for x in nl.split("|", 1)]
            need = wide_cells(l) + wide_cells(r) + 1
        else:
            need = wide_cells(nl.strip())
        if need > cap:
            return False
    return True


def norm(text):
    t = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("...", "…"),
                 (" ", " "), ("　", " ")):
        t = t.replace(a, b)
    return t



def wrap_px(enc, text, width=LINE_PX):
    """Greedy word wrap by pixel width (proportional font)."""
    lines, cur = [], ""
    for w in text.split(" "):
        while enc.pxw(w) > width:
            k = len(w)
            while k > 1 and enc.pxw(w[:k]) > width:
                k -= 1
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:k])
            w = w[k:]
        if not cur:
            cur = w
        elif enc.pxw(cur + " " + w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def dialogue_pages_px(enc, text):
    pages, cur = [], []
    for para in text.split("\n"):
        if para.strip() == "":
            if cur:
                pages.append(cur)
                cur = []
            continue
        for ln in wrap_px(enc, para.strip()):
            cur.append(ln)
            if len(cur) == 2:
                pages.append(cur)
                cur = []
    if cur:
        pages.append(cur)
    return pages


def wrap(text, width, indent_cont=0):
    """Word wrap one paragraph.  Returns list of lines (no line is empty unless the paragraph is)."""
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        while len(w) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:width])
            w = w[width:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = " " * indent_cont + w
    lines.append(cur)
    return lines


def dialogue_pages(text, width=LINE_W):
    """Split text into pages of <= 2 lines.  A blank line forces a new page."""
    pages, cur = [], []
    for para in text.split("\n"):
        if para.strip() == "":
            if cur:
                pages.append(cur)
                cur = []
            continue
        for ln in wrap(para.strip(), width):
            cur.append(ln)
            if len(cur) == 2:
                pages.append(cur)
                cur = []
    if cur:
        pages.append(cur)
    return pages


PICTURE_BANKS = range(0x20, 0x40)       # banks whose data are pictures, maps and palettes


class FreeSpace:
    def __init__(self, rom):
        self.banks = [b for b in range(2, ROM_SIZE // BANK) if all(x == 0xFF for x in rom[b * BANK:(b + 1) * BANK])]
        if not self.banks:
            raise BuildError("no empty banks found")
        self.i = 0
        self.pos = 0
        self.rom = rom
        self.used = 0
        # unused ends of the graphics banks [bank, next free offset]: for pictures, so that text keeps the empty banks
        self.tails = []
        for b in PICTURE_BANKS:
            used = len(bytes(rom[b * BANK:(b + 1) * BANK]).rstrip(b"\xFF"))
            if used and BANK - used >= 1024:
                self.tails.append([b, used + 64])       # margin: data may itself end in FF bytes

    def alloc_picture(self, data):
        """Space for picture data (any bank will do): a graphics bank tail if one is large enough."""
        for tail in self.tails:
            b, pos = tail
            if pos + len(data) <= BANK:
                off = b * BANK + pos
                if bytes(self.rom[off:off + len(data)]) != b"\xFF" * len(data):
                    raise BuildError("bank %02X: the area for pictures is not empty" % b)
                self.rom[off:off + len(data)] = data
                tail[1] = (pos + len(data) + 1) & ~1
                return b, 0x4000 + pos
        return self.alloc(data)

    def alloc(self, data):
        if len(data) > BANK:
            raise BuildError("block larger than a bank")
        if self.pos + len(data) > BANK:
            self.i += 1
            self.pos = 0
        if self.i >= len(self.banks):
            raise BuildError("out of free ROM space")
        b = self.banks[self.i]
        off = b * BANK + self.pos
        self.rom[off:off + len(data)] = data
        self.pos += len(data)
        self.pos = (self.pos + 1) & ~1  # keep things tidy
        self.used += len(data)
        return b, 0x4000 + (off & 0x3FFF)


VIEW_PAGE = 15               # rows per page of the recipe viewer
RECIPE_LINE_PX = 17 * 8      # width of the text area of the recipe viewer
MENU_PX = 13 * 8             # recipe title in the header of the recipe viewer


def recipe_row(enc, seg, text):
    """Recipe screen text (steps, ingredients, notes, titles) and long credits lines: pre-rendered strips (vncell.py)."""
    kind, mode, tail = seg["kind"], seg["mode"], seg["tail"]
    tiles = enc.tiles
    try:
        if mode == RELOC:
            if kind == "MENU":
                line = " ".join(text.split("\n")).strip()
                style = "wide" if vncell.width(line, "wide") <= MENU_PX else "small"
                if vncell.width(line, style) > MENU_PX:
                    raise BuildError("title is %d px wide, max %d" % (vncell.width(line, style), MENU_PX))
                return vncell.trim_cells(line, style, tiles, 14) + tail
            lines = []
            for para in text.split("\n"):
                if para.strip() == "":
                    lines += [None] * STEP_GAP_ROWS
                    continue
                lines += vncell.wrap(para.strip(), "wide", RECIPE_LINE_PX)
            # The viewer turns pages of 15 rows (ingredient rows and a spacer fill the top of the first one).  If only the
            # empty line behind the final newline is left over, it shows up as a blank page: drop the last step gap.
            first = (VIEW_PAGE - 1 - seg["shown_rows"]) % VIEW_PAGE
            if (len(lines) + 1 - first) % VIEW_PAGE == 1 and None in lines:
                del lines[len(lines) - 1 - lines[::-1].index(None)]
            out = b"\xC2".join(vncell.trim_cells(l, "wide", tiles, 17) if l is not None else bytes(SPACE) for l in lines)
            return out + tail
        jp_lines = seg["jp"].split("\n")
        new_lines = text.split("\n")
        if len(new_lines) != len(jp_lines):
            # blank Japanese lines may be left out of the sheet
            used = [i for i, jl in enumerate(jp_lines) if jl.strip("　")]
            if len(new_lines) != len(used):
                raise BuildError("row must have %d line(s)" % len(jp_lines))
            filled = [""] * len(jp_lines)
            for i, nl in zip(used, new_lines):
                filled[i] = nl
            new_lines = filled
        out = []
        for jl, nl in zip(jp_lines, new_lines):
            cap = len(jl)
            if kind in ("INGR", "NOTE") and seg["block"] is not None:
                cap = max(cap, INGR_CELLS)      # the list is moved (see place_blocks): full width rows
            indent = 0
            if kind != "SIGN" and jl.strip("　"):
                indent = len(jl) - len(jl.lstrip("　"))     # blank cells where the menu cursor goes
                cap -= indent
            pad = bytes(vncell.BLANK) * indent
            last = None
            for style in ("wide", "small"):
                try:
                    if "|" in nl:
                        l, r = [x.strip() for x in nl.split("|", 1)]
                        out.append(pad + vncell.split_row(l, r, cap, style, tiles))
                    else:
                        out.append(pad + vncell.line_cells(nl.strip(), style, cap, tiles,
                                                           "centre" if kind == "SIGN" else "left"))
                    last = None
                    break
                except ValueError as e:
                    last = e
            if last is not None:
                raise BuildError(str(last))
        return b"\xC2".join(out) + tail
    except OverflowError as e:
        raise BuildError(str(e))


def build_rows(enc, seg, vi, warnings):
    """Return the new token bytes (without the opening C5 / closing C6) for a translated row."""
    kind = seg["kind"]
    tail = seg["tail"]
    jp_lines = seg["jp"].split("\n")
    text = norm(vi).strip("\n")
    if kind in ("STEPS", "INGR", "NOTE", "MENU", "DEBUG") or (kind == "SIGN" and not sign_fits(text)):
        return recipe_row(enc, seg, text)
    if kind in ("DLG",):
        pages = dialogue_pages_px(enc, text)
        if not pages:
            pages = [[""]]
        out = bytearray()
        for k, pg in enumerate(pages):
            last = k == len(pages) - 1
            out += b"\xC2".join(enc.vline(l) for l in pg)
            if last:
                out += tail
            else:
                out += bytes([C_NL, C_WAIT, C_CLOSE, C_OPEN])
        return bytes(out)
    if kind == "CHOICE":
        lines = [l for l in text.split("\n") if l.strip() != ""]
        if len(lines) < 2:
            raise BuildError("choice needs a question and a last line like 'Có | Không'")
        opts = lines[-1]
        if "|" not in opts:
            raise BuildError("last line of a choice must be 'Option 1 | Option 2'")
        a, b = [x.strip() for x in opts.split("|", 1)]
        if enc.pxw(a) > CHOICE_A_PX:
            raise BuildError("first option '%s' is %d px wide, max %d" % (a, enc.pxw(a), CHOICE_A_PX))
        if enc.pxw(b) > LINE_PX - CHOICE_B_X:
            raise BuildError("second option '%s' is %d px wide, max %d" % (b, enc.pxw(b), LINE_PX - CHOICE_B_X))
        # which option does the cursor start on?  copy it from the Japanese row
        arrow_first = jp_lines[-1].find("⇒") == 0
        cursor = enc.vline("⇒")
        opt = bytearray()
        if arrow_first:
            opt += cursor                                   # pen is at 0, the arrow is one cell wide
        else:
            opt += bytes([0x87, 8])
        opt += enc.vline(a)
        if arrow_first:
            opt += bytes([0x87, CHOICE_B_X])
        else:
            opt += bytes([0x87, CHOICE_B_X - 8]) + cursor
        opt += enc.vline(b)
        q = []
        for para in lines[:-1]:
            q += wrap_px(enc, para.strip())
        out = bytearray()
        # all but the last question line become ordinary pages
        head, qlast = q[:-1], q[-1]
        hp = []
        cur = []
        for l in head:
            cur.append(l)
            if len(cur) == 2:
                hp.append(cur)
                cur = []
        if cur:
            hp.append(cur)
        for pg in hp:
            out += b"\xC2".join(enc.vline(l) for l in pg) + bytes([C_NL, C_WAIT, C_CLOSE, C_OPEN])
        out += enc.vline(qlast) + b"\xC2" + bytes(opt) + tail
        return bytes(out)
    if kind in ("STEPS", "MENU") and seg["mode"] == RELOC:
        if kind == "MENU":
            for para in text.split("\n"):
                if enc.cells(para.strip()) > MENU_CELLS:
                    raise BuildError("title is %d cells, max %d" % (enc.cells(para.strip()), MENU_CELLS))
        lines = []
        for para in text.split("\n"):
            if para.strip() == "":
                lines += [None] * STEP_GAP_ROWS
                continue
            lines += wrap_cells(enc, para.rstrip(), STEPS_CELLS)
        out = bytearray(b"\xC2".join(enc.pline(l) if l is not None else bytes(SPACE) for l in lines))
        out += tail
        return bytes(out)
    if kind == "SIGN" and sign_fits(text):
        line = " ".join(text.split("\n")).strip()
        w = enc.pxw(line)
        return bytes([0x87, (LINE_PX - w) // 2]) + enc.vline(line) + tail
    # FIXED rows: keep the exact cell count of the Japanese text, line by line (two letters share one cell)
    new_lines = text.split("\n")
    if len(new_lines) != len(jp_lines):
        raise BuildError("row must have %d line(s)" % len(jp_lines))
    sp = bytes(SPACE)
    out = []
    for jl, nl in zip(jp_lines, new_lines):
        cap = len(jl)
        if "|" in nl:
            l, r = [x.strip() for x in nl.split("|", 1)]
            gap = cap - enc.cells(l) - enc.cells(r)
            if gap < 1:
                raise BuildError("%d cells, only %d fit" % (enc.cells(l) + enc.cells(r) + 1, cap))
            out.append(enc.pline(l) + sp * gap + enc.pline(r))
            continue
        nl = nl.strip() if kind == "SIGN" else nl.rstrip()
        c = enc.cells(nl) if nl else 0
        if c > cap:
            raise BuildError("%d cells, only %d fit" % (c, cap))
        pad = (cap - c) // 2 if kind == "SIGN" else 0
        out.append(sp * pad + (enc.pline(nl) if nl else b"") + sp * (cap - c - pad))
    return b"\xC2".join(out) + tail


def wrap_cells(enc, text, width):
    """Word wrap for packed text (width in 8x8 cells); continuation lines of numbered steps are indented."""
    m = re.match(r"^\s*(\d+\.|•|-)\s+", text)
    indent = ""
    if m:
        lead_px = sum(enc.madv(c) for c in m.group(0).rstrip()) + 2
        indent = " " * (-(-lead_px // enc.madv(" ")))
    lines, cur = [], ""
    for w in text.split(" "):
        while enc.cells(w) > width:
            k = len(w)
            while k > 1 and enc.cells(w[:k]) > width:
                k -= 1
            if cur:
                lines.append(cur)
                cur = indent
            lines.append(w[:k])
            w = w[k:]
        if not cur.strip():
            cur = cur + w
        elif enc.cells(cur + " " + w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = indent + w
    lines.append(cur)
    return lines


def jp_usage(rom, replaced):
    """How often every Shift-JIS code is still used by text we do NOT replace."""
    use = Counter()
    for b in range(ROM_SIZE // BANK):
        for r in scan_bank(rom, b):
            i = r["start"]
            while i < r["end"]:
                if rom[i] in (C_NL, C_WAIT):
                    i += 1
                    continue
                if any(a <= i < z for a, z in replaced):
                    i += 2
                    continue
                if CODE_TABLE <= i < CODE_TABLE + 2 * NGLYPHS:
                    i += 2
                    continue
                use[(rom[i], rom[i + 1])] += 1
                i += 2
    return use


def apply_translation(rom, rows, log=print, strict=True, menu_art=True):
    """rows: dict id -> vietnamese text.  Returns (new_rom, stats, errors)."""
    rom = bytearray(rom)
    orig = bytes(rom)
    segs = collect(orig)
    by_id = {s["id"]: s for s in segs}
    errors, stats = [], Counter()
    warnings = []
    todo = []
    for sid, vi in rows.items():
        if not vi or not vi.strip():
            continue
        if sid not in by_id:
            errors.append((sid, "unknown ID"))
            continue
        seg = by_id[sid]
        text = norm(vi)
        todo.append((seg, text))
    normal_chars, mini_freq = set(), Counter()
    for s, vi in todo:
        if s["kind"] in ("DLG", "CHOICE") or (s["kind"] == "SIGN" and sign_fits(vi)):
            normal_chars |= set(vi) - {"\n", "|"}
    enc = Encoder(rom)
    enc.tiles = vncell.TileTable()
    if any(s["kind"] == "CHOICE" for s, _ in todo):
        normal_chars.add("⇒")
    want_n, want_m = enc.need(normal_chars, mini_freq)
    replaced = [(s["start"], s["text_end"]) for s, _ in todo]
    reclaimable = []
    if len(want_m) + 2 > len(enc.free):
        use = jp_usage(orig, replaced)
        protect = enc.jp_used
        for i in list(range(256, 339)) + list(range(352, 438)) + list(range(208, 218)) + list(range(224, 250)):
            c = enc.table[i]
            if c != SPACE and use[c] == 0 and c not in protect:
                reclaimable.append(i)
    enc.allocate(want_n, want_m, reclaimable)
    enc.patch_font(rom)
    built = []
    for s, vi in todo:
        try:
            data = build_rows(enc, s, vi, errors)
        except BuildError as e:
            errors.append((s["id"], str(e)))
            continue
        built.append((s, vi, data))
    tile_bank = enc.tiles.first_bank()
    if enc.tiles.tiles:
        enc.tiles.write(rom, tile_bank)
    stats["recipe tiles"] = len(enc.tiles.tiles)
    vwf.install(rom, enc.widths(), enc.ids(), *enc.tall_tables(), tile_bank=tile_bank, tiles=len(enc.tiles.tiles))
    fs = FreeSpace(rom)
    listed = {}                 # ingredient list number -> {row start: (row end, new bytes)}
    for s, vi, data in built:
        a, e_ = s["start"], s["end"]
        mode = s["mode"]
        if mode == FIXED and s["block"] is not None and s["kind"] in ("INGR", "NOTE"):
            listed.setdefault(s["block"], {})[a] = (e_, data)
            stats["ingredient rows"] += 1
            continue
        if s["kind"] == "SIGN" and sign_fits(vi):
            ln = e_ - a
            if len(data) <= ln:
                rom[a:e_] = bytes([OP_NOP]) * (ln - len(data)) + data
                stats["in place"] += 1
            else:
                if rom[a - 1] != 0xFB:
                    errors.append((s["id"], "sign too long and cannot be moved"))
                    continue
                opened = rom[a - 2] == C_OPEN          # "C5 FB text" (window opens here) or "... FB text"
                head = bytes([C_OPEN, 0xFB]) if opened else bytes([0xFB])
                z = a - len(head)
                bank, addr = fs.alloc(head + data + bytes([OP_RET]))
                PLACED[s["id"]] = (bank, addr)
                rom[z:e_] = bytes([OP_CALL, bank, addr & 255, addr >> 8]) + bytes([OP_NOP]) * (e_ - z - 4)
                stats["moved"] += 1
            continue
        if mode == TRAMP:
            ln = e_ - a
            if len(data) <= ln:
                rom[a:e_] = bytes([OP_NOP]) * (ln - len(data)) + data
                stats["in place"] += 1
            else:
                bank, addr = fs.alloc(bytes([C_OPEN]) + data + bytes([OP_RET]))
                call = bytes([OP_CALL, bank, addr & 255, addr >> 8])
                PLACED[s["id"]] = (bank, addr)
                rom[a - 1:e_] = call + bytes([OP_NOP]) * (e_ - a + 1 - 4)
                stats["moved"] += 1
        elif mode == RELOC:
            if len(data) > (e_ - a) * 1.15 and len(data) - (e_ - a) > 150:
                warnings.append((s["id"], "block grew from %d to %d bytes (the recipe viewer may have a size limit)"
                                 % (e_ - a, len(data))))
            bank, addr = fs.alloc(data + b"\xFF")
            for r in s["refs"]:
                rom[r:r + 3] = bytes([bank, addr & 255, addr >> 8])
            stats["relocated"] += 1
        else:
            ln = e_ - a
            if len(data) != ln:
                errors.append((s["id"], "internal: fixed length mismatch %d != %d" % (len(data), ln)))
                continue
            rom[a:e_] = data
            stats["fixed"] += 1
    place_blocks(rom, orig, listed, fs)
    if menu_art:
        try:
            from . import menuart               # the redrawn menu lettering; without it the menus stay as they are
        except ImportError:
            pass
        else:
            menus.apply(rom, fs, menuart.art(orig))
        try:
            from . import labelart              # the redrawn picture labels of the sweets screens and mini-games
        except ImportError:
            pass
        else:
            art = labelart.art(orig)
            try:
                from . import labelart2, labels2     # mini-game, oven, decoration, printer and old Game Boy lettering
            except ImportError:
                labels.apply(rom, fs, art)
            else:
                second = labelart2.art(orig)
                art.update({k: second[k] for k in ("oven_banner", "decorations")})
                labels.apply(rom, fs, art)           # first: the decoration names go in after the pop-ups
                labels2.apply(rom, fs, second)
    stats["glyphs"] = len(enc.slot) + len(enc.mslot)
    stats["free bytes used"] = fs.used
    left = (len(fs.banks) - fs.i) * BANK - fs.pos
    stats["free bytes left"] = left
    for w in warnings:
        errors.append((w[0], "WARNING: " + w[1]))
    fix_checksum(rom)
    return rom, stats, errors


def place_blocks(rom, orig, listed, fs):
    """Copy every translated ingredient list (rows may have grown) to free space and repoint it.  The Japanese list stays
    where it was; untranslated rows are copied unchanged."""
    blocks = ingredient_blocks(orig)
    for k, rows in sorted(listed.items()):
        ptr, pos, end = blocks[k]
        out = bytearray()
        for a in sorted(rows):
            z, data = rows[a]
            out += orig[pos:a] + data
            pos = z
        out += orig[pos:end]
        bank, addr = fs.alloc(bytes(out))
        rom[ptr:ptr + 3] = bytes([bank, addr & 255, addr >> 8])


def fix_checksum(rom):
    c = 0
    for i, b in enumerate(rom):
        if i not in (0x14E, 0x14F):
            c = (c + b) & 0xFFFF
    rom[0x14E], rom[0x14F] = c >> 8, c & 0xFF
