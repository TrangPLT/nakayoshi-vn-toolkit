"""Test helper: build the ROM from the sheet and make dialogue VICTIM... show the (moved) text of rows TARGET...
   python tools/hijack.py out.gbc Q0001=D0177 Q0004=D0381 ..."""
import sys; sys.path.insert(0, '.')
from cakeya import cli, build, sheet, segments
path, rom = cli.find_rom(None)
rows = cli.load_rows(cli.DEF_SHEET)
new, stats, errors = build.apply_translation(rom, rows)
new = bytearray(new)
segs = {s["id"]: s for s in segments.collect(bytes(rom))}
for arg in sys.argv[2:]:
    tgt, vic = arg.split("=")
    if tgt not in build.PLACED:
        print("target not moved:", tgt); continue
    bank, addr = build.PLACED[tgt]
    a = segs[vic]["start"] - 1
    new[a:a + 4] = bytes([0xE1, bank, addr & 255, addr >> 8])
    print(vic, "->", tgt, hex(bank), hex(addr))
open(sys.argv[1], "wb").write(new)
