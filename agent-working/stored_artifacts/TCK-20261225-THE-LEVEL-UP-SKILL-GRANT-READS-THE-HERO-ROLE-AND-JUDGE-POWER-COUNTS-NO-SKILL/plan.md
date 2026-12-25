---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL
phase: open
date: 2026-12-25
tags: [combat, progression]
---

# Plan: level-up skill grant by wits, and judge_power counts skills it has seen
Plan only; source reads ("inspected"). Order: skill-armour PR; then TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT; then this, after the scored brain's second PR (it also edits power_judgement.py).

## What exists today
- `OpponentModel.known_skill_ids` (durable, at most 10 ids, per observer and body, at most 8 bodies): carried forward everywhere, written by nobody.
- The witness tier of the combat_engagement phase (flag ON by default) finds this tick's real fights from the `CombatUpdate`s and writes each nearby body's model of both fighters.
- `judge_power` reads the model only for observers of medium or large wits.
- Group hits: `resolve_multi_attack` is reached only from movement's opportunity blows and carries no skill. `CombatUpdate.merge` lists its fields one by one and replaces `attacker_id` with the later hit's, so a skill id carried beside it would be dropped or mislabelled when a plain hit lands on the same body in the same tick.

## Grant
1. `evolution.py`: skills by level go to a body whose species wits is medium or more; no role read. One helper shared with `level_up_choice`.
2. Swift Reflexes stays in the list; a limits line says it has no effect (ch02 and the attribute contract).
3. The `name_switch_allowlist` row for `EvolutionSystem.evaluate` leaves in the same PR (testing-planner owns the file).

## judge_power
4. `FightBlow.skill_id: Optional[str] = None`, set by `resolve_skill_usage`. FightBlow already holds attacker and defender, `CombatUpdate.merge` concatenates the blows, and they are on the defender's update when the combat_engagement phase runs (fight_record runs later). No new carrier or merge rule; a blow that does no damage records nothing.
5. In the combat_engagement phase, iterate the blows that carry a skill id (not the merged `attacker_id` pairs, which keep only the last hit), before the early return on `real_fights`. The struck body and each witness within the tier's radius add the id to their model of the attacker, each only when `perceives(observer, attacker)`: being hit does not by itself show what struck. A missing model is created by the phase's own observation write, as for a witness today. One writer place; no new durable field.
6. The skill goes into the power number, no band step and no new data: power is computed with the body's strongest strike, the highest of its plain attack and `calculate_skill_damage` of each ACTIVE skill counted for it (the function the blow uses). Observer: its own learned skills. Other body: only `known_skill_ids`, only when the basis is not KIND_BELIEF. Then `band_of` as today. Passives never count.
   - Example: attack 12, defence 4, health 120 is power 26; with Power Strike 32.
   - "Every ACTIVE skill is a strike" holds today. A tripwire test lists the strike skills and fails on a new ACTIVE one, so a heal or buff is not counted as attack unnoticed.
7. One function gives a body's own band (learned active skills counted, condition not), called by `judge_power` and by `kind_experience`. `kind_experience` lifts a kind's danger only up to one above the learner's own band, so without the skill there a body judged band 2 that loses would stop at danger 2, read a tie and never learn the kind is stronger. `apparent_power` has no caller: left. `own_power` also scales the stored `estimated_power`, so a skill user's memory salience and eviction shift (one line in the PR body).

## Seams (called from outside their module)
| Seam | Signature | Caller |
|---|---|---|
| `engine/level_up_choice.py` | `chooses_by_wits(entity: EntityState) -> bool` (new) | `engine/evolution.py` |
| `domains/combat_engagement/power.py` | `power_with_strikes(entity: EntityState, skill_ids: Iterable[str]) -> Tuple[float, Optional[str]]` (new; power and the skill counted) | `engine/power_judgement.py` |
| `domains/combat_engagement/learning.py` | `remembered_skills(known: Tuple[str, ...], seen: Iterable[str]) -> Tuple[str, ...]` (new; the union and cap of 10 that `learn` does inline) | `phase.py`, `learn` |
| `domains/combat_engagement/power.py` | `own_strength(entity: EntityState, band_cuts: Sequence[float]) -> Tuple[int, float, Optional[str]]` (new; own band, power, skill counted) | `engine/power_judgement.py`, `engine/pipeline_phases/kind_experience.py` |
| `core/update_models/combat.py` | `FightBlow.skill_id: Optional[str] = None` (new field, per tick) | written in `engine/combat.py`, read in `phase.py` |
| `domains/combat_engagement/schema.py` | `PowerJudgement.own_strike_skill: Optional[str]`, `other_strike_skill: Optional[str]` (new, not stored) | every reader of a judgement, to recompute it |

If the import contracts do not let `power.py` reach `calculate_skill_damage` in the engine, the function moves to `core`, unchanged.

## Limits
- Cooldown and stamina are not counted: a skill user is judged at its best blow.
- A magical skill's strength is computed from the other body's attributes, which are read as its attack, defence and health already are.
- Witnessing keeps the tier's radius as well as the perception gate. A small-wits observer never counts a skill; a forgotten model forgets it.
- An unseen skill counts 0 until it is seen.

## Verification
CI; one real-kernel scenario (default flags): a medium-wits non-hero levels to 2 and uses Power Strike; a perceiving witness's model lists it and its judgement counts it. Controls: a witness behind a wall, a small-wits witness, a plain blow. Unit rows for the grant, a skill blow followed by a plain hit in one tick, the writer, the two counted skills the strike tripwire, and a skill user of plain band 1 and judged band 2 that loses to one kind until the belief stops, after which `judge_power` reads the kind as stronger (the same body without a skill unchanged).
