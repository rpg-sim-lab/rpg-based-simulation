---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-27"
---

# Character building: the short design (rpg-designer, v5, 2026-12-27)

**In plain words.** Every creature, wolf or human, becomes someone through its kind, its birth, its life and its own choices. It gets stronger by levels, learns skills from many places, and grows into a work, a way of fighting, a place among others, perhaps a new body: at most one of each. It learns what it could become from the ones it lives among and from what it sees, does, suffers and is told, and then makes up its own mind; chance is the small part, and the game keeps the reason so you can read it. We build this in small steps, about 22 changes for the main part, and nearly every one shows you something new. The first after the level-up points is natural skills: wolves bite hard and orcs strike heavily.

**Approved by the owner on 2026-12-27 (#1093 8122652005)** as v4 plus one rule, now in rule 3: **at most one work, one way of fighting, one place among others and one change of body at the same time.** Accepted with it: a town may lack guards; the old role model record goes.

*Basis:* For #1093 8122652005, 8121313814, 8121152678, 8120809778, 8120572763, 8119554379, 8118347860. Each part gets its own design-fit review where it is due. It gives the rules and the order; numbers are common-sense first values in data, and balance comes later. INSPECTED: the original plans, the live-state paper and the named code and data on main. Nothing was run in the game; one small paper script was.

## The idea
**Kind + birth + life + own choices = build.** The kind gives the start and the leaning. The body builds the rest. All kinds use the same rules with different rows.

| From the kind (rows) | From birth (seeded) | Built by the body |
|---|---|---|
| base health, attack, defence, reach, size; leaning per attribute; natural traits; natural skills; ages; natural level; which kinds of path are open | small attribute differences, two gifts, one weakness, taste, perhaps one skill of a parent | level, attribute points, learned skills and how well, class and its stage, gear, marks |

## The rules
**1. Attributes and stats.** An attribute is what the body *is*. A stat is always calculated: attributes + kind base + gear + wounds. Nothing raises a stat directly. Surviving near death does so today; instead the body carries a counted mark, "hardened", and health is calculated from it. The nine in the code stay. **An attribute opens to points only in the change that gives it a real use.**

| Attribute | Its stats | Attribute | Its stats |
|---|---|---|---|
| Strength | attack, carrying weight | Spirit | magic power, resisting fear and magic |
| Vitality | health, defence | Wisdom | what an experience teaches |
| Endurance | stamina and its recovery | Perception | how far and how early it notices |
| Agility | striking, walking, dodging | Charisma | who follows, prices |
| Intelligence | magic attack, how much it can plan | | |

The other nine names in the attribute file: stealth, craftsmanship and survival become **skills** (as the lead says). I differ on the rest: **memory and willpower are stats** (from intelligence and spirit), **instinct and discipline are temperament** (wits and drives already say it), **magic affinity is a gift**, and **faith is not inborn**: it can be won and lost, so it belongs to a later path.

**2. Skills.** One row per skill: effect, cost, range, rest time, **sources** and **requirements**. A body learns it when one source is present and all requirements hold.
- Sources: *natural* (kind, from an age), *inherited* (one skill of a parent, drawn at birth), *practice and deeds*, *another creature*, *scroll or artifact*.
- Requirements: a body part or natural trait, a least attribute, an earlier skill, wits. Never a kind or role name.
- **How well:** 0 to 100, with the original bands (25 less tiring, 50 stronger, 75 faster, 100 master, +35% at most). It rises only by use against a worthy opponent or task, slower near the top. A lesson stops at 75; the rest is practice.
- **A skill must be an accent:** rest time about six blows. Today it is 3 ticks, shorter than one blow, so a skill can land on every blow. Until part 4 gives stamina its meaning, a skill costs the stamina it costs today.

**3. Paths are grown into, one of each family.** A path row names the life it stands for: its family, its skills, its leading attribute, what the body must have. It gives a leaning for points, a taste in gear, and access to further skills. Bodies placed at world start may begin with paths (a town guard); everyone born later grows into them.

| Family | Examples | Where it is kept | How it ends |
|---|---|---|---|
| **Work** | smith, miner, guard, trader | `occupation`, stored today | can be left at any time; the learning stays |
| **Way of fighting** | warrior, ranger, mage; a wolf's pack hunting | `class_id`, stored today | changes slowly: only at a turning point, and only when the other is clearly better; the skills stay |
| **Place among others** | pack leader, war chief | read from the group record, which names its leader; nothing new stored | lost when nobody follows any more |
| **Change of body** | a spider's moult, dire wolf | **one new slot, added only when the first such change is built** | never lost; it can move on along its own line (a spider moults many times) and keeps what the earlier changes gave |

- A body has none or one of each, so a smith can be a warrior and lead a band. Wishes are only compared **within a family**.
- When its paths pull level-up points different ways, **the family it practised most leans the points** (the higher average of that path's two best skills; equal = both by half). Calculated, nothing stored. A first idea.
- **Work taken from need builds the skill, but no years on the path.** It holds nobody back when the wished work opens.

**4. Breakthrough, one shared rule.** For work and ways of fighting. *Mastery* (the average of the path's two best skills) of at least 75, **and** one big moment since it took the path, **and** a low attribute minimum. Then the body chooses among the path's next stages, three at most. Big moments, one list for all: beat a stronger foe, survived near death, lost someone close, was taught by a master. A place has no breakthrough: it grows with its followers. A change of body needs an age or a big moment, and the attribute minimum. Variety comes from many paths.

**5. Levels.** No limit as a rule. (The code stops at 100, far beyond any life; it stays as a safety stop.) Each kind has a natural level; above it, each level costs clearly more. This replaces the original fixed limit per kind.

**6. What the body decides.** The wish grows slowly from daily life and from what it is told (next section). **A turning point is only when it acts on that wish:** coming of age, a level, a teacher or scroll at hand, a big moment. It then takes what is possible **and known to it**, weighs it, draws only among those near the best, and keeps two reasons. A big moment mostly confirms; it turns a life only when another path then beats the present one by a clear margin. "Stay as I am" is always an option, and years on a path weigh for it. The steps are shared; each domain weighs its own options. Going to a teacher, an elder or a scroll is a normal goal in the brain. **Not chosen:** birth, natural skills, ageing.

## How a body finds its way
*Many ways lead to a path: a talent asks an elder, another copies the hero, a third loses an arm and starts again. A town of smiths raises smiths.*

**1. Known paths.** A body can only wish for what it knows. It holds a short list of paths: a trade, a way of fighting, a place in the group, a change of body. Each entry says:
- its **family**;
- how well it knows the path (0 to 1) and **from where**: the way that taught it most, and who; an open list, not fixed values;
- **hints**, each optional: what it takes, who was great at it (name, and how strong it looked), where or from whom to learn it;
- when it was last seen or told.

**2. Ways.** A way is a row of data that says how a path reaches a body. **Every way ends in the same entry**, so nothing behind it changes when a way is added. The first seven:

| Way | How it goes | Who | Part |
|---|---|---|---|
| Lived among | once a day it notes which paths it saw others follow, only from what it already perceived that day; soon well known, and seeing more adds little | all | 3c |
| Parent | the same, but counts more | all that are raised | 3c |
| The admired one | the one who *looks* best at a path (strength, gear) makes that path stand out | all, by sight | 3d |
| Elder | it asks, see 3 | speakers | 3e |
| Passing stranger | the same talk with one from outside its group; brings paths nobody here has | speakers | 3e |
| Wound or loss | **only the path it hits** loses its hold, and another one of that family that it knows and can still follow comes forward. A wound hits the way of fighting, and work whose requirements the body no longer meets; a change of body that breaks what a work or a way of fighting requires hits that path in the same way; the loss of a leader or group hits the place; the loss of someone close hits the path learnt from that one | all | 8c |
| Found by doing | a skill used until it is good (25) makes known the way of fighting that is built on it; needs nobody | all, loners too | 9c |

*Which fields a row has.* A field is added only in the part that first reads it, and a test refuses a field without a reader:
| First read in | Fields |
|---|---|
| 3c | id; who brings it (parent, those around); how much one day adds; the most it can reach |
| 3d | which one of them counts (the best by looks) |
| 3e | needs a language; which hints it can give; how much is lost each time it is passed on; "which one" also gets: older, from outside |
| 8c | what sets it off (a wound, a loss) and which family it hits |
| later | price; push (offers, claims), with the first way that needs them |

"How true" is no field: a hint that is old or wrong shows when the body goes there.
**What a new way costs.** *Only data:* a new mix of what exists. *A small piece of code:* a new bringer, trigger or "which one" (age mates; the customs of a group it joins; a great deed; a scroll). *Real code, one at a time, later:* a master who offers, a call that hurts when refused, a path others decide (a queen bee), a rite at a far place, a vow.

**3. Asking an elder is a normal act.** A young body, or a grown one that doubts its path, goes to an older one of its group that it trusts and that shares its language, at most once a day. The elder tells **one** path from its own list: the one that fits what it can *see* of the asker (strong, quick, clever), with the best example it remembers, and at most two hints.
- So advice can be **partial** (the elder knows no teacher), **old** (the teacher died; the asker finds out on arrival) or **wrong** (nobody can see a gift). Elders never lie.
- A told path is known less well than a lived one, and one step less each time it is passed on. It can still win when it fits the body better: that is how a talent leaves its father's trade.

**4. The wish** = how well it knows the path x fit (gift, leading attribute) x temperament x taste, and for the work family x **work it can see**. It is calculated, never stored. Chance moves it by a tenth at most. **Ways of deciding are weights too,** as data by temperament (we store greed, bravery, sociability and industry):
- *follow* (3c): the less brave, the more the parent's path counts;
- *drift* (3c): when no wish stands out, it goes on as it is and chooses later;
- *forced by need* (3c-2): hungry and without a trade, it takes the nearest work it knows, without years on the path; the old wish stays in the list;
- *fit in* (later, with joining a group): the more sociable, the more the group's common path counts.

Later, each when what it needs exists: rebel, being chosen, refuse, vow.

**5. The craft town** follows from this; there is no rule for it. **The brake is work, both ways, and only as the body sees it:** idle smiths and no free forge make the wish smaller; a lone smith who is always busy makes it bigger. The same brake stops "everyone copies the hero": the admired one can make a path at most half as well known as a daily one, and fit and work still decide. Paths without a work place (a way of fighting) have only fit as a brake; watch this at 9a. Those who find no work look elsewhere (leaving comes with the leave/join design). **A taught trade needs a living master the body knows,** so a craft can die with its last one, and come back with a stranger or an old scroll.

*Paper check (`known-paths/craft_town.py`, no game code, one invented town of 40):* if the wish simply follows the crowd, every town ends with **one** trade within ten generations, even when the young see that work is short. With "soon well known" and work counted both ways, a town with half smiths rises to about 65% and stays there. Small trades still die out in such a small town; newcomers and told paths must bring them back. First values, no tuning. The other ways are not in this script.

**Nobody is locked in.** Practice feeds itself: who fights gets better at fighting. So years on a path hold a body, but a big moment (8c) sets the hold of the path it hits to half for the next choice. This is the one place where an event is stronger than daily life.

**6. Each kind in its own way, by the same rules.** Being told needs a language; how many paths fit in the list follows from wits (small 3, medium 6, large 9). So a wolf pup knows only what it saw its mother and pack do, a goblin hears of the great raider, and a spider that grows up alone knows only its nature.

**7. The record: one, not two.** Known paths say *what one can become*; beliefs about others (COGNITION-C4) say *what I think of that body now*. The great name in a path is a small copy, because it must outlive the person. C4 stores no paths; known paths store no opinion of anyone.

| | |
|---|---|
| Written by | one place only (as with known places), whatever the way |
| Read by | choice of trade, later way of fighting and stage, the search for a teacher, the elder's answer; C3's ambition "become X" takes its paths from here |
| Limit | 3 / 6 / 9 by wits, for all families together; the body's own paths come on top (at most four) and never go; the least known goes first |
| Years on a path | the entry of an own path keeps the day it was taken, empty when need forced it; rule 4 and "Nobody is locked in" read it |
| Fading | half as well known after 20 days without seeing or hearing of it, calculated when read; gone below 0.05; cleared at death |

**8. What must change in the code** (INSPECTED)
- `compute_role_weights` counts every body in the region and pulls the young to the trade that is **short**; a newborn cannot know that, and it works against the craft town. It goes. The goal for grown bodies without a trade does the same with a bid close to the maximum; it must read known paths too, in a PR of its own (3c-2), because it changes the brain. Consequence to accept: a town may then lack guards. An elder may say "we have no guard".
- **A smith's child cannot become a smith today.** Only worker, guard and shopkeeper are open, a smith counts as "worker", and the choice hands on the general role. So real trades must open first (part 3b).
- **Nobody is famous within one run:** fame is carried only from one campaign to the next. Until that changes, great names spread by telling alone, and "the admired one" goes by looks.
- **The old "role model" record goes** (`RoleModelBundle`, flag off; owner yes, #1093 8122652005), with the cuts that move the state hash. The admired one replaces it, and ambitions read known paths instead.
- **The role rows mix the families.** `occupation` holds 21 rows for all kinds. My sorting, to be checked in the plan of 3b against each row's bodies:
  - *work:* worker, miner, blacksmith, merchant, shopkeeper, healer, priest, guard, scout, sentinel (posts), hunter, raider (how it gets its living), hero (an adventurer's life);
  - *way of fighting:* ranger, mage, shaman, brute, guardian;
  - *place:* alpha, leader, dragon_champion;
  - *no path, only nature:* citizen, wild_creature, predator_hunter.
  - Beware: other code reads these labels too (creature territory, guild choice, the job boost), so a moved row must keep what it does today. A chief placed at world start must lead a real group, or his place would be empty; and a placed mage or ranger then has no work, so nothing may take that for "a newborn without a job".
- **`HabitMemory` is not the home for "found by doing".** Its only writer is behind a flag that is off, and writes only failures. The owner has already approved cutting both (#1093 8026826158); that stands. Practice (part 2) stores how well a skill is known, and that is enough. Days of work are stored nowhere, so for trades this way comes later.
- Childhood lasts 1,440 ticks (0.6 days) for every kind on main; daily life cannot shape anybody in that time. The ticket with life stages per kind (a human 20 days) must land first. The 3-day daily runs will show none of this; the scenes must.

## Stored today, or new
| Fact | |
|---|---|
| level, XP, nine attributes, learned skills, class, stages, gear, wounds, last fight results, bravery and three other temperaments, both parents | stored today |
| big moments | the record exists (20 at most) and already names near death, great victory and loss; only betrayal is written today, so new writers |
| how well a skill is known | **new:** one number per learned skill |
| paths of each family | work, way of fighting, group leader: stored today; change of body: **new slot**, with the first change |
| "hardened" mark | today a health bonus of +5 each; it becomes a count |
| known paths | **new:** one record; the telling itself reuses the told-news ticket |
| gifts and weakness | the field exists (all 1.0); must be filled at birth |
| practice room of a level | **new**, last part |
| mastery of a path, natural level, taste, reasons | calculated or data; reasons on the event only |

## Data or code
- **Data only:** a new way that mixes what exists, a new kind, a new trade, a new path or stage, a new skill made of existing effects, a new requirement value, a new teacher or scroll for a skill.
- **Code once:** a new kind of effect (poison, area, charge, guard), a new source, a new sort of big moment, a new stat.
- The four skills and the class tables in the code move to data in the part that first touches them.

## Order: each part is one PR that shows something (1a is the only one without a visible change)
| # | Part | What you see | The body decides |
|---|---|---|---|
| 0 | Level-up points (filed) | brothers grow apart | its points |
| 1a | The four skills move from code to data | nothing changes in play | - |
| 1b | **Skills by nature and need:** the *natural* source and today's level skills, requirements, the longer rest; simple strikes only | wolves bite hard, orcs strike heavily, any clever body can learn Power Strike | nothing yet: the strongest ready skill is used, a fixed rule. A real choice comes when a body has two skills that differ (new effects) |
| 2 | How well: practice | a veteran's blow differs from a beginner's | - |
| 3 | Learning from another (extends the filed lesson) | styles spread through a camp | to seek a teacher, which skill |
| 3b | The role rows are sorted by family; ways of fighting move to their own slot | a mage shows as a mage by way of fighting, not by work | - |
| 3b-2 | Real trades: a young body can take any work its row opens; a smith is no longer "a worker" | smith, miner and healer among the young | - (today's choice) |
| 3c | **Known paths** from daily life and parents; the young one's choice of trade reads them, without the shortage pull | a craft town keeps its craft | its trade |
| 3c-2 | The goal for grown bodies without a trade reads known paths and loses its bid close to the maximum | a grown body takes up a trade it knows, in its own time | whether and when to take a trade |
| 3d | **The admired one** | three of the young become guards after seeing the strongest guard | - |
| 3e | **Asking an elder, or a passing stranger** (on the told-news ticket) | "Told by old Mara of the great smith; went to learn" | to ask, and whether to follow |
| 4 | Endurance gives stamina, opens to points | tireless and short-winded bodies | its points |
| 5 | Agility softened, dodging works, opens to points | quick, hard-to-hit bodies | its points |
| 6 | Born different (ticket COGNITION-C1) | a gifted child among brothers | - |
| 7 | Weak prey teaches nothing; natural level | killers of the weak stop growing | - |
| 8a | Big moments are written | the life story names them | - |
| 8b | Skills from deeds; the "hardened" mark and its limit | "survived twice, learned Last Stand" | - |
| 8c | **Wound or loss** loosens the path it hits and brings another forward | "Badly wounded as a guard; now he is a smith" | whether to change |
| 9a | The way of fighting is grown into, from known paths, with two rows: warrior, and pack hunter for a pack animal | a farmhand becomes a warrior and stays a farmhand; a wolf becomes a pack hunter | to take a way of fighting, or not |
| 9b | Ranger, mage and rogue, as rows | different fighters in one town | the same |
| 9c | **Found by doing** | a spider that lived by ambush becomes an ambusher, with nobody to show it | - |
| 10 | Breakthrough, first for ways of fighting | Champion or Guardian | which stage |
| later | XP from work, together with trade and work in the owner's order | a smith who levels | - |
| later | One each: stages of work (master smith); taking and losing a place (with the leave/join design); the first change of body, with its slot; scrolls; inherited skill; new effects (venom, war cry); fighting role from the way of fighting; practice points; veteran ranks (a name others know: it moves reputation, who follows and who challenges); more kinds' paths | | |

**Size: parts 1a to 10 are 21 PRs, about 22 with XP from work.** Part 3c waits for the life stages per kind, 3e for the told news (3d does not), 8c for 8a, 9c for practice (2) and ways of fighting (9a). Ways of fighting (9a) are the second user of known paths and add no record. **Tickets are filed one by one; now only 1a and 1b.** Part 1b also deletes `verify_skill_legality`: nothing calls it, and it misreads the rest time.

**Why skills before "make the body count"** (the page had it the other way): it is small, visible at once, and classes, teachers and mastery all need it. Attributes then open one by one.

**Held tickets**
- *Skill grant without the hero role*: freed by part 1b, which replaces its scope. Its question "how does an observer judge a skill user" mostly goes away: at one skill in six blows, a skill of 1.5 adds about 8% and one of 2.0 about 17%. So the observer may stay blind to it at first.
- *Levelling pace*: its tuning targets are balance work, so it stays closed until part 7, which takes the rule changes.

## What can grow without limit
**One law: every source of power has a ceiling or a price, written in its row; the loader refuses a row without one.**

| Source | Today | Brake |
|---|---|---|
| Agility | +10% striking speed per point, no end | +2% for the first point, less for each further one, never above double |
| Surviving near death | **+5 health for ever, each time, no end** | a counted mark; at most a quarter of the body's health *without* this bonus |
| Killing the weak | never less than a quarter for the level gap, however weak the foe | nothing for a foe at half its level or below |
| Practice, stages | - | 100, and two stages after the first |
| Lessons | - | short of the teacher's level and skill |
| Inheritance | - | gifts between 0.8 and 1.3; trained values are never inherited |
| One trade in a town | the shortage pull, which knows what no body can | work as the body sees it, both ways (paper check above) |
| Fame, veteran name | give no strength | stays so; it fades, and brings challengers as well as friends |
| Fame -> challengers -> experience -> fame (later) | - | **watch item**, when veteran ranks and challengers are built: a much weaker challenger teaches nothing, and beating one adds no fame |
| Undead fed by fear (later) | - | at most +20%, only while it is feared, gone in a day, ended by burial |
| Troll's meals, dragon's hoard (later) | - | bigger hunger; a hoard can be stolen |

## Where I differ from the original plans
- Class at birth or spawn: now grown into (owner).
- Caps per attribute, and all nine +2 per level: replaced by 12 chosen points and a rising cost.
- Skills for gold at a class hall: a price to the *teacher*; halls can come back as places where teachers live.
- Veteran ranks, up to +15% on everything: no strength, but they move reputation (owner). The strength is already in level and practice; paying it twice feeds the killers.
- Grades E to SSS were shown but never counted: replaced by the path's leaning.
- Third stage and its trial quest: later, as rows.
- Kept: the class and skill names, race skills, mastery bands, talents and a weakness, deed skills, kinds that change (dire wolf, war chief).
