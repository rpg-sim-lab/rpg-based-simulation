---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-28"
---

# Character building: the short design (rpg-designer, v6, 2026-12-28)

**In plain words.** Every creature, wolf or human, becomes someone through its kind, its birth, its life and its own choices. It gets stronger by levels, learns skills from many places, and grows into a work, a way of fighting, a place among others, perhaps a new body: at most one of each. It learns what it could become from the ones it lives among and from what it sees, does, suffers and is told, and then makes up its own mind; chance is the small part, and the game keeps the reason so you can read it. A child can be born with a great gift, a bowman keeps his distance, a beginner misjudges a boar, and two iron swords are no longer the same. We build this in small steps, about 35 changes, and nearly every one shows you something new. The first after the level-up points is natural skills: wolves bite hard and orcs strike heavily.

**Approved by the owner on 2026-12-27 (#1093 8122652005)** as v4 plus one rule, now in rule 3: **at most one work, one way of fighting, one place among others and one change of body at the same time.** Accepted with it: a town may lack guards; the old role model record goes.

**New in v6, from the owner's decisions of 2026-12-28 (#1093 8138312035, 8138451809, 8138898721, 8138986648, 8139326136, 8139490817, 8139619736, 8141162664, 8142389065, 8142474941, 8142743587):** how a body moves and fights, birth talent, a little luck, simple gear properties, and wrong guesses by beginners. His limit: "don't try to do a perfect at first, but at least reasonable and manageable".

| His comment | In v6 | Later |
|---|---|---|
| Birth, the gifted, the potential | yes, "Birth talent" | - |
| Attributes, stats and formulas | a first set, "What a blow and a step cost" | exact balance |
| Fighting styles, kiting, many against many | yes, "How a body moves and fights" | formations, surprise |
| Gear with random properties, saving resources | the simple version | named items, sets, chosen properties |
| Choosing skills in a fight, practising a weaker one | yes, one rule | longer combos |
| Archetype | a small version: a name for path plus character | effects of its own |
| **Memory: short, long, fuzzy** | only one guard: v6 adds no new memory of its own | **its own page, my next one, before known paths (3c)** |
| Levels and growth as a full system | no change: points now, natural level in part 7 | its own page, after the parts below run |
| Teachers and ties; scars | moved to the end of the order | when the rest stands |
| A goal of mastery | no, as he says | - |

*Basis:* For #1093 8122652005, 8121313814, 8121152678, 8120809778, 8120572763, 8119554379, 8118347860. Each part gets its own design-fit review where it is due. It gives the rules and the order; numbers are common-sense first values in data, and balance comes later. INSPECTED: the original plans, the live-state paper and the named code and data on main. Nothing was run in the game; small paper scripts were (craft town; luck and attributes; the lead's movement fights, which use simple paths, no line of sight and an invented boar).

## The idea
**Kind + birth + life + own choices = build.** The kind gives the start and the leaning. The body builds the rest. All kinds use the same rules with different rows.

| From the kind (rows) | From birth (seeded) | Built by the body |
|---|---|---|
| base health, attack, defence, reach, size; **points a level**; leaning per attribute; natural traits; natural skills; ages; natural level; which kinds of path are open | talent rank, up to three birth traits, taste, perhaps one skill of a parent | level, attribute points, learned skills and how well, class and its stage, gear, marks |

## The rules
**1. Attributes and stats.** An attribute is what the body *is*. A stat is always calculated: attributes + kind base + gear + wounds. Nothing raises a stat directly. Surviving near death does so today; instead the body carries a counted mark, "hardened", and health is calculated from it. The nine in the code stay. **An attribute opens to points only in the change that gives it a real use.**

| Attribute | Its stats | Attribute | Its stats |
|---|---|---|---|
| Strength | attack, carrying weight | Spirit | magic power, resisting fear and magic |
| Vitality | health, defence | Wisdom | what an experience teaches |
| Endurance | stamina and its recovery | Perception | how far and how early it notices |
| Agility | striking, dodging, a little walking | Charisma | who follows, prices |
| Intelligence | magic attack, how much it can plan | | |

The other nine names in the attribute file: stealth, craftsmanship and survival become **skills** (as the lead says). I differ on the rest: **memory and willpower are stats** (from intelligence and spirit), **instinct and discipline are temperament** (wits and drives already say it), **magic affinity is a birth trait**, and **faith is not inborn**: it can be won and lost, so it belongs to a later path.

**2. Skills.** One row per skill: effect, cost, range, rest time and **requirements**. A source is a row that offers the skill; the skill row holds what it requires. A body learns it when one source offers it and all requirements hold.
- Sources: *natural* (kind, from an age), *inherited* (one skill of a parent, drawn at birth), *practice and deeds*, *another creature*, *scroll or artifact*.
- Requirements: a body part or natural trait, a least attribute, an earlier skill, wits. Never a kind or role name.
- **How well:** 0 to 100, with the original bands (25 less tiring, 50 stronger, 75 faster, 100 master, +35% at most). It rises only by use against a worthy opponent or task, slower near the top. **Too weak to teach:** a foe at half my level or below, or a dummy (one first value in data, asked in one place). A lesson stops at 75; the rest is practice.
- **A skill must be an accent:** rest time about six blows. Built so by divergence 2.330: the blow skills rest 60 ticks. Until M3 gives stamina its meaning, a skill costs the stamina it costs today.
- **Choosing in a fight.** For each ready skill: how much more than a plain blow does it do *to this enemy*, by the damage formula and not by the power number in its row (**this first question comes with 1b**: today a strong hero picks the fireball though his power strike hurts more); the rest comes with 2b: what does it cost, dearer when little breath is left; does it finish him or set up my next move. Simple wits ask only the first, medium two, large all three and look one move ahead. That gives combos without a rule for any combo.
- **Practising a weaker one.** The value of a skill is what it does now, plus a part of what it could do when mastered: half of the gap in an easy fight, a quarter in an equal one, nothing in a dangerous one, **and nothing against a foe too weak to teach**: the same question as for learning, so nobody practises where nothing is learned. The mastered value is in the skill's row, and a body knows it because it learned the skill from someone or something. No goal of mastery is needed.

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

## How a body moves and fights
**The same rules for every kind; all numbers are first values in data.** The aim: in an equal fight in the open the one who fights close usually wins; a bow is worth most with time, room, or friends in front; a hunter normally beats ordinary game. Nobody is a "melee unit" or an "archer" by birth.

1. **Stepping away.** Leaving an enemy's reach gives him one free blow, as today. A *careful step* avoids it, takes twice as long and costs 8 stamina; anybody may choose it, only when someone could really hit. (Today only timid bodies have it, for nothing.) Circling is free. Enemies never swap places. A body that backs off keeps its course until its next decision; today it turns back to the enemy on the next tick, so both are repaired in one change.
2. **One walking clock.** Kind, ground, load and wounds give one number, the ticks for one tile. Unused parts of a tick are kept, so 1.25 is really 1.25. A tile wanted by two goes to the one who started towards it first.
3. **Walk or run.** Walking costs what a body wins back. Running takes a fifth less time and costs 6 stamina a tile. Below 10 stamina a body is *out of breath*: slow and without skills, until it is back at 30. This replaces today's 30% weaker blows; tiredness is punished once. Its scene shows both sides: the one who chases and the one who gets away (owner, #1093 8142743587).
4. **Bows.** The reach comes from the bow in the hand, never from the kind; goblin archers, who shoot with empty hands today, get a real bow. Reach 5, somewhat weaker than a sword, half damage right beside the enemy. One stands still to shoot; each weapon row says how long.
5. **Two sets for the hands.** A set is what is in the hands: bow, or sword and shield, or two-handed axe. A body has two at most; armour belongs to neither. Changing sets costs one fixed time, half the readiness, about 5 ticks, whatever changes. What is put away still weighs and gives nothing: no attack, no reach, no shield defence.
6. **Guard and charge.** Guard: +50% defence until the next blow or step; no stamina comes back meanwhile. Charge: three tiles straight at one enemy for 10 stamina, next blow +25%; lost when it turns, is blocked or loses him.
7. **Close or at a distance.** At contact a body pictures about three blows ahead for each option it has: keep away and shoot; shoot, then draw; fight close. Score = share of his health I take, minus share of mine I lose, weighed by my caution. It thinks again only when something changes: he reaches me, someone is out of breath or badly hurt, no room is left, a friend comes or falls. The present choice keeps a small margin, so it does not flicker.
8. **Heading off.** Simple minds run at the target; clever ones to where it will be in two or three steps.

**One brain, not two.** Whether to fight, help, eat or flee stays with the scored brain and the one power judgement ("can I win?"). Rule 7 answers only *how*. When all its options are bad it says so, and the brain's flight takes over; it never flees by itself. It **replaces** the fixed fighting roles and the timid/normal/bold style number, each when its last use goes: M1 takes the free retreat of the timid, M5 the fixed kiting distances and the kiting role, and with them the style number; M9 takes what groups use the roles for (who helps, who holds the front), and with it the role itself.

**In a group** each body decides for itself and takes one small job for now: hold the front, take a free side, shoot from behind, shield a weak friend, head someone off. Its own life comes first. The group shares one thing: the target its leader names. No formations, and no bonus for being mixed.

**Beginners misjudge.** For an enemy's pace and strength a body uses the ordinary values of that kind as it believes them, not his true numbers.
- The error is up to 50% either way for a first meeting and shrinks as 1 / (1 + meetings): 25% after one, about 12% after three.
- The error is **calculated** from the body, the kind and what is guessed, so it stays the same until it learns: "he always thought boars slow". Nothing is drawn anew and no guess is stored.
- The fight corrects it: his first blow that hurts me shows both how strong he is and that he can reach me. From then on the body uses what it sees.
- **Kept where?** One small count beside the record of what a body learned about kinds in its own fights: **how many fights with this kind it has had**, added when a fight ends. The learned danger keeps its one meaning. The count is general knowledge, not a note for this one use: prey choice, the elder's advice and the hunter's skill can read it too. When the memory page comes, it moves with the others; only one function reads it.
- The strength error goes into the one power judgement, only where that relies on belief about the kind, and moves it by at most one step. So a beginner can also start a fight he should not.

| Walking / running, ticks per tile | |
|---|---|
| Wolf | 1 / 1, no extra stamina |
| Person in light clothes | 1.25 / 1 |
| Orc; a person in iron armour with sword and shield (by load) | 1.5 / 1.2 |
| Troll | 1.75 / 1.4 |

*Watch:* rule 2 makes every ordinary journey longer. Its change reads travel, hunger and finished work once, before and after; balance is not its aim. The paper numbers of the small-room and wall fights are directions, not odds.

## What a blow and a step cost: the first set of formulas
| | Formula, first values | |
|---|---|---|
| Attack | (kind + half of strength + weapon) x gear x talent x situation x own state x skill | parts of one sort are added, different sorts multiply |
| Defence | (kind + 0.3 per vitality + armour) x gear x talent x guard or cover | |
| Damage | attack² / (attack + 2 x defence + 1), at least 1 | as today |
| **Luck: the graze** | 1 blow in 20 only grazes an average body and does a quarter of the damage; more often with agility, never above 40%; never on a sleeping, held or out-of-breath body | new; seeded, so a world replays the same. It gives the stored, never read dodge number its first reader; no critical hits, their unused fields go |
| Time between blows | weapon rhythm / quickness; quickness = 1 + p / (p + 49), p = agility above 5 | +2% for the first point, +17% for ten; traits and gear add to the same quickness, **all together at most double**. Unused parts are kept, below |
| Health | kind + 2 per vitality | as today |
| Stamina | 100 + 5 per endurance above 5 | today 100 for all |
| Load | (50 + 3 per strength above 5) x size (small 0.7, medium 1, large 1.6); all that is worn, held, put away and in the bag; free up to a quarter, then evenly slower, 1.4 times when full | today no effect, and no use of size |

**One order for every bonus.** Each bonus belongs to exactly one line, and the first change that adds a new sort brings the list as data, with a check that nothing sits in two lines: (1) kind + attributes + weapon or armour, added; the quality is already in the weapon's own number; (2) gear's properties, together at most +50% per stat; (3) talent; (4) situation, or guard and cover; (5) own state: hunger, sleep, wounds, which can only weaken; (6) skill; then the damage; then the graze. **Rounded once, at the very end,** at least 1.
**Small quickness must count.** Today an interval is whole ticks and what is left over is thrown away, so 5% or 9% quicker changes nothing. With M4 the leftover of the last blow counts towards the next one, always less than one tick's worth, and a ready body gathers nothing more: nobody saves up a second blow by waiting. No new field: the refill simply stops at the first tick that reaches 100 and is no longer cut there. When two are ready in the same tick, the one with more left over strikes first: a small gift to the quick, and fairer than today's order by number. A bonus such as a paid bed never takes a leftover away; the page shows at most 100. The rule that keeps two fighters engaged between blows must last at least the slowest interval found in data, slow weapons and the slowest recovery included.

**Why the graze, and not a spread of 15% on every blow.** One rule then gives both luck and dodging, agility has a real use, and you can read it in the story ("the blow only grazed her"). On paper both upset only nearly equal fights: against a foe with 10% more health the weaker one wins 17 in 100 with grazes, 4 with the spread; against +4 attack, none with either. The page showed no graze for average bodies; then two ordinary guards would have no luck at all, so they get 1 in 20.
*Paper (`character-building-v6-paper/`):* ten points in strength, vitality or agility are worth roughly the same and a spread build holds its own; thirty in agility alone loses to everything. Not balanced, only not broken.
A formula enters the game with the part that gives its attribute a use. Perception, wisdom, spirit and charisma stay closed until then.

## Birth talent
**1. The rank.** One hidden roll at birth, the same odds for every kind; nobody is born below common.

| Rank | Of 1,000 births | Extra points a level (normal: 12) |
|---|---|---|
| Common | 600 | 0 |
| Promising | 250 | 1 |
| Gifted | 110 | 2 |
| Excellent | 35 | 3 |
| Legendary | 5 | 5 |

The body places them like all others. So the gift is small in a child and large in its prime.

**Kinds grow at their own pace** (owner, #1093 8138986648: a kind may have a higher average than another). *Points a level* is a field in the kind's row; 12 is normal and holds where a row says nothing. First values: goblin and wolf 11, human 12, elf and orc 13, troll 15, dragonkin 20. The body places all of them.
*Paper (`kind_growth.py`, today's base bodies, no gear):* with 12 for all, the kinds become alike at high levels: a troll's edge over a town guard falls from 9 times to 1.8 times by level 30, and a goblin comes up from a fifth of the guard to three quarters. With their own numbers it is 3.2 times and about half: a troll stays a troll.

**2. The family** (owner, #1093 8138898721). A child takes after **one** parent, the better one in 7 of 10 births. Half the time it has at least that parent's rank, otherwise at most one rank lower. Its own roll may still give more: *rank = the better of its own roll and what the parent hands on*. **Legendary is only ever rolled:** a legendary parent hands on "excellent". A body without parents has only its own roll.
*Paper (`character-building-v6-paper/talent_family.py`), pairs at random:* the ranks settle after about ten generations at 17 / 38 / 33 / 11 / 0.5 in 100, common to legendary. Great families exist, and they can lose it.

**3. Birth traits: how it is special.** Separate from the rank: any body has none to three. Good, bad or mixed; a bad one may be the only one ("nobody worse than common" speaks of the rank).
- **A trait is a data row:** what it changes, how often it appears by itself (first value 3 in 100), how often a parent who has it hands it on (30 in 100). **At most one trait per stat,** so opposites never meet.
- **The first four:** strong arms (+10% attack), thick hide (+25% defence), thin skin (-25% defence), big frame (+15% health). On paper 7 in 100 bodies carry each, and three of four bodies have none.
- **A new trait only when its stat has a reader,** and only if you can see the difference. When rows are added, the chances go down, so that a trait stays something special. The hand-on chance stays well below one half: at 50 in 100 every third body would have it.
- **They need their own small list.** Today's trait catalogue says in words what a whole *kind* is (four-legged, person, venomous) and has no numbers; mixing the two would make one body's gift look like a fact about its kind.

**4. The potential score** (owner, #1093 8138986648) is known at birth, fixed for life and has no level in it:
*potential = round(100 x the kind's points a level / 12) + round(100 x the rank's extra points / 12) + the score points of each trait.* A common human is 100, a gifted one 117, a common troll 125. It tells how well a body *can grow*, not how strong its kind is born; that is why "strength now", the fighting power of the real body, stands beside it. Both are calculated for the page and the daily report; nothing stores them and no creature reads them. An elder or teacher only *sees* that a child is quick or strong, and may be wrong.

**5. All of it is data,** "so we can tune it or change freely" (owner): points a level per kind; the ranks as rows (name, odds, extra points; a new rank is a new row); the two family chances (0.7 and 0.5), and the highest rank a parent hands on; per trait its effect, score points, chance to appear, chance to be handed on, and the kinds it is for (empty = all); the most traits per body. First score points: thick hide +9, big frame +7, strong arms +6, thin skin -9; later quick hands +7, poor night sight -3.

**Where it is kept:** in the birth gift record every body has and hands on today. Its six multipliers were never read by anything; rank and traits take their place. Births stay replayable from the world's seed and the body's number.

## Gear worth finding, the simple version
*Owner, #1093 8139326136: better gear is a real step up, but each type keeps its character; how many properties an item has and how good their numbers are, are separate; a weak creature may use a master weapon if it meets the requirement; arrows are counted "at least for now"; one value score for all gear. All numbers below are first values in data.*

1. **Each weapon and piece of armour is its own thing:** type, quality, properties, wear, maker. Food, arrows and materials stay counted piles. The thing stays the same thing wherever it goes: hand, bag, corpse, ground, shop, heir. Today wear belongs to the *place* on the body, so a new sword inherits the old one's wear and a looted one is like new.
2. **Every landed blow wears gear, by one rule for all kinds of attack:** 1 for the weapon, 0.5 for each piece of armour and for the shield. The law book says so already, but today a plain blow never wears armour (ticket TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR) and a shield never wears at all.
3. **Weapon types feel different:**

| Type | Value | Blow every | Reach | Hands | Weight | Needs, times the quality's number |
|---|---|---|---|---|---|---|
| Sword | +10 attack | 11 ticks | 1 | 1 | 3 | strength x 1 |
| Dagger | +6 | 8 | 1 | 1 | 1 | agility x 0.8 |
| Axe | +16 | 16 | 1 | 2 | 6 | strength x 1.3 |
| Spear | +11 | 13 | 2 | 1 | 4 | strength x 1 |
| Bow | +8 | 13 | 5 | 2 | 2 | agility x 1, and arrows |
| Staff | +5 | 13 | 3 | 2 | 3 | intelligence x 1 |
| Shield | +8 defence | - | - | 1 | 5 | strength x 1 |
| Leather armour | +5 defence | - | - | - | 8 | strength x 0.6 |

   Every thing starts with 100 wear, as today; so a weapon lasts about 100 landed blows, armour and shield 200. Weight and wear are what "light" and "long wear" act on.
   *What the weights do:* a person can carry 50 and is free up to 12.5. Sword, shield and leather weigh 16: about 4% slower, hardly felt. The guard who is half slower (1.5) is one in **iron armour, weight 25**, a later row; a worker with 40 in his sack is as slow. Before G2 only much carrying slows a body visibly.
   *The staff makes magic skills stronger:* 1.2 times, in line 6 (skill). The field joins with the first magic path (9b); before that hardly a body that can hold a staff has a magic skill, so it would have nothing to act on.

4. **Three separate things:**
   - **Quality** is how good the thing itself is: crude 0.3, plain 1, fine 1.4, master 1.8 times the value above. It belongs to the weapon's own number and does not multiply the body's strength. Today's rusted sword is a crude one, the iron sword a plain one.
   - **Rarity** is how many properties it has: common 0, uncommon 1, rare 2, epic 3, legendary 4. It also moves the range of their numbers, as a share of the property's highest uncommon number: uncommon its own range, rare 50 to 110%, epic 85 to 125%, legendary 110 to 140%. Of two things of the same type and quality, a lucky one may score a little above an unlucky one of the next rarity, **never above one two steps up** (owner, #1093 8139490817, 8139619736). Two checks at load, for each type: best uncommon below worst epic, best rare below worst legendary. *Paper (`rarity_rule.py`), exact, all eight types: it holds, with the short and the full list; closest are 13.0 against 13.6 and 25.3 against 26.4.*
   - **Source** is how lucky the numbers are inside that range: rolled once, twice or three times, the best one stays. **The row of the origin says how often; a skilled maker never rolls twice** (owner, #1093 8142743587). His skill sets the quality; what nobody made gets its quality from the origin's row too. All rolled when the thing is made or first appears.
5. **What it asks for:** a body that can hold or wear it, free hands (counted per set, see Moving 5), and enough of one attribute: crude 0, plain 5, fine 15, master 30, times the type's share. What a body can hold and wear are named abilities in its body data, never a test for "animal" or for a kind: *hold* and *wear on the body* now, *head* and *legs* with the first such thing. The list exists; today one word, "armor", covers shield, head and body, so G2 splits it. No level limit. For things that need strength, body size counts as it does for load. So a guard's body lifts a master sword from about level 6, a troll's from level 4, a goblin's from level 9.
   It is asked when putting it on, not again later. Below it the thing can be carried, kept or given away. **One kind of requirement row serves gear and skills.** All starting gear of today passes; a check at load keeps it so.
6. **Gear score:** 100 = any plain thing without properties; quality gives crude 75, plain 100, fine 115, master 125; each property adds its full points times its roll. Fixed when made. It is not the price, not the wear, and not "good for me". Shown only; no creature reads it.
7. **Properties, the first seven:** sharp, swift, sturdy, hearty (raises the most health one can have, not the health now), light, long wear, and teaching (one skill grows faster). Teaching is needed at once: without it a staff has only three rows and could never be legendary. A check at load asks for at least four rows per type. Others join when what they need exists. *Later, once skills bring small triggered effects:* a legendary thing has one **unique** property in place of its fourth, only one of each in a world, worth 10 points. It changes how its owner fights or lives and is not a bigger number; its row says whom it suits.
8. **Arrows** are a counted pile, 20 weigh 2, one a shot. No arrows, no shot: rule 7 counts the shots left, then the second set comes. Archers start with 20, the dead leave theirs, shops sell them, and **whoever has a bow can make ten from one wood and one stone, anywhere** with no enemy near, in 50 ticks (data); running low is a wish like any other. *This part goes in only if archers of every kind that has bows still shoot on the third day of an ordinary world;* goblins cannot buy in town. Shot arrows are not collected.
9. **Teeth, claws, breath** are the normal attack rows of kinds and archetypes (sort, reach, strength, pace); there is no second table for them; the kind's attack already contains them, so nothing is added twice. Part of the body: never an item, never dropped, no properties. A body without a weapon uses its natural row. So the reach written into the kinds goes for good: the spirit guardian and the dragon champion get theirs from a natural row.
10. **Where gear comes from** (owner, #1093 8141162664). Each thing carries the *kind* of its origin: crafted, loot, starting gear, reward; a label, not a history. Each kind is a row: what it can give, how often, how lucky. **Loot may bring new things into the world,** slowly, at a rate in data, so old places need not run dry. What an animal leaves is hide and fangs, never a sword.
    By a subagent's reading almost no new gear enters a world today: nobody goes to a corpse for its gear on purpose, nobody starts to craft, shops begin without gear, and there are no chests. So first **L1**, a body in need of gear walks to a corpse it knows of and takes what it can use; then **L2**, old places give new things. Smiths follow when crafting starts.
11. **Materials** are counted piles with one fixed rarity and one fixed value: no quality, no properties, no rolls, no wear. Their rarity follows from what they are needed for and how hard the work is. **The material does not limit or decide how good the made thing is;** the maker's skill sets the quality only; rarity comes from chance, and the luck of the numbers from the row of its origin (owner, #1093 8142743587).
12. **A creature judges gear by its own build,** with the same picture as rule 7, so one sword is worth much to one and little to another. What it *saves* follows from wits: simple ones nothing, medium ones food and one potion, large ones coin for a better blade and breath to flee.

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
| talent rank and traits | the birth gift record exists, unread; rank and traits replace its content |
| how well it knows a kind | danger learned: stored today; **new:** a count of fights per kind |
| wrong guesses, fighting distance, potential, archetype | calculated, never stored |
| own things | an item record exists, unused; **new:** properties on it |
| practice room of a level | **new**, last part |
| mastery of a path, natural level, taste, reasons | calculated or data; reasons on the event only |

## Data or code
- **Who, when and how much is data; what a word means is code** (owner, #1093 8142474941). A row picks a condition the code knows by name and sets its value; no formulas written in data.
- **Data only:** a new way that mixes what exists, a new kind, a new trade, a new path or stage, a new skill made of existing effects, a new requirement value, a new teacher or scroll for a skill, a birth trait on a stat that is read, a gear property on a stat that is read, a weapon type.
- **Code once:** a new kind of effect (poison, area, charge, guard), a new source, a new sort of big moment, a new stat.
- The four skills and the class tables in the code move to data in the part that first touches them.

## Order: each part is one PR that shows something
After the open work on hunger and collapsing. **Order decided by the owner (#1093 8142389065, 8142743587):** the first milestone is 0, 1a, 1b, the first memory steps, M1 to M4, T1 and T2, and is approved as 15 changes; then each kind's default enemies as data; then ambitions; then gear, bows, practice and paths. The table gives the order inside these blocks. Letters: M = moving and fighting, T = talent, G = gear, P = potions.

| # | Part | What you see | The body decides |
|---|---|---|---|
| 0 | Level-up points (filed) | brothers grow apart | its points |
| 1a | The four skills move from code to data (filed) | nothing changes in play | - |
| 1b | **Skills by nature and need** (filed) | wolves bite hard, orcs strike heavily, any clever body can learn Power Strike | nothing yet: a fixed rule, the skill that hurts this enemy most |
| M1 | Stepping away | a hurt body really gets away from beside its enemy | careful or quick |
| M2 | The walking clock | wolves are fast, trolls slow, armour weighs | - |
| M3 | Walk or run; **endurance opens to points** | chases end when someone is out of breath | when to run |
| M4 | The graze and quickness; **agility opens to points** | quick bodies that are hard to hit | its points |
| T1 | Points a level per kind; Talent rank, takes after one parent; potential on the page | a gifted child among brothers | - |
| T2 | Birth traits, the first four | the strong one, the thin-skinned one | - |
| M5 | Bows, and close or at a distance (rules 4 and 7) | a hunter shoots, backs off, then stands | the distance |
| M6 | Beginners misjudge | a young hunter runs from a boar that is faster | - |
| 2 | How well: practice | a veteran's blow differs from a beginner's | - |
| M7 | Two sets for the hands | the bow goes, the knife comes | when to draw |
| M8 | Guard and charge | a guard holds a door | when to use them |
| 2b | Choosing a skill, practising a weaker one | combos; training on easy foes | which skill |
| G1 | Each thing is its own; one rule for wear | "Mara's old sword"; armour and shields wear out | - |
| G2 | Weapon types and requirements; the weapon in the hand replaces the row's reach and pace | spear and dagger differ; a goblin carries a sword it cannot lift yet | what it can use |
| A | Arrows are counted | an archer runs out and draws a knife | when to make or buy arrows |
| L1 | Gear from the dead, on purpose (one of the "three ways" to gear; needs none of the G parts) | a raider takes the better sword from the fallen | whether to go for it |
| G3 | Quality, properties, source; the gear score on the page | two iron swords differ | - |
| L2 | Old places give new things; the kind of origin | someone comes back from the ruin with a fine axe | whether to search there |
| P | A healing potion heals (filed); drunk when badly hurt and no enemy can hit, or when nothing better is left | a hurt body drinks | when to drink |
| G4 | Gear judged by its own build; saving | a shield bought because of the spear | what to wear and keep |
| M9 | Small jobs in a group; heading off | fighters take free sides, bows stay behind | its job |
| 7 | Weak prey teaches nothing; natural level | killers of the weak stop growing | - |
| 8a | Big moments are written | the life story names them | - |
| 8b | Skills from deeds; the "hardened" mark and its limit | "survived twice, learned Last Stand" | - |
| 3b | The role rows are sorted by family; ways of fighting move to their own slot | a mage shows as a mage by way of fighting, not by work | - |
| 3b-2 | Real trades | smith, miner and healer among the young | - |
| 3c | **Known paths** from daily life and parents (**after the memory page**) | a craft town keeps its craft | its trade |
| 3c-2 | The goal for grown bodies without a trade reads known paths | a grown body takes up a trade it knows | whether and when |
| 3d | **The admired one** | three of the young become guards after seeing the strongest guard | - |
| 9a | The way of fighting is grown into: warrior, and pack hunter for a pack animal; its row names the one special normal attack, which replaces the one before (#1093 8190733119) | a farmhand becomes a warrior and stays a farmhand | to take a way of fighting, or not |
| 9b | Ranger, mage and rogue, as rows; **the archetype name** | different fighters in one town | the same |
| 9c | **Found by doing** | a spider that lived by ambush becomes an ambusher | - |
| 10 | Breakthrough, first for ways of fighting; a stage improves or changes the special normal attack, never adds a second; magic warrior is such a stage | Champion or Guardian | which stage |
| 3 | Learning from another | styles spread through a camp | to seek a teacher |
| 3e | **Asking an elder, or a passing stranger** | "Told by old Mara of the great smith; went to learn" | to ask, and whether to follow |
| 8c | **Wound or loss** loosens the path it hits | "Badly wounded as a guard; now he is a smith" | whether to change |
| later | XP from work; stages of work; taking and losing a place; the first change of body; scrolls; inherited skill; new effects; practice points; veteran ranks; more traits and properties; natural weapons with one inborn property; unique properties, named items | | |

**Archetype** (his "mix of class and character"): a table row that names a way of fighting together with the strongest trait of character, such as warrior + careful = shield bearer, warrior + bold = reckless blade, pack hunter + sociable = caller. It is calculated, shown on the page and used in the story. No bonus: the behaviour already follows from the path and the character. If you want it to *do* something later, it can lean the choice of skills, gear and stages.

**Size: 1a to 8c are 38 PRs** (21 before; moving and fighting +7, talent +1, choosing skills +1, gear, arrows and loot +7, potions +1). No rush: one at a time. The order after M4 may change with what we see. Dependencies: 3c waits for the memory page and the life stages per kind, 3e for the told news, 8c for 8a, 9c for 2 and 9a, M7 for M5, G2 and G3 for G1, G3 also for 2 (teaching needs practice), L2 for G3, A for M7 and G2, M9 for M5. **Tickets are filed one by one; now only 0, 1a and 1b.** Part 1b also deletes `verify_skill_legality`: nothing calls it, and it misreads the rest time.

**One scene per part.** For M1 to M9: one against one in the open, the same in a corner, two and two against four, and a hurt body being chased. Each notes who won and why.

**The law book changes with M4.** Chapter 2 says attacks have no random part, and that wounds are permanent by decision. The graze changes the first, in the same change. The second stays: whether wounds heal is a question for the scars, later.

**Why skills before "make the body count"** (the page had it the other way): it is small, visible at once, and classes, teachers and mastery all need it. Attributes then open one by one.

**Held tickets**
- *Skill grant without the hero role*: freed by part 1b, which replaces its scope. Its question "how does an observer judge a skill user" mostly goes away: at one skill in six blows, a skill of 1.5 adds about 8% and one of 2.0 about 17%. So the observer may stay blind to it at first.
- *Levelling pace*: its tuning targets are balance work, so it stays closed until part 7, which takes the rule changes.

## What can grow without limit
**One law: every source of power has a ceiling or a price, written in its row; the loader refuses a row without one.**

| Source | Today | Brake |
|---|---|---|
| Agility | +10% striking speed per point, no end | +2% for the first point, less for each further one, never above double; grazes at most 40% |
| Gear properties together | - | +50% per stat |
| Situation together | +20%, +40%, +10% | +60% |
| Birth traits | - | at most three, one per stat; rank at most 5 points a level |
| Talent through a family | - | legendary never inherited; half the time a child may fall one rank below the parent it takes after |
| Surviving near death | **+5 health for ever, each time, no end** | a counted mark; at most a quarter of the body's health *without* this bonus |
| Killing the weak | never less than a quarter for the level gap, however weak the foe | nothing for a foe at half its level or below |
| Practice, stages | - | 100, and two stages after the first |
| Lessons | - | short of the teacher's level and skill |
| Inheritance | - | rank and traits only; trained values are never inherited |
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
- One inborn weakness each: left out for now, nobody is born worse (owner).
- Third stage and its trial quest: later, as rows.
- Kept: the class and skill names, race skills, mastery bands, talents, deed skills, kinds that change (dire wolf, war chief).
