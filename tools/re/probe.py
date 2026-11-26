"""Does another game of the series use the same engine?  Looks for this game's routines and data in another ROM.

    python tools/re/probe.py NEW.gbc                  (compares with rom/cakeya.gbc, the unmodified Japanese game 1)
    python tools/re/probe.py NEW.gbc REFERENCE.gbc

Routine signatures are the first instructions of each routine with every 16 bit operand ignored, so routines that moved (and
call other moved routines / use other variables) are still found.  FOUND means "probably the same routine": verify it in a
disassembly (python tools/gbdis.py NEW.gbc START END) before changing any constant.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gbdis import dis

BANK = 0x4000

# (file offset in game 1, signature length in bytes, name, where the constant is used in cakeya/)
ROUTINES = [
    (0x0728, 18, "far call through a bank", "-"),
    (0x07CD, 20, "write one byte to VRAM", "vwf.py"),
    (0x0801, 18, "switch ROM bank", "vwf.py"),
    (0x08D7, 14, "(helper before LCD off)", "-"),
    (0x095C, 40, "move all objects", "-"),
    (0x0A2D, 40, "draw one object into OAM", "-"),
    (0x0D9B, 48, "unpack tiles (raw / run length)", "menus.unpack / pack"),
    (0x0E1D, 40, "load one font glyph", "vwf.py TILELOAD"),
    (0x0EA1, 40, "read a graphics resource record", "menus.record"),
    (0x0ED8, 24, "load a graphics resource", "tools/re/trace.lua"),
    (0x11A3, 40, "run a script (entry A)", "docs"),
    (0x117B, 18, "map address from row / column", "vwf.py"),
    (0x1241, 36, "script VM main loop", "scan.py / segments.py"),
    (0x19CD, 20, "recipe ownership flag", "tools/*.lua"),
    (0x1A33, 22, "copy a glyph into a tile", "vwf.py (1A34)"),
    (0x1B3A, 40, "draw a number", "menus.day_number"),
    (0x4103, 30, "glyph lookup + draw character", "vwf.py HOOK, rom.CODE_TABLE"),
    (0x4125, 30, "draw character at the cursor", "vwf.py"),
    (0x414A, 40, "glyph cache", "vwf.py CACHE_HOOK (4159)"),
    (0x4000, 24, "clear text state", "vwf.py clear hooks"),
]


def signature(rom, start, length):
    """[byte or None], following instruction boundaries."""
    sig, i = [], start
    while len(sig) < length:
        _, n = dis(rom, i)
        if n == 3:
            sig += [rom[i], None, None]
        else:
            sig += list(rom[i:i + n])
        i += n
    return sig


def find(rom, sig):
    first = sig[0]
    out = []
    i = rom.find(bytes([first]))
    while 0 <= i <= len(rom) - len(sig):
        if all(s is None or rom[i + k] == s for k, s in enumerate(sig)):
            out.append(i)
        i = rom.find(bytes([first]), i + 1)
    return out


def addr(off):
    return "%02X:%04X" % (off // BANK, off if off < BANK else BANK + off % BANK)


def main(new_path, ref_path):
    new, ref = open(new_path, "rb").read(), open(ref_path, "rb").read()
    print("file     :", new_path)
    print("title    :", new[0x134:0x143].split(b"\0")[0].decode("ascii", "replace"), " CGB flag %02X  cartridge %02X  size %d KB" %
          (new[0x143], new[0x147], len(new) // 1024))
    print("sha1     :", hashlib.sha1(new).hexdigest())
    empty = [b for b in range(len(new) // BANK) if set(new[b * BANK:(b + 1) * BANK]) <= {0xFF}]
    print("empty banks (all FF): %d %s" % (len(empty), empty))

    print("\nroutines (game 1 -> this ROM)")
    found = 0
    for off, length, name, user in ROUTINES:
        hits = find(new, signature(ref, off, length))
        found += bool(hits)
        where = ", ".join(addr(h) + (" (same)" if h == off else "") for h in hits[:4]) or "NOT FOUND"
        print("  %-8s %-34s %-34s %s" % (addr(off), name, where, user))
    print("  %d of %d found" % (found, len(ROUTINES)))

    print("\ndata")
    table = ref[0x458C:0x458C + 64]                      # start of the (lead, trail) -> glyph code table
    hits = [i for i in range(len(new)) if new.startswith(table, i)]
    print("  glyph code table (rom.CODE_TABLE)  :", ", ".join("%05X" % h for h in hits) or "NOT FOUND")
    glyphs = ref[0x78002:0x78002 + 160]                  # first ten glyphs of the font
    hits = [i for i in range(len(new)) if new.startswith(glyphs, i)]
    print("  font, glyph 0 (rom.FONT_BASE)      :", ", ".join("%05X" % h for h in hits) or "NOT FOUND")

    # banks full of Japanese text: candidates for rom.SCRIPT_BANKS
    score = []
    for b in range(len(new) // BANK):
        data = new[b * BANK:(b + 1) * BANK]
        i = runs = 0
        while i < len(data) - 1:
            n = 0
            while i + 1 < len(data) and data[i] in (0x82, 0x83) and 0x40 <= data[i + 1] <= 0xF1:
                i += 2
                n += 1
            if n >= 6:
                runs += 1
            i += 1
        if runs >= 5:
            score.append((b, runs))
    print("  banks with Japanese text (bank: runs of 6+ kana):", ", ".join("%d: %d" % s for s in score))
    print("  (game 1 script banks are 10-13 and 18-23)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "rom/cakeya.gbc")
