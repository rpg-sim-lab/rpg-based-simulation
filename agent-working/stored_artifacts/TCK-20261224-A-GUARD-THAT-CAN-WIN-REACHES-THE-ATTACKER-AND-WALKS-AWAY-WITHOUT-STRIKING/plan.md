---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
artifact_type: plan
phase: done
date: 2026-12-24
tags: []
---

# Plan: a body may fight a wild creature that attacked its own side

Revision 2: rpg-planner's and rpg-designer's answers are built in. Plan only: code starts when the planner says so, with the rule text on main.

## The rule and its source
- Owner #1093 8030095425: a body that knows of an attack on its own side may fight that attacker, and the attacker may fight back. Every kind.
- Owner #1093 8030563932: the attacker may be struck while the report lasts (300 ticks after the last known strike). A creature that only struck back counts as an attacker.
- It applies when at least one of the two is a wild creature. Fights between people do not change.
- Caution (rpg-designer's wording): "Caution asks whether the body can win: one that judges it can win may strike an attacker that also threatens it, without leaving first. One that judges it cannot win keeps its wary or threatened answer, unless it has come to defend another and weighs standing (AGENCY-07, standing for another)."
- Own side of a wild creature: "its own side is its own kind within its faction, and no other body counts a wild creature as its own side".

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
- `other` is not on the holder's own side in the narrow sense (`same_group` below).

Two pure helpers in the same module:
- `on_own_side(holder, victim) -> bool`: whom the holder stands up for. For a wild holder: its own kind within its faction. For any other holder: its own faction, or a faction whose catalog row gives a report's victim a factor above 0 (hostility "none" and any trust: low, low_medium, medium or high), but never a wild creature.
- `same_group(holder, other) -> bool`: whom the holder never strikes for this reason. Its own faction; for a wild holder, its own kind within the faction. Peace protects a victim, not an attacker.

So a tribe at peace with wolves answers the wolf that bit a tribesman, that tribe's guard does not defend a wolf, and a wolf may answer a boar that hurt a wolf.

Nothing is stored and nothing is written. The answer is worked out from the reports a body already holds.

### The new relation value
`Relation.SIDE_ATTACKER`: "it attacked my own side, and I may fight it". It joins `ATTACK_RELATIONS`. It is not `FACTION_HOSTILE`, so no reader mistakes an animal for a faction enemy.

`relation()` decides in this order:
1. `FACTION_HOSTILE`, as today.
2. `PREDATION`, as today.
3. `SIDE_ATTACKER`, when the shared answer is yes, the holder perceives the other, and the existing power judgement says the holder can win. This is asked in every case, also when the other cannot eat the holder.
4. `THREATENING`, `WARY`, `NONE`, as today.

Two limits, called limits in the code comment, the docs and the ticket, not the rule:
- The fixed order (fight before leaving) lasts until slice 2 weighs both.
- "No target when it cannot win" also lasts until slice 2. By the rule, a body that came to defend another may weigh standing even then.

Step 3 must also run for pairs where neither eats the other, which `relation()` returns early for today. The shared answer reads the held reports first, so a body with no named report pays one length check.

### The readers that change
| reader | today | change |
|---|---|---|
| `hostility.relation` | eating and danger only | the order above |
| `hostility.attack_allowed` | recent hit, or `PREDATION` either way | also when either side has the REASON (the shared answer) and perceives the other. It reads the reason itself, never the `SIDE_ATTACKER` relation: "can win" decides only whether the holder gets a target. The attacker gets permission only, no reason and no target |
| `danger_reports._against_attacker` | the faction verdict | for a pair with a wild creature: the shared answer, without perception, because the holder is still far away. This is what makes the GOAL answer: without it a guard of a faction at peace with animals gets the permission but never sets out |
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
| guard of a faction at peace with animals, starting 13 tiles away | arrives, stands beside the wolf, never strikes | kills it at tick 26 |

The same guard starting 9 tiles away sees the attacker, so its report names the wolf. On main it then never sets out, because it is not hostile to wolves. From 13 tiles it only hears the cry, and a report with no name is answered today. The scenario therefore starts where the guard can see the wolf but not reach it.

A dead victim stays in the state in these scenes, so the reason outlives the victim. A victim that has left the world is on nobody's side, and the reason ends with it.

### How a packmate comes to strike
Only through the new relation, when the attacker is already in its sight. That is enough for the pack scene. No wild archetype has a `defend_weight` (all six that have one are human), so no animal walks to an attack it only heard. That would be new content and a gameplay choice: a limit of this plan, and no content is added.

## Questions, answered

**1. May a body that can win put the fight before its flight?** Yes (rpg-planner, wording by rpg-designer). `THREATENING` never asks who can win, so without this a winning guard turns and flees each time the wolf closes in.
- Measured in four scenes (guard attack 35 and 45, wolf health 70 and 100): with caution first, the guard broke off at tick 27 and landed its first hit at tick 48. With the fight first, it landed at tick 38, and later hits also came about 10 ticks earlier. Both guards win; the first looks broken.

**2. Is a wolf on the side of a people at peace with wolves?** No. No other body counts a wild creature as its own side.

**3. Does a body the creature cannot eat need the "can win" check?** Yes, in every case.

**4. A kind that always flees.** The choice stays within a kind's way of fighting. Nothing in the code or the content says today that a kind always flees:
- No kind declares a way of fighting. AGENCY-07 names it as content still to come (TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS).
- `temperament` (timid, steady, aggressive) is declared for species, but its schema says "no reader yet". "Timid" is not "always flees" either: the goblins are timid too.
- So this is a limit, no field is invented, and there is no test for it. In practice a small plant eater does not judge that it can win against a wolf, and it still flees; that is tested.

## Pairs that change
Only pairs with a wild creature where one side holds a report naming the other:
- people and wild creatures, both ways;
- two wild creatures of different species or factions, for example a spider and the wolf that bit another spider.
Not: people and people; two of one species in one faction; any pair without a named report.

## Durable state, lifecycle and clocks
- No new record or field. Identity of the reason: (holder, attacker, victim), read from the held danger report.
- It starts when the holder's report names the attacker, and ends with the report: forgotten after 300 ticks, attacker seen dead, place reached with no attacker in view, or dropped for a newer one. `DangerReportPhase` stays the only writer and clearer.
- A report written in a tick is read from the next tick on.

## Seam list
Called from outside their module:
- `side_defence.attacked_my_side(holder, other, bodies) -> bool`: by `hostility`, `danger_reports`
- `side_defence.on_own_side(holder, victim) -> bool`: by `danger_reports` (goal score and target order), so there is one meaning of own side
- `MemoryModel.attack_victims_by(source_id) -> tuple[int, ...]`: by `side_defence`
- `Relation.SIDE_ATTACKER`: a value, read through `ATTACK_RELATIONS`

## Tests
Kernel scenarios with `run_with_control`, checked on the strike itself:
1. A guard strikes the wolf that bit a neighbour (today's expected failure turns into a pass), and the orc as before.
2. A guard strikes for a merchant.
3. A strong packmate strikes the person who hit a wolf.
4. A guard of a faction at peace with animals starts out of reach, sets out, and strikes the wolf that bit one of its own.
5. A body that the attacker threatens and that cannot win still flees.

Controls, no strike:
- a wolf that attacked nobody;
- a wolf at the place of a report that names nobody;
- packmates of a wolf that bit a spider;
- a guard at peace with wolves, when another wild creature hurts a wolf;
- two factions of people with no quarrel, one of whom hit the other's friend: the same result as main.

Unit tests: each condition of the shared answer alone; a holder that cannot win gets no `SIDE_ATTACKER`, whether or not the attacker can eat it; a holder that cannot win, with no recent hit and neither hunting the other, still has permission, both ways, and neither gets a target; a victim whose faction the catalog trusts "low" counts as own side, and one with trust "none" does not; a wolf answers a boar that hurt a wolf; permission from both sides; perception lost; a small plant eater and an ordinary wolf that cannot win keep `WARY` or `THREATENING`; the report ends and so does the reason; a kill by `SIDE_ATTACKER` is not a feeding kill; the fourth reader. The guard's hunger stays under 40 in every scene, because above that it may hunt the wolf today.

Existing files to run: attack permission, appraisal, engagement candidates, judgement context, danger reports, tactical and scheduler wake tests.

## Files
- New: `src/engine/side_defence.py`, its unit test, one scenario file (the expected-failure file on this branch grows).
- Changed: `src/engine/appraisal.py` (the value), `src/engine/hostility.py`, `src/engine/danger_reports.py`, `src/core/cognition.py` (read method), `tools/rpg_measure/person_attack_summary.py`.
- Docs: chapters 02 and 04, the permission text in `docs/engine`, known limitations.
- For the milestone, named in the PR body only: the divergence entry and the parity rows on attack permission.

## Limits stated in the PR and the ticket
- The fixed order and "no target when it cannot win", both until slice 2 (see the order above).
- A kind cannot declare that it always flees (answer 4).
- A body with any attack target stops avoiding a second animal that threatens it. Prey and faction targets already work this way; slice 2 weighs it.
- "Can win" is judged afresh each time, so a guard close to the line can gain and lose its target during a fight.
- A guard that cannot win may still set out: the goal multiplies its score by `cannot_win_factor` (0.5), and this stays. The goal may pull it in while wariness holds it about 5 tiles off. In the "cannot win" scene I count how often it turns back and how long it stays, and give both numbers in the PR. If it goes back and forth, that is a limit until slice 2, with no extra code.
- State hashes move: a winning body that is threatened now wakes and acts as a fighter, so the wake order changes.
- An animal does not walk to an attack it only heard.
- A pack of ordinary wolves does not defend against a healthy person: an equal fight counts as "cannot win" until slice 2.
- More wolves will die near towns (told to the owner).

## Revert path
Revert the PR. No stored data changes shape.
