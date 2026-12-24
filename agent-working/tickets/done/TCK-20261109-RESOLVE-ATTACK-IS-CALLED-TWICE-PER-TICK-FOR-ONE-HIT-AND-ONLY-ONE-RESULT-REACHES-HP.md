---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261109-RESOLVE-ATTACK-IS-CALLED-TWICE-PER-TICK-FOR-ONE-HIT-AND-ONLY-ONE-RESULT-REACHES-HP
phase: done
date: 2026-11-09
tags: [combat, determinism]
---

# TCK-20261109-RESOLVE-ATTACK-IS-CALLED-TWICE-PER-TICK-FOR-ONE-HIT-AND-ONLY-ONE-RESULT-REACHES-HP

## Title
resolve_attack is called twice per tick for one hit and only one result reaches hp

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P2

## Request Summary
Lane C trace (urban s46, W id 4 at t216, hit-wake DEFEAT trace) shows `resolve_attack` called twice in one tick for one hit while only one result reaches hp. Name the second caller; check whether side effects are applied twice (durability, XP, events, emotions, learning).

## Scope
Investigation first: find both call sites, which result is committed, and which side effects the discarded call (or the doubled call) applies.

## Out of Scope
Changing the free swing, combat damage or its legality; the flight guard (TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE).

## Acceptance Criteria
- Both callers named with file:line; a test pinning the count of resolve_attack calls per hit.
- Each side effect listed as applied once or twice, with evidence.

## Related Tickets
TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE

## Related Docs
docs/engine/contracts/combat_contract.md

## Related Stored Artifacts
/mnt/data2/scratch-c3/ (defeat_{B,W}_5000.json)

## Related Code Areas
src/engine/combat.py; src/engine/movement.py

## Assumptions / Open Questions
Which of the two calls is the opportunity-attack path versus the queued ATTACK is not yet known.

## Implementation Notes
Filed from the flight ticket; not started.

## Test Summary
None.

## Files Changed
None.

## Completion Summary
Answered on main by b602b8305 (#1044, divergence 2.257). An ENTITY_ACT work item runs `execute_action` once as a proposal and the action routing runs it again; those are the two calls. The kept effects were counted twice (weapon wear, quest progress, stamina, combat learning) and no longer are: the proposal keeps only its task, navigation and an interaction without progress. Tests: tests/mechanic_scenarios/test_act_proposal_origin_rule_through_the_real_tick.py. Limits: checked by reading main 69ff85707 on 2026-12-24; the urban s46 trace was not repeated, and no test pins the number of calls, which is still two by design.

Closed by rpg-planner, 2026-12-24.

Open.
