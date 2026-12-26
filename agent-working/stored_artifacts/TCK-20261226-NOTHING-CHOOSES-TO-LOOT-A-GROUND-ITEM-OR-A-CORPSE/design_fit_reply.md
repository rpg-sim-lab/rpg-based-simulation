---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: report
ticket_id: TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE
phase: open
date: 2026-12-26
tags: []
---

# Design-fit reply: TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE

By rpg-planner, 2026-12-26, for plan commit af3c4dc1f. Source read only, against main 5b5e01f1a and the unmerged gather, search and quest branches.

**Verdict: FIT**, with notes that go into the plan before code.

**Why:** TAKE is a second row in the errand's act table, so no second mechanism. `goods` is a class in the existing place record, with no new field. The next users are visible: selling, storing and craft materials need "walk to a known thing, do one act". The two takers (walk-over and chosen) become one.

## Notes
1. **How success is known.** `errand_end` ends with PLACE_GONE as soon as the place is forgotten, so a body that takes a ground item itself would record PLACE_GONE, not ARRIVED. "I took it" is read from the accepted transfer, not from the empty tile. Test: two bodies go for one item; the taker ends ARRIVED, the other PLACE_GONE.
2. **Layer.** `src/strategy/errand.py` is below the engine and may not import `corpse_offer` or `can_take`. The answer is handed in as a callable, as the search branch does with `GroundRemains`.
3. **Own kill.** Not `attacker_id`: read the dead body's `death_record.last_attacker_id`, and only when its cause is combat. Control: a wolf wounded earlier that starves is nobody's kill.
4. **Worth to THIS body.** Coin and price count only for a kind that keeps coin (`keeps_coin`, `src/engine/serves.py`); gear only for a kind that wears it; food by its diet. Test: a wolf draws no bid from a purse and one from meat.
5. **After a partial take** nothing on the corpse may restart the work or be rejected each tick until the next strategic pass. One assert on the rejection count.
6. **More files.** `perception_settings.yaml` (a `goods` row in `place_signals`) and its schema, and the sight-class table in `known_places`.
7. **Base.** Gather (0a547637f) changes `interaction.py`, `core_actions.py`, `tactical_objective.py`; search A/B rewrites `errand.py` (acts become `ErrandActSpec`) and touches `known_places.py`. The build starts only when gather and search B are on main; then recheck the plan's names on that tree.

## The five open points
1. Yes: class `goods`, a single place_kind `goods`.
2. Yes: no stored claim.
3. Last hitter only, read as in note 3; a weight, not a bar.
4. Yes: a remembered corpse out of sight pulls by food only.
5. One PR. If it does not fit one run, two worker steps on one branch (memory class; then goal, act and removal), never two PRs.
