---
ticket_id: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Test plan: the HUD shows one creature from lists
Numbers in brackets: proofs of docs/viewer/hud_design.md, section 6. Invented lists and facts unless said otherwise.
| What | Step |
|---|---|
| Each kind of list error is named with file, row and field; the rest still shows | 1 |
| A fact is added to a page and taken away again (1); two swapped, one moved to another page (2): lists only | 1 |
| Known, known-empty, not recorded, and left out, in every form | 1 |
| Another theme changes every panel; no colour or size in code (7); no name from a list in code (10) | 1 |
| Two panels with two creatures, and with two sources (9) | 1 |
| A list of 500 names makes only the visible rows | 1 |
| News place and opened thing swapped, wide and narrow (4) | 2 |
| The same tick of a closed and of a growing file gives the same texts (8) | 2 |
| Key, button and slider agree; the slider stays in the recorded ticks; gaps marked | 2 |
| A press and the wheel over a panel do not reach the map; hidden HUD lets all through | 2 |
| Second record: nothing of the first stays | 2 |
| Each new core value: alive, dead, in a gap, missing field, growing file | 3 |
| The fixture record without the later fields (6, first half); an unknown goal and kind | 3 |
| Nightly record: text of ten creatures at three ticks equals a count made straight from the file | 3 |
| Looked at: 1280x720, 1920x1080, 900x700; no text cut, no panel over another | 2, 3 |
