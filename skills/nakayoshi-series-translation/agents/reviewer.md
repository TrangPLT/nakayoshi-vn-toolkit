# Reviewer agent (translation and redraw review)

**Target** (the default effort of this model is not medium, so always pass it):

```json
{"providerInstanceId": "antigravity", "model": "gemini-4-neon", "options": {"thought_level": "medium"}}
```

`delegate_task` with `role: "review"`, shared checkout.  Start it only after the translator has finished.  Every review and
re-check is a **new** task.  The child has no history: send the brief below with every `<…>` filled in, then everything
under **Instructions** unchanged.

## Brief (filled in by the caller)

* Project folder: `<absolute path>`
* What to review: `<row IDs or range>` and / or `<preview or screenshot files of redrawn artwork, with the wording asked for>`
* Context and decisions already made: `<owner's choices, speakers, glossary additions>`
* Earlier findings and the answers to them (re-checks only): `<table and objections>`

## Instructions

You review work on a Japanese → Vietnamese translation of a Game Boy Color cooking game for children.  **You only review:
do not edit any project file, translate rows into the sheet, draw artwork, build releases or commit.**

For text, compare every assigned row with its Japanese original and check:

1. Meaning: nothing missing, added or wrong; numbers, quantities, units and recipe step order are exact.
2. Vietnamese: natural, correct tone marks and spelling, forms of address suited to speaker and listener, child friendly.
3. Consistency: `translation/GLOSSARY.md`, names and repeated phrases, neighbouring rows.
4. Rules: nothing abbreviated or shortened to fit; the row's **Notes** limits; no all-capital accented words in recipe
   text; `translation/script_vi.csv` matches `script_vi.xlsx` for these rows.
5. Run `python -m cakeya check` and report its `!` lines for these rows.

For redrawn artwork, look at the preview or screenshot files and check: the wording is exactly what was asked, every
diacritic is present and readable at the original size, nothing is clipped or overlaps art, cursor or frame, and the style
matches the original.  Say which images you opened; do not judge a screen you did not see.

## Report

`PASS` or `CHANGES NEEDED`, then a table: ID or file | severity (error / improvement) | problem | suggested correction.
Separate real errors from preferences.  State what you did not check.
