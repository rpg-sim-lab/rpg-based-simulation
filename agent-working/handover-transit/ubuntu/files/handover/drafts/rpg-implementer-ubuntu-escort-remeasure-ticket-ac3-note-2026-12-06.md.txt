# Draft (rpg-implementer-ubuntu, 2026-12-06): exact before/after for agent-working/tickets/todos/TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED.md

NOT applied. Base: the file as on origin/main d9e144669 and on my branch, blob sha256 34da8e146bb4aeb850c24dcd22dabfb06db33e962afad5e0ac241d05c50b5785. The ticket stays OPEN in todos/ and its Status, frontmatter and location do not change. No known-red file is touched. Authority: u24 rpg-planner ruling #1045 7453327418 (RE-MEASURE ticket: "the r5 §4 table goes into the ticket as observed with the cause not attributed; the follow-up trace is not wanted"; it "stays open, holding its 2 entries, until a multi-trial read from the new ticket, or until 12-31").

## Edit 1: Acceptance Criteria, item 3 (the only line that changes there)
BEFORE:
```
3. The urban contract-volume drop is explained by an executed read.
```
AFTER:
```
3. The urban contract-volume drop is recorded as observed (the r5 table under Implementation Notes, by body, executed); its cause is not attributed and no trace is wanted (u24 rpg-planner, #1045 7453327418: recruit-contract volume is economy and social depth, outside the RPG-core-first order, and urban s42 200t passes at the escorts head 4b2170703). If the drop shows up again on a later main, a new ticket is filed.
```

## Edit 2: Assumptions / Open Questions (the one sentence)
BEFORE:
```
Whether the drop is the surviving caravan escorts changing who fights and recruits, or something else.
```
AFTER:
```
Whether the drop is the surviving caravan escorts changing who fights and recruits, or something else: not attributed, and no trace is wanted (#1045 7453327418). The ticket stays open, holding its 2 known-red entries (urban s42 200t SOCIAL, frontier_living_world s123 200t COMBAT/NARRATIVE), until a multi-trial read from TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES or until 2026-12-31. Both tests PASS at the escorts head 4b2170703 on one trial; a single-trial pass is not a retirement (#1045 7453327418).
```

## Edit 3: Implementation Notes (currently empty); the text goes under the heading
BEFORE:
```
## Implementation Notes

## Test Summary
```
AFTER:
```
## Implementation Notes
Executed read, observed, cause not attributed (corpus pass r5, GO #1045 7452760467, seal /data/vboxuser/corpus-attribution/r5/out/SHA256SUMS sha256 ddce215ba1eef2039bd9cd1f0e9185c7148d0df82754f9a7188ef4e0f05aa628; the table is contract_volume.md in that folder, sha256 f2bb9b23d4ee62dc1d1cadd28576494fa5d8994dc641affbf3c81925335a763c). urban_political seed 42, 200 ticks, the same 30 bodies in both trees (shared ids 30, none only in one, none whose role or class differ), PRE = 096cd7414 (main before #1068) against T = 4f6acf795 (src, data and config equal to d9e144669, main after #1068):

| event type | PRE | T | change |
|---|---|---|---|
| contract_offer_created | 130 | 96 | -34 |
| contract_offer_accepted | 73 | 56 | -17 |
| contract_milestone_completed | 183 | 138 | -45 |
| contract_completed | 46 | 45 | -1 |
| contract_expired_offer | 50 | 37 | -13 |
| contract_lapsed | 0 | 0 | +0 |

All contracts are of kind recruit (offers 130/96, accepts 73/56, milestones 183/138, completed 46/45, expired 50/37 PRE/T). By body (offers + accepts + milestones): 17 bodies lose volume, 6 gain, 0 unchanged, net -96. The largest fall is entity 21 (a WARRIOR: offers 30 -> 3, accepts 25 -> 1, milestones 68 -> 3, delta -116), then entity 20 (-29); the largest gains are entities 19, 30 and 18 (+43, +39, +34). The full per-body table (25 rows) is in contract_volume.md. This names no cause: an event's entity_id is the body the event is logged on, the other party of a contract is not in the payload, and the table shows no body timeline that states a cause.

At the escorts head 4b2170703 (gate re-run, GO #1045 7452941874, seal /data/vboxuser/gate-rerun/out/SHA256SUMS sha256 caafc350436153e911853e881fd8a6d9b4f4996bf2e584c2117aa287616d2555), the urban s42 200t SOCIAL test (test_urban_political_seed42_200t_social_grade_stability) passes on its one trial (it failed at d9e144669 with SOCIAL 29.29 vs anchor 37.3). One trial per arm: this is not a retirement.

## Test Summary
```

## Notes for the committer
- Edit 1 and Edit 2 each replace one existing line; Edit 3 fills an empty section. Nothing else in the ticket changes.
- Numbers are copied from the sealed files named above (contract_volume.md; rerun.md of the gate seal for the URB42 verdict and the 29.29 / 37.3 values from r5's pass_report.md); nothing was re-run.
