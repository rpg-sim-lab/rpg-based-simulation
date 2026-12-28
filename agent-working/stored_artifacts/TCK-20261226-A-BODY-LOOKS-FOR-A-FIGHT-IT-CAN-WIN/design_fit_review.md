---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN
artifact_type: report
tags: [cognition]
date: 2026-12-27
---

# Design-fit review of plan v1 (architecture-reviewer, design-fit mode, read only)

rpg-planner's answer: all eight findings accepted; plan v2 takes them in. Prey stays out (foes only).

**Verdict: COUPLED.** Findings 1-3 are plan edits, no owner ruling needed. With 1-6 made it is FITS WITH NOTES. The goal, errand act, bid and ends fit P1, P2, P3, P5 and P7. The coupling is in the record: its name `FoeSighting`, its field `could_win`, and its write only for attack targets.

**Consumers:** agreed helper: partly (finding 4). Bounty or warning: yes after 1-3, for appraised bodies only. Prey: only bodies hunted at the time. Partner search: no; friends never enter `opponent_stats`.

1. **Store what was seen, not `could_win`.** The verdict mixes in the observer's own wound and company (`power_judgement.py:83-87`). A body that was hurt or low-level at the sighting would keep "no" after it heals or levels.
   - The B3 design already names the right input: `band_seen`, "the last layer-(b) power band seen", for a subject out of sight (`cognition_milestone_design.md` §4).
   - Change: store `band_seen = judgement.perceived_band` (it already includes the foe's company and condition). In `remembered_foes`, call `judge_power` now and require `own_band > max(perceived_band, band_seen)`. Rewrite the `could_win` anti-drift note, unit rows 1 and 8, and staging step 1.
2. **Write it for every appraised body the actor sees, not only attack targets.** The selector also returns WARY and THREATENING bodies with False (`engagement_candidates.py:35-37, 58-60`). The plan then keeps the old place while the body is looking at it somewhere else, which is wrong for fleeing and warnings too.
   - Change: drop the `is_attack_target` condition; the goal filters. Rename the type to `BodySighting(place, tick, band_seen)`, in `src/core/cognition.py`. Unit row 2 flips.
3. **The writer can leak a live position.** The `recent_hit` branch returns a body from `recently_fought` alone, with no perception check (`engagement_candidates.py:55-60`). I also saw no sleep check in the phase loop; `DangerReportPhase` tests `is_asleep` separately (`danger_reports.py`, `_learnt`).
   - Change: inject a `sees(actor, target, state)` callable from `pipeline.py:339`, as `judge` is (awake and `perceives`). If False, keep the prior sighting. Add a unit test for each case.
4. **Home: OpponentModel is acceptable for now, but only behind a neutral read.** Nothing on main or search B holds this, and I found none in the quests PR 2 files I read. DangerReport is attacks only, AreaSearch fixed things only (`cognition.py:370, 400`), KnownPlace has no bodies.
   - *BodyBelief:* the design puts `last_seen_place`, `last_seen_tick` and `band_seen` there (C4, `StrategicComponent.body_beliefs`, bound 12) and keeps OpponentModel for fought experience (§12 table). Building C4 here is too much. For a cheap move: the three fields map one to one; every reader (scorer, errand `present`, helper) uses `last_sighting(entity, body_id: int) -> Optional[BodySighting]`; all three write sites build the value through one helper; the plan says C4 moves it, with a checkpoint upgrade.
   - *Agreed helper:* that signature serves its place and tick read. The writer does not serve "any body": it covers one appraised body within 10 tiles per tick, 8 kept. A neutral, a friend or a farther foe gives None. Its plan falls back to the objective's `target_position`, so None is safe; tell its planner. Full coverage needs a BodyBelief writer; do not widen `opponent_stats` for it, since combat salience evicts there.
   - Add a seam list to the plan: `last_sighting`, `remembered_foes`, `visited_since`, `sees`, and the hostility read in finding 5.
5. **Drop `_bodies_it_may_fight(remembered=True)`.** The flag switches off three of its rules (life, distance, side attacker), and keeping the pinned count is the wrong reason for it. It also calls `are_entities_hostile`, which has no wild exemption (`faction_verdict_sites.yaml`, scorers row: "no wild exemption"). A wolf sighted as prey could pass and draw a walk to a body the fight code does not treat as a faction enemy.
   - Change: add to `body_verdicts.py` a read such as `faction_hostile_from_memory(entity, other)`, returning `_rated_hostile(entity, other, RelationContext(combat_engaged=False), None)` (`:247`). It is wild-exempt, and with no distance only a plain enemy counts (`faction.py:240-245`).
   - The scan should see no new callee, because `_rated_hostile` is not in `CALLEES`. So disclose the new use in that row's `reason` and in the PR; do not call it "unchanged".
6. **Skip foes in view now.** Otherwise the goal bids for a visible foe the fight goal has just refused. Each step the foe takes updates the sighting, so the walk ends `PLACE_GONE` and that foe rests (`_RESTING_ENDS`, B:`errand.py`).
   - Change: `remembered_foes` leaves out ids in `perceived_neighbours(entity, state, DEFAULT_RADIUS)`. Add a unit row.
7. **`body in state.entities` and the ALLOWED row are acceptable; correct the wording.** I found no `src/` code that stages an `entities_remove`, so dead bodies stay in state and the guard reveals nothing today. Danger reports read the same way (`danger_reports.py`, `_relation`).
   - The row's claim "no position, hp or life" is incomplete: for a foe already fought, `judge_power` reads its live true power even unseen (`power_judgement.py:71, 111-112`). That is an existing limit; say so in the row and in ch04. Use `functions={"remembered_foes"}`. Avoiding the row would mean storing faction and species and changing both reads: not worth it.
8. **Cost, writers and loops: sound as written.**
   - The phase already stores this record each tick for its one target, so there is no new write or dirty mark. The hash will now move every tick while a body is in view.
   - The three write sites and the kill check are right: learning runs earlier and the phase reads the tick-start state.
   - Nearest-only is enough for this ticket, but a weak foe behind a stronger one is not remembered. A passive sighting has salience near 0, so it goes early when a ninth body arrives. State both limits in ch04.
   - No runaway loop found: at most 8 records, each end rests that target, and `visited_since` covers shared spots.
