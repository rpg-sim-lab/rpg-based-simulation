---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE
artifact_type: investigation
date: 2026-12-29
tags: [combat, cognition]
---

# Investigation

Read on main 380d9b03a3, nothing run.

- The engage motive is read in two places: `CombatEngageScorer` (one score for all targets, on the nearest worth engaging) and `decide._chosen_motive` (the strike bid on the chosen body). Neither asks why the body is a target.
- The help value is read in one place, `danger_reports._defend_weight`, for the score of an answer to a report, already with its own life-stage factor and from `fight_wish`, not `engage_motive`.
- `relation()` gives SIDE_ATTACKER only when a wild creature is on either side, the faction does not already make it an enemy, it is not prey and the holder can overcome it. So the rule concerns wild attackers only.
- A body not chosen has motive 0 already, so the defence strike of a body under attack does not change.
- Help values on main: cave spider, swamp troll and small plant eater 0.0; three archetypes 0.1; the rest 0.3 to 1.0.
- Every archetype id gap that remains is behind a flag that is off by default (world boss, lair occupant, territory copy, calamity creature).
