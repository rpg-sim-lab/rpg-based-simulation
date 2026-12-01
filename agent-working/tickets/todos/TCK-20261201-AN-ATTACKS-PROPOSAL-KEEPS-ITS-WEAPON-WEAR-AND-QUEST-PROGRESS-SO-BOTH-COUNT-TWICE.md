---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
phase: open
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

## Title
An attack's proposal keeps its weapon wear and quest progress, so both may count twice

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-01, "to reproduce", on rpg-designer's finding (drafts/rpg-designer-zero-hp-kit-z2-paid-reward-ruling.md, b4d6d38d). INSPECTED on bb1e4a661, nothing executed. Unclassified: HARD or not is for the owner after a repro.

- An ENTITY_ACT runs execute_action twice: a proposal on the tick-start state (executor.py:155, worker_logic.py:40), then ActionRoutingPhase (actions.py:291) on the sliding state. TrustBoundaryPhase.strip drops KILL_REWARD and combat, inventory, readiness, biological and position from the proposal, but not `equipment`, and it keeps quest.progress_delta ("safe quest progress").
- The proposal's update for the attacker carries both: equipment MAIN_HAND -1.0 (combat_actions.execute_attack) and, on a kill, quest progress_delta 1.0. ActionRoutingPhase merges the authoritative result on top; EquipmentUpdate.merge and QuestUpdate.merge both sum.
- Expected from the reading: a landed ordinary ATTACK wears the weapon -2.0 (ch02 section 3 says -1.0), and a HUNT kill advances a quest by 2. A swing the routing then refuses may still wear -1.0. Skills and AOE not read.
- 2026-12-01, services-stage and interaction rows (designer 7c86751e; data executed, #715 7296140596; out cabc8d8d, 66760a9b; code inspected): SELL's surviving copy is the PROPOSAL's. The routing's working body has already had the proposal's transfer applied (patches.py:492), so plan_sale finds no ore. Condition 1 stays a STOP until row S1 (transfers emptied at the strip's output; expect A0 B0 C1 D1, +25/-3/-27/+3). The routing is the one consumer the reader grep missed; its removal is intended. Conditions 2 and 3 (WORK, corpse EAT) are met on main. I1 was NOT EXERCISED (the read-only view dropped the stun), I2 NOT PRODUCED: both are rebuilt with S1 in one new short S9, and both are BLOCKER before the strip covers `interaction`. B1 is its own ticket.
- 2026-12-01, owner answer on services: "Same branch (Recommended)", #715 7296111331. Strip rows executed (#715 7297213349, out d45eb2bf): S1 equals expected, I1 and I2 as predicted; condition 1 and the main-side BLOCKERs are met. CORRECTION (designer f7360bf1): the strip runs in the kernel before refine, so the compactor prunes an empty InteractionUpdate; the rule is `replace(interaction, progress_delta=0.0)`. actor_validity also reads the proposal's transfers/interaction; the designer rules the kept task keeps its rejection. The owner's terms say "any consumer = STOP": both consumers (routing, actor_validity) go to the lead, who decides whether the owner is told before code. No strip code until the corrected plan is with the designer and both death fixes have landed.
- 2026-12-01: owner "Accept the ruling (Recommended)" on the two consumers, #715 7297622212; row E is a BLOCKER before merge and both consumers go in the S10. Bed-claim rows (7297632036, af231cd9): lodged_in_set stays KEPT, the branch isn't widened; row R REPORTED, R control a BLOCKER (one claim, one accepted REST, 20->10, inn +10). Claim-before-grant filed as its own P3 ticket. Plan text cleared by the designer once lodged_in_set reads KEPT.
- 2026-12-01, N1 (designer 9a993893, by reading): on main the proposal's `new_position` makes an ordinary lodger beside an inn a GLOBAL_PROPOSAL UNTRUSTED_DIRECT_MOVEMENT rejection and sets `last_failure_reason`; the strip drops `new_position` (outside navigation), so both go. It is a belief path, not a log entry: information/phase.py:130 can make a claim_failed_search from it. Owner fyi #715 7300011852 (within 7286920627): disclosed in ticket, divergence and S10; row N1; the own job REPORTS failed-search observations from lodging and lead contradictions, BASE vs FIX. Anything beyond is a STOP.

## Scope
1. **Repro first (executed), on current main:** a kernel-level test, one attacker with a MAIN_HAND item and an active HUNT quest, one ordinary ATTACK that kills, through the real tick; read durability and progress before and after. Expected if right: -2.0 and +2; if wrong: -1.0 and +1. Add a landed non-kill attack, a refused swing, a skill and an AOE, and a control attack that misses.
2. If it repeats: a ch02 parity divergence, the owner decides HARD or not and the fix; only then code.

## Out of Scope
- Any fix before the repro and the owner's word. Not part of the zero-hp or heals branches and not a pin cause for them.

## Acceptance Criteria
- The repro is executed and recorded per row; if it doesn't repeat, closed with the line that prevents it.

## Related Tickets
- TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD, TCK-20261109-RESOLVE-ATTACK-IS-CALLED-TWICE-PER-TICK-FOR-ONE-HIT-AND-ONLY-ONE-RESULT-REACHES-HP
- TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP (found reading its Z2 counter)
- overlap scan: search_docs (durability twice, trust boundary strip, quest double count): no open ticket; TCK-20260501-PH8-DURABILITY-CRAFTING and TCK-20260808-ENTITY-EQUIPMENT-OBSERVABILITY-GAP are done and don't cover it.

## Related Docs
- docs/mechanics/02_combat_laws.md section 3

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/executor.py, src/engine/worker_logic.py, src/engine/pipeline_phases/trust.py, src/engine/pipeline_phases/actions.py, src/engine/domain/combat_actions.py

## Assumptions / Open Questions
- Cause inferred until the repro.

## Durable state, lifecycle and clocks
- None new.

## Problem
## Approach
## Revert Path
## Implementation Notes
- 2026-12-01: designer's service ruling (drafts/rpg-designer-act-proposal-services-paid-twice-ruling.md, 95023cce): INTERACT, EAT carried and inn, REST and REPAIR are doubled by this cause; the owner decides (ask m1close/services_paid_twice_owner_ask.md) whether the strip also drops resource_transfers and interaction. Linked: TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD and TCK-20261109-RESOLVE-ATTACK-IS-CALLED-TWICE-PER-TICK-FOR-ONE-HIT-AND-ONLY-ONE-RESULT-REACHES-HP (no duplicate filed). BLOCKER before code for transfers: which copy of SELL survives, WORK at its paying tick, corpse meal, reader grep; P6 in the own job.
- 2026-12-01: V1/V2 (executed by lane A, S9 #715 7287181288; script 1d01d903, out bfa7930d; frontier_living_world s42, one body, one tick): INTERACT progress +2; EAT carried eats 2 rations (hunger -59.95), 2 CARRIED_FOOD intents accepted; EAT at an inn charges 10 (2 x 5) and adds to the building 10; REST charges 20 (2 x 10); REPAIR charges 60 (2 x 30), durability 40 to 100; no transaction_id anywhere and no IDEMPOTENCY_VIOLATION. SELL single. SLEEP and WORK show no resolver intent (their changes are read from the dumps and not interpreted). A doubled payment goes to the owner before any change (the lead's condition); the designer rules first.
- 2026-12-01: OWNER: M1, after both death fixes land and before item 4's reader slices (#715 7286920627, ask b4cd03e6; the ask was then reworded by the designer to 47887af8 with no option or fact changed). One commit in trust.py (ENTITY_ACT allowlist strip); the kept/dropped table in the plan first, a reader of a dropped field = STOP to the designer; measures P1-P4 and L1; a repin is a new owner ask.
- 2026-12-01: addendum rows (executed by lane A, S9 #715 7286877375; script 30c827ef, out f190684b, registry restored): CAUSE AS READ. S5' (cooldown patched to 0): the skill lands (victim 1000 to 972, wear -2.0). S6' (cooldown just ended): refused SKILL_ON_COOLDOWN, wear -1.0, stamina 100 to 90. So a ready skill is refused by its own proposal's cooldown.
- 2026-12-01: designer's addendum (300e4b2e). HARD candidate yes, after one more pair: S5' (power_strike's cooldown patched to 0: must land, wear -2.0) and S6' (cooldown that just ended: must be refused like S1'); else STOP. S2' is NOT EXERCISED (the posture ended the task at t3). Withdrawn: "the held task retries for ever" and "each try costs stamina". R2: a refused fighter gets a HUNT step for a kill it didn't make. Row D belongs to TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR; its expectation is 0.0 here.
- 2026-12-01: skill rows (executed by lane A, S9 #715 7286733194; script 5afbf467, out a682d997): printed verdict AS READ (S1' refused SKILL_ON_COOLDOWN with durability 99 and cooldown set; S2' the held skill never lands in 8 ticks; C' lands on the tick-start state). Caveats: from t3 on S2' is refused as ACTION_WITHHELD_BY_POSTURE, not cooldown, and stamina stayed 100. R2 (attacker 2 adjacent, refused on the dead victim): durability -1.0 and quest +1.0, so a refused swing does wear and count. D: defender 0.0 per slot, placeholder items, proves nothing. Exposure in the gate worlds not shown (0 learned skills at t0).
- 2026-12-01: rpg-designer's ruling (drafts/rpg-designer-act-proposal-applied-twice-ruling.md, 8020e8fb). One law, RPG-AUTH-001 (a proposal keeps only task, navigation, interaction intents), one cause. Class: a SKILL that can't land is a HARD candidate, recommended for M1 if rows S1', S2', C' hold (row S: the proposal's own cooldown makes the routing refuse SKILL_ON_COOLDOWN, so a skill may never land); wear -2.0 and HUNT +2 are correctness bugs fixed by the same change. Corrections to the rows above: R didn't exercise a refused swing (attacker 2 was out of range), M isn't a control, S isn't failed-skill wear. Fix: an allowlist strip in trust.py for ENTITY_ACT only (task, navigation, interaction, unblocked transfers); before code a per-action field table; a reader of a dropped field = STOP. Tests 6, measure P1-P4 + L1, pins and revert are in the file. Owner ask after S1', S2', C'.
- 2026-12-01: REPRODUCED (executed by lane A, S9 #715 7286311994; script e9031669, tree bb1e4a661, out_wear_quest.json 79ec3982; recounted by rpg-planner). Kill: durability -2.0, quest +2.0. Landed non-kill: -2.0. Refused swing: attacker 1 -2.0 and +2, attacker 2 (refused) 0.0. AOE kill: durability 0.0, quest +2.0. Skill: NOT PRODUCED (no hp lost; durability -1.0). Miss control didn't miss (evasion 1.0 still lost hp), so it's no control. One seed, bare state. Classification and fix: the owner, via rpg-designer.
## Test Summary
## Files Changed
## Completion Summary
