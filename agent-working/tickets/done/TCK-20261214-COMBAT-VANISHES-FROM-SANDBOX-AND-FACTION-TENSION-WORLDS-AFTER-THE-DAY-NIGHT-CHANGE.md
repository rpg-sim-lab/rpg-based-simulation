---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE

## Title
Combat vanishes from sandbox_world and unit_faction_tension (seed 42, 1000 ticks) in 6 of 9 runs after the day/night change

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
files 3; src 0-60; layers 2

## Request Summary
Found by the FACTION trace (lane A, 2026-12-14; script /mnt/data2/rpg-measure/faction-trace/held_trace.py 6d5cca7c, output held_trace.out 5f28dc01). Kept runs: before = stamp 1213-002920 on f2c89cdaf, after = stamp 1214-101356 on 5f3a0d0f1 (#1123 day/night), offsets k0..k8.
- sandbox_world_seed42_1000t and unit_faction_tension_seed42_1000t (identical counts): COMBAT score records go from 5-7 per run before to 0 in 6 of 9 runs after. The COMBAT pillar then gives no score, so these are 2 of the 22 rows held by the owner ruling (#1093 7687718968, correction 7687902546).
- Owner ruling #1093 7690021739: all 103 held SimQ rows stay at their committed values until this ticket and the FACTION dead-rules fix land, then one re-anchor of those keys.
- Combat is RPG core (owner 11-24): a world where combat stops in most runs is a behaviour signal, not only a scoring artefact.

## Scope
1. From the kept outputs (no new simulation unless they are not enough, with its own ask), find what stops the fights: no hostile encounters (entities asleep or apart at the old fight times), encounters without an engage decision, or engagements that no longer emit combat_initiated.
2. Classify: defect (fix it, with a test that reproduces the no-combat case) or intended day/night behaviour (record it in docs/mechanics/02_combat_laws.md or the day/night doc, and in the re-anchor's held-rows note).
3. If fixed: re-measure the SimQ anchors for both keys.

## Out of Scope
- Combat balance and tuning.
- The other held rows (FACTION trace ticket) and the FACTION dead-rules defect.

## Acceptance Criteria
- The cause is named with evidence from the run outputs.
- Either a fix with a reproducing test plus a re-measured SimQ anchor sample on both keys, or a recorded behaviour finding with its doc line.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE (the trace that found it)
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (#1125)
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (#1123)
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT (the other combat change after #1123)
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS (worked after this one)
- TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED (seen in the same recordings)

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE/
- Kit: branch evidence/combat-vanishes-capture-kit a7fb0a4b108cc362abe213c3e269f0d2770c16fe (never for main)
- Recordings, kept for the town/beast-pack ticket: /mnt/data2/rpg-measure/combat-trace/1214-134525
- /mnt/data2/rpg-measure/faction-trace/held_trace.out
- /mnt/data2/rpg-measure/simq-reanchor-kit/1214-101356/apply_ruled/held_22.tsv

## Related Code Areas
- src/domains/combat_engagement/
- src/simulation_quality/ (COMBAT scorer inputs)

## Assumptions / Open Questions
- Assumes the kept outputs hold enough positions/decisions to tell "never met" from "met, no fight"; if not, one small re-run needs its own ask.

## Durable state, lifecycle and clocks
N/A for the investigation; a fix that touches activity periods must keep the day/night clock rules of #1123.

## Problem
After #1123, two seed-42 worlds lose all combat records in most runs, so COMBAT stops scoring there. The fights in question are hunts, held to a 10-tile reach (src/ai/goals/opening_steps.py:108, src/engine/tactical.py:255).

## Approach
Trace the kept runs first, then decide between a fix and a recorded behaviour finding.

## Revert Path
A fix reverts as one commit; a behaviour finding is doc-only.

## Implementation Notes
Finding: behaviour, not a combat defect (accepted by rpg-planner, 2026-12-14). No src change.

The lost fights are hunts. Every damaging hit in every recorded run, both shas, is town_council on wild_fauna with attacker hunger 40 or more. In the lost runs the hunters never get game within reach: not "no engage decision" and not "no emission" (no full-HP damaging hit lacks combat_initiated).

COMBAT records per offset (both keys), and, for k1..k7, damaging hits and awake-hungry town/game pair-ticks within 10 tiles (sandbox key; the other key reports the same):

| k | records before | records after | hits before | hits after | hungry pairs in reach before | after |
|---|---|---|---|---|---|---|
| 0 | 7 | 0 | not recorded | not recorded | not recorded | not recorded |
| 1 | 5 | 4 | 7 | 5 | 2263 | 945 |
| 2 | 5 | 0 | 4 | 0 | 309 | 0 |
| 3 | 5 | 0 | 4 | 0 | 309 | 0 |
| 4 | 7 | 0 | 6 | 0 | 1440 | 0 |
| 5 | 5 | 0 | 4 | 0 | 309 | 0 |
| 6 | 5 | 0 | 4 | 0 | 309 | 0 |
| 7 | 6 | 5 | 5 | 6 | 1170 | 575 |
| 8 | 5 | 2 | not recorded | not recorded | not recorded | not recorded |

- Never met (after k2..k6): 0 hungry pair-ticks within 10; the closest is 11.3 tiles. Game sits at resource nodes east of town; in the same offset before, e23 leaves its node about t600 and is near town by t650, after it stays at (49,22) from t500. Town bodies are also hungry less (36% against 76% of body-ticks in t800-899, k2).
- First before/after divergence (k1, k2, k7 alike): t56, e7 position [15,29] -> [15,30], e13 [16,30] -> [15,29]. The #1123 rule behind it is not traced.
- Offset groups on the recorded fields (position, HP, sleep, hunger, task, engagement decisions, combat updates), k1..k7, same for both keys: before {1},{2,3,5,6},{4},{7}; after {1},{2,3,4,5,6},{7}. First differing tick: before k1/k2 631, k1/k4 631, k2/k4 751, any/k7 601; after k1/k2 631, k1/k7 601, k2/k7 601. The kept end_state_hash differs for every k1..k8, so these are not identical runs: the seed changes other state, but for some k not movement or combat.
- Also seen, on both shas, and filed apart: town and wild_beast_pack choose to engage and stand adjacent but never damage each other.

Run log: queue job q6 stopped rc 30 at mypy (one missing annotation in the recorder) before any run; q7 ran rc 0. Free space on /mnt/data2 fell to 6.1G during q7, under the kit's 7G floor, which is checked only at start; no harm.

## Test Summary
No code change; no tests run. Recorded reruns: 28/28 rc 0 and end_state_hash equal to the kept run; mypy on the recorder clean.
Outputs: combat_trace.out 4eb5b554, analyse.out 4ee96db5, analyse_hunt.out 0be8ab5f, analyse_offsets.out a8aa117b, mypy.out 5d4b6d28.

## Files Changed
- docs/mechanics/02_combat_laws.md (one limit line on the reach of a hunt)
- this ticket and its stored artifacts

## Completion Summary
Combat vanished in these two worlds because their only fights are hunts, and after #1123 moved bodies differently the hungry hunters of the lost runs never had game within 10 tiles. Recorded as behaviour with a limit line in ch02 §7. SimQ coverage: no anchor changes; COMBAT on these two keys rests on a few distinct movement trajectories, not nine independent samples.
