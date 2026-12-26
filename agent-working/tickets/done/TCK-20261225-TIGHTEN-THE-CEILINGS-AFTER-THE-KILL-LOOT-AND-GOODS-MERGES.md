---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES

## Title
Tighten the code-health ceilings that the kill-loot, goods and other 12-25 merges left slack

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R3

## Estimate
files 1; src 0; layers 1

## Request Summary
#1361 kept seven slack rows in src/core/inventory.py at main's ceilings, because RPG work was open in that file. That work is merged (#1356, #1357, #1376, #1378, #1385), and other src/ changes merged after #1361 as well. A ceiling above the code is the ratchet left loose, so `tighten` runs again on current main.

## Scope
1. On current origin/main, run `python3 -m codebase.health scan` and `tighten` at the uv.lock tool versions from a scratch venv (3G cap, CPUs 0-3). Commit only what `tighten` writes.
2. Put back main's line, byte for byte, for every row in a held file. The list (lead-planner-u24, main 32cc0cd6c; it replaces the earlier ones):
   - Folders: src/ai/, src/strategy/, src/cognition/, src/systems/strategic_systems/, src/engine/decision/, src/observability/cognition/, and src/engine/tactical*. (decision/ and observability/cognition/ are held whole: the u24 list names files there and may grow.)
   - src/engine/: appraisal.py, candidate_selector.py, engagement_hold.py, felt_swing.py, hostility.py, interruption.py, observed_acts.py, perceived_neighbours.py, power_judgement.py, scheduler.py, work_wake.py, legality.py, movement.py, domain/action_router.py, domain/cognition.py, pipeline_phases/actions.py, pipeline_phases/movement.py.
   - src/content/decision_settings.py, src/content/matrix.py, src/core/decision_bids.py, src/core/held_intent.py, src/core/reflex_id.py, src/world/motivation/pressure_resolver.py.
   - #1352's other files: src/core/strategic.py, src/engine/need_pull.py, src/systems/world_systems/events.py.
   - src/engine/mover_checks.py only while #1387 is open.
   Before the push, check that no held file's row differs from main, and record that with the count here. The scored brain branch may not be visible on this host, so its merge check rests on this list; the PR body says so.
3. Before the push, list the open src/ PRs again and check each one against the new ceilings (scratch merge plus `check`). Put back main's line for any row such a PR would exceed or conflict with. The PR body lists the PRs checked and the rows held.

## Out of Scope
- Raising any row; tool versions; re-keying; any change to src/, data/ or config/.
- The baseline rows #1352 itself changes.

## Acceptance Criteria
- No row rises and none is added; only `value` and `ceiling` change, plus rows removed as gone.
- A row is removed only after checking that its file and symbol are really paid off, not renamed or moved.
- `python3 -m codebase.health check` is clean on the committed tree, run last.
- Each open src/ PR checked merges with this head as cleanly as with main, and shows no `check` failure that main's ceilings do not already cause.

## Related Tickets
- TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER (the run before this one)
- TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS (method and traps in its Implementation Notes)

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/baselines/code_health_exceptions.jsonl

## Assumptions / Open Questions
- Scan, tighten and check are host load: they start only after the quiet window of 2026-12-25 ends, one heavy job at a time, order agreed with rpg-planner-ubuntu.

## Durable state, lifecycle and clocks
No simulation state. code_health_exceptions.jsonl is written only by `codebase.health`.

## Problem
N/A: a baseline slack chore, no code defect. Rows in codebase/baselines/code_health_exceptions.jsonl sit above the measured code after the merges since #1361.

## Approach
Re-run `tighten` on current main, keep main's rows for files under open RPG work, and check the open src/ PRs against the result before the push.

## Revert Path
Revert the commit; the earlier ceilings come back.

## Implementation Notes

- 2026-12-25 on main 0ac0a86d0, scratch venv at the locked versions (complexipy 8.3.0, ruff 0.17.8, ast-grep-cli 0.51.4; jscpd as pinned by codebase.health), MemoryMax=3G, CPUs 0-3.
- Held rows: 302 in the held files of Scope 2, none differs from main. #1387 is merged, so src/engine/mover_checks.py was not held. #1352 is merged too; its files stayed held as listed.
- Open src/ PRs checked: #1394 (972a8cb43) and #1396 (46bdb4883). Each merges with this head without conflict and passes `check`. No further row had to be held.
- The scored brain holds rest on the list in Scope 2; #1394's src/ files are all inside it.
- Removed rows: the files and symbols still exist (relation.py, conservation.py, inventory.py `apply_update` and `can_add_items`, combat_actions.py `execute_attack`), so they are paid off, not moved.

## Test Summary

- Rows 3432 -> 3423: 18 lowered, 9 removed, 0 added, 0 raised; only `value` and `ceiling` change.
- `codebase.health check` on the committed tree: OK. It lists 2 new and 2 worse jscpd rows, report-only, which main shows too. tests/codebase not run locally: no code changed; CI runs it.

## Files Changed

- codebase/baselines/code_health_exceptions.jsonl

## Completion Summary

Eighteen ceilings were lowered and nine paid-off rows removed. Slack is left in the held files and goes to the next tighten.
