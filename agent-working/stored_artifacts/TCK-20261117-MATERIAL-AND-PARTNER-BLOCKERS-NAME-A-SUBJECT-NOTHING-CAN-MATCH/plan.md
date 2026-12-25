---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan: partner, need, material

No code until scored brain PR 2 merges. The count comes first and may change the order. Design-fit review before code (rpg-planner-ubuntu).

## Partner (full detail)
Behaviour: finding no partner stores nothing; the other goals decide what the body does; it asks again on meeting somebody not yet asked, or the same person after one day.

Functions changed in cooperation/services.py (the help plan builds on these):
- `CooperationIntentBridge.map_decision`: the DEFER_NO_PARTNER branch writes no blocker and no `cooperation_blocker` property; the offer branch also records the person asked.
- `CooperationDecisionService.select_for_own_needs`: a live own offer is "waiting" (SOLO-like posture with a trace reason), never DEFER; candidates asked less than a day ago are skipped.
- `CooperationDecisionService._best_partner_report`: takes the skip set.

Whom it asked: the social bond does not serve. `SocialBond.last_interaction_tick` is moved by social events and betrayals (appraisal.py) and by birth seeding, not by an offer; making an offer move it would let any other contact read as "asked". So:

New durable field (design-fit trigger):
- `asked_for_help: Dict[int, int]` on the entity, target id -> tick it may be asked again. Shaped on `reproduction_cooldowns`.
- Owner and only writer: the cooperation phase (through a typed update, applied by patches.py).
- Lifecycle: added when an offer is created; entries past their tick dropped by the same writer; cleared at death. Accepting, finishing or declining the task does not remove an entry.
- Bound: a maximum number of entries (oldest dropped) and the one-day wait, both in a data file.
- Readers: `select_for_own_needs`, canonical state (omitted while empty), inspector.
- Replaces the identity cooldown `cooperation_offer_retry`: its writer in `reap_expired_offers` and its reader go.

Second, separate commit: `ResolveBlockerScorer` loses the town-centre fallback for ALL blocker kinds (rpg-planner) and takes the first blocker that has a place. No place at all: utility 0. No walk for inventory_full, service refusal, nemesis, congestion. A full bag is drawn to town by `TOWN_RETURN`: its utility rises with bag fill (bag ratio x 40 plus hunger and sleep debt), with no half-full threshold, and is 0 for a body with no use for the town or one the town is held against.

Third, separate commit: views/readiness.py counts open blockers only (rpg-planner: the halving for a resolved one is a defect). Scores that move: any body holding only resolved blockers, x2. After the first commit a body that only lacked a partner holds no blocker at all. The PR body names both.

Same PR: correct the reader sentence in docs/simulation/domains/cooperation_contract.md; mechanics 04 for the changed rules.

State: old checkpoints keep old partner blockers; they offer no walk after the second commit. Whether to drop them on load is for the design-fit review.

Revert: revert the PR; the field is omitted while empty.

## Need
The source shows no writer for the near-death memory (see investigation), so the ruled change may have no live effect. Wait for rpg-designer and the count. If it stands: in `HelpNeedEvaluator.evaluate`, a near-death memory adds its 0.15 only to a need already raised while the current aim is a fight or a hunt; it never creates one.

## Material
- `infer_blockers`: no `blocker_node_<id>` with subject `resource`; a failed harvest files a give-up record on the place. out_of_stock and liquidity become failed errands to that shop, not material blockers.
- A blocker only when the item is known and the current task needs it, one per item (`generate_crafting_blockers` already names items).
- Owner of the records: the strategic pass (`blocker_lifecycle`), unchanged.
