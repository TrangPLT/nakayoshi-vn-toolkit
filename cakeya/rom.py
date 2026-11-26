"""ROM helpers: Shift-JIS script scanning for Oishii Cake-ya-san (GBC, Japan)."""
import hashlib, os

BANK = 0x4000
ROM_SHA1 = "f98c3209fe712e5696648d946bd63fbca16b0ed3"
ROM_SIZE = 0x100000
SCRIPT_BANKS = [10, 11, 12, 13, 18, 19, 20, 21, 22, 23]   # banks that hold event scripts / text
FONT_BASE = 0x78002          # glyph #0 (16 bytes per glyph, 512 glyphs)
CODE_TABLE = 0x458C          # 512 x (lead, trail) -> glyph index, bank 1
NGLYPHS = 512
C_NL, C_WAIT, C_OPEN, C_CLOSE = 0xC2, 0xC3, 0xC5, 0xC6
OP_CALL, OP_RET, OP_NOP, OP_END = 0xE1, 0xE2, 0xC0, 0xFF


def load_rom(path):
    d = bytearray(open(path, "rb").read())
    return d


def sha1(data):
    return hashlib.sha1(bytes(data)).hexdigest()


def valid_lead(b):
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEA


def is_pair(rom, i, hi):
    return i + 1 < hi and valid_lead(rom[i]) and 0x40 <= rom[i + 1] <= 0xFC and rom[i + 1] != 0x7F


def parse_tokens(rom, i, hi):
    """Parse text tokens from i: 2-byte chars, C2 (newline), C3 (wait). Returns end offset."""
    n = 0
    j = i
    while j < hi:
        if is_pair(rom, j, hi):
            j += 2
            n += 1
        elif rom[j] in (C_NL, C_WAIT) and n:
            j += 1
        else:
            break
    return j, n


def cpu_addr(off):
    return 0x4000 + (off & 0x3FFF)
