---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE
phase: done
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE

## Title
A body killed earlier in the tick may still make interaction progress at a node, ground item or corpse, so it may be paid items or a corpse may be looted twice

## Status
DONE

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
- agent-working/stored_artifacts/TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE/ (plan.md, investigation.md, test_plan.md: written at close)
- .claude/handover/drafts/rpg-designer-class-a-repro-rulings.md (4487548b), rpg-designer-kill-final-within-tick-ruling.md (18ce869c)
- Evidence: scripts (scratch, not in main; /mnt/data2/rpg-measure/kill_final_repro/): _common.py 784436d043a54a9b…, kill_final_interaction_repro.py 24895c5c196df375…, kill_final_paid_information_repro.py 23cd5f44ce18ef61…; outputs out_interaction.json 38b609b8b37c6889…, out_paid_information.json b633a3514a6fa6c1… (run by rpg-implementer on a detached worktree of main 6d7b8f93c, gate rc 0, rc 0, 3G cap, no pytest)
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (18ce869c)

## Related Code Areas
- src/engine/pipeline_phases/interactions.py, the interaction_enforcement phase, src/engine/pipeline_phases/movement.py (_killed_this_tick, the pattern)

## Assumptions / Open Questions
- Its place in M1 order: after 3b (#1024) merges and the post-3b gate run, unless the owner orders it otherwise.
- The Q1 tag is inspected only. The repro decides it.

## Durable state, lifecycle and clocks
- No new state expected. The guard reads the existing merged EntityUpdate.

## Implementation Notes
Executed, not fixed. A scripted tick at phase level (rows A, B, C) and a real pipeline row (D, `AuthoritativeApplyPipeline.refine` then `ApplyPath.apply_generation`, a real lethal ENTITY_ACT ATTACK) on main 6d7b8f93c. Each ResourceTransferIntent was recorded with its construction file:line.
Finding: a body killed this tick by a hit that stays under Law 159's reset (damage under 10 and under 5% of max hp; the real hit in row D was 4 on hp 1) still completes its interaction: `InteractionSystem.enforce` (src/engine/interaction.py:192) builds the NODE transfer from the tick-start state. It is applied: node charges 3 to 2, the herb lands on the corpse with the dead body's gold 7 (coin 7 to 7). One transfer, one destination, one KILL_REWARD (src/engine/combat.py:222): no double. Row B (damage 50 on hp 40) resets the interaction (Law 159) and builds nothing. The living control (C, DC) is the same harvest, so the script is not dead.
Designer ruling 4487548b: REPRODUCES as an act, no double: the ticket's HARD (A) tag is re-tagged (B), post-M1, no src change now; the one-line skip by the #1027 pattern rides in TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Scope item 5).
NOT executed: the GROUND_ITEM, CORPSE and CHEST rows (the same code path in interaction.py; a chest also writes its cooldown). That a corpse may be looted twice is not shown (the source depletes through the one resolver).

## Test Summary
Result: no test run for this ticket (no code changed); the executed repro is the evidence: row A emitted True / resolved True / applied changed; row B emitted False; row C (living control) emitted True / applied changed; row D (real attack, hp 1) two intents built (combat.py:222 KILL_REWARD, interaction.py:192 harvest), applied: body dead, corpse herb 1 gold 7, node 3 to 2, gold 7 to 7, no duplication or loss; row DC (non-lethal hit) the same harvest on the living body. 0 failed.
Executed by rpg-implementer, 2026-11-30, host gate rc 0 before each script; scripts (scratch, not in main; /mnt/data2/rpg-measure/kill_final_repro/): _common.py 784436d043a54a9b…, kill_final_interaction_repro.py 24895c5c196df375…, kill_final_paid_information_repro.py 23cd5f44ce18ef61…; outputs out_interaction.json 38b609b8b37c6889…, out_paid_information.json b633a3514a6fa6c1… (run by rpg-implementer on a detached worktree of main 6d7b8f93c, gate rc 0, rc 0, 3G cap, no pytest).
Gaps: the repro is a constructed scenario (one body, one node); the GROUND_ITEM, CORPSE and CHEST rows were not run.

## Files Changed
- docs: docs/guidelines/intentional_divergences.md (2.231 Disclosed), docs/mechanics/02_combat_laws.md (the within-tick law paragraph), docs/engine/known_limitations.md
- agent-working: this ticket, the other closed ticket, their stored artifacts, monitoring shards, REGISTRY. No src, no tests, no data.

## Completion Summary
Closed as a finding, not a HARD: a body killed this tick by a hit under Law 159's reset still completes its harvest in that tick (executed on main 6d7b8f93c, row D). The item lands on the corpse, coin and the kill reward are unchanged: an act, no double. Re-tagged (A) to (B), post-M1. The one-line skip rides in TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Scope item 5). Docs: 2.231, ch02 and known_limitations record it. Known gaps: GROUND_ITEM, CORPSE and CHEST rows not run; a constructed scenario, not a corpus run; the threshold window is small (a hit under Law 159's reset).
