---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
artifact_type: investigation
date: 2026-12-25
tags: []
---

# Investigation: what a blocker without a real subject does

Basis: main c87e57cbf, read in source. No world run yet; every "should" below is unmeasured.
Rulings (relayed by rpg-planner-ubuntu, 2026-12-25): three changes, named partner, need and material here; all code waits for scored brain PR 2.

## Writers of a blocker
| Writer | id / subject | Ends how |
|---|---|---|
| `CooperationIntentBridge.map_decision` (cooperation/services.py) | `block_no_partner_<eid>_<tick>` / `suitable_partner`, kind social | never |
| `blocker_lifecycle.infer_blockers` | access by tile, congestion, inventory_full, `blocker_node_<id>` / `resource`, out_of_stock, liquidity | material: only if the bag holds the subject; congestion: quiet spell |
| `blocker_lifecycle.generate_crafting_blockers` (from engine/blacksmith.py) | `blocker_mat_<item>`, `blocker_gold`, real subjects | when the bag holds it |
| `service_refusal_blockers` | access, subject a building id | quiet spell |
| campaigns/grief_urgency, lifecycle.py inheritance | `nemesis_*` / entity id | not by these rules |

## Why the partner blocker is written and piles up
- `select_for_own_needs` falls through to DEFER_NO_PARTNER whenever solo score < 0.5, also when a partner was found but the body has a live own offer or waits out `cooperation_offer_retry` (15 ticks). Waiting is recorded as "no partner".
- The id carries the tick, so each occurrence is a new record. A timeout suppresses only that id; nothing resolves or removes it.

## Readers
| Reader | What a stored partner blocker does |
|---|---|
| `ResolveBlockerScorer` | first open unsuppressed blocker at utility 80; no place: the town centre |
| `DetourSuggestionSystem._subjects_match` | matches only a lead with subject `suitable_partner`; no such lead found in source |
| adventure/generator.py FORM_PARTY | reads only social blockers with a numeric subject (nemesis); the cooperation contract doc says otherwise |
| views/readiness.py | halves readiness for any stored blocker, resolved ones too |
| intelligence.py (two fast paths) | skipped while any blocker is stored |
| work_queue.py | an open blocker puts the body in tier 2 |
| presenter, inspector, fingerprint, canonical state, cognition export | display and hash |
| property `cooperation_blocker` | read only by one integration test |

## The need behind it
- `HelpNeedEvaluator`: combat support from `combat_risk` belief HIGH/EXTREME (0.6/0.8) or a `near_death` turning point; healer need (0.9) under 30% HP; guide 0.5 and carry 0.4 cannot reach DEFER (solo score stays >= 0.5).
- **No src code writes a `near_death` turning point** (writers: victory, great_victory, loss, betrayal). The "old near-death memory" premise is likely false in a live run.
- `combat_risk` is written back to zero when no threat is perceived, so it is a current value.

## The walk to town
- resolve_blocker: the project's objective targets the blocker id with `target_position` = the scorer's place (town centre when none). Removing the fallback also removes the walk for nemesis, congestion, inventory_full and service-refusal blockers. Ruled: the walk goes for all kinds.
- A separate regroup-to-town exists for any body carrying items with no other direction. It is not blocker-caused and must be counted apart.
- The other seat's bare `town_center` objective with no position: source not found. Only the detour branch builds an objective without a position. The run logs the project kind.

## Memory of whom a body asked
No record holds it. `reap_expired_offers` removes the offer; only the asker's `cooperation_offer_retry` cooldown stays. The social bond's `last_interaction_tick` is moved by social events, betrayals and birth seeding, not by offers (combat changes a bond without moving it), so it cannot mean "asked".

## Noticed (fixed in the material change)
blacksmith.py assigns the crafting blockers as the entity's whole strategic update (`replace(existing_upd, strategic=strat_up)`), dropping one staged earlier in the tick. Read, not reproduced.

## Open: measured by the run
(1) resolve_blocker wins by blocker kind and subject; (2) open partner blockers per body over time, and the dominant need at each write; (3) how often the walk to the town centre changed anything.
