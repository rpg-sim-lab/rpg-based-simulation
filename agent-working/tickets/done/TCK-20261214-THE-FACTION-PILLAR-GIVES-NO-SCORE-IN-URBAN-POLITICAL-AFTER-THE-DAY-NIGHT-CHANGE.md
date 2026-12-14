---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE

## Title
The FACTION pillar gives no score in urban_political after the day/night change

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-40; layers 1

## Request Summary
Measured 2026-12-14 with kit df8b2aa9 (evidence/held-simq-cells-remeasure-kit b4f8dc62): after #1123 (day/night, 5f3a0d0f1) FACTION gives no score on urban_political_seed123_500t offset0 or any offset, and none on urban_political_seed42_1000t offset0 (3 of 8 offsets scored), where its parent 22a3deb6d scored. A pillar that stops scoring may be a scorer defect rather than behaviour.

## Scope
1. Find which FACTION input is missing for these two keys, from the kept rows and outputs.
2. Classify: scorer defect (fix it) or behaviour (record it).
3. Report before the 81-key re-anchor is judged.
4. Apply the same trace to the 22 rows the q3 re-anchor held (owner ruling #1093 7687718968): COGNITION 10, NARRATIVE 3, ECONOMY 3, COMBAT 3, SURVIVAL 3.

## Out of Scope
- Any `src/` change; re-anchoring; faction balance.

## Acceptance Criteria
- The missing input is named, with evidence. Met.
- A recorded behaviour finding the re-anchor cites. Met: the Completion Summary.
- The PR names its SimQ coverage. Met: no behaviour, scorer or fixture change.

## Related Tickets
- TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
- TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (#1123)
- TCK-20260806-SIMQ-FACTION-LIFECYCLE-TRAJECTORY

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE/

## Related Code Areas
- src/simulation_quality/quality_report.py, src/simulation_quality/scorers/faction.py, src/observability/event_shapers.py (FactionShaper)

## Assumptions / Open Questions
- Owner ruling #1093 7690021739: all 103 held rows (81 FACTION and the 22) stay at committed until the combat-disappearance ticket and the FACTION dead-rules fix land; then one re-anchor of those keys.

## Durable state, lifecycle and clocks
N/A: an investigation; nothing durable changes.

## Problem
FACTION stopped scoring on two urban_political keys after #1123.

## Approach
Count score records per run and event type from kept outputs, then classify.

## Revert Path
None needed: no code change.

## Implementation Notes
- No code change.
- Process slip: `held_trace.py` was a new analysis script over run outputs and was run without a host-queue ask (stdlib only, no `src` import, no simulation). No rerun needed (rpg-planner, 2026-12-14).
- Seen while reading the scorer: two FACTION rules can never score, on both sides of #1123, so they caused none of the flips. Filed as TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS.

## Test Summary
No tests run: no code, test or fixture change. The trace refuses a run whose record count differs from its row's event count; none did.

## Files Changed
- This ticket, its stored artifacts, TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS (filed), one limits line in docs/simulation_quality/quality_scoring_contract.md.

## Completion Summary
Behaviour finding, no code change. Under owner ruling #1093 7690021739 the held rows stay at committed until the combat ticket and the dead-rules fix land.

### The crossing
A pillar is `no-data` when a run has fewer than `min_events` = 3 score records (`src/simulation_quality/quality_report.py`, `has_data`). All 24 flips are a record count crossing that line. Every event type involved still appears in some after-run, so no emitter stopped. No scorer defect was found behind the flips. Before = f2c89cdaf (stamp `1213-002920`), after = 5f3a0d0f1 (stamp `1214-101356`); `k0` is the audit-mode run, `k1`..`k8` the offsets; in every run the record count equals the row's event count.

### FACTION (records, k0..k8)
| run_key | before | scored | after | scored | k0 change |
|---|---|---|---|---|---|
| urban_political_seed123_500t | 5,2,4,2,1,2,4,2,2 | 3/9 | 2,2,1,2,2,2,1,2,2 | 0/9 | transitions at 151, 268, 449 (and 2 `faction_trajectory_stagnant` at 449) become 145, 242 |
| urban_political_seed42_1000t | 6,4,4,4,4,4,4,4,4 | 9/9 | 2,2,2,2,5,2,5,5,2 | 3/9 | transitions at 348, 545, 563 (and 3 stagnant) become 289, 308 |

`faction_trajectory_stagnant` fires only on a diplomatic change more than 300 ticks after the faction is first seen, so it goes when the late changes go. In seed42 it still fires in the offsets with a third change at tick 399.

### The 22 held rows (records, k0..k8)
| run_key | pillar | before | after | what crosses (k0) |
|---|---|---|---|---|
| urban_political_seed42_1000t | COGNITION | 2,2,2,2,2,2,2,2,2 | 3,3,3,3,2,3,2,2,3 | `decision_divergence_detected` 0 to 1 |
| urban_political_seed123_1000t | COGNITION | 2,2,2,2,2,2,3,2,2 | 3,3,2,2,2,2,2,2,2 | `decision_divergence_detected` 0 to 1 |
| urban_political_seed456_1000t | COGNITION | 3,3,3,3,6,3,3,3,3 | 2,2,2,2,2,2,2,2,2 | `decision_divergence_detected` 1 to 0 |
| urban_political_seed42_2000t | COGNITION | 2,2,2,2,2,2,2,2,2 | 5,5,5,5,3,5,3,3,5 | `decision_divergence_detected` 0 to 3 |
| sandbox_world_seed42_2000t | COGNITION | 3,2,4,5,3,5,5,2,5 | 2,2,2,2,2,2,2,2,2 | `decision_divergence_detected` 1 to 0 |
| frontier_extended_seed42_200t | COGNITION | 3,3,3,3,3,3,3,3,3 | 2,2,2,2,2,2,2,2,2 | `decision_divergence_detected` 1 to 0 |
| hero_guild_routing_seed42_500t | COGNITION | 2,2,2,2,2,2,2,2,2 | 5,5,5,5,5,5,5,5,5 | `decision_divergence_detected` 2 to 5 |
| hero_guild_routing_seed42_1000t | COGNITION | 2,2,2,2,2,2,2,2,2 | 5,5,5,5,5,5,5,5,5 | `decision_divergence_detected` 2 to 5 |
| generated_frontier_3_42_seed42_200t | COGNITION | 3,3,3,2,3,3,3,3,3 | 2,2,2,2,2,2,2,2,2 | `decision_divergence_detected` 1 to 0 |
| generated_frontier_3_42_seed42_1000t | COGNITION | 5,5,5,2,5,6,5,7,7 | 2,2,2,2,2,3,3,2,2 | `decision_divergence_detected` 3 to 0 |
| dungeon_crawl_seed42_2000t | NARRATIVE | 0 in all 9 | 6 in all 9 | `world_emergence_event` 0 to 6 |
| dungeon_crawl_seed123_2000t | NARRATIVE | 0 in all 9 | 5 in all 9 | `world_emergence_event` 0 to 5 |
| dungeon_crawl_seed456_2000t | NARRATIVE | 0 in all 9 | 6 in all 9 | `world_emergence_event` 0 to 6 |
| highland_traverse_seed42_200t | ECONOMY | 1 in all 9 | 3 in all 9 | `gold_transferred` 1 to 3 |
| highland_traverse_seed456_200t | ECONOMY | 1 in all 9 | 3 in all 9 | `gold_transferred` 1 to 3 |
| swamp_border_world_seed42_200t | ECONOMY | 2 in all 9 | 4 in all 9 | harvests 2 to 3, plus 1 `conservation_law_verified` |
| highland_traverse_seed42_200t | SURVIVAL | 1 in all 9 | 3 in all 9 | `body_died` 1 to 3 |
| highland_traverse_seed456_200t | SURVIVAL | 1 in all 9 | 3 in all 9 | `body_died` 1 to 3 |
| simq_routing_test_seed123_500t | SURVIVAL | 2 in all 9 | 4 in all 9 | `body_died` 2 to 4 |
| resource_dense_basin_seed123_200t | COMBAT | 1 in all 9 | 3 in all 9 | `combat_initiated` 1 to 3 |
| sandbox_world_seed42_1000t | COMBAT | 7,5,5,5,7,5,5,6,5 | 0,4,0,0,0,0,0,5,2 | 7 combat records to 0 |
| unit_faction_tension_seed42_1000t | COMBAT | 7,5,5,5,7,5,5,6,5 | 0,4,0,0,0,0,0,5,2 | 7 combat records to 0 (counts identical to sandbox_world) |

The two COGNITION records that are always present are `belief_updated` and `self_model_updated`, both at tick 1.

### Unstable after (a score in some runs only)
FACTION urban_political s42_1000t 3/9; COMBAT sandbox_world and unit_faction_tension s42_1000t 2/9; COGNITION urban_political s42_1000t 6/9, urban_political s123_1000t 2/9, generated_frontier_3_42 s42_1000t 2/9.

### Not established
- Why factions change diplomacy earlier and less often after #1123 (the kept outputs hold no tension history).
- Why combat records vanish in 6 of 9 runs of sandbox_world and unit_faction_tension s42_1000t (traced separately by lane B).
