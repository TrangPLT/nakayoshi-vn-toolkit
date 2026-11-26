"""Variable width text for the dialogue box (Game Boy SM83 patch, written in bank 1's free space).

Character codes used by translated dialogue:
    0x85 nn / 0x86 nn : draw glyph number (nn) / (256 + nn), advance by width_table[glyph] pixels
    0x87 nn           : move the pen to pixel column nn (used to lay out Yes/No choices)
The patch replaces the first instruction of the glyph routine at 01:4103; every other code (Japanese text, the fixed
width Vietnamese codes 0x84 xx used by signs and recipe rows) still takes the original path.

State lives in WRAM CF10..CF21, which the engine already clears whenever a page is cleared (CE63..CF22).
"""
from .rom import BANK

CODE_ADDR = 0x4D10        # file offset == bank-1 address
TABLE_ADDR = 0x5100       # 512 byte width table
IDTAB = 0x5300            # 256 x u16: packed-pair letter id -> glyph slot
TILELOAD = 0x3B00           # bank 0: loads a pre-rendered strip from the tile table
STUB = 0x3FE0             # bank 0: redirects the glyph loader call at 1A34 for packed pairs
HOOK = 0x4103
CACHE_HOOK = 0x4159         # engine's glyph cache search
WIDTH_DEFAULT = 8

PX, LAST = 0xCF10, 0xCF11
FLAGS, INIT = 0xCEF9, 0xCEE8          # 72 "tile created" bits (CEF9..CF01) / "page started" flag (cleared with every page)
(W, S, T, TR, YIN, RC, GPL, GPH, MH, ML, N, MSK, COL, MASK, ID) = range(0xCEE9, 0xCEE9 + 15)
FRAMEF = 0xDC00                       # 1 while the window frame is the tall (5 row) one; survives page clears
VC, NSLOT, VCT = 0xDA00, 224, 0xCEF8     # recipe viewer tile cache (224 keys x 2 bytes), slot temp
CF_END = PX                              # the "tile created" bits must end before the pen state
NCOLS = 18                            # text tiles per row (144 px): the whole inside of the box frame
EXTRA = 0x54                          # tile ids 54-57 (both VRAM banks): columns 16, 17 of the four text rows
LINE_PX = NCOLS * 8
CELL_ROWS = 13                        # pixel rows per glyph cell; line 1 starts at pixel row 0, line 2 at row 13
TALLW, TIDS, TF, TALLD = 0x5500, 0x5600, 0x5680, 0x5700
TABLE_BANK_ADDR = 0x4000 + (TABLE_ADDR & 0x3FFF) - 0x4000  # same bank (1): address == file offset


class Asm:
    def __init__(self, base):
        self.base = base
        self.out = bytearray()
        self.labels = {}
        self.fix = []

    def pc(self):
        return self.base + len(self.out)

    def label(self, name):
        self.labels[name] = self.pc()

    def b(self, *vals):
        for v in vals:
            if isinstance(v, (bytes, bytearray)):
                self.out += v
            else:
                self.out.append(v & 0xFF)

    def w(self, v):
        self.out += bytes([v & 0xFF, v >> 8])

    def jr(self, op, name):
        self.out.append(op)
        self.fix.append((len(self.out), name, "jr"))
        self.out.append(0)

    def abs(self, op, name):
        self.out.append(op)
        self.fix.append((len(self.out), name, "abs"))
        self.out += b"\0\0"

    def done(self):
        for pos, name, kind in self.fix:
            tgt = self.labels[name]
            if kind == "jr":
                rel = tgt - (self.base + pos + 1)
                assert -128 <= rel <= 127, (name, rel)
                self.out[pos] = rel & 0xFF
            else:
                self.out[pos] = tgt & 0xFF
                self.out[pos + 1] = tgt >> 8
        return bytes(self.out)


JR, JRNZ, JRZ, JRNC, JRC = 0x18, 0x20, 0x28, 0x30, 0x38
JP, CALL = 0xC3, 0xCD


def routine(strip_end=0x03):
    """strip_end: first lead byte that is NOT a pre-rendered strip."""
    a = Asm(CODE_ADDR)
    A = a
    A.label("legacy")
    A.b(0xFA, 0x7A, 0xCF, 0xB7); A.jr(JRNZ, "leg2")          # only the dialogue box
    A.b(0xFA); A.w(FRAMEF); A.b(0xB7); A.jr(JRZ, "leg2")     # frame still tall from an earlier page?
    A.b(0xFA); A.w(INIT); A.b(0xB7); A.jr(JRNZ, "leg2")      # this page uses the tall font: keep it
    A.b(0xC5)
    A.abs(CALL, "frame_short")
    A.b(0xC1)
    A.label("leg2")
    A.b(0x78, 0xFE, 0x81)                        # ld a,b / cp 81   (the instructions the hook overwrote)
    A.abs(JP, "orig")
    # ---------------------------------------------------------------- entry
    A.label("entry")
    A.b(0x78)                                   # ld a,b
    A.b(0xFE, 0x03); A.jr(JRC, "legacy")        # b < 3: ordinary code
    A.b(0xFE, strip_end); A.jr(JRNC, "vchk2")   # only the lead bytes the tile table really uses: the game's own data
    A.b(0x50, 0x59)                             # has other unknown codes (e.g. 66 5F) that must stay invisible
    A.abs(JP, "pairgo")                         # pre-rendered 8x8 strip (vncell.py): continue like any character (4125)
    A.label("vchk2")
    A.b(0xFE, 0x85); A.jr(JRC, "legacy")        # cp 85 / jr c
    A.b(0xFE, 0x88); A.jr(JRNC, "legacy")       # cp 88 / jr nc
    A.b(0xFA, 0x7A, 0xCF); A.b(0xB7); A.jr(JRNZ, "legacy")   # CF7A must be 0 (dialogue window)
    A.b(0xFA, 0x65, 0xCF); A.b(0xB7); A.jr(JRNZ, "legacy")   # CF65 must be 0 (normal font bank)
    # new line? (row changed) -> pen back to the left edge
    A.b(0xFA, 0x27, 0xCF)                       # ld a,(CF27)
    A.b(0x21); A.w(LAST)                        # ld hl,LAST
    A.b(0xBE); A.jr(JRZ, "rowok")               # cp (hl)
    A.b(0x77)                                   # ld (hl),a
    A.b(0xAF); A.b(0xEA); A.w(PX)               # xor a / ld (PX),a
    A.label("rowok")
    # first glyph of a page (the page clear zeroes INIT): build the tall box frame, then the box grows (see lyc stub)
    A.b(0xFA); A.w(INIT); A.b(0xB7); A.jr(JRNZ, "inited")
    A.b(0xC5)
    A.abs(CALL, "frame_tall")
    A.b(0xC1)
    A.b(0x3E, 0x01, 0xEA); A.w(INIT)
    A.label("inited")
    A.b(0x78); A.b(0xFE, 0x87); A.jr(JRNZ, "glyph")
    A.b(0x79); A.b(0xEA); A.w(PX); A.b(0xC9)    # 87 nn : pen := nn
    # ---- glyph c of the tall table
    A.label("glyph")
    A.b(0x26, 0x00, 0x69)                       # ld h,0 / ld l,c
    A.b(0x11); A.w(TALLW); A.b(0x19)            # ld de,TALLW / add hl,de
    A.b(0x7E); A.b(0xEA); A.w(W)                # ld a,(hl) / ld (W),a
    A.b(0x26, 0x00, 0x69, 0x29, 0x29, 0x29, 0x29)   # hl = 16 * index
    A.b(0x11); A.w(TALLD); A.b(0x19)
    A.b(0x7D, 0xEA); A.w(GPL); A.b(0x7C, 0xEA); A.w(GPH)
    A.b(0xFA); A.w(PX); A.b(0xFE, LINE_PX); A.abs(0xD2, "advance")      # off the right edge: nothing to draw
    A.b(0x47)                                   # ld b,a
    A.b(0xE6, 0x07, 0xEA); A.w(S)               # shift = px & 7
    A.b(0x78, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0xEA); A.w(T)     # first tile column
    A.b(0xFA, 0x27, 0xCF, 0xE6, 0x01); A.jr(JRZ, "l0")
    A.b(0x3E, 0x01, 0xEA); A.w(TR); A.b(0x3E, 0x05, 0xEA); A.w(YIN); A.jr(JR, "go")   # 2nd line starts at pixel row 13
    A.label("l0")
    A.b(0xFA, 0x67, 0xCF, 0xB7); A.jr(JRZ, "l00")            # sign mode (FB): the single line starts at pixel row 8
    A.b(0x3E, 0x01, 0xEA); A.w(TR); A.b(0xAF, 0xEA); A.w(YIN); A.jr(JR, "go")
    A.label("l00")
    A.b(0xAF, 0xEA); A.w(TR); A.b(0xEA); A.w(YIN)
    A.label("go")
    A.b(0x3E, CELL_ROWS, 0xEA); A.w(RC)
    A.label("rowlp")
    A.b(0xFA); A.w(GPL); A.b(0x6F, 0xFA); A.w(GPH); A.b(0x67)
    A.b(0x56, 0x23)                             # ld d,(hl) / inc hl
    A.b(0x7D, 0xEA); A.w(GPL); A.b(0x7C, 0xEA); A.w(GPH)
    A.b(0x1E, 0x00)                             # ld e,0
    A.b(0xFA); A.w(S); A.b(0xB7); A.jr(JRZ, "shd")
    A.b(0x4F)
    A.label("shlp")
    A.b(0xCB, 0x3A, 0xCB, 0x1B, 0x0D); A.jr(JRNZ, "shlp")   # srl d / rr e / dec c
    A.label("shd")
    A.b(0x7A, 0xEA); A.w(MH)
    A.b(0x7B, 0xEA); A.w(ML)
    A.b(0xFA); A.w(MH); A.b(0xB7); A.jr(JRZ, "nohi")
    A.b(0xFA); A.w(T); A.b(0x47)
    A.b(0xFA); A.w(MH)
    A.abs(CALL, "ink")
    A.label("nohi")
    A.b(0xFA); A.w(ML); A.b(0xB7); A.jr(JRZ, "nolo")
    A.b(0xFA); A.w(T); A.b(0x3C, 0xFE, NCOLS); A.jr(JRNC, "nolo")
    A.b(0x47)
    A.b(0xFA); A.w(ML)
    A.abs(CALL, "ink")
    A.label("nolo")
    A.b(0xFA); A.w(YIN); A.b(0x3C, 0xFE, 8); A.jr(JRNZ, "ys")
    A.b(0xFA); A.w(TR); A.b(0x3C, 0xEA); A.w(TR); A.b(0xAF)
    A.label("ys")
    A.b(0xEA); A.w(YIN)
    A.b(0xFA); A.w(RC); A.b(0x3D, 0xEA); A.w(RC)
    A.abs(0xC2, "rowlp")                        # jp nz
    A.label("advance")
    A.b(0xFA); A.w(PX); A.b(0x21); A.w(W); A.b(0x86, 0xEA); A.w(PX); A.b(0xC9)
    # ---------------------------------------------------------------- ink(a = mask, b = tile column)
    A.label("ink")
    A.b(0xEA); A.w(MASK)
    A.b(0x78, 0xEA); A.w(COL)
    A.b(0xFA); A.w(TR); A.b(0x57, 0x78, 0x14)   # ld d,a / ld a,b / inc d
    A.label("ilp")
    A.b(0x15); A.jr(JRZ, "idone")
    A.b(0xC6, NCOLS); A.jr(JR, "ilp")
    A.label("idone")
    A.b(0xEA); A.w(N)                           # n = TR * NCOLS + column
    A.b(0xE6, 0x07, 0x47, 0x3E, 0x01, 0x04)
    A.label("fl1")
    A.b(0x05); A.jr(JRZ, "fl2")
    A.b(0x87); A.jr(JR, "fl1")
    A.label("fl2")
    A.b(0xEA); A.w(MSK)
    A.b(0xFA); A.w(N); A.b(0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0x5F, 0x16, 0x00)
    A.b(0x21); A.w(FLAGS); A.b(0x19)
    A.b(0xFA); A.w(MSK); A.b(0xA6); A.jr(JRNZ, "known")
    A.b(0xFA); A.w(MSK); A.b(0xB6, 0x77)
    A.abs(CALL, "inittile")
    A.label("known")
    A.b(0xFA); A.w(N); A.b(0x5F, 0x16, 0x00, 0x21); A.w(TIDS); A.b(0x19, 0x7E)
    A.b(0x26, 0x00, 0x6F, 0x29, 0x29, 0x29, 0x29)
    A.b(0x11, 0x00, 0x90, 0x19)
    A.b(0xFA); A.w(YIN); A.b(0x87, 0x3C, 0x5F, 0x16, 0x00, 0x19)
    A.b(0xFA); A.w(TR); A.b(0xFE, 0x02); A.jr(JRNC, "ink1")
    A.b(0xCD, 0xE2, 0x07)
    A.b(0x4F, 0xFA); A.w(MASK); A.b(0x2F, 0xA1)
    A.b(0xCD, 0xCD, 0x07)
    A.b(0xC9)
    A.label("ink1")                              # bottom border row: tiles live in VRAM bank 1
    A.b(0xF3, 0x3E, 0x01, 0xE0, 0x4F)           # di / VBK = 1
    A.abs(CALL, "waitv")
    A.b(0x7E, 0x4F, 0xFA); A.w(MASK); A.b(0x2F, 0xA1, 0x4F)   # c = (hl) & ~mask
    A.abs(CALL, "waitv")
    A.b(0x71, 0xAF, 0xE0, 0x4F, 0xFB, 0xC9)
    # ---------------------------------------------------------------- VRAM helpers
    A.label("waitv")
    A.b(0xF0, 0x41, 0xE6, 0x03, 0xC8, 0xFE, 0x01, 0xC8); A.jr(JR, "waitv")
    A.label("wb1")                               # (hl) = a in bank 1
    A.b(0x4F, 0xF3, 0x3E, 0x01, 0xE0, 0x4F)
    A.abs(CALL, "waitv")
    A.b(0x71, 0xAF, 0xE0, 0x4F, 0xFB, 0xC9)
    A.label("wcell")                             # map (hl) = b, attribute (hl) = c
    A.b(0xF3)
    A.abs(CALL, "waitv")
    A.b(0x70, 0x3E, 0x01, 0xE0, 0x4F)
    A.abs(CALL, "waitv")
    A.b(0x71, 0xAF, 0xE0, 0x4F, 0xFB, 0xC9)
    A.label("wput")                              # tile byte: bank 1 for the bottom row
    A.b(0xF5, 0xFA); A.w(TR); A.b(0xFE, 0x02); A.jr(JRNC, "wp1")
    A.b(0xF1, 0xC3, 0xCD, 0x07)                 # pop af / jp 07CD
    A.label("wp1")
    A.b(0xF1)
    A.abs(JP, "wb1")
    # ---------------------------------------------------------------- inittile: blank tile + map cell
    A.label("inittile")
    A.b(0xFA); A.w(N); A.b(0x5F, 0x16, 0x00, 0x21); A.w(TIDS); A.b(0x19, 0x7E)
    A.b(0xEA); A.w(ID)
    A.b(0x26, 0x00, 0x6F, 0x29, 0x29, 0x29, 0x29)
    A.b(0x11, 0x00, 0x90, 0x19)
    A.b(0x1E, 0x00)
    A.label("itl")
    A.b(0x7B, 0xFE, 0x06, 0x3E, 0x00); A.jr(JRNZ, "p0")      # row 6 of the bottom tile row is the box border
    A.b(0xFA); A.w(TR); A.b(0xFE, 0x03, 0x3E, 0x00); A.jr(JRNZ, "p0")
    A.b(0x3E, 0xFF)
    A.label("p0")
    A.abs(CALL, "wput")
    A.b(0x23, 0x3E, 0xFF)
    A.abs(CALL, "wput")
    A.b(0x23, 0x1C, 0x7B, 0xFE, 0x08); A.jr(JRNZ, "itl")
    A.b(0xFA); A.w(TR); A.b(0xCB, 0x37, 0x87, 0x5F, 0x16, 0x00)    # swap / add a,a : TR * 32
    A.b(0xFA); A.w(COL); A.b(0x83, 0x5F)
    A.b(0x21, 0x21, 0x9C, 0x19)                 # ld hl,9C21 / add hl,de
    A.b(0xFA); A.w(TR); A.b(0xFE, 0x02); A.jr(JRNC, "m3")
    A.b(0xFA); A.w(ID); A.b(0xCD, 0xCD, 0x07, 0xC9)
    A.label("m3")
    A.b(0xFA); A.w(ID); A.b(0x47, 0x0E, 0x08)    # ld b,id / ld c,08 (bank 1 tile)
    A.abs(JP, "wcell")
    # ---------------------------------------------------------------- frame
    A.label("frow")                              # hl = map address, de = table (20 ids, then 20 attributes)
    A.b(0x3E, 20, 0xEA); A.w(RC)
    A.label("fr1")
    A.b(0x1A, 0x47, 0xD5, 0x7B, 0xC6, 20, 0x5F, 0x1A, 0x4F, 0xD1)    # b = id / c = attribute
    A.abs(CALL, "wcell")
    A.b(0x23, 0x13)
    A.b(0xFA); A.w(RC); A.b(0x3D, 0xEA); A.w(RC); A.jr(JRNZ, "fr1")
    A.b(0xC9)
    A.label("frame_tall")                        # window map: row 3 = plain interior, row 4 = bottom border
    A.b(0x21, 0x80, 0x9C, 0x11); A.w(TF + 40)
    A.abs(CALL, "frow")
    A.b(0x21, 0x60, 0x9C, 0x11); A.w(TF)
    A.abs(CALL, "frow")
    A.b(0x3E, 0x01, 0xEA); A.w(FRAMEF)
    A.b(0xC9)
    A.label("frame_short")                       # back to the engine's own 4 row frame (row 3 = border)
    A.b(0x21, 0x60, 0x9C, 0x11); A.w(TF + 40)
    A.abs(CALL, "frow")
    A.b(0xAF, 0xEA); A.w(FRAMEF)
    A.b(0xC9)
    # ---------------------------------------------------------------- recipe viewer: big tile cache (up to 224 tiles)
    # Replaces the engine's cache search at 4159 (bc = key: glyph index or strip code, de = map address).  On the recipe /
    # pause screens (CF7A == 2, tile base 20) EVERY character goes through the big cache: the engine's cache and this one
    # use the same tile ids, so mixing them overwrote tiles that were still on screen.  Slots 0..95 are tile ids 20..7F of
    # VRAM bank 0 (like the engine's own cache), slots 96..223 are ids 00..7F of VRAM bank 1 (map attribute 08).
    A.label("cache_sel")
    A.b(0xFA, 0x7A, 0xCF, 0xFE, 0x02); A.jr(JRNZ, "eng")     # ld a,(CF7A) / cp 2
    A.b(0xFA, 0x7B, 0xCF, 0xFE, 0x20); A.jr(JRZ, "vc_char")  # ld a,(CF7B) / cp 20
    A.label("eng")
    A.b(0xD5, 0x21, 0x63, 0xCE)                  # push de / ld hl,CE63   (the instructions the hook overwrote)
    A.abs(JP, "engine_cache")
    A.label("vc_char")
    A.b(0xD5)                                    # push de : map address
    A.b(0x21); A.w(VC); A.b(0x1E, 0x00)          # ld hl,VC / ld e,0
    A.label("vcs")
    A.b(0x2A, 0xB8, 0x2A)                        # ld a,(hl+) / cp b / ld a,(hl+)
    A.jr(JRNZ, "vcn")
    A.b(0xB9); A.jr(JRZ, "vcf")                  # cp c / jr z,found
    A.label("vcn")
    A.b(0x1C, 0x7B, 0xFE, NSLOT); A.jr(JRNZ, "vcs")
    A.b(0x21); A.w(VC); A.b(0x1E, 0x00)          # not cached: first empty slot
    A.label("vca")
    A.b(0x2A, 0xB6); A.jr(JRZ, "vcnew")          # ld a,(hl+) / or (hl)
    A.b(0x23, 0x1C, 0x7B, 0xFE, NSLOT); A.jr(JRNZ, "vca")
    A.b(0x21); A.w(VC + 1); A.b(0x1E, 0x00)      # cache full: reuse slot 0
    A.label("vcnew")
    A.b(0x71, 0x2B, 0x70)                        # ld (hl),c / dec hl / ld (hl),b : remember the key
    A.b(0x7B, 0xEA); A.w(VCT)                    # ld a,e / ld (VCT),a
    A.b(0xFE, 96); A.jr(JRNC, "vcb1")
    A.b(0xC6, 0x20); A.jr(JR, "vcid")            # bank 0: id = 20 + slot
    A.label("vcb1")
    A.b(0xD6, 96)                                # bank 1: id = slot - 96
    A.label("vcid")
    A.b(0x6F, 0x26, 0x00, 0x29, 0x29, 0x29, 0x29)   # ld l,a / ld h,0 / hl = id * 16
    A.b(0x11, 0x00, 0x90, 0x19)                  # + 9000
    A.b(0x54, 0x5D)                              # ld d,h / ld e,l
    A.b(0xFA); A.w(VCT); A.b(0xFE, 96); A.jr(JRC, "vcl")
    A.b(0x3E, 0x01, 0xE0, 0x4F)                  # VBK = 1
    A.label("vcl")
    A.b(0xCD, 0x33, 0x1A)                        # call 1A33 : load the strip (bc = key) into the tile at de
    A.b(0xAF, 0xE0, 0x4F)                        # VBK = 0
    A.b(0xFA); A.w(VCT); A.b(0x5F)               # ld a,(VCT) / ld e,a
    A.label("vcf")                               # e = slot, the map address is on the stack
    A.b(0x7B, 0xD1)                              # ld a,e / pop de : map address
    A.b(0x62, 0x6B)                              # ld h,d / ld l,e
    A.b(0xFE, 96); A.jr(JRNC, "vcm1")
    A.b(0xC6, 0x20, 0x47, 0x0E, 0x00); A.jr(JR, "vcw")    # ld b,id / ld c,attr 00
    A.label("vcm1")
    A.b(0xD6, 96, 0x47, 0x0E, 0x08)              # ld b,slot-96 / ld c,attr 08
    A.label("vcw")
    A.abs(JP, "wcell")
    A.label("vc_clear")                          # called instead of "ld hl,CE63" by the engine's cache clear routines
    A.b(0x21); A.w(VC); A.b(0x01); A.w(NSLOT * 2)
    A.label("vcz")
    A.b(0xAF, 0x22, 0x0B, 0x78, 0xB1); A.jr(JRNZ, "vcz")
    A.b(0x21, 0x63, 0xCE, 0xC9)                  # ld hl,CE63 / ret
    A.labels["orig"] = HOOK + 3
    A.labels["pairgo"] = 0x4125
    A.labels["engine_cache"] = CACHE_HOOK + 4
    # ------------------------------------------------------------ pair glyph builder
    # called (through the bank-0 stub) instead of 0E1D when bc = (L, T) with L in 03..7F:
    # glyph = glyph(IDTAB[L-3]) with glyph(IDTAB[T]) shifted right by width(first) pixels.
    A.label("pairload")
    A.b(0x26, 0x00, 0x69, 0x29)                  # ld h,0 / ld l,c / add hl,hl
    A.b(0x11); A.w(IDTAB); A.b(0x19)
    A.b(0x2A, 0x5F, 0x56, 0xD5)                  # ld a,(hl+) / ld e,a / ld d,(hl) / push de   (slot of 2nd)
    A.b(0x78, 0xFE, 0xA0); A.jr(JRC, "pla")      # lead A0..BF: letter id = lead - 0x23, else lead - 3
    A.b(0xD6, 0x20)
    A.label("pla")
    A.b(0xD6, 0x03, 0x6F, 0x26, 0x00, 0x29)
    A.b(0x11); A.w(IDTAB); A.b(0x19)
    A.b(0x2A, 0x4F, 0x46, 0xC5)                  # bc = slot of 1st, push bc
    A.b(0x21); A.w(TABLE_ADDR); A.b(0x09, 0x7E, 0xF5)   # a = width(first), push af
    A.b(0x03)                                    # inc bc  (glyph number + 1)
    A.b(0xCD, 0x1D, 0x0E)                        # call 0E1D : first glyph -> CA63
    A.b(0x21); A.w(0xCA63 + 15); A.b(0x16, 0x04)
    A.label("pl1")                               # push ink of the first glyph, rows 6/7, 4/5, 2/3, 0/1
    A.b(0x7E, 0x2F, 0x4F, 0x2B, 0x2B, 0x7E, 0x2F, 0x47, 0x2B, 0x2B, 0xC5, 0x15)
    A.jr(JRNZ, "pl1")
    A.b(0xF8, 0x0C, 0x2A, 0x4F, 0x46, 0x03)      # ld hl,sp+12 ... bc = slot of 2nd + 1
    A.b(0xCD, 0x1D, 0x0E)                        # call 0E1D : second glyph -> CA63
    A.b(0xF8, 0x09, 0x5E)                        # ld hl,sp+9 / ld e,(hl)  : width of the first glyph
    A.b(0x21); A.w(0xCA63 + 1)
    A.label("pl2")
    A.b(0xC1)                                    # pop bc : ink rows (even, odd) of the first glyph
    A.abs(CALL, "mix")
    A.b(0x41)                                    # ld b,c
    A.abs(CALL, "mix")
    A.b(0x7D, 0xFE, 0x74); A.jr(JRNZ, "pl2")
    A.b(0xE8, 0x06, 0xC9)                        # add sp,6 / ret
    A.label("mix")                               # hl -> hi plane byte of 2nd glyph row, b = ink of 1st
    A.b(0x7E, 0x2F, 0x53, 0x14)                  # ld a,(hl) / cpl / ld d,e / inc d
    A.label("m1")
    A.b(0x15); A.jr(JRZ, "m2")
    A.b(0xCB, 0x3F); A.jr(JR, "m1")
    A.label("m2")
    A.b(0xB0, 0x2F, 0x22, 0x23, 0xC9)            # or b / cpl / ld (hl+),a / inc hl / ret
    return A


def build_patch(strip_end=0x03):
    A = routine(strip_end)
    code = A.done()
    return code, A.labels


LYC_STUB_TOP = 0x3FA0
LYC_STUB = 0x3FF0         # bank 0: window split line = 0x67 (tall box) while the page uses the tall font, else 0x6F


def frame_tables():
    r3_ids = [0x52] + [0x53] * 18 + [0x52]
    r3_att = [0x00] * 19 + [0x20]
    r4_ids = [0x50] + [0x51] * 18 + [0x50]
    r4_att = [0x40] * 19 + [0x60]
    return bytes(r3_ids + r3_att + r4_ids + r4_att)


def install(rom, widths, ids=None, tall_w=None, tall_d=None, tile_bank=57, tiles=0):
    """Write the routines, hooks and tables into `rom` (bytearray).
    widths: {glyph slot: pixels}; ids: {mini letter id (0..255): glyph slot} for packed pairs;
    tall_w / tall_d: width (256 B) and glyph data (256 x 16 B) of the tall dialogue font; tiles: number of strips in the tile table."""
    code, labels = build_patch(0x03 + (tiles + 255) // 256)
    assert CODE_ADDR + len(code) <= TABLE_ADDR, len(code)
    assert all(x == 0xFF for x in rom[CODE_ADDR:TALLD + 256 * 16]), "bank 1 free area is not empty"
    rom[CODE_ADDR:CODE_ADDR + len(code)] = code
    rom[TABLE_ADDR:TABLE_ADDR + 512] = bytes([WIDTH_DEFAULT]) * 512
    for slot, w in widths.items():
        rom[TABLE_ADDR + slot] = w
    for i, slot in (ids or {}).items():
        rom[IDTAB + 2 * i] = slot & 0xFF
        rom[IDTAB + 2 * i + 1] = slot >> 8
    rom[TALLW:TALLW + 256] = tall_w or bytes(256)
    rom[TALLD:TALLD + 256 * 16] = tall_d or bytes(256 * 16)
    odd = [0x60 + t for t in range(16)] + [EXTRA, EXTRA + 1]
    even = [0x70 + t for t in range(16)] + [EXTRA + 2, EXTRA + 3]
    tids = (odd + even) * 2              # rows 1, 2: VRAM bank 0 / rows 3, 4: the same ids in VRAM bank 1
    assert len(tids) == 4 * NCOLS and TIDS + len(tids) <= TF
    assert 4 * NCOLS <= 8 * (CF_END - FLAGS)
    rom[TIDS:TIDS + len(tids)] = bytes(tids)
    ft = frame_tables()
    rom[TF:TF + len(ft)] = ft
    entry = labels["entry"]
    assert bytes(rom[HOOK:HOOK + 3]) == bytes([0x78, 0xFE, 0x81]), "unexpected bytes at the hook"
    rom[HOOK:HOOK + 3] = bytes([0xC3, entry & 0xFF, entry >> 8])
    sel = labels["cache_sel"]
    assert bytes(rom[CACHE_HOOK:CACHE_HOOK + 4]) == bytes([0xD5, 0x21, 0x63, 0xCE]), "unexpected bytes at 4159"
    rom[CACHE_HOOK:CACHE_HOOK + 3] = bytes([0xC3, sel & 0xFF, sel >> 8])
    # bank 0 stub + patched call in the glyph copy routine 1A33
    pl = labels["pairload"]
    assert all(x == 0xFF for x in rom[STUB:STUB + 16]), "bank 0 stub area is not empty"
    # bank 0: glyph loader hook.  b < 3: the engine's own font glyph (0E1D); b >= 3: 8x8 strip from the tile table
    assert all(x == 0xFF for x in rom[TILELOAD:TILELOAD + 64]), "bank 0 tile loader area is not empty"
    stub = bytes([0x78, 0xFE, 0x03, 0xDA, 0x1D, 0x0E, 0xC3, TILELOAD & 0xFF, TILELOAD >> 8])
    rom[STUB:STUB + len(stub)] = stub
    body = bytearray([0x78, 0xD6, 0x03, 0x67, 0x69,              # ld a,b / sub 3 / ld h,a / ld l,c   : hl = tile index
                      0x7C, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F,  # srl a x3 : index >> 11
                      0xC6, tile_bank, 0x5F,                     # add a,first bank / ld e,a
                      0x7C, 0xE6, 0x07, 0x67,                    # and 7 : (index & 7FF) high byte
                      0x29, 0x29, 0x29,                          # * 8
                      0x7C, 0xF6, 0x40, 0x67,                    # + 4000
                      0x7B, 0xCD, 0x01, 0x08, 0xF5,              # ld a,e / call 0801 (switch bank) / push af
                      0x11, 0x63, 0xCA, 0x06, 0x08])             # ld de,CA63 / ld b,8
    loop = bytes([0x7E, 0x23, 0x2F, 0x4F, 0xAF, 0x12, 0x13, 0x79, 0x12, 0x13, 0x05])
    body += loop + bytes([0x20, (-(len(loop) + 2)) & 0xFF]) + bytes([0xF1, 0xC3, 0x01, 0x08])
    rom[TILELOAD:TILELOAD + len(body)] = body
    # the engine's cache clear routines also clear the recipe viewer cache
    vcc = labels["vc_clear"]
    for addr in (0x4000, 0x4019, 0x4022):
        assert bytes(rom[addr:addr + 3]) == bytes([0x21, 0x63, 0xCE]), hex(addr)
        rom[addr:addr + 3] = bytes([0xCD, vcc & 0xFF, vcc >> 8])
    assert bytes(rom[0x1A34:0x1A37]) == bytes([0xCD, 0x1D, 0x0E]), "unexpected bytes at 1A34"
    rom[0x1A34:0x1A37] = bytes([0xCD, STUB & 0xFF, STUB >> 8])
    # window split line: 0x6F (4 row box) or 0x67 (5 row box) depending on INIT
    assert all(x == 0xFF for x in rom[LYC_STUB:LYC_STUB + 16])
    lyc = bytes([0xFA, INIT & 0xFF, INIT >> 8, 0xB7, 0x3E, 0x6F, 0x28, 0x02, 0x3E, 0x67, 0xE0, 0x45, 0xC9])
    rom[LYC_STUB:LYC_STUB + len(lyc)] = lyc
    assert bytes(rom[0x39C:0x3A0]) == bytes([0x3E, 0x6F, 0xE0, 0x45]), "unexpected bytes at 039C"
    rom[0x39C:0x3A0] = bytes([0xCD, LYC_STUB & 0xFF, LYC_STUB >> 8, 0x00])
    # same for the box at the top of the screen (shops, ...): split line 0x1F -> 0x27
    assert all(x == 0xFF for x in rom[LYC_STUB_TOP:LYC_STUB_TOP + 16])
    lyc = bytes([0xFA, INIT & 0xFF, INIT >> 8, 0xB7, 0x3E, 0x1F, 0x28, 0x02, 0x3E, 0x27, 0xE0, 0x45, 0xC9])
    rom[LYC_STUB_TOP:LYC_STUB_TOP + len(lyc)] = lyc
    assert bytes(rom[0x36F:0x373]) == bytes([0x3E, 0x1F, 0xE0, 0x45]), "unexpected bytes at 036F"
    rom[0x36F:0x373] = bytes([0xCD, LYC_STUB_TOP & 0xFF, LYC_STUB_TOP >> 8, 0x00])
    # the Yes/No cursor arrow is drawn one tile row lower (second line = tile row 3 of the window map)
    for addr in (0x13AC, 0x13E6):
        assert rom[addr - 1] == 0xC6 and rom[addr] == 0x20, hex(addr)
        rom[addr] = 0x21
    # the second option's cursor arrow moves from cell 5 to cell 6 (option 1 may be 8 px wider)
    for addr in (0x13C4, 0x13FE):
        assert rom[addr - 1] == 0xC6 and rom[addr] == 0x05, hex(addr)
        rom[addr] = 0x06
