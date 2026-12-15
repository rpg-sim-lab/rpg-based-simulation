# M1 item 8, rule text DRAFT 2 (final for the owner questions): the hero is work, the guild is a membership (decision 63)
rpg-designer, 2026-12-01. Docs draft only (owner yes #715 7307572814): no code, no branch, no host. All code facts INSPECTED at origin/main 86cf91782; nothing run. Nothing here is accepted: the questions in section 5 are the owner's, and the catalog text changes with the answers.
Already ruled and kept: ID-02's decision-63 amendment, ORG-01 to ORG-04, decisions 37/38/46/61, the kernel spec's R3 rows (Item 6, stage R3). This draft adds what they leave out: how a person comes to the work, what the guild is, and what happens to the hero-guild FACTION that today owns towns.

## 1. What the code does today (why the item is bigger than a rename)
1. **`occupation` has no runtime writer.** CHANGE_OCCUPATION and coming of age write `role_set` (action_intent.py:284); no IdentityUpdate field sets `occupation`. It's set only when a body is built or rebuilt. So "occupation adventurer", which R3 re-grounds onto, can't be taken up or left yet.
2. **The role is a zero default.** `IdentityComponent.role = 0` is HERO and `faction = 0` is HERO_GUILD (state.py:593-594): a body built without them is a hero of the guild by accident.
3. **Who may adventure is a cognition profile**, not the role, mostly (`supports_adventure_routing`, five of seven profiles true): workers and citizens with `practical_humanoid` can already take adventure routes. The role only adds a x1.10 quest bonus, the capability match, and a fallback for the hero_adventurers bodies.
4. **The guild is a building and a faction, not an organization.** A visit to a guild building gives leads and a quest to anyone who arrives (GuildAction.visit; ENABLE_GUILD_QUEST_GENERATION is ON). There is no membership, rank or dues (Bible 07 section 7 says so).
5. **The hero-guild FACTION is the towns' government.** Every town region's owner is HERO_GUILD at build (compiler.py:553, resolver.py:975) and on "liberation" (world_dynamics.py:156). So its treasury is the purse that pays wages, beds' and quests' givers, and receives tax (treasury.py: "today only HERO_GUILD owns regions"). Retiring it as a being without moving that breaks the town economy.
6. `ClanState` (state.py:769) is a working precedent for a collective with members, a leave path, succession and dissolution.

## 2. Catalog text, draft
### 2a. ID-02, the decision-63 amendment, gains
> **Adventuring is work like any other.** A person takes it up by its own decision, when it knows of adventuring work and judges itself able to do it, and it holds it as its occupation until it decides on other work. Nothing but its own decision makes it an adventurer or stops it: not birth, not a level, not a place it appears in. Where a world starts with adventurers already in it, that is the world's declared past, as a starting farmer is.
> The word names no power. What an adventurer is worth to itself or another is its strength, skill, gear and deeds.

### 2b. New ORG-05 (organizations.md)
> **ORG-05: A guild is an organization people join and leave.** Membership is a fact about one person and one organization: when it began, and if it ended, when and how. A person joins by its own decision at a place of the organization, under the organization's declared terms, and leaves by its own decision or its death; leaving needs no permission. Membership gives only what the organization declares it gives. It is never a faction, a kind, a home or an occupation: a member may live anywhere, work at anything, and hold its own quarrels (ORG-02).
- Disposition: to be ACCEPT (RULED) on the owner's answers. Evidence: MISSING (section 1, 4).
- Two memberships in different organizations: permitted (ORG-02's "permitted, not required"). Two in the same one: one record at a time; a return is a new record.

### 2c. CONFLICT-03 / decision 47 are unchanged: faction enmity between people-kinds is by declared relations of the faction a person lives under, not of a guild.

## 3. Kernel spec, draft
1. **Occupation as a live field.** `IdentityUpdate.occupation_set: Optional[str]` (typed, appended last); CHANGE_OCCUPATION and coming of age write it; destination occupations come from content (roles.yaml ids), never from EntityRole. `role_set` stays until its readers are gone (R3), written from the occupation's declared legacy role, one direction only.
2. **Taking up and leaving adventuring.** The occupation-change decision gains "adventurer" as a candidate:
   - open when the subject KNOWS of adventuring work (a posted quest, a lead to a den, a bounty: KNOW-05's knowledge, not the true map) and its perceived chance (Item 2's one power seam) isn't "cannot overcome" for all of it;
   - closed for a kind that doesn't keep coin? NO: no person class. The test is the work's own terms (a giver that pays, EXCH-02) and the subject's wits band being enough to take a bargain (the band in content).
   - leaving: the same decision, when another occupation wins, or when it has known of no such work for a declared time (data).
   - Not a timer, a level or a roll at birth.
3. **Adventure routing eligibility** (adventure_scorer): the cognition profile stays the gate for "can plan such a route"; the EntityRole.HERO fallback (tier 3) goes; the hero_adventurers module declares its profile. The x1.10 and the capability match re-ground to occupation "adventurer" and to the quest's required skills (R3's row; "traits split by ':'" there is a name read too, listed for the inventory).
4. **The guild record.** `GuildState` in `AuthoritativeState.guilds`, modelled on ClanState: guild_id, name, building ids, founded_tick, dissolved_tick, members: tuple of `GuildMembership(entity_id, joined_tick, left_tick, ended_by)` with a typed end (LEFT, DEATH, DISSOLVED). The guild owns the list (ORG-01); the body holds nothing. Built from content: one guild per world module that declares one, at its guild building(s). A world with no guild building has none.
   - **Writers:** join = GuildVisitPhase on a completed visit whose objective is JOIN; leave = the subject's own decision (LEAVE objective or a declared lapse); DEATH by the lifecycle phase, in the tick of the death record.
   - **Inspection:** the presenter's guild view; the entity view shows current memberships (shaped, never the raw record).
   - Bounded: ended records keep the latest per person.
5. **What membership gives in M1**: the owner's Q3. Draft default: nothing is gated; the guild counter serves anyone, as today.
6. **The towns' owner.** Region ownership at build, at liberation, and the treasury key read the settlement's declared faction in content, not Faction.HERO_GUILD (Q4). Every wage, tax, reward and service then moves with the key. The four-bucket account stays M2's debt (treasury.py).
7. **The hero-guild faction's 30-odd people** (the hero_adventurers trio in 10 worlds): their faction is the settlement they live in; their occupation and membership as Q2 answers. faction_relationships' 14 hero_guild rows and perspectives' 7 are re-keyed row by row, each listed with its present effect. forest_wardens and dwarven_mine_clan keep their own relations: only their `legacy_engine_bucket: HERO_GUILD` goes, with the bucket (R2).
8. **Zero defaults.** IdentityComponent.role and faction lose their meaning-bearing default: the builders must state a faction, and None/neutral is the default (checked at build; R3 and R2 inventory rows).
9. **The HERO rows** (R3's table stands), plus rows it doesn't have:
   - chronicle (+0.3), culture, fame, belief institution: `entity_role == "HERO"` in a death's payload (four readers). Category 2: a death is notable by who the person was to others, which no field states yet (organizations.md: no standing toward one named person). Draft: the bonus goes; fame and belief read deeds and public reputation, which exist, for every person alike. (Q5)
   - perception/filter.py:84 `signal.kind == "HERO"`: kind is the species since M1 step 4, so dead; removed.
   - evolution.py:94: heroes get points and skills, others automatic attribute growth. R3 says every subject that levels gains points; it doesn't say who spends them for a body that makes no such choice. (Q6)
   - regional influence (Bible 05:77-83, regional_sovereignty.md): hero death -5, monster death +5 by role. Re-grounds on the declared faction of the dead and the killer (R2's region-owner row), listed, not decided here.
10. **Stages, each its own PR, all after Item 2 (power seam) and item 7** (re-cut on rpg-planner's read, 2026-12-01):
   - **8a0 the zero defaults** (point 8) alone: the one change that moves built state for every body made without a stated role or faction. Hash read first: the canonical state with `identity.role` and `identity.faction` dropped equals BASE's at every compared tick (HARD, the first differing path otherwise), and the bodies whose two fields moved are exactly those built without stating them, listed. A world where nothing moved must be hash-equal.
   - **8a the occupation writer** (no reader): hash-equal except `occupation`, proved by the same projection.
   - **8b the guild record** beside the old reads (no reader): hash-equal except `guilds`.
   - **8c taking up and leaving**, and the adventuring readers (with R3's rows).
   - **8d the towns' owner and treasury**, never inside another stage, with R2's region-owner row ready before it: its own coin read (G4) on 3 worlds at 5000 t AND the hunger-rule W window (24,000 t) because wages, beds and meals are paid from that purse; a stop if any payee or payer is lost (PAYEE_MISSING above BASE's).
   - **8e deletions** (role, faction value, dead rows), after the ratchet rows are 0.

## 4. Own-job counts (HARD unless REPORTED; before data; 3 gate worlds x s42, spied plus twin)
- G1 adventuring occupations set by anything but the subject's own decision (or the declared start): 0.
- G2 readers of EntityRole.HERO or Faction.HERO_GUILD in decision paths: 0 (the ratchet's rows).
- G3 memberships with no join decision, or living in the record of a dead person after its death tick: 0. Two open records of one person in one guild: 0.
- G4 coin: total unchanged by 8d (treasury renamed, never minted or lost): difference 0 at t0 and every tick against BASE's total.
- G5 a body built without a stated faction or occupation reads as a hero of the guild: 0 (static and at t0).
- G6 (NOT EXERCISED is never a pass) at least one person takes up and one leaves adventuring in the three worlds at W, else REPORTED as not exercised.
- REPORTED: adventurers per world per day, quests accepted per occupation, wages and tax per treasury before and after, guild visits by members and not, deaths by cause.

## 5. Owner questions (each with options; my recommendation first)
- **Q1. How does a person become an adventurer?** A: by its own decision, as another occupation, once it knows of such work (recommended; "the world decides who adventures", 11-10-11). B: no stored label at all; a person is an adventurer while it is doing a quest or den (simplest; nothing to lose when it stops, but shops, guards and others can't tell who to ask). C: the guild enrols people.
- **Q2. The adventurers a world starts with** (30 bodies, all placed by one module). You turned down "a starting job set at spawn". A: they start with the occupation as the world's past, like a starting farmer, and everything after is their own decision; no one born later gets it (recommended). B: they start as citizens of the town and only become adventurers if they choose to (most worlds start with none).
- **Q3. What does guild membership give in M1?** A: nothing is gated; it's a record people join and leave, and the guild still serves anyone (recommended: the smallest true step; benefits are a later feature). B: only members get quests and leads at the guild. C: members also pay dues and get a share.
- **Q4. Who owns a town and its treasury, once the hero guild isn't a government?** A: the settlement's own council, the existing `town_council` faction, declared per town in content (recommended: the purse keeps its amounts, only its owner's name changes; the guild owns its building and nothing else). B: the guild keeps owning towns as an organization (keeps the old shape under a new name). C: nobody; regions are unowned and the purse is the settlement's building (largest change; it's M2's ledger).
- **Q5. Whose death is remembered more?** A: nobody by label; fame and belief come from deeds and reputation, for everyone (recommended). B: members of a guild or holders of office. C: keep a bonus for adventurers by occupation.
- **Q6. Who spends level-up points?** Today heroes get points, everyone else grows by its body's aptitude. A: bodies whose wits band is medium or more get points and choose; others grow by aptitude as now (recommended: a declared property, no person class). B: everyone gets points, spent by aptitude where no choice is made. C: everyone grows by aptitude.
- **Q7. (with item 7) Dragonkin**: the unsent ask of 11-19: guards a place, not hunts (they declare no hunger). Text: rpg-designer-dragonkin-ruling.md.

## 6. Not decided, not checked
The three-category inventory itself (R3 step 1). Whether `role_family: "adventurer"` (roles.yaml hero, hunter) should be the content key instead of an id. Which worlds have guild buildings. ch04 and ch07's hero and guild lines one by one, and the parity rows: the accepted version must list each with before/after. faction_relationships effects row by row. Campaign survivors' carried `occupation`.
