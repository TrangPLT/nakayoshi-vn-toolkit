<img src="assets/icon.svg" width="64" height="64" alt="">

# Oishii Cake-ya-san (GBC) – Vietnamese translation toolkit

Tools to translate **Nakayoshi Cooking Series 1: Oishii Cake-ya-san** (Game Boy Color, Japan, 1 MB) into
**Vietnamese (with full diacritics)**:

> This is an unofficial fan translation toolkit, not affiliated with or endorsed by the game's publisher.  It
> contains no ROM and no copy of the game's full script: bring your own copy of the game, and run step 1 to
> create the translation sheets in `translation/`.  Do not publish ROMs or the extracted script.

| Step | One click | What it does |
|------|-----------|--------------|
| 1 | `Extract_Text.bat` | Dumps **all** game text (2 531 rows) into `translation/script_vi.xlsx` + `.csv` |
| 2 | *(translate)* | Fill the **Vietnamese** column in Excel / Google Sheets |
| 3 | `Check_Sheet.bat` | Lists rows that are too long / use unsupported characters |
| 4 | `Build_Patch.bat` | Repacks the ROM → `build/Oishii_Cake-ya-san_VI.gbc` + `.ips` + `.bps` patch |

Needs only **Python 3.8+** (no extra packages) and the original ROM in `rom/`
(`Nakayoshi Cooking Series 1 - Oishii Cake-ya-san (Japan).gbc`, SHA-1 `f98c3209fe712e5696648d946bd63fbca16b0ed3`;
the file name does not matter). No ROM is distributed here – share the `.ips` / `.bps` patch instead.

Command line equivalents: `python -m cakeya extract | check | build | apply | fontsheet`.

## The spreadsheet

The workbook has an **Instructions** tab (rules and limits per row type; also saved as `translation/INSTRUCTIONS.txt`)
and the **Script** tab with the rows to translate.

`translation/script_vi.xlsx` (or `.csv`, UTF-8; import it into Google Sheets with *File → Import → Upload*, export back
with *File → Download → CSV/XLSX* – the build reads either).

| Column | Meaning |
|--------|---------|
| **ID** | Stable id (`D`ialogue, `Q` choice, `S`ign, `I`ngredient, `R` recipe steps, `M`enu, `N`ote, `X` debug). **Never edit** |
| Type / Mode | How the row is inserted (see below) |
| Address | `bank:address` in the ROM |
| Bytes / Cells / Max/line | Size of the original text, and the width limit in cells |
| **Japanese** | Original text (`↵` inside the cell = line break) |
| **Vietnamese** | **Your translation** – leave empty to keep the Japanese |
| Notes | Rules for this row type |

Row types and what to write:

* **DLG** – a dialogue box page (2 lines, **proportional font, 144 px per line ≈ 28 letters**). Write natural text; the
  tool **word-wraps** it and adds extra pages automatically when it needs more room. A blank line forces a new page.
  Line breaks (Alt+Enter) are optional.
* **CHOICE** – question, then the **last line must be `Option 1 | Option 2`**
  (option 1 ≤ 40 px ≈ 8 letters, option 2 ≤ 88 px), e.g. `Có chuyện vui gì à?` ⏎ `Có | Không`.
  The cursor position (⇒) of the original is kept automatically.
* **SIGN** – place name on the map sign, one line, centred, same font as the dialogue, max 144 px (about 28 letters).
* **INGR** – recipe ingredient row, `Name | amount` (the amount is right-aligned to the pixel), about 30 letters in total (e.g. 136 px).
* **STEPS** – recipe page: free text, wrapped normally (about 32 letters per line, no indent); a blank line starts a new
  paragraph (one blank row); no size limit.
* **MENU / NOTE** – short menu entries; keep them short.
* **DEBUG** – hidden debug menu, can stay Japanese.

Characters: every Vietnamese letter with tone marks (`ă â ê ô ơ ư đ` and `à á ả ã ạ …`, upper and lower case),
digits and `. , ! ? ' " - : ; ( ) / % & + = * # ~ < > @ … ♥ ♪ ★ ×`. `...` is turned into `…` (one cell).
Dialogue uses a **variable-width font** (narrow letters 2-4 px, space 3 px): about 28 letters per line instead of 18, in a taller 11-pixel font.
Ingredient rows, recipe pages and recipe titles are laid out **pixel by pixel at build time** (`cakeya/vncell.py`): every line is rendered
with the 8 pixel high "recipe font" (`cakeya/vnfont.py`; the same letter shapes as the dialogue font, 4-5 px wide, `i l j t r f` 1-2 px, a space 3 px)
and cut into 8×8 tiles.  The game still draws one tile per cell, so identical tiles are stored once in the **tile table** (spare ROM banks,
about 1500 tiles) and a patched tile cache (224 tiles, VRAM banks 0 and 1) shows them on screen.  The result is true proportional text:
about 32 letters per line, steps wrap normally, and ingredient amounts end exactly at the right edge.  A fixed-size row that does not fit in
the original number of cells with this font (long credits, or an unusually long row; the ingredient lists are moved to free space, so their `INGR` / `NOTE` rows are always 17 cells wide) uses the older 3 px font (`cakeya/vnmini.py`) instead of being abbreviated.
A blank sheet line between two recipe steps becomes one blank 8 px row (`STEP_GAP_ROWS` in `cakeya/build.py`; a text row is always 8 px high).

## How it works (short version)

* The game stores text as 2-byte Shift-JIS-like codes inside an event-script VM (banks 10-13 and 18-23). Each code is
  mapped to a glyph through a 512-entry table in bank 1 (`0x458C`); glyphs live in bank 30 (`0x78002`, 16 bytes each).
* The build generates a compact Vietnamese font (`cakeya/vnfont.py`: letters + combining marks composed with Unicode NFD),
  assigns the glyphs actually needed to unused / no-longer-needed glyph slots, and rewrites the code table.
* Dialogue that fits is written in place. Longer text is moved to empty ROM banks and the original spot becomes a
  script `CALL` (`E1 bank addr`) – so no script pointer has to be changed. Recipe pages / menus are moved and their
  `[bank][addr]` pointers are rewritten. Ingredient rows are fixed-width.
* **Variable-width text engine** (`cakeya/vwf.py`): a small SM83 routine written into free space of bank 1 and hooked
  into the glyph routine at `01:4103`. Translated dialogue uses codes `85/86 nn` (glyph `nn`) and `87 nn` (move pen);
  every glyph has a width in a table at `01:5000`. The routine ORs glyph rows into 8×8 tiles at the right pixel offset
  (18 tiles per row: ids `60-7F` and `54-57`, VRAM banks 0 and 1) and writes the tile map. Japanese text still uses the original path.
* `docs/ROM_NOTES.md` has the reverse-engineering notes; `docs/SERIES_PLAYBOOK.md` explains how to reuse this toolkit for
  another game of the series, and `skills/nakayoshi-series-translation/` packages it as a Claude Code skill
  (`python skills/nakayoshi-series-translation/install.py`).

## Status / known limits

* Verified in an emulator (Mesen): proportional dialogue (in place and moved), multi-page overflow, Yes/No choices with
  cursor, map signs, mixed Japanese/Vietnamese pages, full-ROM build with all rows filled (boots and plays).
* Also verified with a real save: recipe name, ingredient rows (right-aligned amounts) and scrolling recipe steps, and
  map signs, all with the two-letters-per-cell mini font.
* The recipe font is 8 pixel high (text rows are 8 px apart), so tone marks are 2 px high and a hat plus a tone mark are drawn
  side by side.  Restyle the glyphs in `cakeya/vnfont.py` (`B` bitmaps and the mark tables).
* ROM space: moved dialogue uses the 16 empty banks (256 KB). A very verbose translation could fill them; the build
  reports the space left (`Free ROM left`).
* Text **drawn as graphics**: the title logo, title options, pause menu and day counter are redrawn in Vietnamese
  (`cakeya/menuart.py`, `cakeya/logoart.py`), and so are the sweets list, the results screen, the weighing game's
  ingredient names, the mini-game pop-ups and the recipe badge (`cakeya/labelart.py`), the time / count / meter labels
  of the mini-games, the oven instruction, the decoration names, the printer messages, the screen shown on an original
  Game Boy and the small cookie shape icons (`cakeya/labelart2.py`; some screens were rearranged to fit the larger
  letters, see `cakeya/layouts.py`).  The `labelart*.py` lettering is game 1 artwork and is kept on
  `main` only.  Still Japanese pictures: the second title logo and the ingredient packets.
* The font is still compact (5-row letters, 4 px wide); polish glyphs in `cakeya/vnfont.py` (`python -m cakeya fontsheet` renders a preview).
