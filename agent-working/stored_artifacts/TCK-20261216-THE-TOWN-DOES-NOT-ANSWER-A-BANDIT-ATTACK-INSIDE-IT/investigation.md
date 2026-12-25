---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
artifact_type: investigation
tags: []
---

# Investigation: how the town learns of an attack, decides, and acts (step A, plan only)

Written 2026-12-22 by rpg-implementer-2 at origin/main 588b845a1. Every hop below is **INSPECTED** (source read); nothing was executed. Context scan: `search_docs` (known_limitations 1.6 only relevant hit), `graphify query` (CombatEngageScorer, appraisal, engagement_hold), then the reads. The design read (`design_read.md`, v2) is the design source; this file checks it against the code and adds file:line.

## 1. Paper chain, tick by tick (owner rule 7651596373)

Setting: bandit B (level-2 GUARD of bandit_company) hits shopkeeper V inside town. Guard G stands 15 tiles away.

| Tick | Hop | What happens | file:line |
|---|---|---|---|
| T | B acts | B's COMBAT_ENGAGE goal won (nearest hostile within 10) and a `CombatUpdate` with `attacker_id` lands on V's entity update | `src/ai/goals/scorers.py:210-251` (scorer); `src/engine/combat.py:74` (`calculate_damage`), `:172` (`resolve_attack`) |
| T | V is told it was hit | `combat.last_hit_attackers` / `last_hit_tick` typed record; V's `perceived_neighbours` includes B via `_felt_hit` | `src/engine/observed_acts.py:43` (`attacked_me_recently`); `src/engine/perceived_neighbours.py:44,49` |
| T | Witness hop | `CombatEngagementPhase.apply` ends with `_apply_witnessed_combat`: any body within `WITNESSED_COMBAT_RADIUS` (10, `phase.py:96`) of V or B gets an OpponentModel update for both | `src/domains/combat_engagement/phase.py:174-218`, call at `:475`; pairs from `_real_combat_this_tick` `:226-246` |
| T | **Dead end 1** | The witness gets an estimate only: no goal, no destination, no report. A body outside 10 tiles (G at 15) gets nothing | same, `:198-217` |
| T+1.. | G's own scorer | `CombatEngageScorer` takes `perceived_neighbours(entity, state, 10.0)`, keeps those `are_entities_hostile`, picks the nearest. B is 15 away: empty list, utility 0 | `src/ai/goals/scorers.py:214-226`; radius `src/core/combat_constants.py:28` |
| T+1.. | **Dead end 2** | Even a guard at 8 tiles that does see B scores engage on B only if B is hostile to it and nearest; it never asks whom B is hitting | `scorers.py:226-231` |
| T+1.. | Engagement phase | `select_candidate` picks one body within 10 per actor; posture = ENGAGE/PROBE/SKIRMISH/AVOID/PANIC_FLEE from risk | `phase.py:~326-340`, `src/engine/engagement_candidates.py:20`, `src/domains/combat_engagement/selector.py:27-80` |
| T+1.. | **Dead end 3** | `can_overcome` compares own power band to believed danger of the kind; equal bands tie to "cannot overcome" (WARY) | `src/engine/appraisal.py:84-92`; use at `:107,:113` |
| T+n | If an objective is made | DEFEAT_ENEMY objective from the scorer's metadata; its step is the hostile-engagement branch's, ends when target leaves 10 tiles or dies | `scorers.py:251`; `src/engine/tactical_objective.py:137-160`; `src/systems/strategic_systems/entity_target_objective.py:39-59` |
| any | Help channels | `CALL_HELP` posture handled in resolver; `GUARD_ALLY` / `RESCUE_ALLY` defined but not selected | `src/domains/combat_engagement/resolver.py:72`; `schema.py:23,26`; `src/domains/cooperation/postures.py:23-24` |

Confirms design_read section 1 points 1-3 from code. Point 4 (hero_guild vs bandit_company row) is data; out of scope.

## 2. Where the new state and settings can live (precedents found)

- **Memory home:** `MemoryModel` (`src/core/cognition.py:467`) holds `SpatialMemory`, `CombatMemory` (`:441`, bounded, only sanctioned write path `memory_store.py`), `NavigationExperienceMemory`. Search-cell marks are `SpatialMemory.swept_cells` (cell to tick), forgotten after `search_cell_forget_ticks` (data, 2400): the same pattern as `threat_report_forget_ticks`.
- **Writer precedent:** `KnownPlacesPhase` (`src/engine/known_places.py:781`): perception writes typed records to one output, one reader allowed, enforced by `tests/architecture/test_perceived_places_have_one_reader.py`. A ThreatReport writer should follow it.
- **Settings precedent:** `data/content/perception/perception_settings.yaml` loaded by `src/content/perception_settings.py` (search_cell_tiles line 58, forget ticks line 60, with comments naming the owner ruling and a load-time check). Hearing a cry is a perception setting; `emitted_signals` (`src/engine/perception_signals.py:30`) is where a body's noise is derived, and the gate scores signals against senses.
- **Base combat numbers** (data, arithmetic only, no level or gear, not executed): frontier_guard atk 12 def 4 hp 120; bandit_scout atk 18 def 5 hp 70 (`data/content/entities/stat_profiles.yaml:82,100`). `damage = int(atk*atk/(atk+2*def+1))` (`src/engine/combat.py:74-88`): bandit hits a guard for 12, a guard hits the bandit for 6. Hits to kill: bandit kills a guard in 10, one guard kills a bandit in 12; two guards in 6 rounds, three in 4. The level-2 uplift and flank bonus are not included; that table needs an executed run (host slot) before step B is tuned.

## 3. Collisions found (open PRs at 588b845a1)

- **#1203 (lane A, `rpg-m1-power-bands-callers`)** touches `phase.py`, `selector.py`, `appraisal.py`, `hostility.py`, `candidate_selector.py`, `engagement_candidates.py`, `tactical_objective.py`, `perceived_neighbours.py`, `domain_logic.py`, adds `power_judgement.py` and `data/content/strategy/power_settings.yaml`. It makes one seam for "can I win". My defend score's can-win term and step B must call that seam, so **no code until #1203 merges**; this plan names files, but line numbers above must be re-read after it merges.
- **ubuntu 8b (core/state.py, updates.py):** not an open PR at this time; a typed memory field in `core/cognition.py` is preferred over `core/state.py` (the memory model already lives there), which removes the state.py overlap and leaves only `updates.py` if a new update type is needed (avoidable: reuse `cognition_bundle_set`, the path `phase.py:~440` already uses).
- #1204 (testing spy library) is test tooling; the held kit #2 waits on it.
