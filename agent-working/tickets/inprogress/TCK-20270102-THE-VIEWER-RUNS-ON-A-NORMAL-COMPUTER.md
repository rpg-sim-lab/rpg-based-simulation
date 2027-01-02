---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER

## Title
The viewer runs on a normal computer

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src 0; layers 1

## Request Summary
The seats' host has no graphics card and no desktop. The owner watches on his own computer.

## Scope
1. One command builds the program with its art for the system the owner names, and packs it.
2. Opening: a record by file choice or by dropping it on the window, packed (`.gz`) or plain; `run + tick` from the command line, so that a report can point at a moment.
3. One short page: where to get a nightly record and how to open it.

## Out of Scope
Installers, signing, updates, a store, a live connection.

## Acceptance Criteria
- The owner opens a nightly run on his computer and watches it.
- The built program is not in the repository; the command makes it again.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (before this one)

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER/ (investigation, plan, test_plan)

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Opened by the owner, for Windows (rpg-private#2 8307454578). Built on GitHub, not on the seats' host (investigation.md).

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
A viewer that only runs in a virtual screen shows the owner still pictures.

## Approach
Godot's own export; the engine version stays pinned.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes
Both steps are built. Step 1 is opening a record; step 2 is the export preset, the two workflow jobs and the owner's page (`docs/viewer/viewer_on_windows.md`). The export and the Windows start have not run yet: the first GitHub run shows them. The ticket stays open until the owner has tried the program.
- `viewer/start/` holds the words, what lies beside the program, the button and file window, the parts of one run and the check. The command line, the file window and a dropped file all end in `open()` of `main.gd`.
- `--check` and `--tick` need `--record`. Started without words, `example.review_record.jsonl.gz` beside the program is opened.
- Added beyond the plan: Escape (`close`) puts away the sentence about a refused file while another record stays shown.
- For step 2: the preset must leave `art/export` out of the pack. Its JSON files without the pictures would make the program take the pictures to be inside it and not in `art/` beside it.

## Test Summary
gdUnit4, by folder, all passed: map 47, core 65, art 8, every script loads 1. After the last move of code, `opening_test.gd`, `main_test.gd` and the script test were run again and passed. The printing and ending of the program under `--check` is not run by a test (it would end the test runner).

## Files Changed
- New: `viewer/start/{launch_words,beside_program,run_parts,record_check,open_screen}.gd`, `viewer/test/map/opening_test.gd` (with their `.uid` files)
- Step 2: new `viewer/export_presets.cfg`, `docs/viewer/viewer_on_windows.md`; changed `.github/workflows/viewer.yml`, `tests/tools/test_viewer_workflow.py`, `viewer/README.md`
- Changed: `viewer/main.gd`, `viewer/map/map_view.gd`, `viewer/art/art_library.gd`, `viewer/core/data/keys.json`, `viewer/test/map/main_test.gd`, `viewer/README.md`, `docs/viewer/map.md`

Step 2: `tests/tools/test_viewer_workflow.py` covers the preset, the job order, the rights, the checked downloads and the check line.

## Completion Summary
