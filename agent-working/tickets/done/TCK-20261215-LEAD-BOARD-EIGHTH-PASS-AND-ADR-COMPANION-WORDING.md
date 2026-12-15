---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261215-LEAD-BOARD-EIGHTH-PASS-AND-ADR-COMPANION-WORDING
phase: done
date: 2026-12-15
tags: [ai, process-improvement, governance]
---

# TCK-20261215-LEAD-BOARD-EIGHTH-PASS-AND-ADR-COMPANION-WORDING

## Title
The lead board gets its eighth status pass, the rules page gains the @slow kit rule, and the engine ADR stops calling its accepted companion unaccepted

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 4; src none; layers 1

## Request Summary
Lead-owned upkeep. `agent-working/lead/board.md` was last passed on 2026-11-17 and no longer matched the project; lead-planner-u24's
catch-up (#634 7737213999) is folded into it. The owner rule #1093 7709730784 was not yet a row on `rules_in_force.md`. The owner
approved a wording fix to `docs/architecture/next_generation_engine_adr.md` lines 17-18 (#715 7300295321): the distributed-workers
ADR amendment was accepted on 2026-11-11 (#715 6777076537), not "not yet accepted".

## Scope
- Rewrite `board.md` as the eighth pass at main 575632a62: current rows, residue list re-checked on the host.
- Add the #1093 7709730784 row to `rules_in_force.md`.
- ADR companion sentence: wording only.

## Out of Scope
- Any rule change; any code; the u24 host page (written by lead-planner-u24 only).

## Acceptance Criteria
- Board cites only current owner rules and points at `rules_in_force.md` instead of repeating them.
- Rules page has the new row; frontmatter of all three files validates.
- ADR diff is the one sentence.

## Related Tickets
- TCK-20261109-NEXT-GENERATION-ENGINE-ADR, TCK-20261109-DISTRIBUTED-WORKERS-ADR-AMENDMENT

## Related Docs
- `agent-working/lead/board.md`, `agent-working/lead/rules_in_force.md`, `docs/architecture/next_generation_engine_adr.md`

## Related Stored Artifacts
- none

## Related Code Areas
- none

## Assumptions / Open Questions
- Board rows for u24 come from the 12-15 catch-up; u24 states may have moved since.

## Durable state, lifecycle and clocks
- none

## Problem
The board was four weeks stale, a standing owner rule was missing from the rules page, and the ADR misstated its companion's status.

## Approach
Doc edits only, by the lead.

## Revert Path
Revert the commit.

## Implementation Notes
- Residue items re-checked with `ls`/`git branch`/`git ls-remote` on 2026-12-15.

## Test Summary
- `tools/validate_frontmatter.py` on each changed doc: OK.

## Files Changed
- agent-working/lead/board.md
- agent-working/lead/rules_in_force.md
- docs/architecture/next_generation_engine_adr.md

## Completion Summary
Board eighth pass written at main 575632a62, rules row added, ADR companion sentence corrected. Hand-closed by lead-planner (small_change).
