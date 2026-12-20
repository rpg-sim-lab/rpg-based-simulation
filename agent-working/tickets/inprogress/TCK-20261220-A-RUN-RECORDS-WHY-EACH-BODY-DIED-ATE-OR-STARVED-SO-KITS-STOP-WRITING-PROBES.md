---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
phase: open
date: 2026-12-20
tags: [observability]
---

# TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES

## Title
A run records why each body died, ate or starved, so kits stop writing one probe per question

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 8; src 151-400; layers 1

## Request Summary
lead-planner-u24 finding from the token analysis (owner #1093 7884003786: speed the process up). Today one RPG behaviour question costs 3-5 kit versions, because each kit writes its own probe to recover causes the run already knew. The people taboo alone needed 17 probe scripts and 15 kits (~4.3k lines). Examples from q128/q129 (2026-12-20): goblin eid 30's last meals and refusals, human eid 6's missing town meals and "food in reach" (not recorded, so it needed a run), and the killer of each fearing-side death. rpg-planner agrees and files it in-domain. Owner exception to the no-pickups rule (7609112756): YES, #1093 7884048859 (12-20). Lane B order: people-taboo PR, M1 HARD mid-run-spawned senses, this ticket, then testing's kit #2 (spy plugins; the library ticket TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-... has a reader spy for this ticket's reader).

What exists, so this ticket only adds the gaps:
- `LifecycleComponent.death_record` holds cause, tick, last attacker and hazard kind for every death (src/observability/death_ledger.py reads it).
- `meal_eaten`, `hunger_weakened_entered` and `hunger_starving_entered` events (src/observability/extraction/hunger.py) carry kind group, the hunger drop and the eating way (`sources`), but not what was eaten (carcass species/eid, node, town meal).
- Run ledger starving milestones (docs/observability/starvation_watch.md, gate row V9).

Dispatch (2026-12-20): moved from u24 lane B to the ubuntu agent-working seats (owner #1093 7887010239; rpg-planner dispatch and STOP list #634 7886971092; refusal and AC5 rulings #634 7887024436). Plan stage only until rpg-planner approves. Approved to code with conditions 2026-12-20 (#634 7887781326); they are in plan.md section 11. Three additions to the scope below come from it: loot refusals read from the target tile, one loot row per accepted corpse transfer, and the food_true row. TCK-20261029 stays open.

## Scope
1. One per-body cause record, built by READ-ONLY observation of the states the run already produces, in every observability mode kits use (including OFF/LIGHT), written as one file per run:
   - each death: tick, cause, killer eid + kind + culture for ALL victims (not only humans), hazard kind;
   - each meal: tick, way, and what was eaten (carcass of species/eid, node id/kind, town/inn meal, carried item), hunger before/after;
   - each refused take or meal with its reason (e.g. the people taboo, a food taboo);
   - hunger sampled every N ticks (N in a data file, #715 6997644382), plus the weakened/starving line crossings;
   - at each starving-line crossing: the food the body knows of and the nearest edible source within reach (distance, kind), as the body's own perception sees it, not as the omniscient world sees it;
   - eids on both sides of every predation/attack row the gate already counts.
2. A reader in tools/rpg_measure that answers the usual kit questions from that file (trail of a body, deaths by cause and killer kind, meals by source, starvers with food in reach), so a kit calls it in one line instead of a new probe.
3. Docs: docs/observability/ page for the record and its reader; parity entry in infrastructure.yaml.

## Out of Scope
Any behaviour change. New durable entity/world state: the record is an observation output, not simulation state. SimQ pillars reading it (later). Replay/itinerary readers (TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER covers replay; reuse its shapes where they fit).

## Acceptance Criteria
1. Hash-neutral: for crowded_frontier s42 and frontier_living_world s456 at 1000 ticks, the state hash every 100 ticks and the final hash are equal with the record on and off.
2. Cost: head/base tick time at or under the 3% bar (1.03) on the three gate worlds, with the record on in the mode kits use.
3. Completeness: every death in a 7200-tick gate run has a record with a killer or a non-combat cause (0 unknown), and every meal has a source (0 unknown).
4. Perception honesty: "food in reach" lists only sources the body knows of or perceives (test with a source the body cannot perceive).
5. Reader: re-answers the q128 questions (goblin eid 30's trail, human eid 6's meals, fearing-side deaths by killer) from one run's file, checked against the q128 console values.
6. The sample interval and reach radius live in a data file.
7. Unit tests per record type; an architecture test that the recorder never writes simulation state.

## Related Tickets
TCK-20261029-RUN-LEDGER-CANNOT-SHOW-NEED-HARM-SHORT-OF-DEATH (overlap: hunger short of death; close or fold at plan stage); TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER; TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (done; source of the hunger events); TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE (the case that sized this).

## Related Docs
docs/observability/starvation_watch.md; docs/engine/contracts/observability_contract.md (budget); docs/engine/performance_contract.md; docs/mechanics/03_economic_laws.md 3.2.

## Related Stored Artifacts
Evidence of the cost: /mnt/data2/rpg-measure/people-taboo/ (probe scripts, kits v1-v5, verify kits).

## Related Code Areas
src/observability/death_ledger.py, src/observability/extraction/hunger.py, src/observability/run_ledger.py, src/observability/starvation_watch.py, tools/rpg_measure/.

## Assumptions / Open Questions
- Whether the record hangs off the event extractor (already in every mode SimQ runs) or a separate lightweight observer is a plan decision; design-fit review at plan stage (a reusable mechanism).
- "Food in reach" must reuse the body's perception query, not a new world scan; if that costs too much, sample it only at line crossings.

## Durable state, lifecycle and clocks
None in the simulation. The record is a per-run output file; lifecycle = the run's output folder.

## Problem
Kits recover causes by writing new probes each time because the run does not record what was eaten, refused, or in reach, nor a killer for every victim, in a form a kit can read.

## Approach
Extend the existing read-only extraction with the missing fields; write one per-run file; add a reader; prove hash-neutral and under the tick bar.

## Revert Path
Revert the commits; no state or data migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
