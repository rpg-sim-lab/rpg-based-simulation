---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
phase: open
date: 2026-12-26
tags: []
---

# Plan, PR 1: quests that can be done and are paid

Read on main 82626f450 (inspected only, nothing run). Design: rpg-designer's quest pursuit draft (sha a374c283), rules 1 and 5.

## What the code does today
- `GuildAction.visit` posts every quest at a dummy building id 1000, so `reward_payer` finds no building and no coin is ever paid.
- A generated quest has no objective. Six templates sit in `src/quests/generator.py`; only EXPLORE and HUNT have a progress rule.
- `q_slime_cull` has no target kind and can never complete. The explore target is a random float point, unchecked.
- The world recipes' `quest_definitions` are only counted in the compile report; no body holds them. Out of scope.

## Changes
1. **Templates and numbers in data.** New catalog family (the `guild_settings` shape): per template id, name, quest kind, level band, goal, gold, target kind;
   settings `quest_reward_xp: 33`, explore min and max distance, pressure weight scale, `explore_target_snap_tiles: 3`. Gold and goal keep today's level scaling.
   XP is the one flat number for every quest and level (owner, 12-26).
2. **Offerable means completable and payable.** A pure function: level band; the kind has a progress rule (EXPLORE; HUNT with a real target kind); the posting
   building's holder exists (`reward_payer`) and its treasury balance covers the gold now. `q_slime_cull` leaves the data. GATHER, BOUNTY and LIBERATE stay as
   data rows that are not offered.
3. **A real posting building.** `guild_visit` passes the town hall it arrived at; `visit` posts there. The holder is the faction that owns the ground (towns: the
   town council), and the reward leaves its treasury through the existing transfer. A treasury that is short at payment time already owes the coin (OwedRecord).
4. **An objective per offered quest.** EXPLORE: REACH_LOCATION at a passable tile (`is_statically_open`; the rolled point or the nearest open tile within the snap
   radius, else not offered). HUNT: DEFEAT_ENEMY naming the target kind; the body to hunt is chosen by PR 2, from what the holder perceives.
5. **No empty trips.** `GuildNeedScorer` bids 0 when the hall could give neither a quest (step 2) nor a vein lead the body does not hold. Without this, a body
   of level 13+, or at a hall that cannot pay, keeps a free slot and keeps walking there.

## Levels after this PR
1-5: survey only. 6-8: survey and wolf cull. 9-12: wolf cull. 13+: no quest.

## Answers
**Existing tests that pin the old quests** (expectations change; your ruling):
- `tests/unit/quest/test_quest_generation.py`: tier 1 and tier 3 names, reward scaling on XP, gather favoured under scarcity, hunt under trauma (level 8), target_pos rows.
- `tests/unit/world/test_guild_pipeline.py`: two visit rows build a state with no town hall and no owner, so no quest is offered; `visit` gains the building.
- `tests/unit/ai/test_guild_need_scorer.py`: the positive row needs a hall that can give something.
- `tests/unit/engine/test_leads_without_coordinates.py`, `test_kernel_feature_flags_propagation.py`: call or patch `visit`, signature only.
- `tests/unit/quest/test_guild_quest_record.py`: uses a level 1 quest; re-run.
- Hash pins that include the catalog fingerprint move.
- `tests/architecture/tuning_literal_allowlist.yaml` and `_baseline.yaml` hold three rows for the literals that move to data: testing-planner's files, asked before the kit.

**What an observer sees with PR 1 alone.** No body pursues a quest. A survey completes only if its holder happens to walk within 2 tiles of the point, 15 to 40
tiles from the hall; a wolf cull only by kills the holder makes anyway. I do not know how often (the baseline reports created and current, not completed). So:
fewer kinds of offer, and on a chance completion 33 XP plus coin out of the town treasury. That treasury also tops up maintenance wages.

**Smallest slice of pursuit.** A QUEST goal for EXPLORE only, continuing the same record, at a flat bid. It needs the errand walk of #1424 and is the core of
PR 2, so I recommend keeping it there. One small thing I do recommend here: `quest_hold_max: 1` (data, design rule 3). Today a body can hold three surveys and,
with nothing pursuing them, has no free slot for any other project.

**Durable fields.** None new: objectives and `source_building_id` exist on the record. No new cross-domain seam, so I see no design-fit trigger.
An old save keeps its dummy-id quests (XP only, as today), its quests without objectives and its slime culls until PR 2's expiry.

## Tests
- Unit: each offer filter (kind, target kind, payer, balance, snap or refuse); hold max; scorer bids 0 when nothing can be given; determinism; each offered quest
  has an objective.
- Real kernel: a body visits the hall, takes a survey, is walked over the target and is paid; treasury down R, taker up R, `total_coin` unchanged; XP up 33.
  Two kinds of body. Control: a hall whose holder's treasury cannot pay offers nothing.
- A holder's quest objective in a record that is not current moves nobody (a test row, since nothing should read it).

## Docs
`docs/simulation/quest_contract.md` (tiers, payer, objectives), chapter 04, one divergence entry with its test.

## Revert
Plain commit revert. `ENABLE_GUILD_QUEST_GENERATION` off still turns the visit off.
