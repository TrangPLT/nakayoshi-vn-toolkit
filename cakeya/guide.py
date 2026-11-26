"""Text of the "Instructions" tab of the translation spreadsheet."""

ROWS = [
    ["Topic", "What to do / limits"],
    ["Workflow",
     "Fill the 'Vietnamese' column of the 'Script' tab. Leave a cell empty to keep the Japanese text. Never edit the "
     "ID, Type, Mode, Address columns (the build matches rows by ID). Save, then run Check_Sheet.bat (finds problems) "
     "and Build_Patch.bat (makes the ROM + patch)."],
    ["Sharing", "Google Sheets: File > Import this file, translate, then File > Download > .xlsx or .csv and put it in "
                "the translation folder (script_vi.xlsx or script_vi.csv). Both formats are read."],
    ["Line breaks", "Alt+Enter inside a cell = new line (Google Sheets: Ctrl+Enter). In dialogue you normally do NOT "
                    "need them: the tool wraps the text and adds pages by itself."],
    ["Characters",
     "All Vietnamese letters with tone marks (upper and lower case), digits and  . , ! ? ' \" - : ; ( ) / % & + = * # ~ "
     "< > @ … – — × ♥ ♪ ★.  '...' becomes one '…'. Curly quotes are converted. Other characters are rejected by "
     "Check_Sheet.bat. Type letters in normal Unicode (Telex/VNI are fine)."],
    ["Type DLG",
     "Dialogue page in the text box. Proportional font: about 28 letters per line (144 px), 2 lines per page. Extra "
     "pages are added automatically. A blank line forces a new page. Keep each row's meaning but you may split or "
     "merge sentences freely inside the row. The same row can be longer than the Japanese."],
    ["Type CHOICE",
     "Question, then the LAST line must be   Option 1 | Option 2   (e.g. 'Có | Không'). Option 1 max 40 px (about 8 "
     "letters), option 2 max 88 px (about 17 letters). The question uses full lines (can be 2 pages). The cursor start "
     "position of the original is kept."],
    ["Type SIGN",
     "Place-name sign / credits line: ONE line, centred automatically, drawn with the same font as the dialogue. Max "
     "144 px (about 28 letters); a longer line is drawn with a smaller font instead."],
    ["Type INGR",
     "Recipe ingredient row:   Name | amount   (e.g. 'Bột mì | 100g'). The amount is right-aligned to the pixel. Total about 30 "
     "letters. A row that does not fit its space is drawn with a smaller font automatically. Keep the same number of lines as the Japanese."],
    ["Type NOTE / MENU / X",
     "NOTE = small recipe header line, MENU = recipe or menu name (about 20 letters; longer titles use a smaller font), X = hidden debug "
     "menu (may stay Japanese). Keep the number of lines of the Japanese; fixed rows must fit the cell count."],
    ["Type STEPS",
     "Recipe page, free text, scrolls. About 32 letters per line; wrapped automatically like normal text (no indent). "
     "Separate steps with a blank line. No length limit."],
    ["Mode TRAMP / RELOC / FIXED",
     "TRAMP = dialogue (text may grow, moved to free ROM). RELOC = recipe page / menu name (moved, pointers rewritten). "
     "FIXED = must fit the original space (signs, ingredient rows)."],
    ["Spaces and tabs", "Use normal spaces. Do not align text with many spaces: right alignment ( | ) and centring are "
                        "done by the tool."],
    ["Style tips",
     "Short natural sentences. The font is tiny: avoid long compound words and rare capitals. Names: keep one spelling "
     "for each character (Komugi, ...). Numbers can be digits."],
    ["Text that is NOT here",
     "Title screen, pause menu (レシピ / セーブ), day counter ('1にちめ') and other texts drawn as pictures are not in this "
     "sheet; they need graphics editing."],
    ["Testing", "Build_Patch.bat writes build/Oishii_Cake-ya-san_VI.gbc. Open it in an emulator (BGB, Mesen, SameBoy...) "
                "and use the original Japanese .sav to reach recipes. 'Free ROM left' in the build output must stay > 0."],
]
