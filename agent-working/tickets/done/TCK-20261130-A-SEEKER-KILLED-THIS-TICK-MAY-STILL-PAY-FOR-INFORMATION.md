---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION
phase: done
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION

## Title
A seeker killed earlier in the tick may still pay coin to an information provider, a transfer from a body whose holdings the death transfer also moves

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

- The site: src/engine/pipeline_phases/paid_information.py:99 (`entity.combat.alive` / `lifecycle.active` read from the tick-start snapshot).
- The possible effect: coin leaves a dead-this-tick seeker by both the paid-information transfer and the death transfer, or the conservation check sees a double debit.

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
- agent-working/stored_artifacts/TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION/ (plan.md, investigation.md, test_plan.md: written at close)
- .claude/handover/drafts/rpg-designer-class-a-repro-rulings.md (4487548b), rpg-designer-kill-final-within-tick-ruling.md (18ce869c)
- Evidence: scripts (scratch, not in main; /mnt/data2/rpg-measure/kill_final_repro/): _common.py 784436d043a54a9b…, kill_final_interaction_repro.py 24895c5c196df375…, kill_final_paid_information_repro.py 23cd5f44ce18ef61…; outputs out_interaction.json 38b609b8b37c6889…, out_paid_information.json b633a3514a6fa6c1… (run by rpg-implementer on a detached worktree of main 6d7b8f93c, gate rc 0, rc 0, 3G cap, no pytest)
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (18ce869c)

## Related Code Areas
- src/engine/pipeline_phases/paid_information.py, src/core/conservation.py, src/engine/pipeline_phases/movement.py (_killed_this_tick, the pattern)

## Assumptions / Open Questions
- Its place in M1 order: after 3b (#1024) merges and the post-3b gate run, unless the owner orders it otherwise.
- The Q1 tag is inspected only. The repro decides it.

## Durable state, lifecycle and clocks
- No new state expected. The guard reads the existing merged EntityUpdate.

## Implementation Notes
Executed, not fixed. The same method as the interaction repro (phase-level rows A and C, a real pipeline row D and a control DC), on main 6d7b8f93c.
Finding on the coin claim: NOT REPRODUCING. The `INFORMATION_PURCHASE` intent is built (src/engine/pipeline_phases/paid_information.py:172, cost 20) for a living seeker and for one killed this tick, but coin never moves: seeker 100 to 100 in the living control and provider 50 to 50; the killed seeker's 100 goes to its corpse by the death transfer (100 to 0, corpse 100), provider unchanged, total 150 to 150. The cause is not a kill guard: `_service_result` (src/core/conservation.py) debits 0 because `is_no_payee` is True (the intent's source is a body, not a building, and no treasury is named), and divergence 2.217 accepts the service anyway.
What a killed seeker does get: the lead is built and its project record is removed (`projects_remove`), a class (B) breach of the within-tick law (a lead on a dead body's strategic state); the read of every reader of a dead body's leads found no decision, inheritance, grief or lifecycle path that reads them (they are only recorded: fingerprint, presenter, inspector, cognition recorder and export); no path revives the same body (a risen body is a new id). Designer ruling 4487548b: close as not reproducing on the coin claim; the lead and project record are (B), post-M1, in the same line as the interaction finding, riding with TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Scope item 5). One small extra: `projects_remove` drops the dead body's project record while 2.226 says a death ENDS a live project and keeps the record (count 1 in a constructed case; not a ticket).
The free purchase is its own ticket: TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING (it also covers the ledger row TOWN-182 reading `verified`; this change does not edit TOWN-182).

## Test Summary
Result: no test run for this ticket (no code changed); the executed repro is the evidence: row A (seeker killed, hp 1) emitted True / resolved False / applied changed (the seeker dead, its 100 gold on the corpse, provider 50 unchanged, total 150 to 150); row C (living control) emitted True / resolved False / applied no change (100 and 50 unchanged); row D (real attack) two intents built (combat.py:222 KILL_REWARD, paid_information.py:172), applied: seeker dead, corpse 100, provider 50, total 150 to 150; row DC no change. 0 failed.
Executed by rpg-implementer, 2026-11-30, host gate rc 0 before each script; scripts (scratch, not in main; /mnt/data2/rpg-measure/kill_final_repro/): _common.py 784436d043a54a9b…, kill_final_interaction_repro.py 24895c5c196df375…, kill_final_paid_information_repro.py 23cd5f44ce18ef61…; outputs out_interaction.json 38b609b8b37c6889…, out_paid_information.json b633a3514a6fa6c1… (run by rpg-implementer on a detached worktree of main 6d7b8f93c, gate rc 0, rc 0, 3G cap, no pytest).
Gaps: the repro is a constructed scenario; the control row shows the purchase never moves coin at all (no payee), so the script cannot distinguish a dead from a living seeker on coin, which is the finding.

## Files Changed
- docs: docs/guidelines/intentional_divergences.md (2.231 Disclosed), docs/mechanics/02_combat_laws.md (the within-tick law paragraph), docs/engine/known_limitations.md
- agent-working: this ticket, the other closed ticket, their stored artifacts, monitoring shards, REGISTRY. No src, no tests, no data.

## Completion Summary
Closed as NOT REPRODUCING on the coin claim: no coin moves for a living or a dead seeker, because the purchase has no payee (2.217), not because of a kill guard. A seeker killed this tick still gets its lead and loses its project record: class (B), post-M1, riding with TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Scope item 5). The free purchase is its own ticket, TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING. Docs: 2.231, ch02 and known_limitations record it. Known gaps: a constructed scenario; the lead and project-record breach is not fixed; the project-record removal versus 2.226 is a note, not a ticket.
