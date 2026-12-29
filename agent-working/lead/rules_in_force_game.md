---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Owner rules in force: the game

For rpg, testing and lead seats, and for whoever changes game code. How we work is on `rules_in_force.md`, which every seat reads; the upkeep rules are there too.

| id | rule | date | status |
|---|---|---|---|
| #715 6966949325 | Fantasy kinds have their own origins (undead from corpses, magic); no "every kind" rule from natural species only | 2026-11-18 | IN FORCE |
| #715 6997644382 | Tuning values (calendar, timers, rates, thresholds) live in data files, not in src constants | 2026-11-19 | IN FORCE |
| #715 7074277591 | Checks never split victims into person and non-person; kinds are equal, only properties differ | 2026-11-22 | IN FORCE |
| #715 7074514233 | Combat has many motives: group combat measures by motive, not diet; uneaten kills are not bad by default | 2026-11-22 | IN FORCE |
| #715 7131896269 | Fantasy RPG core first (levelling, combat, strategy); economy and politics only work-enough | 2026-11-24 | IN FORCE |
| #715 7277753834 | No rpg/core engine optimisation now; performance findings are flags only | 2026-11-30 | IN FORCE |
| #1045 7548260204 | Every action comes from the brain: no fixed reflex lists that bypass it; rework in the cognition milestone | 2026-12-09 | IN FORCE |
| #1045 7572628217 | Realism is a shortcut, not a goal: judge designs by fun, diversity, unpredictability, richness | 2026-12-10 | IN FORCE |
| #1045 7572551320 | A reflex is a fast path inside the entity's thinking component (same per-kind data and trace), not a separate system | 2026-12-10 | IN FORCE |
| #1093 7608097334 | SimQ is maintained as integration and end-to-end testing | 2026-12-11 | IN FORCE |
| #1093 7608108357 | SimQ checks scores and event data | 2026-12-11 | IN FORCE |
| #1093 7651336050 | Action selection weighs needs and goals; no detailed per-case conditions in the entity | 2026-12-12 | IN FORCE |
| #1093 7651419538 | No narrow exceptions to world rules: never bend a foundation rule (e.g. night sight) for one case; only natural traits differ | 2026-12-12 | IN FORCE |
| #1093 7651559173 | Day/night is factor-based scoring, not if(day)/else(night) branches | 2026-12-12 | IN FORCE |
| #1093 7836525274 | The full RPG is observer-only. Town defence step A runs beside the M1 close; its fight-back and flight hold are the first slice of the scored-brain rework (8025134361). P0 may start (8024823309) | 2026-12-18 | IN FORCE |
| #1093 7883066824 | Survival-rate balance gets little effort now: a shift or extinction from food scarcity or ecosystem balance is disclosed in the PR body, with no kits, tuning or owner ask. People-on-people predation and defect-caused deaths still stop. Light rebalancing of bodies that die far too fast: 8016021588 | 2026-12-20 | IN FORCE |
| #1093 8016021588 | Bodies that die far faster than common sense expects may be rebalanced lightly (health, drain, formula); small effort, no tuning loop | 2026-12-24 | IN FORCE |
| #1093 8024823309 | RPG todo tickets may start (rpg-planner picks). Cognition code waits until #1274, KindExperience, town defence step A and the needed item 6 R3 rows are merged or moved out. Item 8 stage 8e is after M1. M1 closed 2026-12-25 (8066747749) | 2026-12-24 | IN FORCE |
| #1093 8039611449 | The daily batch report lists every PR since the last batch that changed src/, data/ or config/, and counts each behaviour PR's watch line (seen and fine, seen and wrong, never happened); it blocks nothing | 2026-12-24 | IN FORCE |
| #1093 8052302838 | New logic is judged by common sense, project direction and one small run that shows it works. An old SimQ score is not a target: nobody traces or repairs a score only because it moved (8052270520). Until later phases SimQ only points out dramatic changes; no larger SimQ build now | 2026-12-25 | IN FORCE |
| #1093 8052442722 | The SimQ nightly goes red only for a dramatic change, a failed run or a missing earlier night; other moves are listed. Dramatic: a pillar loses its data in at least half of its runs (all, if fewer than 10), or moves a grade the same way in at least half (10 or more runs). The 15 grade_stability slow tests are deleted | 2026-12-25 | IN FORCE |
| #1093 8060531674 | A looter takes the coin and what fits its bag (food it may eat first); the rest stays on the body | 2026-12-25 | IN FORCE |
| #1093 8066747749 | Milestone 1 (systemic_foundation) is closed on e5ba1823e with its known gaps listed; the todo hold of 7609112756 has ended. [SUPERSEDED BY #1093 8096321376] Testing, RPG and ubuntu stay without background workers; each is a new owner ask | 2026-12-25 | IN FORCE |
| #1093 8067514804 | World rules: a people may attack those its data calls intruders, in its own region, seen by a member; every kind helps its own, strength in data; exhaustion wins over a present attacker; a hit in a fight counts as the last known strike for the 300 ticks; an heir on bad terms does not inherit; guards, adventurers and raiders start with plain gear (own PR, after the scored brain) | 2026-12-25 | IN FORCE |
| #1093 8071951008 | Ground in a town stops healing whoever stands on it, but only after resting works properly (the recover ticket lands first); natural healing stays | 2026-12-26 | IN FORCE |
| #1093 8083681157 | World rules: a level-up gives only the new level's extra health and heals no wounds (after resting works, own PR); everyone standing around the same enemy, as far as a body sees them, counts as one side; a walk ends with the goal it belongs to | 2026-12-26 | IN FORCE |
| #1093 8086210617 | Once the open fight changes are merged, cognition and actions together are the main RPG work on both hosts. No ambition ships until bodies have at least three really different ways to pursue it; existing actions without a starter are connected first (gear, craft, sell, store, quests, train, news). [Its clause that new fight problems are only filed: SUPERSEDED BY #1093 8118261397; order of work: same comment] | 2026-12-26 | IN FORCE |
| #1093 8086027660 | Cognition slices are tested on paper (the rules' own chances) until the system is complete; the long runs planned for it wait. Per behaviour PR unchanged: CI, one small real-kernel scenario, one review | 2026-12-26 | IN FORCE |
| #1093 8110827018 | The "SimQ coverage" line of a game PR names each piece of new logic SimQ cannot see yet, or says the PR adds none; "None, on purpose" is no longer used. New logic worth measuring records its event in the same PR (changes only, not per tick), with a common-sense weight if a score is wanted; no tuning, calibration run or new reference scores (8111058491, corrects 8110926466). A score that falls badly with no clear cause is flagged in one line and work goes on. The one full rebalance waits for an owner ask | 2026-12-27 | IN FORCE |
| #1093 8118261397 | RPG work goes from the root to the leaves, both hosts: (1) body and world: needs, rest, movement, senses, fighting, basic interaction, with the paused fight work started again; (2) mind: memory, goals, search, pause and resume, flight; (3) growth: levels, skills, gear, learning; (4) trade and work: only what the layers above need; (5) groups: factions, war, politics later. First ambitions are "grow strong" and "see the world"; "get rich", selling, recipes and crafting wait. Work already written is finished, gear buying included | 2026-12-27 | IN FORCE |
| #1093 8118347860 | Character building (classes, skills, attributes, gear, levelling, fighting style) is a main RPG feature. rpg-designer writes one design that starts from the project's original plans, extended by outside research that fits the vision; classes are grown into; a body chooses its own build from its character plus some chance. The design is approved: 8122652005. The skill grant and levelling pace tickets follow its parts | 2026-12-27 | IN FORCE |
| #1093 8119554379 | How attributes grow: mainly points at level-up that the body places itself (kind, life so far, temperament, aim, height reached, plus some seeded chance); this may be built now. Later a small, capped gain from doing things, which decides where and not how much and is never something a body aims for | 2026-12-27 | IN FORCE |
| #1093 8120572763 | Character building needs no population tests, balance dashboard or full specification before building: a short design, then parts with common-sense first values in data, one real-kernel scene each and its event; balance comes later | 2026-12-27 | IN FORCE |
| #1093 8120809778 | Character building: (a) skills come from many sources (natural, inherited, practice, other creatures, scrolls, artifacts), each skill with requirements, a source being a data row; (b) no hard level limit for now; (c) attributes are the primal properties, stats are calculated from them; (d) one simple shared class breakthrough first, variety from many classes, a class with a few next stages at most | 2026-12-27 | IN FORCE |
| #1093 8122652005 | The character building design is approved (rpg-designer, v4; later choices: the rows from 8138312035 on). A body holds at most one path of each of four families: work (can be left, the learning stays), fighting (changes slowly), a place among others (lost when nobody follows), a change of body (stays). The old role model record is removed. Built one part at a time after the fight and collapse fixes and the level-up points: skills into data, then natural skills; each part gets its design-fit review where due | 2026-12-27 | IN FORCE |
| #1093 8124563468 | Creatures come only from births or declared world creation, never from beyond the edge of the map. A kind that dies out is gone; only the undead can return | 2026-12-27 | IN FORCE |
| #1093 8138312035 | Character building: ordinary walking gets slower so that fast and slow bodies can exist; a lone archer normally loses to an equal swordsman in the open, a hunter normally beats ordinary game; fights get a little luck; the top talent rank comes only by chance; gear starts with simple random properties; a body weighs keeping away, shooting then drawing, fighting close and leaving about three blows ahead; the inexperienced sometimes misjudge | 2026-12-28 | IN FORCE |
| #1093 8138663775 | The memory model is approved (now, great moments, opinions that fade; page v1), with the removal of the unused records it lists. A special case goes in only if it visibly changes what creatures do or clearly saves cost; otherwise it is left out, not filed | 2026-12-28 | IN FORCE |
| #1093 8138898721 | Birth talent: a child takes after one parent, more often the better one. Rank and traits are separate; a body may be born with a bad trait | 2026-12-28 | IN FORCE |
| #1093 8138986648 | Potential is a score fixed at birth: what its kind gains per level, its rank and its traits. Kinds may differ in it. Every number is data, none is in code. The score is only shown, no creature reads it | 2026-12-28 | IN FORCE |
| #1093 8139326136 | Equipment: quality raises the base numbers, rarity sets how many properties, the source how good the rolls are. A main and a second weapon with a cost to switch; natural weapons follow the same rules but are never items; arrows are counted; an item asks for a fitting body and enough of an attribute, no level limit; a fixed gear score, not a price | 2026-12-28 | IN FORCE |
| #1093 8139619736 | Rarity: five tiers with 0 to 4 properties, epic between rare and legendary. A higher rarity rolls in a higher range and may be beaten slightly only by the tier just below (8139490817). Later one unique property per legendary item, only one of each in a world | 2026-12-28 | IN FORCE |
| #1093 8141162664 | An item carries the kind of its origin (crafted, loot, starting gear, reward), not an exact history. A material has one fixed rarity and value, nothing rolled, and does not limit what is made from it | 2026-12-28 | IN FORCE |
| #1093 8142474941 | Code or data: code says what a term means and what follows from it; data holds the content and the conditions (who, when, how much), picked from conditions the code knows by name, no formulas. Each part ships logic with a small content set, thin first; measured per PR by a scene, per big change by the daily batch, per milestone on the same worlds | 2026-12-28 | IN FORCE |
| #1093 8142743587 | The milestone "Creatures grow and fight in their own way" (8142389065) is approved: 15 changes, one at a time. Finish line: 10 in 100 same-kind pairs and three of five brother pairs differ, reported by kind, behaviour included. Right after it, as its own change: each kind's default enemies as data. A maker's skill sets only an item's base quality. Its order changed: 8152485659, 8170315719 | 2026-12-28 | IN FORCE |
| #1093 8143554847 | Orcs may attack elves and human mages that come within five tiles, a row in data. Armour slows a body by its weight only | 2026-12-28 | IN FORCE |
| #1093 8152485659 | The one big plan for the simulation is approved with 18 points (in the comment). Which text wins: newest owner decision, approved plan, law book and world rules, design pages, old tickets; code is never the authority. A change that breaks a law line corrects that line. What happened, what a creature knows and what the viewer sees stay three separate records. No change may aim at zero fights | 2026-12-28 | IN FORCE |
| #1093 8154517475 | RPG work no longer keeps the calm pace: its tickets follow each other without waiting, in the order of the big plan | 2026-12-28 | IN FORCE |
| #1093 8154569084 | rpg-planner may run two workers at once on u24, only on changes that edit different files | 2026-12-28 | IN FORCE |
| #1093 8154846676 | A milestone's before and after numbers come from three runs with different seeds, the same seeds both times | 2026-12-28 | IN FORCE |
| #1093 8158577262 | Trial on u24 until 2026-12-31: a fresh reviewer reads each finished RPG change first and rpg-planner reads its findings and the most important code; rpg-designer prepares the growth tickets | 2026-12-29 | IN FORCE |
| #1093 8170315719 | Foundation first: each of the nine attributes does something real, with common-sense first values in data, before #1480 (level-up points) merges. No deep balance | 2026-12-29 | IN FORCE |
| #1093 8170953266 | Attributes: charisma stays but takes no points until a feature uses it; a point gives only a small gain outside the blow, so a young body starts capable; strength gives physical attack and carrying; agility gives several speeds | 2026-12-29 | IN FORCE |
| #1093 8171168081 | Endurance gives more stamina, which every effort spends. Intelligence: how hard a spell hits, planning, learning from teachers and books. Wisdom: skills ready again sooner, firmness, learning from fewer fights. Magic attack is separate from strength and weapons | 2026-12-29 | IN FORCE |
| #1093 8171370268 | How long actions take: movement has its own clock, the readiness bar is for blows and skills only, every other action has its length in data. Agility does not quicken walking or running in the open; a melee blow has no wind-up | 2026-12-29 | IN FORCE |
| #1093 8171585807 | The attributes table v2 is the first version. Magic apart from the body, and magic defence from spirit, land before #1480. Attack and defence may hold fractions; the final damage is cut to a whole number. A busy body thinks again only on a real event | 2026-12-29 | IN FORCE |
| #1093 8174020923 | A body busy with an action that takes time gives no free blow at an enemy that walks away. A shop deal is settled at its end (8173992764) | 2026-12-29 | IN FORCE |

## Replaced rules

Old ids and the rule that holds now. The old wording is in the comment with that id.

- #1093 7609112756 -> #1093 8024823309
- #1093 8015742335 -> #1093 8066747749
- #1093 8126228534 -> #1093 8174020923
- #1093 8138451809 -> #1093 8138898721
