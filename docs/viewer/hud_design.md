---
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering, hud]
---

# HUD of the Godot viewer: design of the first version

Kept by `hud-designer`. Approved by the owner as the first version, with the condition that it can grow and change without a rebuild (rpg-private#2 8303506388). It says what the watcher sees and how the HUD is cut into parts; the order of work is the wiring plan's. It opens no building and orders no art.

Lines marked (proposal) were chosen by the seats and not put to the owner. The clickable page behind this text is a throwaway: its look and behaviour were approved, its code is not a model. It has its facts and places fixed in the code, so moving a panel meant touching every panel. Section 5 is there to prevent that.

## 1. What a watcher wants to know, in this order
| # | Question | Where it is answered |
|---|---|---|
| 1 | What is happening? | news, always visible |
| 2 | Who is that? | one click: the opened thing |
| 3 | Why does it do that, and who wins? | first view of a creature |
| 4 | How is the world doing? | one click: world view |
| 5 | Show me everything about it | one more click: detail pages |

A fact is ranked by this test: does it explain what the creature does NEXT, or WHO WINS? What the record happens to hold is no reason to show it first (8302089183).

## 2. Places on screen
| Place | Holds |
|---|---|
| left | the opened thing, one at a time: creature, event, one people, world |
| right | the news, always visible |
| top middle | number alive; a click opens the world view |
| bottom | time bar |
| middle | the map, always free |

Decided in 8302559062. One key hides everything. On a narrow window the news moves below the opened thing.

## 3. What each thing shows, in order
Facts marked + need the record first: [needs, action, readiness] TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION; [gear, stats, skills, wounds, stamina] TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA.

**Creature, first view**: kind and name, role, people (a link) | goal and to whom | running action as a bar + | health, level | readiness + from a blow until it is full again | stamina, hunger, tiredness +, a full bar is always good | worn gear, open wounds + | in a fight: each opponent with health, level, readiness +.
**Creature, detail pages** (one open at a time, the choice stays for the next creature):
1. Fighting: attack, defence, dodge, speed, reach + | skills with strength, price, rest + | nine attributes +
2. Things: worn, by slot + | gold | carried, with number +
3. Life: last day as a strip (health line, goals below it) | latest events | hours lived | family, last
**Dead creature**: how it died, in place of goal, action and needs.
**Event**: who, what, whom | when | up to three events of the last day that led to it.
**World view**, pages: Peoples (number alive and its line; per people a bar, a line, the change in the last day; who loses most on top; here is the switch "which peoples live where" for the map (8301527137), and the list is its legend: each people with its map colour and dot shape) | Deaths (what kills most, who kills whom) | Places (+ later; same place marks as the map, never swords or skull).
**One people**: number and line | born and died in the last day | who died lately | what killed them | who is alive, strongest first.
**Building** (proposal, first version only this): kind, who is inside.
**News**, three weights: big, a people dies out (taller, with a sentence) | normal, humans and goblins | small, animals among themselves and level-ups. A fight that ends in a death is that death's row. Many blows are one fight. Which kinds count as normal is a value in a list, because other worlds have other kinds.

## 4. Moves
- Every name is a link. Opening an event moves the map to its place and the clock to its moment (8301573963, 8301706709). Opening anything else never moves the map.
- Back restores the thing and its time. Pages of the same thing are no step for back.
- Opening an event pauses. "Now" returns to the newest moment watched. Marks for events that were not watched yet do not show on the time bar. Going back in time keeps later news visible but dimmed.
- Previous and next event: of the creature last opened when it has one, else of the world.
- "Go to" asks the map to go there.
- The switch "which peoples live where" stays on when the world view is closed. While it is on, a small sign stands beside the number alive; a click on it opens the legend again (proposal).
- Pictures stand without words; the word, the exact number and the full sentence are on mouse-over (8301793026); built as "on focus", with the mouse as one way to focus, so that keys or a gamepad can follow. Names, page titles and numbers stay as text. A picture that is missing or misread is replaced by one word until it is redrawn. What one must know is never only on mouse-over (proposal).
- A finished action stays half a second of real time while the clock plays, faded, without its bar; paused, the exact tick is shown (shown to the owner in the page; same rule on the map).

```
number alive -> WORLD (Peoples | Deaths | Places) -> ONE PEOPLE <-> CREATURE (first view -> Fighting | Things | Life)
map figure ---------------------------------------------------------^    ^ |
news row -> EVENT (its names) -------------------------------------------+ |
            ^------------------------------- a row in Life ----------------+
```
Every thing is at most three clicks from the map. No deeper level than the detail pages; a new fact goes on a page or replaces a weaker one.

## 5. How it grows without a rebuild
**Fixed from the first day** (changing one of these is expensive, so they are few):
- F1. One way in: a panel is GIVEN two things, the thing it shows and a source (the world picture of the shown tick, plus named histories up to that tick, such as the last day or the deaths). It fetches nothing itself: not the open thing, not the record, not the server, not another panel. So the same panel can stand twice beside itself, for two creatures or two runs.
- F1a. Every value comes with a status: known or not recorded; later also believed, with by whom and since when. Forms draw the status, so a belief can never look like a fact.
- F2. One state, owned by the core: clock, LIST of opened things (today always one), back list, filters, map switches. The map's selection is worked out from it: the opened creature or place, else nothing. Panels ask for a change ("open this", "go to that time") and are told when it changed. Orders to the simulation, if a player ever takes part, get an exit of their own and never go through this state.
- F3. A thing is a pair (kind, id), unique within one run; the source says which run. Links, back, map and news use only this pair.
- F4. Lists decide WHAT is shown, parts decide HOW. Six lists, as data files:

| List | One row says |
|---|---|
| kinds of things | name, picture, which pages it has |
| pages | title, picture, its facts in order; the first view is a page like the others |
| facts | where in the world picture, which form, picture, sentence for mouse-over, when to leave it out; for a list, which page describes its rows |
| events | picture, sentence, weight, who is linked |
| places | which panel sits where, also for a narrow window |
| words | every text on screen, by key |

- F5. Few forms, each its own small scene that knows nothing about creatures, each built when a page first needs it: picture, number, bar, line over time, strip, slots with numbers, row with names, list of rows, comparison bars. A fact names its form. A list draws only the rows one can see; sorting is the core's work (500 bodies).
- F6. Look (colours, sizes, frames, font) in one Godot theme, named by purpose, never in a panel.

**What a later wish costs**
| Wish | Change |
|---|---|
| a new fact of a creature | one row in facts, one in pages |
| other order, or a fact moved to another page | rows in pages |
| a new event, another weight | one row in events |
| items, places or quests to open | one row in kinds, its pages and facts |
| panels swapped or a new place | rows in places |
| another look, bigger text, another language | theme, words |
| a new way to draw something | one new form |
| a live game instead of a finished run | nothing: only the clock differs |
| follow one creature, two things side by side | a new mode: the same panels, given a second thing or a second source |
| a belief of a creature | a status on the value (F1a), drawn by the forms |
| keys or a gamepad | another way to focus |

**Limits, so that the structure stays small**: the lists hold names, order and choices, no formulas and no conditions beyond "leave out when". Anything that must be worked out (who killed whom, change in a day, news weight of a fight, whether a value is urgent) is a named value in the core, tested there. Not built now: free window dragging, saved layouts, several themes, a general layout engine, plug-ins.

**A fact that is not there**: a fact missing in an older record is left out of the first view and "not recorded" on a detail page. An unknown kind, item or event gets the stand-in picture and its plain name. The HUD never stops on it.

## 6. Proof that it can grow
Each is a test in the building tickets. They use INVENTED facts, events and kinds in test lists and a test world picture, because a real one could be a special case in the code. They change lists only; if a panel's code must change, the cut is wrong and is repaired before going on.
1. Add an invented fact to the creature's first view and take it away again.
2. Swap two facts, move one to another page.
3. Add an invented event and give it another weight.
4. Swap news and opened thing, on a wide and on a narrow window.
5. Add an invented kind of thing with one page; open it, go on by a link, come back.
6. Play a record without the + facts; later one with an unknown item.
7. Another theme: every panel looks different. A check finds no colour or size written in a panel.
8. The same tick of a finished file and of a growing file gives the same panels.
9. One panel stands twice, with two creatures.
10. A check finds no name of a fact, event or kind in panel or form code.

And for people (the owner tries them on a recorded run): find the last death and who did it; say what a creature on the map wants; follow from killer to victim and back; find which people loses most, and who of them died.

## 7. Order of building (proposal; the ticket cut is viewer-planner's)
1. State, lists, the first forms, places, theme, time bar, creature with what the record has today. Proofs 1, 2, 4, 6 (first half), 7 to 10.
2. News and event, links, back. Proof 3.
3. World view and one people. Proof 5.
4. Detail pages and the + facts as the record gets them. Each should cost only list rows: this is the real test of section 5. Proof 6, second half.
Places and theme belong to step 1, because later they are expensive.

## 8. Seam to the map
As in the live map design, section 4. The core owns what is open and works out the map's selection from it; the wiring plan, sections 1 and 2 ("one selected body", "map owns selection", "moving the camera never opens a panel" stays true), needs that correction. The HUD adds: an opened people gives its members; a click on a building opens the list of who is inside. Action pictures, fight and death are the same pictures on both sides. Filters for the news do not hide anything on the map (proposal).

## 9. Still open
- Names for creatures; "Human 9" is what the record gives.
- What may interrupt the watcher. Today: nothing.
- Look and font; the font needs a licence.
- Why a creature chose its goal: needs its own design on the RPG side.
- Starting values to judge while watching: half a second, three related events, who counts as normal in the news.

## 10. Sources
Navigation and priority: [object-oriented UX](https://alistapart.com/article/object-oriented-ux/), [priority guides](https://alistapart.com/article/priority-guides-a-content-first-alternative-to-wireframes/), [progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/).
Structure (Godot manual): [scene organization](https://docs.godotengine.org/en/stable/tutorials/best_practices/scene_organization.html) (a part has no dependencies, siblings do not know each other, a parent passes things on: F1, F2), [resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html) (data apart from nodes, as text files: F4), [theme](https://docs.godotengine.org/en/stable/tutorials/ui/gui_skinning.html) (one theme with variations instead of local changes: F6), [containers](https://docs.godotengine.org/en/stable/tutorials/ui/gui_containers.html) (nested containers instead of fixed positions: places). The full list: hud_references.md.
