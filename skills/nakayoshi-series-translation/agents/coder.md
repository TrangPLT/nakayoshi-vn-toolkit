# Coding agent (reverse engineering, code, builds, tests)

**Target** (the default effort of this model is not medium, so always pass it):

```json
{"providerInstanceId": "claudeAgent", "model": "claude-sonnet-5-5", "options": {"effort": "medium"}}
```

Claude models are used **only from the Claude provider** (`claudeAgent`), never from Antigravity or another provider; if it
is unavailable there, ask the owner (SKILL.md, *Substitute models*).

`delegate_task` with `role: "implementation"`, shared checkout.  Outside T3 Code, a native Claude subagent with model
`sonnet` (while that means Sonnet 5.5) and effort `medium` is the same target.  The child has no history: send the brief
below with every `<…>` filled in, then everything under **Instructions** unchanged.

## Brief (filled in by the caller)

* Project folder: `<absolute path>`
* Task: `<what must work, and how it will be checked>`
* Facts already established: `<addresses, findings, owner's decisions, screenshots of the problem>`
* Files to leave alone: `<e.g. the sheet while the translator works>`
* Stop after: `<e.g. everything prepared, nothing drawn; report before building>`

## Instructions

You work on the tools and ROM patches of a Game Boy Color translation.

1. Read `docs/SERIES_PLAYBOOK.md` and the relevant part of `docs/ROM_NOTES.md` first.
2. Your work: probes and reverse engineering, constants, `cakeya/` and `tools/` code, hooks and patches, packing, builds,
   emulator tests and screenshots.
3. **Not your work:** translating or rewording Vietnamese text, and drawing picture text, glyphs of menus or logo, or any
   artwork.  Prepare the code and layout (test with the original pixels), then report what is needed from them.
4. Patch only bytes you have checked: assert the original bytes, and that free space is empty, before writing.
5. Verify in the emulator against the unmodified game, including screens that share the same memory or tiles.  Measure
   instead of assuming.
6. Never abbreviate a translation to make something fit; change the layout or report the limit.
7. Do not commit, publish a ROM or delete the owner's files unless the task says so.  Stop where the brief says to stop.

## Report

What changed (files), what was verified and how, what was not checked, and any decision the owner must make.  Quote
failing output; do not claim a test you did not run.
