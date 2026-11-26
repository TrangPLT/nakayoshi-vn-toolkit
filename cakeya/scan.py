"""Find text regions inside script banks (kana Shift-JIS pairs + C2/C3 control bytes)."""
from .rom import *

def pair_ok(rom, i, hi):
    return i + 1 < hi and 0x81 <= rom[i] <= 0x83 and 0x40 <= rom[i + 1] <= 0xFC and rom[i + 1] != 0x7F


def scan_bank(rom, bank):
    lo = bank * BANK
    hi = lo + BANK
    out = []
    i = lo
    while i < hi - 1:
        if pair_ok(rom, i, hi):
            s = i
            # a leading "xx C5": xx is a parameter, C5 the open-window opcode
            prev = rom[s - 1] if s > lo else 0
            n = 0
            j = s
            while j < hi:
                if pair_ok(rom, j, hi):
                    j += 2
                    n += 1
                elif rom[j] in (C_NL, C_WAIT) and n:
                    j += 1
                else:
                    break
            out.append(dict(start=s, end=j, nchars=n, prev=prev, next=rom[j] if j < len(rom) else 0, bank=bank))
            i = j
        else:
            i += 1
    return out
