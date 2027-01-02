---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES
phase: done
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES

## Title
The export carries names and aliases

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src 0; layers 1

## Request Summary
The Godot viewer finds a picture by the recorded name. Some names reach their picture only through an alias, and aliases and English names never leave the registry today.

## Scope
1. `export-runtime --names` also writes `names.json`: for every registry key its aliases, its English name when it has one, its safety class and its fallback.
2. A typed record for the file, with a size bound in the budgets page.
3. The name rule of the store contract is cited in the file's description; the known gap about aliases is closed.

## Out of Scope
A new release; new keys, names or aliases (23 terrains have no English name: they come with the first figures); the web client.

## Acceptance Criteria
- Without the switch every file of the export is byte-identical to today.
- With the switch, release rc-0012 exports, and `plain`, `ruin`, `river`, `shop`, `camp`, `dungeon` and `lair` lead to their pictures by the written rule.
- An alias whose target has no picture in the release is listed with its fallback, not dropped.
- The strict local Aseprite proof is run again, because the change touches the guarded store files.

## Related Tickets
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (reads the result)
- TCK-20270102-THE-ASSET-STORE-SERVES-THE-GODOT-VIEWER

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/assets/store_contract.md
- docs/assets/budgets.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES/

## Related Code Areas
visual_assets/store/runtime_export.py, visual_assets/store/cli.py, visual_assets/store/contracts/; to follow: the switches `--animation` and `--slices`

## Assumptions / Open Questions
The owner opened the build of this ticket (rpg-private#2 8304576590).

## Durable state, lifecycle and clocks
one generated file per export, written once with the export, never changed; no clock

## Problem
A world full of `plain` would show stand-ins, or the viewer would need its own list of names.

## Approach
One more optional file beside `animation.json` and `slices.json`, from the registry that the release is already checked against.

## Revert Path
Revert the commit; nothing depends on the file before the viewer reads it.

## Implementation Notes
`export-runtime --names` writes `names.json` (record `runtime_names`) from the registry already checked equal to the candidate's: every key, sorted, with its aliases and, when present, label, safety class and fallback (the registry's own record type). `store/names.py` is pure; the record refuses doubled keys or aliases, an alias equal to a key and unsorted lists. Bound: `MAX_REGISTRY_BYTES`. The real file of rc-0012 is 17,831 B. Checked by asset-planner: every other file of the rc-0012 export is byte-identical to an export from main. No registry or catalog file changed.

## Test Summary
New `test_runtime_names.py` (rc-0012 exports and the seven names lead to their pictures; every key and alias once with the registry's values; no switch, no file, other files byte-identical; repeatable; alias to an unpictured target; record refusals; CLI switch). Run: `tests/visual_assets/store/unit`, `test_boundaries.py`, `test_budgets_parity.py`, `test_aseprite_local_proof.py`, `tests/docs`: 1592 passed, 2 skipped, 1 xfailed, and the stale Aseprite proof. Run by asset-planner on the finished branch: the strict Aseprite run (215 passed, none skipped; new proof record) and `tests/visual_assets` without the slow and Aseprite tests (2378 passed, 1 skipped).

## Files Changed
- visual_assets/store/contracts/names.py (new)
- visual_assets/store/names.py (new)
- visual_assets/store/runtime_export.py
- visual_assets/store/cli.py
- tests/visual_assets/store/unit/test_runtime_names.py (new)
- tests/visual_assets/test_boundaries.py
- docs/assets/store_contract.md
- docs/assets/budgets.md

## Completion Summary
`export-runtime --names` writes `names.json`: every key with its aliases, English name, safety class and fallback. All seven names of the acceptance criteria reach their picture in rc-0012; without the switch the export is unchanged.
