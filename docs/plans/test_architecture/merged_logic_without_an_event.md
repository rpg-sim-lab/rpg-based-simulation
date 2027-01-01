---
status: active
layer: testing
authority: P2
audience: agent
tags: [testing, observability]
---

# Merged game logic and the events that record it

Which game logic merged from 2026-12-12 to 2026-12-27 leaves a typed event, and which SimQ scores. A list, not a build order (owner, #1093 8110827018, 8110926466, 8111058491): a missing event is added when a feature next touches that code; a common-sense weight is enough; SimQ is rebalanced once, on an owner ask.

Source: the 125 commits on main that changed game code in that time, sorted from their pull request texts, with every event name checked in the code. 35 change no behaviour or are tooling, 48 repair an existing rule, 42 bring new logic, which gives 31 pieces.

| | Pieces |
|---|---|
| No event of the logic itself | 24 |
| Event recorded, not scored | 3 |
| Event recorded, but SimQ reads it wrongly | 1 |
| Event recorded and scored | 3 |

"Trace today" names what a reader can use without a new event. The review record, the cause record and the decision trace are optional files; the daily batch writes the first two. A counter is kept in the replay only and reaches no report.

## No event: add one when the code is next touched

| Logic | PRs | Trace today | Ticket | Worth an event |
|---|---|---|---|---|
| Every "can I win" judgement uses one power judgement; a bad wound counts one band lower, companions nearby one higher | #1203 #1405 | none | fight motives, partly | yes, on the fight-start event: own band, wound, companions counted, the foe's band; not one event per judgement |
| A body learns how dangerous a species is from its own decisive fights | #1275 | none | none | yes |
| Bodies that see or hear an attack may answer it, each kind with its own strength; heroes, merchants and scouts too | #1284 #1396 #1409 #1412 | counter of how a report ended | fight motives, partly | yes: one event, "answers an attack", with the reason and the kind |
| A body may strike a wild creature that attacked its own side | #1338 | none | fight motives | yes, as a reason in the event above |
| A creature's turn compares fleeing, keeping away, striking, eating and going on | #1394 | decision trace, off by default | reflexes and goal time, partly | yes |
| A cornered body turns on its attacker | #1411 | none | fight motives, partly | yes |
| A hunter gives up a chase that does not close | #1139 | decision trace, off by default | reflexes and goal time | yes |
| A tired body goes only to an inn it remembers; one that cannot pay sleeps elsewhere | #1407 #1448 | `rest_refused` covers the refusal at the inn only | known places; work and shops | yes |
| A starving body that knows no food searches wider, also at night | #1107 | known food in the cause record | known places and search | yes |
| A vague lead has no coordinates: the body walks to the region and looks | #1154 | none | known places and search | yes |
| A declared taboo list stops eating one's own kind | #1170 #1176 | refusals for loot in the cause record | none | yes, as a check that stays at 0 |
| A body joins a guild at a hall it remembers, and leaves it at death | #1206 #1274 #1433 | the guild's member list in the state | none | yes |
| A body that agrees to help goes to the place it was told | #1430 #1446 | counter of how a task ended | none | yes |
| Children and elders start fewer fights | #1434 | none | fight motives, partly | maybe: the life stage on the fight-start event |
| A decayed body leaves its goods on the ground | #1305 | pickups in the run ledger | none | maybe |
| A dead body carries what its kind is made of | #1385 | corpse loot in the run ledger, any kind | none | maybe |
| Every death settles its goods the same way, and the heir gets what the body still held | #1320 #1357 | none | none | maybe |
| A council holds a town and its treasury | #1255 | coin totals in the run ledger | none | maybe |
| A territorial body walks its own land | #1408 #1427 | goal in the review record | reflexes and goal time, partly | maybe |
| A body visits a known place out of curiosity | #1424 | goal in the review record | known places; goal time | maybe |
| Each kind has a peak hour that moves its goals | #1123 | sleep ledger start hours, goals in the review record | reflexes and goal time, partly | no: a count over the review record gives it |
| A starving body eats what it carries with an idle enemy in sight | #1109 | meals | births, deaths and hunger, partly | no |
| A town draws only bodies that have a use for it | #1356 | goal in the review record | goal time, partly | no |
| Role numbers and kind names give no privileges | #1185 #1249 #1314 | none | none | no: a removal |

## Event recorded, not scored

| Logic | PRs | Event | Ticket |
|---|---|---|---|
| A sleep lasts until the body is rested; a hit or hunger wakes it | #1123 | `sleep_started`, `sleep_ended`, `body_collapsed` | sleep clock window |
| A badly hurt body moves slower | #1418 | `body_state_entered`, `body_state_left`; no row in the weights list | none |
| A body puts on the better thing it carries | #1423 | `item_equipped`, not in the light modes | reflexes and goal time, partly |

## Event recorded, but read wrongly

| Logic | PRs | Event | What is wrong |
|---|---|---|---|
| Guilds offer only quests that can be done, and the town pays | #1429 | `quest_started`, `quest_completed`, `quest_reward_dispensed` | A quest that is paid, or waits for its pay, is read as started. A quest given up leaves no event: `quest_failed` is never sent. rpg-planner has filed the ticket. |

## Event recorded and scored

| Logic | PRs | Event | Pillar |
|---|---|---|---|
| A territorial body moves its home to where it last ate | #1408 | `world_emergence_event` | NARRATIVE, as any world event |
| Deep land kills over hours, not on contact | #1304 | `hazard_drain_applied` | WORLD, SURVIVAL |
| A body places its level-up points by its kind, temperament, taste and life | #1316, amended by divergence 2.326 | `level_up`; the split and its reasons are not read | PROGRESSION |

## Limits of this list

The sorting rests on the pull request texts, not on every full change. The line between a repair and new logic is a judgement for a few: skill blows and armour (#1351), partial looting (#1370), the retired region goal (#1352), the end of walks home without a goal (#1365) and flight past a region's edge (#1373) are counted as repairs, and so is leaving out a goal with no free place (#1438). rpg-planner read the list and set the last column (2026-12-27).
