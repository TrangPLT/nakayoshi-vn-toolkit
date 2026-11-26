# Series playbook: translating another "Nakayoshi Cooking Series" game

How to reuse this toolkit on another game of the series, based on game 1 (*Oishii Cake-ya-san*, GBC, J).

> **Not verified:** only game 1 has been examined.  That the other games share its engine is a guess until
> `tools/re/probe.py` says so.  Every address below is a **game 1** address.

Related documents: [ROM_NOTES.md](ROM_NOTES.md) (engine details and addresses), [../README.md](../README.md) (translator's
workflow), `translation/GLOSSARY.md` (names and terms; reuse it so the series stays consistent).

---

## 1. What game 1 turned out to be

| Topic | Finding |
|---|---|
| Cartridge | GBC only, MBC5 + RAM + battery, 1 MB, 64 banks, 16 completely empty banks |
| Script | Event-script VM in bank 0 (`00:1241`).  Byte `< C0` = 2-byte character, `>= C0` = opcode (`C2` newline, `C3` wait, `C5/C6` window, `E1/E2` call/return, `FB` sign mode, `FF` end) |
| Encoding | Shift-JIS pairs mapped to glyphs by a 512-entry table (`01:458C`); font at `0x78002`, 16 bytes per glyph |
| Text banks | 10-13 and 18-23; bank 7 holds `[bank][lo][hi]` pointer tables (recipes: 333 bytes per recipe from `0x1ECE1`) |
| Screens | Dialogue / signs (window layer, `CF7A = 0`); recipe viewer, pause list and save prompt (one tile per character, `CF7A = 2`) |
| Pictures | Resource table at `07:4000` (21 bytes per record), tiles raw or run length packed, tile maps raw |
| Not text | Title logo and options, pause box, day counter, score screen, sweets header, print badge, printer errors |

## 2. Solution used (and what to keep)

| Part | Files | Idea |
|---|---|---|
| Extract / sheet | `scan.py`, `segments.py`, `sheet.py`, `guide.py`, `cli.py` | Every string becomes a row with a stable ID, a type and its rules |
| Insert | `build.py` | `TRAMP`: long dialogue moves to empty banks behind a script `CALL`; `RELOC`: data moved, pointer rewritten; `FIXED`: same cell count |
| Dialogue font | `vntall.py`, `vwf.py` | 13-row proportional font with stacked marks, 5-row box, 18 columns (144 px) |
| Recipe text | `vncell.py`, `vwf.py` | Lines drawn pixel by pixel at build time, cut into 8x8 strips, stored once; 224-tile cache on the console |
| Ingredient lists | `segments.py`, `build.place_blocks` | Whole list moved so each row can be full width and amounts align |
| Menu pictures | `menus.py` (layout, code patches), `menuart.py` + `logoart.py` (lettering) | New tiles packed in the game's own format; small code patches |
| Other picture labels | `labels.py` (layout, code patches), `labelart.py` (lettering) | Lists, headers, name tables, sprite pop-ups and badges; free tiles are chosen per screen |
| Larger picture labels | `labels2.py`, `layouts.py` (screen rearranging and code patches), `labelart2.py` (lettering) | Mini-game, printer and warning screen labels; moved screen elements to fit taller letters |
| Patches | `patchfile.py`, `bps.py` | `.ips` and `.bps`, verified against the original ROM |

Unused leftovers (do not extend them): the two-letters-per-cell "pair" code (`encoder.pack_text`, `vwf.py` `pairload`,
`IDTAB`).  `vnmini.py` (3 px font) is only a last-resort fallback for rows that do not fit.

## 3. Tools

Python 3.8+ builds the game with no extra packages.  The picture tools need Pillow.  The emulator driver and Mesen are
**not in git** (`tools/skill/`, `tools/mesen/`): copy both folders, or install the `translate-retro-game` plugin (see
`tools/skill.py`) and run `python tools/skill/fetch_emu.py mesen`.

| Tool | Use |
|---|---|
| `python -m cakeya extract / check / build / apply / fontsheet` | The normal workflow |
| `tools/re/probe.py NEW.gbc` | Which game 1 routines and data exist in another ROM |
| `tools/re/trace.lua` | Emulator probes: characters drawn, resources loaded, who writes VRAM / RAM, memory dumps |
| `tools/skill/emu.py` | Headless run: route file in, screenshots and log out |
| `tools/gbdis.py ROM START END` | Disassembler (hex file offsets) |
| `tools/bankview.py ROM FIRST COUNT OUT.png` | Banks as 2bpp tiles (finds uncompressed graphics) |
| `tools/gfxres.py OUT.png IDX…` | Render single picture resources (one tile stream, no record chain) |
| `tools/screens.py OUT.png IDX… / --all / --tiles` | Render whole screens as the loader builds them, with grid; tile streams for sprite and code-placed lettering |
| `tools/artkit.py SPEC.json export / preview / freeze` | Drawing kit: originals, previews on real screenshots (with screen simulation), approved art without original pixels |
| `tools/menutest.py OUT.gbc` | Menu layout patches with the original pixels (`--layout`: oven and decorations too) |
| `tools/tileuse.lua` | Which screens show or rewrite chosen background tiles (used before taking tiles for the wider text box) |
| `tools/logo.py extract / check / test / selftest` | Title logo work pictures and test ROMs |
| `tools/hijack.py`, `tools/mktest.py` | Make a chosen scene show chosen rows / test text |
| `tools/wramtouch.lua`, `scribble.lua`, `winlog.lua`, `cursor.lua` | Check that RAM / tiles are free, window and cursor behaviour |

`tools/force.lua`, `ownall.lua` and `pickrecipe.lua` write through `emu.memType.gbMemory`.  Reads through that type returned
0 for work RAM, and `ownall.lua` never unlocked the recipe list: do not trust them without checking.  Use `gbWorkRam`
(offset = address - `0xC000`).

Emulator examples:

```bash
python tools/skill/emu.py build/GAME.gbc --out OUT --route tools/routes/title.txt --shot-every 50 --sheet
python tools/skill/emu.py rom/cakeya.gbc --out OUT --route tools/routes/pause_save.txt --sav SAVE.srm \
       --script tools/re/trace.lua --var 'MODE="res"'
```

Routes in `tools/routes/` (`FRAMES BUTTONS` per line) are timed for game 1: `title`, `walk` (long random walk),
`recipe_scroll` and `pause_save`.  The last three need a battery save (`--sav`); ask the player for an `.srm` from late
in the game.  Record new routes for each game.

---

## 4. Procedure for a new game

Finish each step's check before starting the next one.

### Step 0 – Set up the project
With the `nakayoshi-series-translation` skill (source in `skills/`, installed by its `install.py`):

```bash
python ~/.claude/skills/nakayoshi-series-translation/scripts/new_game.py DEST --rom NEW.gbc --reference GAME1.gbc --emulator-from GAME1_PROJECT
```

It copies the toolkit and documents, puts the ROM at `rom/cakeya.gbc` (the name the tools expect), keeps game 1's artwork
only as examples in `docs/examples/` (so the build leaves the new game's pictures alone), copies the emulator and runs the
probe.  It does not copy translation sheets, builds or ROMs from game 1.  The constants in `cakeya/` still describe game 1.

### Step 1 – Probe the engine
```bash
python tools/re/probe.py NEW.gbc path/to/game1.gbc
```
| Result | Meaning |
|---|---|
| All routines `(same)`, table and font found | Same engine build: mostly constants and data tables to change |
| Found but moved | Same engine: every address in section 5 must be translated |
| Core routines (`4103`, `1241`, `1A33`, `0D9B`) not found | Do the reverse engineering again; the Python side (sheet, fonts, packing) is still reusable |

Confirm each hit with `gbdis.py`.  `FOUND` is a hint, not proof.  Note the empty banks: they are the translation's space.

### Step 2 – Get the text out
1. Set `rom.py`: `ROM_SHA1`, `ROM_SIZE`, `SCRIPT_BANKS` (probe lists banks with Japanese), `FONT_BASE`, `CODE_TABLE`.
2. Set the recipe table constants in `segments.py` (`INGR_PTR`, `INGR_STRIDE`, `N_RECIPES`) and empty `PLAYER_MENU`.
   `ingredient_blocks` runs inside `collect`, so extraction fails until these are right.
3. `python -m cakeya extract --fresh`.
4. Check coverage:
   * read the rows: wrong type or cut-off text means `classify` (it uses the byte before the string) needs adjusting;
   * the scanner only starts strings with lead bytes `81-83`: search separately for strings beginning with kanji;
   * `MODE="chars"` while playing: every logged source address must belong to a row;
   * look at every `DEBUG` row: two of game 1's were real player text ("saved", "don't save").  Add such IDs to
     `PLAYER_MENU` instead of changing `classify`, which would renumber IDs and break the sheet.

### Step 3 – Translate
Model: Gemini 4 Hydrogen, medium effort only (section 6), through the skill's translator agent; then its reviewer agent
(Gemini 4 Neon, medium).
Update `guide.py` (instructions tab) and `cli.note_for` (per-row notes).  Fix names in the glossary first.  Work in the
`.xlsx`; keep the `.csv` identical.

### Step 4 – Dialogue engine (`vwf.py`)
1. Move every hook, free-space and RAM address in section 5.  `install` checks the original bytes at most patch points, so a
   wrong address normally stops the build; that is not proof the right ones are right.
2. Prove free memory by measurement: `wramtouch.lua` (RAM), `scribble.lua` (fill tile ids and look for damage), `winlog.lua`
   (window layout and split line).
3. Check: first dialogue, two-line and multi-page text, Yes/No with the cursor on both options, signs, a box at the top of
   the screen.

### Step 5 – Recipe, pause list and save screens
Check these in game, with screenshots:
* every character drawn in that mode goes through **one** tile cache (two caches sharing tile ids corrupted text);
* the table of strips must not contain bytes the engine treats specially: second byte `FF` is skipped on purpose;
* only the lead bytes the strip table really uses may be intercepted: the original data holds other unknown codes that
  must stay invisible;
* the viewer's page size (15 rows here): a lone final newline produced a blank page;
* every recipe, first page **and** scrolled to the end.  To open recipe `k` through the first menu slot:

```python
rom = bytearray(open("build/GAME.gbc", "rb").read()); a = 0x1ECE1          # recipe table of game 1
rom[a:a + 333] = rom[a + 333 * k:a + 333 * (k + 1)]
open("swap.gbc", "wb").write(rom)
```

### Step 6 – Picture menus
Drawing the lettering and logo (items 8 and 9): Gemini 4 Hydrogen, medium effort only.  Finding resources and patching
code: the coding agent (Claude Sonnet 5.5, medium).
1. **Find out what is a picture:** `MODE="chars"` logs nothing on that screen.
2. **Find the resource:** `screens.py --all` shows every screen and `--all --tiles` every tile stream (add `--tall` for
   sprite lettering); `MODE="res"` gives the record numbers of a scene.  Game 1: title `08`/`09`,
   pause `60`/`61`.
3. **Map tiles to the screen:** `MODE="dump"`, then compare `vram.bin` tile maps and tile data with the unpacked stream
   (`menus.unpack`).
4. **Measure the room:** neighbouring character art, shared tiles, palettes (4 colours per 8x8 cell), cursor sprites.
5. **Find the code around it** with `MODE="vram"` and `MODE="watch"`: cursor positions, animations, number drawing, lists
   that draw into the same cells.
6. **A new tile id is only free if no screen that shares the data uses it.**  Check the pause menu *and* the recipe viewer
   *and* the save window.
7. **Test the layout with the original pixels** (as `menutest.py` does) before drawing anything.
8. Write a spec for `artkit.py` (start from `tools/examples/artkit_game1.json`), export the originals for the drawing
   model, and let it work against `preview --lcd`.  Show the previews, get approval, then `freeze` the art (or put menu
   lettering into `menuart.py`).
9. Logo: `logo.py extract`, draw (game 1's lettering is hand-made bitmaps in `logoart.py`), `logo.py check`, preview,
   approve, add the `logo` entry.  Mind sprites placed over the picture (candle flames in game 1).

### Step 7 – QA and release
`python -m cakeya check` (no `!` rows) → `build` → play: new game intro, continue, walking and signs, shops (Yes/No),
recipes, pause and save, title options, score and sweets screens, printer, credits.  Release only the `.ips` / `.bps`,
never the ROM.

---

## 5. Constants to review (game 1 values)

| File | Constants |
|---|---|
| `rom.py` | `ROM_SHA1`, `ROM_SIZE`, `SCRIPT_BANKS`, `FONT_BASE 78002`, `CODE_TABLE 458C`, opcode values |
| `segments.py` | `classify` rules, `find_refs` (bank 7), `INGR_PTR 1ECE1`, `INGR_STRIDE 333`, `N_RECIPES 10`, `INGR_CELLS 17`, `PLAYER_MENU` |
| `build.py` | `LINE_PX` (= `vwf.LINE_PX`, 144), `CHOICE_A_PX 40`, `CHOICE_B_X 56`, `VIEW_PAGE 15`, `RECIPE_LINE_PX`, `MENU_PX`, reusable glyph slot ranges in `apply_translation` |
| `vncell.py` | `TABLE_BANK_LAST 62` (strip table banks), `BLANK` cell |
| `vwf.py` hooks | `01:4103` glyph, `01:4159` cache, `00:1A34` loader call, `01:4000/4019/4022` cache clears, `00:039C/036F` window split, `13AC/13E6/13C4/13FE` Yes/No cursor |
| `vwf.py` free space | code and tables in `01:4D10-66FF`; bank 0 `3B00`, `3FA0`, `3FE0`, `3FF0` |
| `vwf.py` RAM / video | `CEE8-CF01`, `CF10-CF11`, `DA00-DBBF`, `DC00`; variables `CF26/27/65/67/7A/7B`; dialogue tiles `60-7F` and `54-57` in both VRAM banks |
| `menus.py` | record numbers `08/09/60` (nothing checks these), tile ids and map cells, `2748`, `06:77FF`, `2F95`, `3FB0` (stub), `3026/30DC/3102` |
| `labels.py` | every record number, map position, name table, sprite frame and tile number; check that `labelart.py` is game 1 art and do not apply it to another game |
| `labels2.py`, `layouts.py` | every record number, cell rectangle, digit position, code address and free area (`10:7ED0`); `labelart2.py` is game 1 art |
| `menuart.py`, `logoart.py`, `tools/logo.py` | wording, line positions, colours, areas to keep (cake) |
| `cli.py`, `.bat` files, `README.md` | title, file names, output names |
| `tools/re/trace.lua` | `GLYPH`, `RES`, `VWRITE`, `BANKVAR` (all `--var`) and the `CAxx/CFxx` variables it prints |

Bank 0 free space is small and several patches sit in it: before adding code, check the bytes are `FF`.

## 6. Choices already made (reuse unless the owner says otherwise)
* **Translation and image redraw only with Gemini 4 Hydrogen at medium effort** (steps 3 and 6, and any later fix to
  text or artwork).  If a model is unavailable, ask the owner to choose a substitute; never pick one yourself (details
  in the skill's `SKILL.md`).
* Coding (reverse engineering, code, builds, tests): the coding agent, Claude Sonnet 5.5 at medium effort.
* Claude models only from the Claude provider (`claudeAgent`), for every role and substitute.
* Translations and artwork previews are reviewed by Gemini 4 Neon at medium effort (reviewer agent, changes nothing).
* **Never abbreviate or shorten a translation to make it fit.**  Widen the box, move the data or change the font.
* Readability first: tall dialogue font with stacked marks; the same letter shapes on recipe screens; no old 3 px font.
* Recipe steps wrap like normal text, no indent; ingredient amounts aligned to the right edge.
* No all-capital words with accents in the 8 px font (write `Bước`, not `BƯỚC`).
* For artwork: report options and room, **preview before drawing into the ROM**, and wait for approval.

## 7. Open items in game 1
* Still Japanese pictures: the second title logo (record 64), ingredient packet lettering (records D3, D5).
* Not seen in an emulator: the "time up" pop-up, ending and credits lines, printer messages other than error 02.  Nothing
  has been tried on real hardware.
* The decorating games are reached with a test copy of the ROM: byte `17CE` = `2C`, `2D` or `2E` starts one in place of
  the egg game.
* Mini-games can be reached in the emulator by writing 10 to `CFE5` (number of unlocked sweets).
* Recipes were checked by swapping them into the first slot, not by opening each from the menu.
* `DA00-DBBF` / `DC00` were seen untouched only on the tested routes.
