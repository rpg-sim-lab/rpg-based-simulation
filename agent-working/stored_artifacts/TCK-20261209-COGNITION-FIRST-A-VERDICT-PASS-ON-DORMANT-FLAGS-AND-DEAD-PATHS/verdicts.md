---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS
phase: done
artifact_type: investigation
date: 2026-12-24
tags: [cognition, feature-flags]
---

> Approved by the owner as drafted, 2026-12-24 (#1093 8026826158, answers 5 to 8), including the deletion of the perception model (P27).

# Dormant flags and dead paths: proposed verdicts (v1)

rpg-designer, 2026-12-24, for rpg-planner. Ticket: TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS. The owner decides.
Input: inventory.md on origin/rpg-ubuntu-2-cognition-flag-inventory 29add8888 (59 items: 17 flags, 42 dead paths).

**Evidence: INSPECTED on origin/main c5a1ed39c, nothing run.** I repeated the name search over src, data, config and frontend for 57 names; every "no reader" or "test-only" claim I searched held. I read the code for F5, F12, F13, F14, P1, P11, P10, F9's outputs and F17's outputs. Everything else rests on the inventory's own check. Also read: lane C's static read of the flags (cognition_part_a/read2_a3_off_flags.v2.md, on main 40f51a393), which the inventory could not reach; it agrees on F3, F6, F10, F11 and F14.

## 1. Result

| | Flags | Dead paths |
|---|---|---|
| Cut | 9 | 39 |
| Rework in a named slice | 4 | 3 |
| Leave to the world track | 2 | 0 |
| Leave as is (deferred by the owner, or a tool) | 2 | 0 |
| **Total** | **17** | **42** |

**No flag is switched on.** The inventory proposed three (F9, F12, F13).

## 2. Where I differ from the inventory

| Item | Inventory | Mine | Why |
|---|---|---|---|
| **F13** habit bias on fighting style | switch on | **cut** | It records losses only (`success=False` is fixed in habit_phase.py), so a body only ever gets more timid, by up to 0.2 bravery, and never recovers. The visible effect is backwards: a frequent loser turns EVASIVE, and an evasive body retreats without taking the free swing. The rule is also written twice (movement.py, tactical.py). The idea moves to C5a as data: losses lower, and wins raise, how bold a body is |
| **P11** estimate_threat | rework into C5b | **cut** | It adds up how dangerous a REGION is. C5b judges how strong a BODY is. Nothing in the design needs it |
| **F5** memory update, with P19 | split, keep half | **cut whole** | Only combat losses reach it. The one live effect: after losing with no other cause found, the body scores hunting weak enemies 1.0 lower until 30 newer entries push that memory out. "Boost party trust" can never be produced, and the time urgencies have no reader. C5a's fight history by power band does this job properly. Cut the reader in adventure/scoring.py too. This confirms design B6 |
| **F12** creature territory | switch on | **cut** | Each goblin or orc near a camp slowly "matures" and then spawns another from nothing, with rates in a table of kind names. Births already run on their own cadence, and code must not hold kind lists (#715 7074277591) |
| **F9** world emergence | switch on | **world track** | The signals it writes on bodies (`exposed_world_signals`, `force_route_reevaluation`) have no reader. Switching it on adds cost and no behaviour |
| **F17** information hub | rework into C4 | **cut** | The event it emits has no reader and the other branch is inert; telling between bodies (C4) replaces it. **Keep the `information_providers` field:** paid information, lead contradiction and the entity index read it live. Only the flag, the propagation phase and the gated branch in engine/quests.py go |
| **P1** quest generation (scar, blocker) | rework into C2 | **cut**, with P2, P3 | A second quest model beside the live one in src/quests; TCK-20261123-A-BROKE-BODY-... says there is to be no second one. Add one line to the quest-pursuit ticket: scarred regions and missing materials are possible quest sources |
| **P10** process_rumor | rework into C4 | **cut** | Writes free-text beliefs; C4 has typed beliefs and its own telling rule |
| **P14** AmbitionProfile, **P15** altruism | rework (C3, C1) | **cut** | C3 stores ambitions elsewhere, and altruism is not one of the seven traits. A trait without a reader is not added (design B5) |
| **P22** SocialMemory count | fix, then decide | **cut** | Nothing writes the field, so there is nothing to fix. It closes TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-... |
| **P29** last_outcome, **P30** reserved_detour_depth | rework (C4, C2) | **cut** | Written, never read; neither design asks for them |
| **P7**, **P31** | rework (C5a, C2) | **cut, in that slice** | The slice writes its replacement; no code is reused |

## 3. The contested ones that stay

- **P32 directives: rework in C3.** The design drops the step from ambition to directive but keeps existing directives as inputs (section 15.4): a group objective becomes a candidate plan, and an avenge directive raises a vengeance ambition. Until C3 they do nothing.
- **P27 PerceptionModel: cut, but only if the owner reverses decision 8** (parked, not removed). What bodies perceive today comes from the live sense check; what they remember comes from known places, and later C4. Nothing reads this model.

## 4. All items

**Cut now**
- Flags: F3, F5 (with P19), F6, F10, F11, F12, F13, F14, F17.
- Dead paths: P1 to P6, P8 to P22 (P19 with F5), P24, P25, P28 to P30, P33 to P37, D1, D3, D4, D5. P27 waits for the owner.

**Cut inside a slice:** P7 (C5a), P23 and P31 (C2).

**Rework:** F4 (C5a), F7 (C4), F8 (C2; the per-tick pass goes, and its options become plan steps), F15 with P26 (C3), P32 (C3), P38 (C5a).

**World track:** F9; F16 (magical and demonic origins fit the owner's rule on fantasy kinds, #715 6966949325, but it fires only on a calamity tick).

**Leave:** F1 (boss, owner decision 14); F2 (audit tool; moving it is not worth a ticket).

## 5. How to land the cuts

1. **Cuts that move the state hash go in one PR**, so it moves once: F5, F13's habit memory, and P14 to P22 and P24 where the field is in the canonical dict. The ticket makes this an owner ask before code. They also change checkpoint fields. P23 moves it again later, with C2.
2. The other cuts are plain deletions with their tests.
3. **No trial run is needed first.** Design B6 asked for an A3 run before each verdict. That was for switching things on, and nothing is. Code that is off cannot be missed. So the whole trial ticket can go; the owner ordered it, so it is question 4 below.
   rpg-planner's conditions for the cut tickets: the hash-moving cuts land before or after slice 1's PR 1, never mixed with it; each cut also removes its row in docs/guides/feature_flags.md and marks its parity rows.
4. This is cognition code, so it waits for the same merges as slice 1 (#1093 8024823309).

## 6. For the owner

1. Approve the table: 48 cuts, 7 reworks, nothing switched on.
2. **Reverse decision 8 and delete the unused perception model?** Recommended: yes. The alternative is to keep it parked for the perception epic.
3. Allow one change of the state hash for the cut fields.
4. Drop the planned trial runs of the off flags (TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME)? You ordered them (#1045 7471392508, widened by 7471418804). Recommended: yes, nothing is being switched on. F9 and F16 get their own check when the world track starts.
