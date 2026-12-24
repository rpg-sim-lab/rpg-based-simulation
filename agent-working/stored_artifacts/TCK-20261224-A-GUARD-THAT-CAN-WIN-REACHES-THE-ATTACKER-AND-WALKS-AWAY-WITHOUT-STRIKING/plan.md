---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
artifact_type: plan
date: 2026-12-24
tags: []
---

# Plan: a body may fight a wild creature that attacked its own side

Plan only. Code starts when the planner says so: after rpg-planner's answers to the questions below, and with the CONFLICT-03 text on main.

## The rule and its source
- Owner #1093 8030095425: a body that knows of an attack on its own side may fight that attacker, and the attacker may fight back. Every kind.
- Owner #1093 8030563932: the attacker may be struck while the report lasts (300 ticks after the last known strike). A creature that only struck back counts as an attacker.
- It applies when at least one of the two is a wild creature. Fights between people do not change.

## The defect
A guard hears a wolf bite a neighbour, walks to it, stands next to it and never strikes. An animal is judged by eating and danger only (decision 47). The guard is not hungry and can win, so the answer is `NONE`, and an attack on a `NONE` body is refused. The expected-failure test on this branch shows it (e9a78423d); an orc in the wolf's place is struck.

## Order with other work
1. rpg-implementer-ubuntu changes `danger_reports.py` first (which report is dropped, a victim that was not seen, several attackers). It leaves `_against_attacker` alone.
2. This ticket follows, on top of that. If a report then names several attackers, "names the attacker" below means any of them.

## Design

### One shared answer
A new leaf module `src/engine/side_defence.py`. It imports `body_verdicts` and the faction service, never `hostility` or `danger_reports` (`danger_reports` already reaches `hostility` through `candidate_selector`, so the other direction would be a cycle).

`attacked_my_side(holder, other, bodies) -> bool` is true when all of these hold:
- one of the two is a wild creature;
- `holder` holds a report that names `other` as the attacker;
- the victim of that report is on the holder's own side;
- `other` is not of the holder's own group.

Two pure helpers in the same module:
- `on_own_side(holder, victim) -> bool`: same faction, or a faction at peace and trusted. When the holder is a wild creature: same faction and same species.
- `same_group(holder, other) -> bool`: same faction, and for a wild holder also the same species. See question 2.

Nothing is stored and nothing is written. The answer is worked out from the reports a body already holds.

### The new relation value
`Relation.SIDE_ATTACKER`: "it attacked my own side, and I may fight it". It joins `ATTACK_RELATIONS`. It is not `FACTION_HOSTILE`, so no reader mistakes an animal for a faction enemy.

`relation()` decides in this order:
1. `FACTION_HOSTILE`, as today.
2. `PREDATION`, as today.
3. `SIDE_ATTACKER`, when the shared answer is yes, the holder perceives the other, and either the holder can win or the other cannot eat it.
4. `THREATENING`, `WARY`, `NONE`, as today.

Step 3 must also run for pairs where neither eats the other, which `relation()` returns early for today. The shared answer reads the held reports first, so a body with no named report pays one length check.

### The readers that change
| reader | today | change |
|---|---|---|
| `hostility.relation` | eating and danger only | the order above |
| `hostility.attack_allowed` | recent hit, or `PREDATION` either way | also when either side has the reason and perceives the other. The attacker gets permission only, no reason and no target |
| `danger_reports._against_attacker` | the faction verdict | for a pair with a wild creature: the shared answer, without perception, because the holder is still far away |
| `danger_reports._hostile_source_in_view` | the catalogue's hostile list | also keeps the report while its named attacker is in view and the shared answer is yes |

The fourth reader is new to this ticket. Without it, a faction at peace with animals drops its report on arrival, with the attacker in view, and the reason goes with it.

Report access: `MemoryModel` gets one read method, `attack_victims_by(source_id)`, next to `has_danger_report_from`. The architecture test that allows `.dangers` in only two files stays as it is.

### Every other place that reads the relation values
| place | reads | with `SIDE_ATTACKER` |
|---|---|---|
| `perceived_hostile` (engaged neighbours, scheduler wake) | `ATTACK_RELATIONS` | a target: wakes and holds the body like any hostile |
| `tactical_avoid.classify_neighbours` | `ATTACK_RELATIONS`, `THREATENING`, `WARY` | a target. A body with a target does not run the avoidance step; this is so today for any target |
| `engagement_candidates` | the same | an attack target, so it gets a combat posture |
| `is_feeding_kill` | `PREDATION` | not a meal: the kill counts toward trauma, like other fights |
| `opening_steps._hunt_step`, `tactical._prey_in_sight` | `PREDATION` | no hunt starts and hunger gets no exemption |
| `person_attack_summary.engagement_motive` (tool) | the strings | add the string to the motive "HOSTILE"; else it lands in "UNCLASSED" |
| `perceived_hostiles`, `CombatEngageScorer`, `judge_power` | not the relation | no change |

## What I measured
A script outside the repository patches this proposal into one process. Real kernel, default flags, seed 42, 60 ticks, one pair each. These are scenes, not rates.

| scene | today | proposed |
|---|---|---|
| guard and wolf (45 health) | never strikes | strikes and kills it at tick 26 |
| town guard, merchant bitten | never goes | kills it at tick 28 |
| strong wolf, its packmate hit by a person | stands 6 tiles away for 60 ticks | first strike at tick 24 |
| ordinary wolf, its packmate hit by a healthy person | keeps away | the same: it judges it cannot win |
| weaker guard that cannot win (attack 22, wolf of 200 health) | not run | keeps away, never strikes |
| guard of a faction at peace with animals | never goes | see question 2 |

A dead victim stays in the state in these scenes, so the reason outlives the victim. A victim that has left the world is on nobody's side, and the reason ends with it.

### How a packmate comes to strike
Only through the new relation, when the attacker is already in its sight. That is enough for the pack scene. No wild archetype has a `defend_weight` (all six that have one are human), so no animal walks to an attack it only heard. That would be new content and a gameplay choice: a limit of this plan, and no content is added.

## Questions

**1. May a body that can win put the fight before its flight?** The rule says no caution is removed. But `THREATENING` never asks whether the body can win. Read literally, a winning guard turns and flees each time the wolf closes in.
- Measured in four scenes (guard attack 35 and 45, wolf health 70 and 100): with caution first, the guard broke off at tick 27 and landed its first hit at tick 48. With the fight first, it landed at tick 38, and later hits also came about 10 ticks earlier. Both guards win; the first looks broken.
- Recommended: fight first, only when the body judges it can win. A deer that cannot win still flees, exactly as today.

**2. Is a wolf on the side of a people at peace with wolves?** The swamp tribe's row toward the wild pack is "hostility none, trust low". So by the own-side wording a wolf is on the tribe's own side, and "never against one of its own side" then forbids a tribe guard to answer a wolf that bit a tribesman. The conditions also ask that a faction at peace with animals does answer.
- Measured: with the wording as it stands the guard never goes; with the reading below it kills the wolf at tick 16.
- Recommended: peace protects a victim, not an attacker. The exception covers the holder's own faction only (for animals, its own kind).

**3. A body the creature cannot eat** (step 3 of the order) gets the target without a "can win" check, as for a faction enemy today; the combat posture still judges the odds. Recommended: accept.

## Pairs that change
Only pairs with a wild creature where one side holds a report naming the other:
- people and wild creatures, both ways;
- two wild creatures of different species or factions, for example spiders whose own kind a wolf bit.
Not: people and people; two of one species in one faction; any pair without a named report.

## Durable state, lifecycle and clocks
- No new record or field. Identity of the reason: (holder, attacker, victim), read from the held danger report.
- It starts when the holder's report names the attacker, and ends with the report: forgotten after 300 ticks, attacker seen dead, place reached with no attacker in view, or dropped for a newer one. `DangerReportPhase` stays the only writer and clearer.
- A report written in a tick is read from the next tick on.

## Seam list
Called from outside their module:
- `side_defence.attacked_my_side(holder, other, bodies) -> bool`: by `hostility`, `danger_reports`
- `side_defence.on_own_side(holder, victim) -> bool`: by `danger_reports` (target order), so there is one meaning of own side
- `MemoryModel.attack_victims_by(source_id) -> tuple[int, ...]`: by `side_defence`
- `Relation.SIDE_ATTACKER`: a value, read through `ATTACK_RELATIONS`

## Tests
Kernel scenarios with `run_with_control`, checked on the strike itself:
1. A guard strikes the wolf that bit a neighbour (today's expected failure turns into a pass), and the orc as before.
2. A guard strikes for a merchant.
3. A strong packmate strikes the person who hit a wolf.

Controls, no strike:
- a wolf that attacked nobody;
- a wolf at the place of a report that names nobody;
- packmates of a wolf that bit a spider;
- two factions of people with no quarrel, one of whom hit the other's friend: the same result as main.

Unit tests: each condition of the shared answer alone; permission from both sides; perception lost; a deer and an ordinary wolf that cannot win keep `WARY` or `THREATENING`; the report ends and so does the reason; a kill by `SIDE_ATTACKER` is not a feeding kill; the fourth reader. The guard's hunger stays under 40 in every scene, because above that it may hunt the wolf today.

Existing files to run: attack permission, appraisal, engagement candidates, judgement context, danger reports, tactical and scheduler wake tests.

## Files
- New: `src/engine/side_defence.py`, its unit test, one scenario file (the expected-failure file on this branch grows).
- Changed: `src/engine/appraisal.py` (the value), `src/engine/hostility.py`, `src/engine/danger_reports.py`, `src/core/cognition.py` (read method), `tools/rpg_measure/person_attack_summary.py`.
- Docs: chapters 02 and 04, the permission text in `docs/engine`, known limitations.
- For the milestone, named in the PR body only: the divergence entry and the parity rows on attack permission.

## Limits stated in the PR
- An animal does not walk to an attack it only heard.
- A pack of ordinary wolves does not defend against a healthy person: an equal fight counts as "cannot win" until slice 2.
- More wolves will die near towns (told to the owner).

## Revert path
Revert the PR. No stored data changes shape.
