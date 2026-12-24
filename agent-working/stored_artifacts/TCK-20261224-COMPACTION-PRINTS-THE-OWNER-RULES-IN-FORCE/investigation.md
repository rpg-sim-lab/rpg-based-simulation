---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE
artifact_type: investigation
date: 2026-12-24
tags: [process-improvement, hooks]
---

# Investigation

- SessionStart already asks a seat to reread its note and the rules page. `rpg-implementer-ubuntu` compacted three times and did not (owner decision #1093 8020159812).
- Claude Code measures each hook output on its own and saves one over 10,000 characters to a file, showing the first 2,000 (code.claude.com/docs/en/hooks). The role card and note share the first entry, so the rules need their own.
- The real page joined from both copies has 68 rules, 11,494 characters: more than one output, less than two.
- The lead edits the page in the main checkout and it reaches `origin/main` later, so neither copy is always the newer one. On 2026-12-24 the checkout had 88 lines and `origin/main` 53.
- The SessionStart matcher `compact` covers automatic and manual compaction (same page).
- The docs do not say whether two identical commands in one file run twice; the two entries differ in their arguments, and both ran in the real compaction.
