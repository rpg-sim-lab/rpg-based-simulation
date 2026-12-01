---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
artifact_type: plan
tags: []
---

# Plan: the ENTITY_ACT proposal keeps only its allowlist (M1; own branch after both death fixes, before item 4's reader slices)

Written by rpg-implementer, 2026-12-01. PLAN ONLY. Designer 8020e8fb section 4 and addendum 300e4b2e; owner #715 7286920627. Revert: ONE commit in trust.py (plus the origin marker, S-1).

## Change (blocked until the STOP findings S-1 and S-2 of the investigation are ruled)
1. In `TrustBoundaryPhase.strip` (pipeline_phases/trust.py), for an ENTITY_ACT PROPOSAL keep only task, navigation, interaction and the already-unblocked resource_transfers (the three kept intents of RPG-AUTH-001); drop everything else by default (an allowlist, so a field added to EntityUpdate is dropped unless listed).
2. HOW the proposal is told from a brain decision is NOT decided here (S-1): options for the designer to rule, not mine: (a) a typed origin marker the executor and worker_logic set when they build the act proposal and the strip reads; (b) apply the allowlist where the proposal is built (executor.py:166, worker_logic.py:40-46) instead of at the boundary (the boundary then keeps today's behaviour for everything else); (c) key on the update's origin work item if the packet is available. Each changes where "the boundary is the one place the law names" lives.
3. Docs in the same change: ch02 section 3 (wear -1.0 per landed swing, once), the HUNT-count sentence in quest_contract (one kill, one step), PROG-077 and the skill rows, a divergence (Bug Fix) listing the paths of section 5 of the investigation, `docs/engine/authoritative_pipeline.md` Trust Boundary text (it already says the stage preserves only the core Intents), parity rows.

## Tests (ruling section 6) mapped to files; each red first on a scratch copy of main, through the real tick (Kernel.tick_once, the repro shape of wear_quest_twice_repro.py) and the worker path (worker_logic) as well as LocalSequentialExecutor
- NEW tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py: K -1.0/+1; N -1.0/0; A +1 (quest once); R2 (attacker 2 at (12,10), refused on the dead target) 0.0/0; D defender armour -0.5 per slot per hit unchanged (a placeholder item id must be a real catalog item: the repro's ids were not read); S1 a ready skill lands once (hp lost, cooldown set, stamina drained ONCE, wear -1.0); S2 the same skill again before its cooldown is refused and costs no wear or stamina; S3 the same held task lands again after the cooldown; unchanged-rows EAT, REST, SLEEP, SELL, WORK (one delivery, one price each) on main and branch.
- NEW tests/unit/pipeline/test_trust_boundary_act_allowlist.py: a field added to EntityUpdate is dropped for an ENTITY_ACT proposal unless listed; the kept fields are exactly task, navigation, interaction, unblocked transfers; the brain decision (S-1's origin rule) keeps every field it keeps today.
- Mutant (inside the mechanic test): drop the strip: K, A and S1 go red.
- Existing files to run: tests/unit/pipeline and tests/unit/engine trust tests (test_trust_boundary*), tests/mechanic_scenarios/test_hunting*, the quest tests, tests/architecture, the three gate worlds' pins (they move widely: each moved pin names its first differing tick and the actor and action there; any other cause = STOP to the designer).
- Liveness L1 test: a held SKILL task refused for cooldown ends or waits per the ruling's section 5 (check after the fix: with the cooldown real, does the held task end or wait; if it waits, is ATTACK ever chosen).

## Measure (ruling section 8; 3 gate worlds x s42 x 5000 t, BASE and FIX, ONE spy, reusing the Z/R spy's shape: wrap ResourceTransferIntent, equipment and quest update application, and the skill dispatch counters)
- P1 HARD: per accepted act, the attacker's MAIN_HAND durability change by act: 0 rows with -2.0 (ATTACK, SKILL).
- P2 HARD: HUNT progress steps per credited kill: all 1.
- P3: skills dispatched, landed, refused by reason, BASE and FIX; FIX landed > 0 if FIX dispatched > 0; 0 dispatched on both = NOT EXERCISED (the rows carry it). No gate-world body dump shows a learned skill at t0 (investigation of the exposure search: 38/55/30 bodies, all empty); levelling to a skill within 5000 t is NOT shown.
- P4 HARD: PAID reward per death still 1 (the Z2 counter).
- L1 HARD: the longest chain of ticks a body holds one SKILL task with no landed act and no other change: >= 300 t on FIX = FAIL.
- Reported, not judged: deaths by cause, engagements by motive, starvations, levels, quests completed.
- The kits: the joint spy from the zero-hp own job (BASE arm, FIX arm) is the model: a read-only wrapper layer, one arm per head, counts kept apart; the P1-P4 counters are new wrappers on `EquipmentUpdate.merge` / `QuestUpdate.merge` / the skill dispatcher. Kits go on an evidence branch, never in a main PR.

## Order and gates
Own branch off main AFTER both death fixes land and before item 4's reader slices (slice 0, data only, may land before it). Gates: unit, integration, architecture, mechanic_scenarios, checkpoint/digest by name, mypy, code health, import contracts, registry no-drift. A moved pin is an owner ask, listed per file with its first differing tick.


## UPDATE after the designer's rulings (8adecba1; docs only)
- The change is: the allowlist FUNCTION in trust.py (keeps task, navigation, interaction, unblocked resource_transfers; drops everything else, including `cognition_bundle_set`), plus ONE call in `Kernel._phase_resolution` guarded by `res.work_id == packet_work_id(self._state.tick, res.entity_id, "ENTITY_ACT")`, one commit; `TrustBoundaryPhase.strip` is unchanged. Options (a)-(c) of the earlier plan are withdrawn (S-1 ruled).
- Add to the scope: the fifth effect (a double combat learning) and row E (the invalid actor, same change, no edit of actor_validity.py).
- Rows added: C1 a conclusive kill with ENABLE_COMBAT_ENGAGEMENT ON: the attacker's opponent sample count +1 (main expected +2, red first), the defender's unchanged; C2 the same tick, memory_update's own write (temporal urgency) is in the final bundle; C3 a refused swing on a dead target: the attacker's opponent model unchanged; E a stunned actor and a dead actor with a scheduled ATTACK: wear, quest, stamina, cooldowns unchanged; S1's stamina read at state tick 5; AOE row drains 10.0 once; D 0.0 on main and branch.
- Measure: P5 HARD added: per conclusive attack the attacker's opponent sample moves by 1 (0 rows of 2). L1's counter keys on the held task and the actor, not on the posture.
- Before the code, the kept-twice rows V1 (INTERACT progress, one tick; InteractionUpdate.merge sums, +2 expected) and V2 (EAT carried, EAT inn, REST, SLEEP, SELL, WORK, REPAIR: delivered units, gold paid, accepted results in one tick; is there a transaction_id; does a second copy get IDEMPOTENCY_VIOLATION) are RUN on main first (scripts written, S9 pending). If one is double it is not fixed silently: the number goes to the designer first, and if a service is paid or delivered twice it goes to the owner as a finding before any change. If all are single they stay ALLOW.
- Disclose at the S10: tests that call refine() with a raw update do not exercise the fix; the real-tick tests do. Code only after both death fixes land (the owner's terms).


## AMENDMENT (designer, inspected; services ruling 95023cce and the interaction finding): resource_transfers and interaction
- The allowlist drops `resource_transfers` AND `interaction` for every ENTITY_ACT proposal (a per-action list would go stale); the routing runs the same execute_action for the same body, so anything legal comes from there; a refused action rightly delivers nothing.
- But `actor_validity.py:122` turns a BLOCKED actor's proposal interaction into `InteractionUpdate(reset=True)` (the stage reads `entity_update.interaction is not None`, :88, :120-125). Dropping interaction to None would let a stunned or dead body KEEP its gather progress. RULED: for an act proposal that carries an interaction, REPLACE it with an EMPTY `InteractionUpdate()` (no target, progress 0, no reset), not None; `resource_transfers` still `[]`; actor_validity.py untouched.
- P6 HARD: interaction progress +1 at most per body and tick for a body whose work item that tick was ENTITY_ACT; ENTITY_BRAIN decision ticks are counted separately and reported (B1 below: a decision that carries its own +1 and is routed the same tick may count +2 by reading; a ticket is filed only if it reproduces).
- Rows on main first (script written, NOT RUN, S9 pending: /mnt/data2/rpg-measure/wear_quest/wear_quest_interaction_repro.py, written after 6a93e9af which stays unchanged): I1 a stunned gatherer at progress 3 with a held INTERACT: reset on main (expected 0); I2 a gatherer hit for >= 10 in the tick: reset (Law 159, interaction.py:74-80); B1 a body deciding to gather through tactical_objective._reach_location_step's arrival decision (tactical_objective.py:~63-78; the decision carries task INTERACT plus interaction.progress_delta 1; routed the same tick it may count +2).
- Branch rows to add to the tests: I1 (stunned: progress reset to 0, not kept), I2 (hit: reset), the MUTANT: `None` instead of an empty InteractionUpdate fails I1 (the stunned body keeps progress 3); P6 as above.

## CORRECTION (2026-12-01; see investigation.md CORRECTION)
SELL: the proposal's copy survives on main (A 1, B 1, C 1; the routing made 0), so condition 1 is a STOP until row S1 passes (A 0, B 0, C 1, D 1, accepted, +25/-3, building -27/+3). The routing is ONE consumer of the proposal's transfers (patches.py:492 via the working body); ruled an intended removal. I1 and I2 are BLOCKERs before the strip covers `interaction`, run from wear_quest_strip_rows_repro.py (sha e25fe365, not run).
