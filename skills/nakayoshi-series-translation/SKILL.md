---
name: nakayoshi-series-translation
description: Translate another Game Boy Color game of the "Nakayoshi Cooking Series" (MTO) into Vietnamese by reusing the toolkit built for game 1, Oishii Cake-ya-san - project scaffolding, engine probe, text extraction to a spreadsheet, Vietnamese fonts and text engine patches, recipe screens, picture menus and title logo, emulator checks and IPS/BPS patches. Use it for any work on a Nakayoshi cooking game ROM or on a project made from this toolkit, even when the user only asks to translate, repack, fix a font, redraw a menu or check untranslated text.
---

# Nakayoshi Cooking Series translation

The toolkit and everything learned from game 1 are bundled with this skill.  Paths below are relative to the skill folder.

| Path | Content |
|---|---|
| `references/SERIES_PLAYBOOK.md` | **Read first.** Findings, tools, step by step procedure with checks, constants to change, pitfalls |
| `references/ROM_NOTES.md` | Game 1 engine and addresses (read the part for the system you are working on) |
| `references/GLOSSARY.md` | Names and terms; keep the series consistent |
| `references/GAME1_README.md` | The translator-facing workflow of game 1 |
| `references/game1.txt` | Where the game 1 project was when this skill was installed (reference ROM, emulator) |
| `agents/coder.md` | Coding agent (Claude Sonnet 5.5, medium): target and task brief |
| `agents/translator.md` | Translator agent (Gemini 4 Hydrogen, medium): target and task brief |
| `agents/reviewer.md` | Reviewer agent (Gemini 4 Neon, medium): target and task brief |
| `scripts/new_game.py` | Creates a project for a new game from the bundled toolkit |
| `assets/toolkit/` | Snapshot of the code and tools |

## Starting a new game

1. Ask for the new ROM if you do not have it.  The probe also needs the unmodified game 1 ROM; look in the folder named in
   `references/game1.txt` (`rom/cakeya.gbc`), otherwise ask.
2. Create the project (the destination must be new or empty):

   ```bash
   python scripts/new_game.py DEST --rom NEW.gbc --reference GAME1.gbc --emulator-from GAME1_PROJECT
   ```

3. Read the probe output before changing code:
   * routines `(same)`: mostly data tables, constants and artwork to change;
   * routines moved: translate every address of playbook section 5;
   * core routines (`4103`, `1241`, `1A33`, `0D9B`) missing: the engine differs; reverse engineer again and say so.
4. Follow the playbook from step 2.  Do not run a build and trust it before the addresses have been checked: several
   constants (picture record numbers, data tables) are not validated by the code.

An existing project made from this toolkit: use its own files and `docs/`; this snapshot may be older.

## Model for translation and image redraw (required)

**Translation and image redraw are processed only by Gemini 4 Hydrogen at medium effort.**  No other model or effort level
does this work, including the model that is reading this skill.  Reviewing it is the job of the reviewer agent below, which
uses a different model and changes nothing.

| Needs that model | Coding agent's work (see *Agents*) |
|---|---|
| Translating or revising Vietnamese text (sheet rows, menu and logo wording, glossary terms) | Reverse engineering, probes, constants |
| Drawing or restyling picture text and artwork (`menuart.py`, `logoart.py`, `labelart.py`, `labelart2.py`, glyph bitmaps for menus and logo, preview images) | Build tools, code patches, packing, patches |
| Fixing any of the above after a check | Emulator tests, screenshots, reporting |

Target (T3 Code `delegate_task`):

```json
{"providerInstanceId": "antigravity", "model": "gemini-4-hydrogen", "options": {"thought_level": "medium"}}
```

* **You are Gemini 4 Hydrogen at medium effort:** do the work yourself; do not delegate it.
* **Otherwise** (another model, or Gemini 4 Hydrogen at another effort): call `orchestrator_capabilities` once, then
  `delegate_task` with the target above.  The child gets no conversation history, so the task must name the files and rows,
  quote the rules below, say what to deliver, and say where to stop (for artwork: preview images only, nothing into the
  ROM until the owner approves).  Keep the shared checkout unless the owner wants a separate one, and do not edit the same
  files while the child works.
* Check the result yourself (build, `check`, emulator screenshots).  Do not correct its translation or artwork yourself:
  start a new delegated task with the findings.
* **If the model or this effort level is unavailable:** follow *Substitute models* below.

## Agents

| Agent | Definition | Model, effort | Does | Never |
|---|---|---|---|---|
| Coder | `agents/coder.md` | Claude Sonnet 5.5, medium | Reverse engineering, code, patches, builds, emulator tests | Translates, draws art, commits unasked |
| Translator | `agents/translator.md` | Gemini 4 Hydrogen, medium | Translates and fixes sheet rows and wording | Draws art, changes code, commits |
| Reviewer | `agents/reviewer.md` | Gemini 4 Neon, medium | Reviews translations and redraw previews | Edits any file |

These are task definitions to send through `delegate_task` (read the file, fill in its brief, send brief and instructions
as `task`).  They are not Claude Code `.claude/agents` files, which cannot select a Gemini model.

**Claude models come only from the Claude provider** (`providerInstanceId: "claudeAgent"`).  Never run a Claude model
through another provider (for example Antigravity, which also lists Claude Sonnet), not even when the Claude provider is
unavailable.  This holds for every role and for substitutes.

Every coding task goes to the **coding agent** (the table above lists what counts as coding).  If you already are Claude
Sonnet 5.5 at medium effort, follow its instructions yourself.  Otherwise delegate it, then check the result.  Talking to
the owner, planning, handing out tasks and reporting stay with you.  Do not let two agents edit the same files at once.

Every translation task goes to the **translator agent**.  Exception: if you already are Gemini 4 Hydrogen at medium effort,
follow its instructions yourself.  Then:

1. Run `python -m cakeya check` and build.
2. Start the **reviewer agent** on the same rows (always delegated, also when you are the translator).  Artwork previews are
   reviewed the same way before the owner sees them.
3. For errors, start a new translator task (artwork: a new Gemini 4 Hydrogen task) with the findings and your objections,
   then a new reviewer task.  After two fix rounds with errors left, stop and show the owner the disagreement.
4. Report the reviewer's verdict.  A review does not replace the owner's approval of artwork.

If the reviewer's model or effort is unavailable, follow *Substitute models* below.

## Substitute models

A model is unavailable when it or its effort level is not listed, its provider is disabled or not signed in, the delegated
task fails to start or ends because of the model (quota, access), or there is no delegation tool.  This applies to the
coder, translator, redraw and reviewer roles.  **Never pick a substitute yourself: ask the owner first.**

1. Call `orchestrator_capabilities` again (without a search term; search for a model the owner names) and keep only
   providers that can run a child task.  Drop every Claude model that is not under the Claude provider (`claudeAgent`).
2. Prompt the owner with the question tool (`AskUserQuestion`; plain chat if there is none).  Say which role and model are
   unavailable and why, and offer up to three substitutes that really are available, each with provider, model and effort
   level, your recommendation first, plus **"Wait, do not substitute"**.  The owner may also type another model.
3. Wait for the answer.  Work that does not need that role may continue.
4. Use the chosen model and effort with the same agent brief.  The choice covers that role for the current task only; ask
   again next time unless the owner says to keep it.  Change these files only if the owner asks for a permanent change.
5. Name the substitute model in the report.  Warn before using one model as both translator and reviewer.
6. If the owner chooses to wait, or nothing suitable is available, stop that step.  Report translations or art that have no
   review as **unreviewed**.

If there is no delegation tool, a substitute can only be you or a native subagent; offer exactly that.

## Rules agreed with the owner

* Never abbreviate or shorten a translation to make it fit.  Widen the box, move the data or change the font.
* Readability first: tall dialogue font with stacked tone marks, same letter shapes on recipe screens, no all-capital
  accented words in the 8 pixel font.
* Artwork (menus, logo): report what fits and the options, show preview images, wait for approval, then put it in the ROM.
* When asked to stop before a step, stop there and report.
* Verify in the emulator with screenshots and say plainly what was not checked.  Compare with the original ROM when something
  looks wrong.
* Release only `.ips` / `.bps` patches, never a ROM.  Commit only when asked.

## Honesty about reuse

Only game 1 has been examined.  That another game shares the engine is unproven until probed, and a `FOUND` signature is a
hint to verify in a disassembly, not proof.

## Improving the skill

The source lives in the game 1 repository (`skills/nakayoshi-series-translation/`, playbook in `docs/`).  After adding
findings there, run `python skills/nakayoshi-series-translation/install.py` to refresh the installed copy.
