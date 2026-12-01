---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
phase: done
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

## Title
An attack's proposal keeps its weapon wear and quest progress, so both may count twice

## Status
DONE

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
- Left out on purpose, each its own ticket: the armed body's health and stamina refill on a level-less XP gain (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA); an ordinary attack never wearing the defender's armour (TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR); the town fallback resetting a gatherer that carries an item (TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM); the bed claim made before the bed is granted (TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED); the still body that gathers without acting, the evictable new opponent model and the unlocated coin-total drop (the three stage 1 follow-up tickets). Not part of the zero-hp or heals branches and not a pin cause for them.

## Acceptance Criteria
- The repro is executed and recorded per row (red on main b7ae07560 and 86cf91782, green on the branch) and the cause is one law: an ENTITY_ACT's worker proposal keeps only its allowlist, so the routing's effects count once. DONE: red-first compare a3976ba1 and the rerun dbdaaa8b; green run 113/113 (green5 compare 7b69751c) and the chain (compare b58a1938) with 0 reds.
- One wear per landed swing, one HUNT step per kill, a learned ready skill lands once, a service is delivered and charged once, an invalid actor's proposal leaves nothing behind (rows K, N, A, R2, S1, S1u, S2, S3, C1, C2, C3, E, V1, and the services rows). DONE by the test files listed under Test Summary.
- Both later consumers of the proposal's fields are named and proven: the routing (intended removal) and actor_validity (kept; row E BLOCKER met, owner 7297622212). DONE.
- The disclosed behaviour changes are written in divergence 2.257, docs/engine/known_limitations.md and the PR body: N1 (7300011852), the interruption line, the proposal's lodged_in_set, gather slower. DONE.
- Owner answers on the two windows and the extractor pin (7302802674) applied in one commit. DONE.
- Not in this ticket: the armed-body refill (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA), the armour wear (TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR), the bed-claim shield, B1, the town fallback reset (TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM).

## Related Tickets
- TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD, TCK-20261109-RESOLVE-ATTACK-IS-CALLED-TWICE-PER-TICK-FOR-ONE-HIT-AND-ONLY-ONE-RESULT-REACHES-HP
- TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP (found reading its Z2 counter)
- overlap scan: search_docs (durability twice, trust boundary strip, quest double count): no open ticket; TCK-20260501-PH8-DURABILITY-CRAFTING and TCK-20260808-ENTITY-EQUIPMENT-OBSERVABILITY-GAP are done and don't cover it.

## Related Docs
- docs/mechanics/02_combat_laws.md section 3

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE/ (plan.md, investigation.md, test_plan.md, kept_dropped_table.md)

## Related Code Areas
- src/engine/executor.py, src/engine/worker_logic.py, src/engine/pipeline_phases/trust.py, src/engine/pipeline_phases/actions.py, src/engine/domain/combat_actions.py

## Assumptions / Open Questions
- Cause inferred until the repro.

## Durable state, lifecycle and clocks
- None new.

## Problem
An ENTITY_ACT work item ran `execute_action` twice: as a worker PROPOSAL on the tick-start state and again in ActionRoutingPhase on the sliding state, and what the proposal kept was counted twice. Executed on main: weapon wear -2.0 and a HUNT quest +2 for a kill; AOE quest +2; a SKILL never landed (the proposal's cooldown made the routing refuse it); stamina and combat learning twice; an inn meal, a bed and a repair charged twice; interaction progress +2; a refused or stunned or killed actor's proposal kept its effects; ALLOCATE_AP spent two points for one.

## Approach
One allowlist, one kernel line: `strip_act_proposal` (src/engine/pipeline_phases/trust.py) keeps `entity_id`, `task`, `navigation` (with `lodged_in_set`) and `interaction` with `progress_delta=0` (an int), `resource_transfers=[]`, every other EntityUpdate field its declared default; `authoritative_result_update(result, tick)` applies it to a result whose work id is the ENTITY_ACT packet id of its own entity and returns any other result's update as the same object; `Kernel._phase_resolution` calls it in one line, before the kernel's own grief write. Docs, divergence 2.257, parity COMB-365, PROG-077, the mechanisms note and known_limitations follow in their own commits; the two test windows (660, 530) and the regenerated extractor pin (kernel_runs.jsonl e55e9e5e) are one owner-approved commit (7302802674).

## Revert Path
Revert the src commits (b37b8f6f the strip and the kernel line, with the annotation 0f04719c and the int fix 76aa09b8) and the owner-approved commit 0264cc0c (windows and pin); the docs commits revert with them. The strip is the kernel's one line plus one trust.py function, so one revert of the src range undoes the behaviour; the tests then go red as on main (red-first compare a3976ba1).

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
Executed (lane A, S9s on #715): red-first on main b7ae07560 (compare a3976ba1, rerun dbdaaa8b, S1u on main d0c65e93); green run 113/113 on 2bebc51e (green4 compare 7b69751c) and green5 on 0264cc0c (out d9c50003, junit f5bdc220, compare 7b69751c, 113 of 113); the chain on 0264cc0c (compare b58a1938: 7729 testcases, 0 reds, mypy, code-health, import contracts 17 kept, 0 broken); diagnostics v3 (summary 44623c15: progress int on both arms, windows 660/530 green); regeneration check (compare 75f8e611, 12 passed). Files: tests/unit/pipeline/test_trust_boundary_act_allowlist.py, tests/mechanic_scenarios/test_act_proposal_{effects_once,interaction_once,invalid_actor_row_e,origin_rule,services_once}_through_the_real_tick.py, tests/helpers/act_proposal_scenes.py.

## Files Changed
src/engine/kernel.py, src/engine/pipeline_phases/trust.py, src/engine/lodging.py (comment), src/engine/work_shift.py (comment); docs/engine/authoritative_pipeline.md, docs/engine/authoritative_mutation_pipeline_contract.md, docs/engine/known_limitations.md, docs/guidelines/intentional_divergences.md (2.257), docs/mechanics/02_combat_laws.md, docs/mechanics/03_economic_laws.md, docs/parity_ledger/combat_movement.yaml (COMB-365), docs/parity_ledger/progression.yaml (PROG-077), docs/brainstorm/mechanism_verification_view.md, registries/mechanisms.yaml; tests (above) and tests/mechanic_scenarios/test_forage_loop_wild_food.py (WINDOW), test_grazing_on_plant_cover.py (ticks), tests/fixtures/event_extractor_characterization/kernel_runs.jsonl (the pin); agent-working: the ticket, stored artifacts, working log, monitoring shards.

## Completion Summary
An ENTITY_ACT's effects are now made once: the worker's proposal keeps only its task, navigation and an interaction without progress, and the routing makes the act. Divergence 2.257 (Bug Fix).
Known gap: two later consumers of the proposal's fields were found and owned (7297622212): the action routing applied the proposal's transfers through its working body (removed on purpose) and actor_validity reads the task and interaction (kept); row E (a stunned or killed actor leaves nothing behind) is met.
Known gap: N1 (owner fyi 7300011852): a lodger standing beside an inn no longer gets a false GLOBAL_PROPOSAL (UNTRUSTED_DIRECT_MOVEMENT) and last_failure_reason; information/phase.py:130 could turn that code into a claim_failed_search observation (a belief path); no frequency claim.
Known gap: the function the plan called one is two functions in trust.py (`strip_act_proposal` and `authoritative_result_update`), so the kernel stays at its complexity ceiling.
Known gap: an armed body's hp and stamina refill to max on any identity update with a stat recalculation (a kill's XP, a skill's cooldown); K's and the armed S1's stamina are not claimed here (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA).
Known gap: an interruption loses all gather progress, and a longer gather meets more of them (by reading and timing, not executed as the cause: the strategic town fallback; TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM).
Known gap: gathering is slower (a gather takes 8 acts and about 88 ticks where main took 4 and about 44, in the staged scene, uninterrupted); in a living world the numbers are reported by stage 1 (no cause claimed): Gather, reported, one seed, different histories: completed 42 -> 55, 191 -> 193, 24 -> 27; mean ticks 33 -> 57, 33.5 -> 83.9, 45.9 -> 33.9. Starvation, deaths 0 on every arm: bodies/body-ticks crowded 3/879 -> 4/1005, frontier 14/19414 -> 15/19262, urban 7/2895 -> 5/877. In a living world more than half the gathering progress comes without acts, on both versions; the fix changes only the part made of acts (diag 09752884 / 6bf1c93d). Those numbers go to the owner before the merge.
Known gap: Stage 1 (one seed, three worlds, judge.txt 1ece0a21, 87 rows): one FAIL, P5 on frontier at tick 872, an UNDECIDABLE eviction at the opponent-memory cap, pre-existing by reading and not executed on main; a kit defect counted it as a FAIL and the row stays as printed (designer: one FAIL row, read as a kit mis-count of an evicted key, trace 04d0ebb8; 874 rows: 0 wins executed, the eviction's shape by arithmetic; never read as P5 PASS for that cell). P4 and P6a PASS in all three worlds; P5 PASS in crowded and urban. NOT EXERCISED and not claimed by stage 1: P1, P1r, P2, P3/L1, P6b (0 rows or 0 doubles on BASE); the red-first and tick tests carry those claims.
Follow-ups (own tickets): TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING, TCK-20261201-A-NEWLY-LEARNED-OPPONENT-MODEL-CAN-BE-EVICTED-THE-SAME-TICK-BY-A-LOWER-SALIENCE-OBSERVATION, TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED.
Known gap: the pinned extractor output moved for lifecycle_full_coverage_world from call 70 (202 of 3200 outputs; first: body 13's resource_harvested at tick 71); calls after 70 are not traced one by one.
Known gap: the proposal's navigation keeps `lodged_in_set`, so a refused or stunned body's proposal can still lodge it (TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED).
Services: an inn meal, a bed and a repair were charged twice on main (executed); each is now charged once; SELL's surviving copy was the proposal's and is now the routing's; a wage and a corpse meal had a refused second copy.
Closed 2026-12-01 on head 0264cc0c; the PR number is recorded on #715 when the lead opens it.
