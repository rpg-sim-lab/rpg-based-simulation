---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE
phase: open
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE

## Title
A body killed earlier in the tick may still make interaction progress at a node, ground item or corpse, so it may be paid items or a corpse may be looted twice

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30, as a "to reproduce" HARD M1 ticket, by the designer's Q1 ruling (drafts/rpg-designer-kill-final-within-tick-ruling.md, 18ce869c). A phase tagged (A), one that can double a death, kill reward, XP or transfer, gets one ticket per phase, and gets a fix only on an executed repro.

The source is the Q1 phase list in TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (done, #1027, main 163cc20eb), Implementation Notes. That list is inspected, not executed.

- The site: src/engine/pipeline_phases/interactions.py:29 (the liveness guard reads `state.entities`, the tick-start snapshot), then interaction_enforcement resolves the progress.
- The possible effect: a dead-this-tick body is paid items or takes loot, or a corpse is looted twice next to the death transfer.

The law (Bible ch02, "A Kill Is Final Within The Tick", from #1027): "A body whose death is resolved in a tick takes no further action in that tick, and nothing that presumes it alive is applied to it afterwards."

Overlap scan: search_docs (dead body killed this tick, interaction routing, paid information, snapshot liveness) and graphify found the death-authority siblings (#1025, #1027, TCK-20260928, all done) and nothing open for this phase. The Q2 and Q3 todos (TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN, TCK-20261129-A-HARD-LAW-FLAG-FOR-A-SECOND-DEATH-OR-A-SECOND-KILL-REWARD) cover other things.

## Scope
1. **Repro first (executed), on current main.** Build one scripted tick in which a body is killed in the actions phase while it holds the state this phase acts on. Then show whether the phase still acts for it.
   - Report the outcome by field (items, coin, kill rewards, death record), with the file and line that applied it.
   - Scratch only, under /mnt/data2/rpg-measure; ask rpg-planner for the host slot.
2. **If it reproduces:** a fix by the #1027 pattern. The phase skips a body whose merged update leaves it dead (`_killed_this_tick`, or a shared helper if a second phase needs it), with tests:
   - the dead body is skipped;
   - a living-body control still acts;
   - the transfer or reward happens exactly once.
   Docs: a ch02 note if the law text needs it, a divergence entry, and a parity ledger entry.
3. **If it doesn't reproduce:** close as NOT REPRODUCING, citing the repro output and the guard or ordering that prevents it.

## Out of Scope
- The movement phase (#1027), the actions pass (the Q2 ticket), and the hard-law flag (the Q3 ticket).
- The (B) phases: position_swaps, guild_visit, occupancy.
- Deduplicating KILL_REWARD or transfers at apply.

## Acceptance Criteria
- An executed repro decides REPRODUCES or NOT REPRODUCING, with its output file cited.
- If it reproduces: the fix and the tests above are green, plus tests/unit, tests/integration, tests/architecture, tests/mechanic_scenarios, and the checkpoint/digest tests by name. Kernel pins and gate worlds: any moved output is reported with its cause. A repin is an owner ask.

## Related Tickets
- TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (#1027, the pattern and the Q1 list)
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025)
- TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Q2), TCK-20261129-A-HARD-LAW-FLAG-FOR-A-SECOND-DEATH-OR-A-SECOND-KILL-REWARD (Q3)
- TCK-20260928-ENTITY-DEATH-AUTHORITY-BOUNDARY-CHECK

## Related Docs
- docs/mechanics/02_combat_laws.md (Death; A Kill Is Final Within The Tick), docs/mechanics/03_economic_laws.md (atomic conservation), docs/guidelines/intentional_divergences.md 2.230, 2.231

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (18ce869c)

## Related Code Areas
- src/engine/pipeline_phases/interactions.py, the interaction_enforcement phase, src/engine/pipeline_phases/movement.py (_killed_this_tick, the pattern)

## Assumptions / Open Questions
- Its place in M1 order: after 3b (#1024) merges and the post-3b gate run, unless the owner orders it otherwise.
- The Q1 tag is inspected only. The repro decides it.

## Durable state, lifecycle and clocks
- No new state expected. The guard reads the existing merged EntityUpdate.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
