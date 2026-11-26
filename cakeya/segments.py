"""Locate and classify every translatable string in the ROM."""
import re
from .rom import *
from .scan import scan_bank

# entry modes
TRAMP = "TRAMP"   # script dialogue: text can grow, redirected through a CALL (E1) to free space
RELOC = "RELOC"   # data block addressed by a [bank][lo][hi] pointer: moved, pointer(s) rewritten
FIXED = "FIXED"   # must fit in the original number of cells


def decode_tokens(rom, a, b):
    """Shift-JIS pairs + C2/C3 -> sheet text.  C2 -> newline, C3 -> {W}."""
    out = []
    i = a
    while i < b:
        c = rom[i]
        if c == C_NL:
            out.append("\n")
            i += 1
        elif c == C_WAIT:
            out.append("{W}")
            i += 1
        else:
            pair = bytes(rom[i:i + 2])
            try:
                out.append(pair.decode("cp932"))
            except UnicodeDecodeError:
                out.append("{%02X%02X}" % (pair[0], pair[1]))
            i += 2
    return "".join(out)


def find_refs(rom, bank, start):
    """3-byte [bank][lo][hi] references to `start` in bank 7 (the pointer tables)."""
    cpu = cpu_addr(start)
    pat = bytes([bank, cpu & 255, cpu >> 8])
    lo, hi = 7 * BANK, 8 * BANK
    return [lo + m.start() for m in re.finditer(re.escape(pat), bytes(rom[lo:hi]))]


def classify(rom, seg):
    prev, nxt = seg["prev"], seg["next"]
    start, end = seg["start"], seg["end"]
    # trailing control tokens
    t = end
    while t > start and rom[t - 1] in (C_NL, C_WAIT):
        t -= 1
    seg["text_end"] = t
    seg["tail"] = bytes(rom[t:end])
    seg["body_cells"] = (t - start) // 2
    if prev == C_OPEN:
        seg["mode"] = TRAMP
        seg["kind"] = "DLG"
        tail = seg["tail"]
        if nxt in (0xE0, 0xDF) and tail == bytes([C_NL]):
            seg["kind"] = "CHOICE"
        if nxt == 0xFF and seg["nchars"] > 100:
            seg["kind"] = "PAGE"
        return True
    if prev == 0xFB:
        seg["mode"] = FIXED
        seg["kind"] = "SIGN"
        return True
    if prev in (0x00, 0x01, 0x02):
        seg["mode"] = FIXED
        seg["kind"] = "INGR" if prev == 0x01 else "NOTE"
        if seg["nchars"] < 2:
            return False
        return True
    if prev == 0xFF:
        refs = find_refs(rom, seg["bank"], start)
        if refs and nxt == 0xFF:
            seg["mode"] = RELOC
            seg["refs"] = refs
            seg["kind"] = "STEPS" if seg["nchars"] > 60 else "MENU"
        else:
            seg["mode"] = FIXED
            seg["kind"] = "MENU"
        return True
    if prev in (0xC2, 0xC4):
        seg["mode"] = FIXED
        seg["kind"] = "DEBUG"
        return True
    return False


# found among the debug menu strings, but shown to the player: "saved!" and "don't save"
PLAYER_MENU = ("X0009", "X0010")


# The ingredient lists: one block of FF-terminated rows per recipe, each reached through one pointer in bank 7.
# A list can therefore be moved as a whole, which lets every ingredient row use the full width of the screen.
INGR_PTR, INGR_STRIDE, N_RECIPES = 0x1ECE1, 333, 10
INGR_CELLS = 17


def ingredient_blocks(rom):
    """[(pointer offset, block start, block end)]; end includes the four FF bytes after the last row."""
    out = []
    for k in range(N_RECIPES):
        p = INGR_PTR + INGR_STRIDE * k
        bank, lo, hi = rom[p:p + 3]
        a = i = bank * BANK + (hi << 8 | lo) - 0x4000
        while rom[i] != 0xFF:
            i = rom.index(0xFF, i) + 1
        assert all(x == 0xFF for x in rom[i:i + 4]), "unexpected end of an ingredient list"
        out.append((p, a, i + 4))
    return out


def collect(rom):
    segs = []
    for b in SCRIPT_BANKS:
        for s in scan_bank(rom, b):
            if s["nchars"] < 1:
                continue
            if not classify(rom, s):
                continue
            segs.append(s)
    segs.sort(key=lambda s: s["start"])
    prefix = {"DLG": "D", "CHOICE": "Q", "PAGE": "R", "SIGN": "S", "INGR": "I", "NOTE": "N", "MENU": "M", "STEPS": "R", "DEBUG": "X"}
    blocks = ingredient_blocks(rom)
    counters = {}
    for s in segs:
        p = prefix[s["kind"]]
        counters[p] = counters.get(p, 0) + 1
        s["id"] = "%s%04d" % (p, counters[p])
        s["jp"] = decode_tokens(rom, s["start"], s["text_end"])
        s["addr"] = "%02X:%04X" % (s["bank"], cpu_addr(s["start"]))
        if s["id"] in PLAYER_MENU:
            s["kind"] = "MENU"      # the ID keeps its old prefix so that existing sheets stay valid
        if s["kind"] == "STEPS":
            # ingredient rows the viewer lists above these steps (tool rows, header 02 00, are not listed)
            k = (s["refs"][0] - INGR_PTR - 3) // INGR_STRIDE
            i, shown = blocks[k][1], 0
            while rom[i] != 0xFF:
                shown += rom[i] != 2
                i = rom.index(0xFF, i) + 1
            s["shown_rows"] = shown
        s["block"] = next((k for k, (_, a, z) in enumerate(blocks) if a <= s["start"] < z), None)
    return segs
