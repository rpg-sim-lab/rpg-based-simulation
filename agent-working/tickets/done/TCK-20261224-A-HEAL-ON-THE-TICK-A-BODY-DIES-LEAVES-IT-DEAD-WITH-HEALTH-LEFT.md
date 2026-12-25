---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

## Title
A heal on the tick a body dies leaves it dead with health left

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 15; src small; layers 2

## Request Summary
Found by the independent review of TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN. It is the "class B" that divergence 2.256 names and defers; it had no ticket. Main has it too.

A starving body with 1 HP on a tick when hunger takes 1 HP, and a heal on the same tick (staged phase calls, not a full refine; how often a real world reaches this is not known):

| heal on that tick | result |
|---|---|
| paid bed (+5) | 5/100 HP, dead, STARVATION |
| level-up | 112/112 HP, dead, STARVATION |
| vitality point (+10) | 10/110 HP, dead, STARVATION |

A lethal land drain followed by a paid bed or a level-up is dead of HAZARD at 4 or 112 HP. At 2 HP, with the land and hunger both draining, the same heals save the body.

Two more cases found later:
- 1 HP, a heal of 5 and an update that says "alive" on the hunger tick: alive with 5 HP before #1304, dead with 5 HP after it.
- The town heal on a body killed that tick: dead with 1 HP. On a body that the land kills, it hides the death.

## Scope
- RULED (rpg-planner, through rpg-planner-ubuntu): dead at 0 HP for every cause. Losses first in phase order (hits, land, hunger). If they reach the body's health it is dead and no heal of that tick counts; if they leave health, the heals land as before. The recorded cause is the loss that took the last health.
- One place decides, not a check in each heal, with a test per cause.
- An update that says "alive" does not outrank the losses and never brings back a body already dead.

## Out of Scope
Heal amounts and prices; how a level-up refills health.
Old age: `TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE`.
Left as they are, both older than this ticket and both only in the event stream; filed as `TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM`:
- `event_shapers.py`, combat events: `combat_damage`, `combat_initiated`, `near_death_survival` and "caught fleeing" read the net health change, so a heal of the same tick lowers the damage or hides the event (`entity_killed` still fires). The correction needs about 28 tests' fake updates to carry the hit's damage.
- `event_shapers.py`, `commitment_abandoned`: reads the same net change, so a body killed on the tick of a large heal can read as quitting its project.

## Acceptance Criteria
1. After any tick, a body its losses (hits, land, hunger) killed holds 0 HP. Old age is not a loss of health: it ends the life with the health the body had, as before.
2. Bible ch01 Death Attribution states the rule. Divergences 2.256 and 2.291 are updated at the milestone, not here.

## Related Tickets
TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN; TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN; TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM (filed by this ticket, not overlapping: it is about events, this one about health and death); TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP (the two test failures below; not overlapping)

## Related Docs
docs/mechanics/01_entity_anatomy.md (Death Attribution); docs/guidelines/intentional_divergences.md 2.256, 2.291

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT/

## Related Code Areas
src/core/health_rule.py; src/engine/apply.py; src/engine/patches.py; src/engine/world_dynamics.py; src/engine/pipeline_phases/{actions,movement,hardening}.py; src/observability/{death_ledger,tick_facts}.py

## Assumptions / Open Questions
None left; the ruling is in Scope.

## Durable state, lifecycle and clocks
No new state.

## Problem
A body can be dead with health left when a heal lands on its last tick.

## Approach
`src/core/health_rule.py` holds the rule: an update's losses (hits plus land), and the health left after the losses and then the heals. The apply step uses it and has the last word; hunger and natural healing join it there. The steps that name a death earlier in the tick (the hit judging, the land, near-death hardening) and the death ledger read the same functions, so the recorded cause and the kill's reward agree with the end of the tick.

## Revert Path
Revert the PR.

## Implementation Notes
- `health_rule.py`: `losses_of` (hits plus land, or a larger net loss) and `settle_health` (0 when the losses reach the health, else the heals up to `max_hp`). `CombatPatch`, hunger and natural healing in the apply step, the land step, near-death hardening and the death ledger use them.
- `apply_mid_tick` (`killed_this_tick.py`) gives the actions and movement passes the body with its losses taken and its heal held back, so a hit is judged on what the losses leave.
- `alive_set` False ends a life at 0 HP; True never revives and does not outrank the losses. Its six writers are the five hit builders in `combat.py` and the land step. A later resurrection needs its own declared path.
- Observers: the attack rows (`tick_facts.attacks`) and the death ledger read the hit's own damage; the ledger books hits before the land, so health lost per source shifts a little for dying bodies.
- Hunger's death is known only at the apply step, so groups and clans see it on the next tick, as before.
- Cost: about 0.24 microseconds per update that changes health.
- Existing tests whose expectation changed, each agreed with rpg-planner-ubuntu: `test_no_alive_claim_brings_a_dead_body_back`; `test_body_killed_this_tick_does_not_move.py` (losses that reach health end the body although the update says alive); the tick-start mutant in `test_opportunity_hit_resolves_on_the_sliding_hp.py` (now an unrecorded, unpaid kill, no longer a body alive at 0 HP).
- Independent review: no fault in a body's outcome over 4,000 random one-tick sequences; its five smaller findings are fixed here, or filed or cited under Out of Scope.

## Test Summary
On 8c709a428 (main d1641d699 merged), `-m "not slow and not extra_slow"`, run in parts, 10,324 tests: 2 failed, the rest passed, skipped or xfail as marked. Parts: architecture and registry 1,481 passed; movement, observability, combat, world, core, progression, actions, entity, entities, resource 4,089 passed, 2 failed, 2 skipped; engine, strategic, content, mechanic scenarios 4,587 passed, 3 skipped, 17 xfailed, 1 xpassed; API 142 passed. Type gate 0; codebase.health OK (2 new, 2 worse, report only).

The 2 failures are in `test_simulation_mining_pipeline.py`, and main fails the same way (checked on a copy of d1641d699). `test_artifact_exporter.py` then `test_duckdb_query_service.py` in the same process leave about 3.9 GB of address space reserved (about 250 MB resident), so DuckDB cannot allocate under conftest's 4 GB address cap. With either file left out, or the cap off, they pass. No branch file takes part. Tracked by TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP (PR #1332).

One run of the whole set in a single command does not finish on this host: `test_unwired_subject_check.py::test_the_real_tree_completes_...` meets the same cap in a grown worker and takes the worker down (it passes alone and in its part). Combined runs therefore do not count as results.

## Files Changed
src: `core/health_rule.py` (new), `engine/{apply,patches,killed_this_tick,world_dynamics}.py`, `engine/pipeline_phases/{actions,hardening,movement}.py`, `observability/{death_ledger,tick_facts}.py`. Registry: `mechanisms.yaml` (attributes_biology cites the rule). Docs: Bible ch01, `known_limitations.md`. Tests: the new files are named in Test Summary.

## Completion Summary
A body whose losses in a tick take its last health is dead at 0 HP, with the cause of the loss that took it, whatever heals share the tick. One module decides it.
