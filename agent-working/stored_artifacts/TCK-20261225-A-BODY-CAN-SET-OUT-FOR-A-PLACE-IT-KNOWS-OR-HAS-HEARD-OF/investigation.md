---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
artifact_type: investigation
tags: [cognition]
---

# Investigation

All facts are inspected (source read at eb7b9d669). Nothing was run. graphify was queried from the main checkout (this worktree has no graph).

## The pattern today: own-land rounds
- Scorer: computed ring point, skips points closed or given up (`src/ai/goals/own_land_scorer.py:17-42`); bid from `data/content/living/own_land.yaml`.
- Done for the period is derived from ended project records (`src/engine/own_land.py:81-85`); no stored field.
- End: `_purpose_is_met` / `_completed` (`src/systems/strategic_systems/intelligence.py:201-217`), `ProjectEnd.ARRIVED` only here (`src/core/strategic.py:53`).
- Drive read from the body's profile, else its archetype's (`src/engine/own_land.py:27-36`).

## Walking to an objective
- A numeric `target` is resolved as a node id, else a building id (`src/engine/tactical.py:758-800`). Arriving at a node issues INTERACT (harvest); at a building, a survival act by project kind, idle for others (`src/engine/tactical_objective.py` `_reach_location_step`; `src/engine/building_arrival.py` `building_arrival_update`).
- A non-numeric target such as `node:3` falls back to `target_position`; `_place_is_gone` and `eat_at_hunger_corpse` then do nothing (`tactical_objective.py:79-87`, `tactical_avoid.py:88-98`). The arrived body idles.
- A record follows a moved position only for targets listed in `_MOVING_TARGET_IDS` (`src/ai/goals/live_record_route.py:142-155`); a different `target_id` supersedes (`:supersede_on_win`, `src/core/strategic.py:535-542`).
- Winner floor `TIER5_WINNER_UTILITY_FLOOR` (`intelligence.py:1305`); the project is built by the generic branch (`intelligence.py`, `else:` after OCCUPATION_CHANGE), objective kind from `metadata["obj_kind"]`.

## Known places
- `KnownPlace` (`src/core/cognition.py:322`): id `<class>:<id>`, kind, position, `last_seen_tick`, sign, `refusals`.
- Reader `known_places_of(subject, class, accept)` (`src/core/cognition.py:480`).
- A place seen empty is forgotten (`src/engine/known_places.py:376-398`). At most K=8 per place_kind, oldest `last_seen_tick` evicted (`:443`).
- A re-sight refreshes `last_seen_tick` after `known_place_refresh_ticks` 50; place perception every 5 ticks (perception_settings.yaml:48,82).
- Refusals: purposes BED and TRADE_OR_WORK (`cognition.py:302-306`); sole writer is the known-places phase, from the door the body arrived at on a hunger/fatigue/recover project (`known_places.py:648-687,694`); window `place_recheck_ticks` 600 = a quarter of `TICKS_PER_DAY` 2400 (`src/core/calendar.py:10`), though the yaml comment calls it one day.
- Leads with no coordinates: VAGUE/APPROXIMATE name a region only (ch04; TCK-20261216). There is no told place record yet (C4).

## Records, registrations
- Terminal project records are not trimmed (`live_projects_in_the_trim`, `src/core/strategic.py:620`; `detour.py:216`); TCK-20261020-TERMINAL-PROJECTS-ARE-RECORDS-WITH-NO-RETENTION-BOUND is open.
- `activity_settings` must list every GoalKind or raises (`src/content/activity_settings.py:47-53`).
- One-record settings family precedent: `repository.py:185,424,764`, `matrix.py:593`, `schema.py:634`.
- `dangers` is read only through `src/engine/danger_reports.py` (its docstring; `DangerReport.place`, `cognition.py:364`).
- `last_moved_tick` is set on any position change (`movement.py:635`); None before a first step and after an old restore (`navigation_component.py:53`).
- Curiosity is declared only by `cautious_commoner` (low) and `profit_seeker` (medium) in `drive_profiles.yaml`.

## Unverified
- That the strategic pass reaches an idle arrived body within a cadence (needed for the look to end).
- That no extractor or SimQ scorer mislabels a new GoalKind project (`src/observability/extraction/quests.py:51`).
- Which pinned hashes move with the catalog fingerprint and the new behaviour.
