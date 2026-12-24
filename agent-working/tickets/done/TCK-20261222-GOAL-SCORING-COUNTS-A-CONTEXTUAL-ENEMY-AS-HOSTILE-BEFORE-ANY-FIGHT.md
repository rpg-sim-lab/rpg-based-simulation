---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT
phase: done
date: 2026-12-22
tags: [combat, faction]
---

# TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT

## Title
Goal scoring counts a contextual enemy as hostile at 10 tiles, before any fight

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 6; src small; layers 2

## Request Summary
A contextual hostility row (`medium_contextual`, or a perspective's contextual group) means "an enemy when a fight is on, or within 5 tiles". `CombatEngageScorer` (`src/ai/goals/scorers.py:225`) always passes `combat_engaged=True`, so the row counts as hostile at the scorer's whole radius, 10 tiles, before any hit. A body can choose to walk over and start a fight that the row does not ask for. The tactical layer passes the real answer (`is_engaged`, `src/engine/body_verdicts.py:234`), so the two layers disagree between 5 and 10 tiles.

Every `src/` site that passes a constant `combat_engaged=True` (read 2026-12-22 at a166462ad, which holds #1203; nothing run):

| site | what it decides | kind |
|---|---|---|
| `src/ai/goals/scorers.py:225` `CombatEngageScorer` | whom to go and fight | **chooses a goal** |
| `src/ai/goals/scorers_support.py:23` `perceived_hostiles` | the present and acting threats that gate the retreat goal and the need escalation; also an observer count | **feeds a goal choice** |
| `src/engine/cognition.py:145` emotional state | "outnumbered" panic, read by the retreat goal and the flee gate | **feeds a goal choice** |
| `src/engine/cognition.py:47` saliency | which 5 bodies a decision sees | **feeds a goal choice** |
| `src/systems/world_systems/intake.py:36` | a "danger" concern, within 3 tiles only, so the constant changes nothing for a row with the 5-tile rule | **feeds a goal choice** |
| `src/systems/strategic_systems/intelligence.py:188` `_threat_resolved` | whether a survival lock may end | **feeds a goal choice** |
| `src/systems/strategic_systems/intelligence.py:344` | whether an arrival confirms a lead | belief update |
| `src/domains/cooperation/providers.py:111` | who is left out as a partner | chooses a partner |
| `src/engine/tactical_threat.py:79` `perceived_threats` | whom to flee, and what wakes a worker | tactical choice (flight) |
| `src/engine/legality.py:466` `check_flanking` | flanked or surrounded | legality and geometry only |
| `src/engine/legality.py:537` `get_engaged_hostiles_at_pos` | opportunity attacks and sidestep cost, adjacent bodies | legality and geometry only |
| `src/engine/combat.py:493` | splash victims | legality only |
| `src/engine/combat_rewards.py:98` | reward class after a fight | no choice; a fight did happen |

## Scope
- rpg-planner rules what goal scoring should count: the real engagement (as tactics do), or the wider range on purpose.
- If ruled, the scorer passes the real engagement. The other goal-feeding sites are ruled one by one.
- Measure before and after which fights start, and who strikes first. (Replaced on 2026-12-24 by one real-kernel scenario with a control, rules #1093 8024911069.)

## Out of Scope
- The sites marked legality only.
- The relation rows themselves.

## Acceptance Criteria
1. Each goal-feeding site has a ruling, with its reason in the code or the Bible.
2. A test shows the ruled behaviour at 7 tiles, before and after a hit.
3. The pin in `tests/unit/world/test_council_people_and_their_relations.py` moves with the ruling.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.269, engagement appraises by the same test as targeting)

## Related Stored Artifacts

## Related Code Areas
- src/ai/goals/scorers.py
- src/content_semantics/relation.py
- src/engine/body_verdicts.py

## Assumptions / Open Questions
- Is the wider range wanted, so that peoples with a border dispute seek each other out? For rpg-planner. Answered 2026-12-23: no (Implementation Notes).

## Durable state, lifecycle and clocks
No durable field.

## Problem
Contextual rows act like standing enmity whenever a goal is chosen. The scorer passed a constant `combat_engaged=True` (`src/ai/goals/scorers.py:225` at a166462ad).

## Approach
Rule each site, then pass the real engagement where the ruling says so.

## Revert Path
Revert the PR.

## Implementation Notes
rpg-planner's ruling, 2026-12-23, copied verbatim (its order: after 8d and after flight change 1):

Basis: call sites read at main 1e60394da; nothing was run.
1. Choosing whom to go and fight: CombatEngageScorer (scorers.py:225) passes the pair's REAL engagement, as tactics do since divergence 2.269. A contextual row means "an enemy in a fight, or within 5 tiles"; walking 10 tiles to start one is standing enmity, which has its own row. A border dispute that should make peoples seek each other out must be declared as hostile, not reached through this constant.
2. Noticing a possible danger stays wide (True at 10 tiles): perceived_hostiles, the "outnumbered" panic (cognition.py:145), saliency (cognition.py:47), intake.py:36, _threat_resolved, tactical_threat.py:79. These must keep ONE answer among themselves, so that what starts a retreat is what ends it. None of them starts a fight. Give each a one-line reason in the code. The question whether a peaceful neighbour should count towards "outnumbered" goes to the cognition milestone.
3. Lead confirmation (intelligence.py:344) and partner choice (providers.py:111) stay wide: a possible enemy is no partner, and seeing one does confirm a rumour of danger.
4. Legality-only sites: unchanged.
Tests: at 7 tiles, no fight goal before a hit and a fight goal after one; at 5 tiles, a fight goal without a hit; a plainly hostile row at 7 tiles, unchanged. The pin in test_council_people_and_their_relations.py moves with it.
Order: after 8d and after flight change 1 (same scorer files). It changes who starts fights, so it is on the risk list: first strikes per pair before and after, and base + head nightly batches as the long run. It needs a divergence entry and a STRAT row. Not dispatched.

What was built, 2026-12-24:
- `CombatEngageScorer` passes `is_engaged(entity, n, state.tick)`. No other goal-scoring site changed; their reasons are in Bible ch04 (planner's yes), not in the code.
- Eight pairs a perspective calls intruders lose the fight goal within 5 tiles too, until a fight is on. rpg-planner accepted it on 2026-12-24 because a hungry wolf still hunts; trespass is its own ticket (TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS).
- The wolf-and-person test was blind: the den's terrain killed the person, and its detector read an action that a one-hit kill clears. Both fixed; the strict xfail is removed (rpg-planner-ubuntu decision).

## Test Summary
- Scorer: 5 to 11 tiles, with and without a blow; intruder and plainly hostile rows. Kernel scenario: `test_a_border_dispute_starts_no_fight_from_a_distance.py`; its two "before a blow" cases fail on the old scorer.
- `tests/architecture`, `tests/unit/strategic`, `tests/unit/ai`, `tests/unit/world`, hunting and council kernel scenarios: pass. The wolf-and-person test passes on main's code too.
- Independent review: the source change is right; its five findings on the test and the texts are fixed.

## Files Changed
- `src/ai/goals/scorers.py`; a comment in `data/content/social/faction_relationships.yaml` (no data value).
- Tests: `test_council_people_and_their_relations.py`, `test_a_border_dispute_starts_no_fight_from_a_distance.py` (new), `test_hungry_wolf_meets_a_wounded_person.py`, `test_hungry_wolf_hunts_prey_it_out_bands.py`.
- Docs: Bible ch04, divergences (2.288 new), STRAT-274 and STRAT-378, `conflict-combat.md`, `survival-needs.md`.

## Completion Summary
Nobody walks over to start a fight with a contextual enemy any more: the fight goal reads whether a fight is really on, as tactics do. Known side effect: a badly hurt person near a hungry wolf rests instead of holding a fight goal it never acted on, and was hit sooner in one staged scene (tick 30, before 46).
