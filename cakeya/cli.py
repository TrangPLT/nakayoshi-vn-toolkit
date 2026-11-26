"""Command line: python -m cakeya <extract|check|build|apply|fontsheet> ..."""
import argparse, glob, os, sys, time
from .rom import *
from . import sheet, segments, build, patchfile, vnfont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_ROM = os.path.join(ROOT, "rom", "cakeya.gbc")
DEF_SHEET = os.path.join(ROOT, "translation", "script_vi.xlsx")
OUT_DIR = os.path.join(ROOT, "build")


def find_rom(path=None):
    cands = [path] if path else [DEF_ROM] + sorted(glob.glob(os.path.join(ROOT, "rom", "*.gb*"))) + \
        sorted(glob.glob(os.path.join(ROOT, "*.gb*")))
    for c in cands:
        if c and os.path.exists(c):
            data = load_rom(c)
            if len(data) == ROM_SIZE and sha1(data) == ROM_SHA1:
                return c, data
    for c in cands:
        if c and os.path.exists(c):
            data = load_rom(c)
            if len(data) == ROM_SIZE:
                print("WARNING: %s is not the expected Japanese dump (sha1 %s)" % (c, sha1(data)))
                return c, data
    sys.exit("Original ROM not found. Put 'Nakayoshi Cooking Series 1 - Oishii Cake-ya-san (Japan).gbc' into the rom/ folder "
             "(expected sha1 %s)." % ROM_SHA1)


def cell_cap(s):
    if s["kind"] in ("INGR", "NOTE") and s["block"] is not None:
        return segments.INGR_CELLS
    if s["mode"] == segments.FIXED:
        return max(len(l) for l in s["jp"].split("\n"))
    if s["kind"] in ("DLG", "CHOICE"):
        return build.LINE_PX
    return build.LINE_W


def note_for(s):
    k = s["kind"]
    if k == "CHOICE":
        return "Last line: 'Option 1 | Option 2' (option 1 max %d px, option 2 max %d px). Question: %d px per line." % (
            build.CHOICE_A_PX, build.LINE_PX - build.CHOICE_B_X, build.LINE_PX)
    if k == "SIGN":
        return "Sign: one line, centred automatically, same font as dialogue, max %d px (about 28 letters)." % build.LINE_PX
    if k == "INGR":
        return "Recipe row: 'Name | amount' (right aligned), about 30 letters; row space is %d px (a longer row uses a smaller font)." % (cell_cap(s) * 8)
    if k == "STEPS":
        return "Recipe page: free text, auto-wrapped like normal text (about 32 letters per line, no indent). Keep step numbers ('1. ...')."
    if k == "MENU":
        return "Recipe title: one line, about 20 letters (longer titles use a smaller font)." if s["mode"] == segments.RELOC else "Menu entry: keep length ≤ %d cells." % cell_cap(s)
    if k == "DEBUG":
        return "Hidden debug menu - safe to leave Japanese."
    if k == "NOTE":
        return "Recipe header line, max %d cells." % cell_cap(s)
    return ("Dialogue page. Proportional font: %d px per line (about 28 letters), 2 lines per page; extra pages are added "
            "automatically (blank line = force new page)." % build.LINE_PX)


def cmd_extract(a):
    _, rom = find_rom(a.rom)
    segs = segments.collect(rom)
    old = {}
    if os.path.exists(a.out) and not a.fresh:
        for r in sheet.read_table(a.out):
            if r.get("Vietnamese"):
                old[r["ID"]] = r["Vietnamese"]
    rows = [sheet.COLUMNS]
    for s in segs:
        rows.append([s["id"], s["kind"], s["mode"], s["addr"], s["end"] - s["start"], s["body_cells"], cell_cap(s),
                     s["jp"], old.get(s["id"], ""), note_for(s)])
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    sheet.write_table(a.out, rows)
    base = os.path.splitext(a.out)[0]
    if a.out.lower().endswith(".xlsx"):
        sheet.write_csv(base + ".csv", rows)
    from . import guide
    with open(os.path.join(os.path.dirname(a.out), "INSTRUCTIONS.txt"), "w", encoding="utf-8") as f:
        for topic, text in guide.ROWS[1:]:
            f.write("== %s ==\n%s\n\n" % (topic, text))
    print("wrote %s (%d rows, %d translated kept)" % (a.out, len(segs), len(old)))


def load_rows(path):
    rows = {}
    for r in sheet.read_table(path):
        if r.get("ID"):
            rows[r["ID"].strip()] = r.get("Vietnamese", "")
    return rows


def cmd_build(a, check_only=False):
    path, rom = find_rom(a.rom)
    sheet_path = a.sheet
    if not os.path.exists(sheet_path):
        alt = os.path.splitext(sheet_path)[0] + (".csv" if sheet_path.endswith(".xlsx") else ".xlsx")
        if os.path.exists(alt):
            sheet_path = alt
        else:
            sys.exit("Spreadsheet not found: %s  (run extract first)" % a.sheet)
    rows = load_rows(sheet_path)
    n = sum(1 for v in rows.values() if v and v.strip())
    print("ROM   : %s" % path)
    print("Sheet : %s (%d/%d rows translated)" % (sheet_path, n, len(rows)))
    new, stats, errors = build.apply_translation(rom, rows)
    for sid, msg in errors:
        print("  %s %-7s %s" % ("~" if msg.startswith("WARNING") else "!", sid, msg))
    errors = [e for e in errors if not e[1].startswith("WARNING")]
    print("Result:", ", ".join("%s=%s" % kv for kv in sorted(stats.items())))
    if errors:
        print("%d row(s) have problems and were left in Japanese." % len(errors))
        if a.strict:
            sys.exit(1)
    if check_only:
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "Oishii_Cake-ya-san_VI.gbc")
    open(out, "wb").write(new)
    ips = os.path.join(OUT_DIR, "Oishii_Cake-ya-san_VI.ips")
    patchfile.make_ips(bytes(rom), bytes(new), ips)
    patchfile.verify_ips(bytes(rom), bytes(new), ips)
    bpsf = os.path.join(OUT_DIR, "Oishii_Cake-ya-san_VI.bps")
    from . import bps
    p = bps.make(bytes(rom), bytes(new))
    assert bps.apply(bytes(rom), p) == bytes(new)
    open(bpsf, "wb").write(p)
    print("ROM    -> %s" % out)
    print("Patch  -> %s  and  %s (both verified against the original ROM)" % (ips, bpsf))
    print("Free ROM left for text: %d bytes" % stats.get("free bytes left", 0))


def cmd_apply(a):
    rom = load_rom(a.rom)
    new = patchfile.apply_ips(bytes(rom), a.patch)
    out = a.out or os.path.splitext(a.rom)[0] + "_VI.gbc"
    open(out, "wb").write(new)
    print("wrote", out)


def cmd_fontsheet(a):
    from PIL import Image
    chars = vnfont.VI_CHARSET + vnfont.BASIC_CHARSET
    cols = 32
    rows = (len(chars) + cols - 1) // cols
    im = Image.new("L", (cols * 9, rows * 9), 150)
    for i, c in enumerate(chars):
        g = vnfont.render(c)
        for y in range(8):
            for x in range(8):
                im.putpixel(((i % cols) * 9 + x, (i // cols) * 9 + y), 0 if g[y] & (0x80 >> x) else 235)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(a.out)
    print("wrote", a.out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="cakeya")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="dump every translatable string to the spreadsheet")
    e.add_argument("--rom")
    e.add_argument("--out", default=DEF_SHEET)
    e.add_argument("--fresh", action="store_true", help="do not keep existing Vietnamese text")
    e.set_defaults(fn=cmd_extract)
    for name in ("build", "check"):
        b = sub.add_parser(name, help="build the patched ROM + IPS patch" if name == "build" else "validate the sheet only")
        b.add_argument("--rom")
        b.add_argument("--sheet", default=DEF_SHEET)
        b.add_argument("--strict", action="store_true", help="exit with error if any row has a problem")
        b.set_defaults(fn=(lambda a: cmd_build(a)) if name == "build" else (lambda a: cmd_build(a, True)))
    ap = sub.add_parser("apply", help="apply an IPS patch to a ROM")
    ap.add_argument("rom")
    ap.add_argument("patch")
    ap.add_argument("--out")
    ap.set_defaults(fn=cmd_apply)
    f = sub.add_parser("fontsheet")
    f.add_argument("--out", default="font_preview.png")
    f.set_defaults(fn=cmd_fontsheet)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
