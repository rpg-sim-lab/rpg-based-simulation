---
ticket_id: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Test plan: the viewer runs on a normal computer
| What | How |
|---|---|
| Opening by drop, choice and command line gives the same picture | gdUnit4, `main_test.gd` |
| A second record leaves nothing of the first (bodies, tick, camera limits, tail) | gdUnit4: a small world after a big one |
| A refused file changes nothing that is shown and says why | gdUnit4 |
| `--tick` inside, before and after the record | gdUnit4 |
| `--check`: good record 0, refused 1, no pictures 1 | gdUnit4 on the function; the workflow on the program |
| Pictures: in the project, beside the program, nowhere | gdUnit4 with made-up folders |
| The preset packs the JSON files and leaves out tests, add-on, tools | Python test on the preset |
| The program starts on Windows and opens the example | third job of the workflow |
| It looks right and is smooth | the owner, on his computer |
