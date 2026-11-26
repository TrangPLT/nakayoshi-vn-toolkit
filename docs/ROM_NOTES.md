# ROM notes – Oishii Cake-ya-san (GBC, J)

* Header: title `COCK CAKE`, MBC5+RAM+BATTERY (0x1B), 1 MB (64 banks), SHA-1 f98c3209fe712e5696648d946bd63fbca16b0ed3.
* **Text engine** (bank 0): script VM, current script pointer `CF24`, bank `CF2B`, call stack `CF2F` (3 bytes/entry).
  Main loop `1241`: byte `< C0` = 2-byte character (lead, trail) drawn through `4103` (bank 1); `>= C0` = opcode via the
  table at `194C` (`op - C0`, 2-byte handler addresses).
  * `C0/C1/C7` NOP (1 byte), `C2` newline (auto-scroll after 2 lines), `C3` wait for A/B, `C4` reset text, `C5` open
    window, `C6` close window, `FB` sign-text mode, `FF` end of script.
  * `E1 bank lo hi` = CALL, `E2` = RET, `DC bank lo hi` = JUMP, `DD flag bank lo hi` = conditional jump.
  * `D2/D3/DF/E0/DE/F5 xx` = 2 bytes, `D8/E3/D6/E7/F2 …` = 3 bytes, `CC/D4/DD/E8…` = 5, `E4/E9/F9/FA` = 6.
* **Glyph lookup** (`4103`): searches 512 (lead, trail) pairs at `01:458C` (ROM `0x458C`); the index is the glyph number.
  Glyph `n` = 16 bytes at ROM `0x78002 + 16n`: plane0 = 0, plane1 = NOT ink (8×8, one cell per character).
  Index 0..255 symbols / digits / latin (fullwidth), 256-338 hiragana, 352-437 katakana, 448-489 kanji. 197 slots
  hold the "space" code (`8140`) and are free. A 96-tile cache (`CE63`) holds the glyphs currently on screen.
* **Yes/No cursor**: arrow tile = code `00 71`; first option is drawn at cell 1, second at cell 6 (hard-coded `+5` in
  `139F/13D9`), so the choice line layout is `⇒A` + spaces + `B` with `B` starting at cell 6.
* **Text banks**: 10-13 and 18-23 (event scripts, signs, recipe tables); bank 7 holds `[bank][lo][hi]` pointer
  tables for recipe data (`0x1ECE4…`). Recipe pages are `FF`-terminated blocks of lines separated by `C2`.
* Empty (all `FF`) banks used for relocated text: 2, 9, 24-29, 51, 55, 57-62.
* Several screens are tile graphics, not text (title, pause menu, day counter).

## Variable width patch (cakeya/vwf.py)
* Tile ids `60-7F` (VRAM `9600-97FF`) are the only free text tiles in the dialogue window (the engine's own cache is
  limited to 32 glyphs for the same reason; ids `80+` and the map at `9800` follow), so proportional lines are 16 tiles
  (128 px) wide: slot = (row & 1) * 16 + column.  *(superseded, see "Tall font" below)*
* Pen state in WRAM `CF10..CF21` (inside the `CE63..CF22` region cleared on every page clear): `CF10` pen x,
  `CF11` last row, `CF12..19` ink bits of the current tile, `CF1A..21` spill into the next tile.
* New code `01:4D10..`, width table `01:5000` (512 bytes, default 8).

## Packed pairs (two mini letters per cell)
* Code `(L, T)` with `L` in `03..7F`: letter 1 = `IDTAB[L-3]`, letter 2 = `IDTAB[T]` (u16 glyph slots, table at `01:5200`).
  The 4103 hook jumps into the original routine at `4125` with `de = (L,T)`, so the engine's 96-tile cache keys on the
  pair. When the cache misses, `1A33` calls its glyph loader; that call (`1A34`) now goes to a stub at `00:3FE0`
  which sends pair keys (`bc >= 0x300`) to `pairload` in bank 1 and everything else to `0E1D`.
* `pairload` loads glyph 1 and glyph 2 with `0E1D` and ORs glyph 2 shifted right by `width(glyph 1)` into glyph 1.
* The recipe viewer is `CF7A = 2`, tile base `CF7B = 0x20` (tile ids 20..7F, 96 tiles, deduplicated by key).
* Recipe ownership flags live at `CF7E + id/8` (`19CC`); `tools/force.lua` can jump the CPU to a routine.

## Tall font and 5 row dialogue box (cakeya/vntall.py + vwf.py)
* Glyphs are 13 pixel rows (16 bytes each, table at `01:5700`, widths `01:5500`, tile id table `01:5600`, frame table
  `01:5680`).  Code `85 nn` = glyph `nn`, `87 nn` = pen to pixel `nn`.  Line 1 starts at pixel row 0 of the text area,
  line 2 at row 13; marks are stacked (hat on the letter, tone mark above the hat).
* The dialogue box is the window layer split by a STAT/LYC interrupt (`03:0383..`): the box starts at line `LYC+1`.
  `LYC` is now loaded by a stub (`00:3FF0`, called from `039C`): `0x6F` (4 row box, engine default) or `0x67` (5 row box)
  when `INIT` (`CEE8`, cleared with every page) is set, i.e. when the page uses the tall font.
* The engine draws a 4 row frame (window map `9C00`, rows 0..3, bottom border on row 3) at every window open.  At the first tall
  glyph of a page `frame_tall` rewrites row 3 as plain interior and row 4 as the bottom border (`FRAMEF` = `DC00`
  remembers this); at the first ordinary glyph of a later page `frame_short` puts the border back on row 3.
* The window frame is 20 columns (border on columns 0 and 19), so the inside is 18 columns.  Text tile rows are window
  map rows 1..4, **columns 1..18 = 144 px** (`NCOLS = 18`, 72 tiles; `build.LINE_PX` is taken from `vwf.LINE_PX`):

  | text columns | row 1 (bank 0) | row 2 (bank 0) | row 3 (bank 1) | row 4 (bank 1) |
  |---|---|---|---|---|
  | 0..15 | `60-6F` | `70-7F` | `60-6F` | `70-7F` |
  | 16, 17 | `54, 55` | `56, 57` | `54, 55` | `56, 57` |

  Rows 3, 4 use map attribute `08`; row 4 is the tile row with the bottom border at pixel row 6.  The mapping is the
  table at `01:5600`.  Bank 1 accesses use `di`... `ei` helpers (`wb1`, `wcell`, `ink1`) so interrupts never see
  `VBK = 1`.  (Older variants: 16 columns / 128 px without the extra ids; 14 columns in `work/vwf_v3_14col.py`.)
* Choice lines are unchanged: arrows at text tiles 0 and 6, option 2 starts at pixel 56, so it may now be 88 px wide.
  Signs are centred in 144 px, which is the middle of the screen.
* Why `54-57` are free where a text box opens:
  * Bank 0: graphics record `0C` (the frame tiles, `07:4000 + 21 * 12`) loads 16 tiles at `9500`: ids `50-53` are the
    frame, `54-5F` are blank.  Field tile sets stop at id `4F` in both banks.
  * Static scan of all resource maps: every map that shows `54-57` of a bank also shows ids `60-7F` of that bank (or
    belongs to such a screen, record `9B` beside `93`): sweets list, results, title and other full screen pictures.
    The mini-games show them too (not from a record map).
  * Measured with `tools/tileuse.lua`: on the original ROM no visible cell showed `54-57` while a text box was open
    over the field, and the game wrote those tiles only with the box closed (boot excepted).  On the patched ROM
    (new game, town walk, menus, recipe viewer, mini-games, sweets list, results) no screen showed one of these tiles
    after the dialogue text had last written it ("stale-refs=0").  Not covered: the ending / staff credits.
* The Yes/No cursor arrow (`013AC`, `013E6`) is drawn one tile row lower (`+0x21` instead of `+0x20`).
* Tiles are drawn by read-modify-write of plane 1 in VRAM (`07E2` read, `07CD` write): ink = both planes 0, blank = plane 1 set.
  The "tile created" bitmap lives at `CEF9..CF01` (72 bits; the old 64 bit place `CEE0..CEE7` ends at `INIT` and is
  now unused); page flag `CEE8`, temporaries `CEE9..CEF7`, recipe cache slot `CEF8`, pen `CF10, CF11`.

## Recipe screen: pre-rendered strips + big tile cache (cakeya/vncell.py, vwf.py "vc_*")
* The recipe viewer (`CF7A = 2`) draws one tile per script cell (2 bytes) through the glyph hook at `01:4103`.  Text for the recipe screen is
  now rendered pixel by pixel at build time and cut into 8x8 strips; a cell is `(3 + idx >> 8, idx & 255)` where `idx` is the strip's index in
  the **tile table** (1bpp, 8 bytes per strip, spare banks from `first_bank` upwards, 2048 strips per bank).  A fully blank cell stays `81 40`.
* `00:3B00` (`TILELOAD`, patched in through the stub at `00:3FE0`) switches to the table bank and builds the 16 byte game tile (plane 0 = 0,
  plane 1 = NOT ink) in `CA63` for any key with lead byte >= 3.
* `vc_char` (bank 1) replaces the engine's 96 entry cache for `CF7A = 2`: 224 slots, table at `DA00` (2 bytes per key, cleared whenever the
  engine clears `CE63..`, see the three patched `ld hl,CE63` at `01:4000/4019/4022`).  Slots 0-95 = VRAM bank 0 tile ids `20-7F`, slots 96-223 =
  VRAM bank 1 ids `00-7F` (map attribute `08`; the viewer never selects bank 1 tiles itself).  `DA00-DBBF` was never written in boot / kitchen /
  recipe viewer tests (see `tools/wramtouch.lua`).  In the dialogue window (`CF7A = 0`) the same strips go through the engine's 32 entry cache.
* The cache switch is at `01:4159` (the engine's cache search, `cache_sel`): with `CF7A = 2` and `CF7B = 20` (recipe viewer, pause menu,
  save prompt) **every** character, Japanese glyphs included, goes through the big cache.  The two caches share tile ids `20-7F`, so using
  both on one screen overwrites tiles that are still visible.  Strips outside those screens use the engine's own cache.
* Only lead bytes `03 .. 03 + ceil(tiles / 256) - 1` are strips.  The original data contains other unknown codes (e.g. `66 5F 43 52`
  between the two save prompt options) which the game skips without drawing; the hook must leave them alone.
* Ingredient lists: ten blocks of `FF`-terminated rows (`16:4000-4F09`, four extra `FF` after the last row), one per recipe, each
  reached only through the first pointer of the recipe's record (`07` bank, `0x1ECE1 + 333 * n`).  The pause menu reads the
  same lists.  The build moves translated lists to free space so that every `INGR` / `NOTE` row can be 17 cells wide (the
  original rows are 3-17 cells).  The sponge list at `16:7197` has no pointer (apparently unused) and keeps its row sizes.
* The recipe viewer shows the steps in pages of 15 rows (the listed ingredient rows and one spacer fill the top of the first).  Every
  line, the last one included, must end with `C2`; when only the empty line behind the final `C2` is left for a new page, which
  would show blank, the build drops the last gap between steps.
* Recipe font capitals with marks are only as tall as lower case letters (8 rows leave no room), so avoid all-caps words
  such as `BƯỚC` in recipe text; write `Bước`.  `Đ` and plain capitals are full height.
* `X0009` (`12:726C`, "saved") and `X0010` (`16:737A`, "don't save") look like debug strings but are shown to the player.  Leading
  ideographic spaces of a fixed row are kept as blank cells (room for the menu cursor); blank lines may be left out of the sheet.

## Menu pictures (cakeya/menus.py; lettering in cakeya/menuart.py, applied by the build)
* Graphics resources: bank `07:4000`, 21 bytes per record (flags, tile destination, x, y, w, h, mask, then `[bank][lo][hi]` of tiles, map,
  attributes, palettes), loaded by `00:0ED8` (record number in A).  Tiles are raw or run length packed (`00:0D9B`); maps are raw.
  `python tools/gfxres.py out.png 09 60` renders records.
* Title options: record `09`, 6 x 6 tiles, stream tiles 304-339 (`9300`, shown) and 340-375 (`9540`, source of the dot fade-in at `01:4C83`).
  The character art starts right beside the block, so it cannot be widened.  Cursor positions: four `(x, y)` pairs at `00:2748`.
* Pause menu: record `60`.  The box is widened to column 11 (text 6 tiles; tiles 89, 8B, 8D, 93 are the new ones: the recipe viewer reuses
  other tiles of this record).  Cursor x: `06:77FF`.  The item list must stop one cell earlier (`00:3026`, `00:30DC`, `00:3102`), so a name
  in that list can be at most 72 px.
* Day counter: number drawn by `00:2F95`; the stub at `00:3FB0` puts it in column 16 (one or two digits) after the word.
* `python tools/menutest.py out.gbc` applies the whole layout with the original Japanese pixels, to test it without new artwork.
* Sweets list: record `93` (names, 14 x 22 cells at column 3; tiles in the stream of record `90`; last two rows = `?????`).
  `menus.sweets_list` widens it to 16 cells at column 2 (only when the art has a `sweets` picture; `tools/menutest.py` tests
  it with the Japanese pixels).  Locked sweets are overwritten by code at `00:2502` (destination, bank, source, width).
  The side arrows are sprite frames at `05:61E6` (x offsets); they move 4 px out, to screen x 9 and 139.  Keep name ink
  within screen x 19-136 so that the moving arrows do not cover it.  Number of unlocked sweets: `CFE5`.
* Other picture labels (`cakeya/labels.py`, lettering `cakeya/labelart.py`, game 1 artwork kept on `main`): sweets and results titles (map cells 4-15,
  rows 0-2 of records `90` / `98`), activity names (record `9B`; stars come from the map table `31:6BF4`), weighing names
  (table `10:53E4`, 2 x 12 cells per name) and the "current" label (record `20`), pop-ups (sprite tiles `C0-FD` of VRAM
  bank 1, repeated in the streams of records `22 25 2D 35 49 51 55`; frames `06:4000`), recipe badge (sprite tiles in
  records `60` / `68`; one frame per line at `04:4251` and `04:4094`; the recipe book shows only the second line).
* Second set (`cakeya/labels2.py`, lettering `cakeya/labelart2.py`, also
  game 1 artwork kept on `main`): mini-game labels in background records `24 28 2C 30
  38 3C 48` (cells the code writes digits into are "holes"), printer messages (sprite tiles of records `61` / `69`),
  the original Game Boy screen (record `04`).  The oven instruction (records `50` / `51`) and decoration names (records
  `4C-4F`, new table at `11:5D80`) are in `cakeya/labels.py`.  `labels.apply` (pop-ups) must run before the decorations.
* Larger lettering needed moved screen elements and the code that draws on them (`cakeya/layouts.py`: chilling, bowl and
  frying bars, cookie cutting).  The cookie shape icons became 24 x 16 with their own tiles in VRAM bank 1 and stubs at
  `10:7ED0`; the shapes drawn on the dough are unchanged.
* Picture data goes into the unused ends of banks `20-3F` first, then into the empty banks.
* Title logo: record `08` (20 x 10 cells = screen lines 0-79, palettes `3F:4080`, VRAM bank 0; the series line comes from the bank 1 tiles
  of record `09`).  `menus.logo(rom, fs, picture)` takes a 160 x 80 RGB picture, re-encodes only the cells that differ into free tile
  places (4 colours per cell from one of the 8 palettes) and is applied when `menuart.art()` returns a `logo` entry.
  `tools/logo.py extract|check|test|selftest` produces the work pictures and test ROMs.  Three candle flame sprites sit on the drawn cake
  at about x 47-65, y 47-63 (their positions are set by the game).

