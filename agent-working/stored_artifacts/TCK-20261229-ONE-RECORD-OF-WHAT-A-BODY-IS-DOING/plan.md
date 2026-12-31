---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
artifact_type: plan
---

# The common record of what a body is doing: plan (rpg-planner, v2, 2026-12-29)

For #1093 8171370268 (each action has a length, the bar only for blows and skills, everything editable in data). The owner settled the wakes in #1093 8171585807. The design review's points are in. Read from the code; nothing run. All numbers are first values.

**In short.** One small record on the body says what it does, with what, since when and until when. One data row per action says how long it takes and what the rules are. The effect comes at the end. The record replaces today's harvest counter and the hidden start tick of paid work, so there is one way to be busy instead of two. The first change moves harvest, picking up, looting and paid work onto it; eating, trade and the rest follow in groups.

## 1. The data row
| Field | Meaning | Eat | Harvest wood |
|---|---|---|---|
| `id` | its name | `eat` | `harvest_wood` |
| `sort` | what happens at the end; a name from a fixed list in the code | `consume` | `take` |
| `ticks` | length, or `from_target`: the thing's own row says it | 20 | `from_target` (8 to 25) |
| `quicker_with` | the attribute that shortens it, or none | none | `strength` |
| `per_point`, `most` | how much a point above 5, and the limit; left out = the common values 1% and 25% | - | - |
| `stamina_per_tick` | price; above 0, no stamina comes back while it lasts | 0 | 0, later 0.2 |
| `bar` | `waits` or `fills` while it lasts | `waits` | `waits` |
| `hit_share`, `hit_points` | a hit this hard in one tick stops it: share of health, points; left out = never | 0.05, 10 | 0.05, 10 |
| `serves_need` | the need it stills, which never wakes it; or none | hunger | none |
| `when_stopped` | `lost`, or `part`: the part done counts | `lost` | `lost` |
| `part_worth` | only with `part`: how much of the part done counts; 1 = all of it | - | - |
| `head_start` | how much better something else must be to stop it; left out = one common number | - | - |

The sorts: **take** (harvest, pick up, loot), **work** (a shift for pay), then **consume** (eat, drink), **wear**, **trade**, **make** (craft, repair), **learn**, **visit** (quest, guild). Only the first two are built in the first change.

**A new action without code:** a row with an existing sort, named by the content that uses it. A resource row names its harvest action, an item row names how it is used. So "drink a potion" is a row `drink`, sort `consume`, 10 ticks, agility, and the potion's row says `use: drink`.
**What still needs code:** a new sort. A wrong name or an impossible number stops the load.
**The bar's own numbers** (100 a blow, 10 a tick, 1 a point of agility, 5 stamina) go to data in the graze and agility change.

## 2. The record on the body
| Field | Example |
|---|---|
| `action` | `harvest_wood` |
| `target` | which place, thing or body: a sort and a number |
| `what` | which good, recipe or skill, by its name in the content; may be empty |
| `since_tick` | 4,100 |
| `until_tick` | 4,114: its last working tick, 15 in all |

Empty when the body does nothing. The end is fixed at the start, so the record counts nothing and does not change while it lasts, and a level gained halfway changes only the next action. A shortened length is rounded to the nearest whole tick, at least 1. How far it is follows from the two ticks.
`what` is empty in the first change. It is there from the start because a purchase needs shop and good, a craft smithy and recipe, a lesson teacher and skill, and a second change of the saved form is dearer than a field.
Two bodies that talk each have a record that names the other. They share one length, start both or not at all, and stop in the same tick. That is one more sort, not another field.

**One answer to "is it busy".** Today seven places read it from the body's task, and looting has no task at all. New rule:
- the **task** is a request for one tick: which row, with whom, what. Starting the action empties it;
- the **record** is the only answer to "busy". Who acts and who walks ask it first, so an empty task no longer means "idle" for a body at work;
- what the brain **chose**, and why (its project), stay where they are. Nobody reads them as busy, and the record never changes them.
Not in the record: a **step** (its own clock), a **blow** (the bar), a skill's rest, and **sleep and rest**, which give something every tick and have no fixed end. An action starts only when the last step's time is over. The first change leaves the blow out; the next one makes it an entry too (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING, #1093 8178806107).

## 3. Inside one tick
1. **Who acts.** A busy body gets no other act and no step. It thinks only when something wakes it (section 5).
2. **Decide.** Everybody else chooses. Starting an action is a request like any other.
3. **Walks and blows** happen, as today, before any action ends. **A choice made this tick beats the record:** a woken body that chose to flee or strike does so in this tick, and its record is cleared as stopped (with `part`, the part done is paid as for any stop). One that chose another action starts it at once.
4. **One place for actions**, in place of today's two for harvest. It takes them in this order:
   - **stop:** the body died or collapsed, was hit hard enough, cannot pay the stamina any more, was moved so that its target is out of reach, asked for something else, or its target is gone. The record is cleared and the reason noted. With `part`, the part done is paid now. Hunger or tiredness that brings a body down is a stop like any other;
   - **end:** the last tick is reached and nothing stopped it. All conditions are checked again, then the effect goes through today's transfer of goods and coin, and the record is cleared. A hit in the last tick still stops it;
   - **start:** new records are written, last tick included. A body whose action ended, or was stopped by anything but its own choice, starts nothing in the same tick. A hit in the tick of the start does not hinder the start: only a running action is stopped (rpg-planner, 2026-12-31).
5. **Count.** The bar stands or fills by the row, stamina is paid by the row, where both are counted today.

Later in the tick come two things that reach an action only in the next one: damage from the ground (fire, poison), which is lost health and not a hit, and a new long-term plan of the body, which asks for a stop and never clears the record itself.
Paid work changes here: today the wage is given before the blows, so a hit in the last tick costs nothing. From now on a hit large enough to stop the action stops the shift there too, and the part rule applies as for any stopped shift: 199 of 200 ticks pay 5 of 6 coins. A smaller hit changes nothing.

Always this order, bodies by number, no chance: the same seed gives the same run.

## 4. When something is missing at the end
| Case | What happens |
|---|---|
| The thing is gone, or another body took it first | nothing is gained, the time is lost, the body thinks in the next tick |
| Shop: sold out, or the price rose over its coin | no deal, coin and goods stay; the price is the one at the end |
| The other body leaves, dies or starts something else (talk) | both stop |
| The bag is full | stops, as today |
| Paid work stopped at 120 of 200 ticks | 3 of 6 coins, cut down to whole coins, tax on those 3. The town counts only whole shifts as upkeep done. Proof also for the last tick: a large hit pays 5 of 6, a small one the full 6. If towns fall into disrepair because shifts are often stopped, the part counts there too, later |
| Eating is stopped | the food is still there |
| Two finish at one tree in the same tick | the one who started first gets it; if both started together, the lower number (rare). The other leaves with nothing and thinks again. Today only the number counts; the order is set in the one place that hands out goods |
| Not enough stamina | an action starts only if the body can pay for its whole length; if something else drains it on the way, the action stops |

## 5. How the brain sees it
- Every decision asks the record itself whether the body is busy, and until when. Sleep and rest have no record (their end is not known) and keep their own questions; starting either clears a running record.
- A busy body does not think at its usual turns. Otherwise it would drop half of its work for a small gain. It is woken only by a real event (#1093 8171585807). The list stands in the settings that already say what wakes a sleeper, one line per event, and a line can be switched off there:
  - any hit, also one too small to stop the action; woken, the body weighs, and "go on" may still win;
  - an enemy that comes for it, or a cry for help, but only when its own senses tell it. So a busy body can still be surprised;
  - a need, once, at the moment it becomes pressing, and never the need that the action serves: hunger does not wake a body from its meal. A need that pressed already when the action began does not wake it either: the body chose with that need in view. No new field: "pressing now and not one step before" can be worked out. The owner did not name this event, so its line is the first to switch off;
  - its partner or target is gone: the action stops and it thinks in the next tick;
  - its own action has ended: it is free again and thinks in the next tick, not at its next usual turn. Without this a gatherer stands idle for up to ten ticks after every item (seen in a trace, 2026-12-31).
- The wake for a need gives the body its plan and then its choice, one tick after the other, as for a sleeper. A single wake outside the plan's turn could change nothing and would never come again.
- Woken, it compares "go on" with the rest, by the same worths as a fight. Going on has a head start (`head_start` in the row), so only something clearly better stops it.
- Others can see that a body is busy. Nothing uses it in the first change.

## 6. What becomes of the old fields
| Old | New |
|---|---|
| harvest and loot: target, progress, start, kind | the record; the old part is removed |
| looting follows from walking onto the thing | a request like the others |
| paid work: start tick hidden in the task | the record |
| "needs a full bar" and "empties the bar" for harvest | gone with the first change; for eating and gear with their groups |
| `step ready` tick, bar, skill rests, sleep debt | stay |

**Old saves.** The saved form changes once: the next free number, in the pull request of this change, with no other change to the saved form. A save made in the middle of a harvest or a shift loads with an idle body: it loses at most 25 ticks of harvest, or one shift's pay. The loader empties a stored task that asks for the old harvest or shift. An action name that the data no longer has loads as idle, with a note.
It needs the memory clean-up first, which brings the rule for removed saved fields.

## 7. Parts
One pull request, five worker steps:
1. **Rows and record**: rows, their check at load, the record, its typed update (set, clear; when both come in one tick, the clear is done first and the set stands), saving, the one question "is it busy". Nobody uses it yet.
2. **Harvest**: the one place for actions, and who acts and who walks ask the record.
3. **Picking up, looting and chests**, by request (3a).
4. **Paid work**, `part`, and who comes first at one tree. Then 4b: the old part is removed and the saved form takes version 8 (paid work counts on the old part until then; cut changed by rpg-planner, 2026-12-31).
5. **Wakes and head start** (5a), then the scenes and the documents (5b; cut by rpg-planner, 2026-12-31).

Then one small pull request per group: eat, gear, potion (its plan says where a body stands while it eats, so that nobody blocks the inn's door for 20 ticks; the count of who holds the door comes first); trade, quest, lesson; craft and repair; stamina for work, and no stamina back during a blow's recovery.

**Proof of the first change.** Two kinds, a person and a wild plant eater or an orc, each with a control: harvest to the end; a harvester that is hit and chooses to flee takes its first step in that same tick; a hard hit stops it, a small one does not; a body gnawed at by a weak enemy (five hits of 4% in five ticks, none of which stops the action) looks up and decides, and may go on; a very hungry body finishes its meal (with the eat group); a body that collapses at work; two at one tree; a shift stopped halfway is paid in part; no blow can come from a bar that filled during work; save and load in the middle of an action gives the same end. And a test for the owner's condition: change every field of a row in data only and add one row, and the game follows with no code change.
**Its event:** an action was stopped, with action, reason and part done. The end is already seen by its effect.
**Watch:** wood, ore and herbs brought in, wages paid. **Wrong if** a body stays busy past its last tick, or starts and stops the same action again and again.

## 8. Settled by the owner
1. Dropped: a busy body gives no free blow (#1093 8174020923). The free blow itself is gone (#1093 8178325408), so nothing is left to rule.
2. **The shop's goods and price count at the end of the deal** (#1093 8173992764). Holding goods back for a buyer can come later.

For information:
- A small hit does not stop an action, only one of more than 5% of its health, or of 10 points. That is today's rule for harvesting, now a number in each row.
- Work stopped early is paid for the part done (on the approved page): 120 of 200 ticks gives 3 of 6 coins.

## Since the plan was written (rpg-planner, 2026-12-31)
- The bar's numbers and a blow's stamina are in `data/content/combat/blow_settings.yaml`; what is left over of a full bar now counts for the next blow. "No blow can come from a bar that filled during work" stays as it is: with `bar: waits` the bar stands still.
- A step has its own clock, and a body can run; an action starts only when the last step's time is over.
- The saved form is at version 7, so this change takes 8, once, in step 4b, when the old part goes. Until then the record is part of the hash only while it is set.
- Step 1: today's code does have a length for picking up and looting (10 ticks, `interaction.py`), so the two rows ship with 10. To be ruled by rpg-planner.
- Step 2: the one place runs inside the existing interaction routing slot, after walks and blows, so no clock reading is added. A kind of node with no content row gathers with the default row from the settings file. `HarvestAction` went with `HarvestSystem`, whose length it was the only user of.
- Step 4b: the readers that ask the record (the leader's check, the movement candidates) now see paid work too. Wanted: a body at paid work stands still like any other busy body (rpg-planner).

- Step 5b (rpg-planner): a body at work does not weigh its long-term plan at its usual turn either, only on an event; a new plan for another place stops every running action.
- Repairs after the reviews (rpg-planner):
  - a body at work weighs its plan on a new danger report (`cry`) and a need come to press (`need`), and in the tick in which its action ends or stops; it looks for no fight;
  - one rule, after the plan is settled, asks the stop: the pass changed the current project or step and the new step is not done where the body stands (also a creature out of reach, a rest elsewhere); an action starting in that tick counts as running;
  - an action starts only when the last step's time is over; a request without the stamina is taken up;
  - the load refuses a row the code cannot use;
  - no `busy()` helper: it had no caller in the game. The answer to "busy" is the record itself; sleep and rest keep their own questions. This replaces "one question" in sections 5 and 7.

## For the next groups
- A request must name its row and `what`: a building does not always mean work, and "eat here" must differ from "work here".
- "Is this the same request" compares the target only today; it must compare the row and `what` too, or a change from one deal or recipe to another at the same building counts as going on.
- The load does not check that a body can ever pay a row's price times its length; needed once a price is above 0.
- A tiredness that comes to press between the last plan turn and the start of a long shift is weighed at the shift's end only.
- An end needs more than transfers (wear, learn, consume).
- Talk needs a paired start and stop.
- Two one-tick takers are parted by the lower number, not by the earlier start.

## Design review
Two rounds, 2026-12-29. Record FIT, data row FIT, order within a tick FIT after its notes were taken in: a new choice counts in the tick it is made, and a body that flees from paid work is paid its part. Sentence for the pull request: "The record and its data row fit for later actions such as trade, craft and talk, and a body's new choice takes effect in the tick it is made."
