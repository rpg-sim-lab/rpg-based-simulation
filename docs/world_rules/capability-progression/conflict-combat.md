---
status: authoritative
layer: architecture
authority: P1
audience: agent
tags: [architecture, world, content]
last_verified: "2026-10-09"
---

# World Rule Family: Conflict / Combat

**Purpose/scope.** What constitutes an opposed interaction where subjects pursue incompatible
outcomes, and the domain semantics of physical combat specifically. Treats Conflict as broader
than Combat; does not force every conflict through Combat, and does not create a universal
conflict-resolution framework merely to support every imaginable contest. Reuses rather than
redefines Capability, Authority, Reach, Cost, and Life/Body.

**Status.** Batch 07 (Capability/Progression/Conflict), drafted 2026-09-22, revised the same
day per a follow-up Rule-admission and semantic cleanup
(`tmp/world-rule-batch-7-followup-ext-ai.md`): CONFLICT-02 reclassified from a Domain Rule to
Inherited — the semantic requirement that decisions must respect subject-local perception/
knowledge is already fully established by Batch 06 (PERC-01, KNOW-01, AGENCY-01, AGENCY-02);
that live combat targeting correctly uses `PerceptionGate` is real, valuable Repository
evidence supporting that already-established boundary, not a new Conflict-specific semantic
claim. CONFLICT-01 survives the same re-examination unchanged. Candidates below originated as
external-reviewer hypotheses (`tmp/world-rule-batch-7-ext-ai.md`); each carries this session's
disposition and repository evidence. Structured per the normalized five-category methodology
established in Batch 05/06's admission-discipline passes.

---

## Domain Rules

## CONFLICT-01 — Conflict is broader than Combat; not every opposed interaction resolves through physical combat

> An opposed interaction (subjects pursuing incompatible outcomes) may resolve through
> resource/opportunity contention, forced yielding, or displacement — without any physical
> combat encounter occurring. Combat is one Conflict-resolution mechanism this repository
> implements, not the only legitimate shape Conflict may take.

**Disposition: ACCEPT.** Passes the admission test: no earlier Rule names Conflict as its own
category distinct from Combat — this is genuinely new content directly required by the batch
instruction's own §7.

**Repository evidence: SUPPORTED, via real non-combat contention mechanisms.** Two entities
competing for the same scarce resource node resolve their incompatible outcomes without
combat: `ResourceOpportunityProvider`'s reward scaling by `remaining_charges`/`max_charges`
(Batch 06 evidence) means whichever entity depletes a node first genuinely reduces what the
other can still gain — a real, resolved incompatible-outcome interaction with no fight. An
opportunity blocked by insufficient resources (`blocker_penalty=2.0`, Batch 06's AGENCY-01
evidence) is a subject losing access to a contested outcome through resource insufficiency, not
combat. `ECOL-04`'s own regional-scarcity/migration feedback (Batch 05 evidence) is a further
real instance: subjects contending for the same limited regional resources, resolved through
migration/yielding, never a fight.

**Scenarios:** [CP-S09](../scenarios/capability-progression-batch-07.md#cp-s09) (conflict
without combat).

## CONFLICT-03 — Permission to attack is symmetric between two parties; whether a party starts a fight is its own decision

> Whether one subject may attack another is a fact about the pair, and it holds in both
> directions: if A may attack B, then B may attack A. Permission is not intent. A "contextual
> threat" (a creature that is dangerous when intruded on or provoked, not an enemy by race)
> differs from an enemy in when it CHOOSES to fight, which belongs to its own decision-making
> layer (AGENCY-02). It never differs in whether it is ALLOWED to fight back or strike first.

**Amendment, who is a threat or a quarry comes from appraisal, not faction (decided by the owner
directly, 2026-10-09; rows 47 and 49 of the memo):**

> Every creature judges another from what it perceives: the other's size and apparent strength,
> whether one could eat the other, and its own hunger and condition. That appraisal decides
> hunting, fleeing and wariness for every kind. A hungry creature may hunt one whose body its
> diet can eat and which it judges it can overcome, whatever their factions. A creature is wary
> of one that could eat and overcome it, keeping its distance and staying alert, and flees one
> that approaches, stalks or chases it. Hunger is never read by the other side: a wolf lying
> still or walking past draws wariness, not panic. Faction enmity remains an additional, social
> reason for people-kinds to fight (war, feud), on top of the appraisal, not instead of it.

- **Why:** decision 46 (roles from properties). Today "hostile" is a faction verdict
  (`src/engine/hostility.py:41-66`, `is_hostile_compat`; `src/ai/goals/scorers_support.py:18`).
  A hare could flee a wolf only if their factions were declared enemies, and a wolf could not
  hunt a hare of its own wild faction (this Rule's same-faction refusal; since item 6 stage R2 that refusal is the declared `own_faction` taboo of a people faction; a people faction also declares `any_people` and hunts no person, 2.278).
- **Shape (Lane A, relayed by rpg-planner):** a relation between two creatures adds PREDATION (a
  is hungry, a's diet can eat b's body, a judges it can overcome b, a perceives b) and DANGER (b
  could eat and overcome a, and a perceives b; the response scales with what b is doing). The
  threat terms (AGENCY-07, CONFLICT-04, decision 32) read any relation.
- **Engineering, not this Rule:** how "can overcome" is estimated (today `apparent_power` reads
  the opponent's true stats, `src/domains/combat_engagement/power.py:58`, which KNOW-02 objects
  to), the wariness distance, and how approach or stalking is perceived.
- **Alternatives not taken:** appraisal only, with faction dropped as a reason to fight; faction
  hostility kept as the main gate with a narrow hunting exception; prey fearing only a
  hungry-looking predator; prey fleeing any predator on sight.
- **Evidence: PARTLY SUPPORTED since #536 (2.107).** A faction verdict never decides a fight with
  a wild creature: animals of a wild faction are wild creatures, a raider and a wolf have no
  faction verdict either way, and a faction verdict cannot make an attack on a wild creature
  legal (`tests/unit/engine/test_wild_creature_regarded_by_appraisal.py`). A hungry wolf regards
  the herd as prey and a sated one does not
  (`tests/unit/engine/test_hungry_wolf_hunts_prey_it_out_bands.py`). A wolf spawned at runtime (a lair, a camp) is a wild creature exactly as a compiled one is, so
  its fights with a hero are decided by appraisal in both directions, never by the faction verdict (2.216).
  A wolf and a healthy person tie in kind bands, so it leaves the person alone; a badly hurt one is judged a band
  weaker, and a hungry wolf attacks it (`tests/mechanic_scenarios/test_hungry_wolf_meets_a_wounded_person.py`). **Still open:**
  - Monster factions keep faction hostility until the code step of TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS lands. The accepted rule (CONFLICT-05, owner 2026-11-19, #715 6985558474) regards a monster kind by its declared reason to fight; faction hostility remains a reason to fight only between people-kinds.
  - **Still CONFLICTING for people after hunting (rpg-planner's read of `origin/main`,
    2026-10-09):** pursuit and intercept start from membership in the hostile list alone
    (`src/engine/tactical.py`: faction hostility, plus PREDATION once hunting lands). Since PR2 of M1
    item 2 the one power judgement (`judge_power`) orders the targets; the 2026-10-09 read stands for
    whether a pursuit starts. The only thing that pre-empts a pursuit is the AGENCY-07
    safety retreat (`:231`). So an unarmed worker charges a scout, and in `urban_political`, seed
    43, a merchant's intercept started the loop that ran six people off the map. "On top of the
    appraisal, not instead of it" needs a pursuit to start from appraisal (can I overcome it,
    does it threaten me or mine) plus a reason (defence of self or goods, a duty that is a real
    property of the occupation). It must never come from a list of roles that do not chase
    (decision 46). **Fixed in milestone 1** (the appraisal child). No milestone 0 change.
  - **A chase ends at the edge of what the pursuer perceives (since #474, `39f353b95`,
    2026-10-10; divergence 2.104, COMB-344).** A pursuer drops the chase when the target leaves
    its perception, and an interceptor aims at a chasing target's current position, not ahead of
    its aim point. Still open: a chase has no duration limit (`chase_ticks` is never
    incremented), and pressing hunger or sleep does not yet end a held chase (the need-wake
    work, SURV-07).
  - **CONFLICTING: invaders kill all wildlife on sight (rpg-planner's trace, 2026-10-10).**
    `bandit_company`, `goblin_warband` and undead are aligned as invaders and so are
    faction-hostile to every non-invader, including `wild_fauna` and `wild_beast_pack`. The
    plant-eater herds died mostly to them. By this amendment, faction enmity is a reason for
    people-kinds to fight people-kinds. Between a people-kind and a wild creature, the appraisal
    decides, in both directions: hunt when hungry, when the diet can eat the other and it can be
    overcome; defend or flee when threatened; otherwise ignore it or stay wary. Wolves attack
    people the same way, not by a faction verdict. **Fixed in the hunting batch** (rpg-designer
    applying decision 47, no new ruling), which discloses its effect on attacks on people.
  - **Scope of the change, by milestone (decided by the owner directly, 2026-10-11; row 62 of the memo; completed in milestone 1 by CONFLICT-05).** In the
    hunting batch, only a kind with a diet in a faction declared wild dropped faction hostility and went by the appraisal. In milestone 1,
    every non-people kind goes by its declared reason to fight (CONFLICT-05): the undead hate the living, a spirit or a dragonkin guards a place, a troll
    hunts by its diet and the appraisal (dragonkin moved from hunting to guarding by the owner, 2026-12-02, #1045 7332882672: it declares no hunger, so hunting would never fire). Faction is a reason to fight only between people-kinds (a species with the trait `keeps_coin_and_trades`, 2.103).
    **Alternatives not taken:** every non-people kind at once in the hunting batch (the undead, slimes and spirits had no diet
    and would have ignored people until a drive existed); wild animals only, for good (monsters would stay enemies by a label).

**Amendment, defending one's own side (decided by the owner, 2026-12-24: #1093 8030095425; wording by rpg-designer):**

> A body that knows a creature has attacked one of its own side has a reason to fight that attacker, when
> the attacker or the body itself is a wild creature. This holds for every kind: a guard may strike the
> wolf that bites a villager, and a wolf may strike the guard that strikes its packmate.
>
> - **Its own side** is every body whose attack it would answer: its own faction, and a faction it is at
>   peace with and trusts at least a little. For a wild creature a faction is only a label, so its own side
>   is its own kind within its faction, and no other body counts a wild creature as its own side. A body
>   never gains this reason against one of its own side.
> - **It knows** the attacker only if it saw that creature strike, or holds a report that names it. A cry
>   with no named attacker tells it where, not who: a creature found standing there, even beside the
>   victim, is not the attacker until it is seen to strike.
> - **An attack** is a strike that hurt. Why it was struck, and who struck first, are not asked: a hunt for
>   food is an attack on the prey's side, and a defender that strikes becomes an attacker to the other side.
> - **The reason lasts** as long as the body's own report of that attack, and ends with it.
> - **Permission belongs to the pair:** while either of the two has this reason and perceives the other,
>   each may strike the other. Knowledge stays with the one that has it. Being allowed to strike tells the
>   other nothing and gives it no reason; it answers from what it perceives itself.
> - **A reason is not a duty and removes no caution.** Whether the body strikes, waits or leaves stays its
>   own choice (AGENCY-07) within its kind's way of fighting, and a creature it was wary of or threatened by
>   is still that. Caution asks whether the body can win: one that judges it can win may strike an attacker
>   that also threatens it, without leaving first. One that judges it cannot win keeps its wary or threatened
>   answer, unless it has come to defend another and weighs standing (AGENCY-07, standing for another).
>
> A wild creature that has hurt nobody gains no enemy by this. Pairs without a wild creature are untouched.

"Wild creature" is decision 47's test: a body that eats, in a faction of the wild alignment.

- **Decided by the owner with it, 2026-12-24 (#1093 8030563932):** the attacker may still be struck after it stopped attacking, while the report lasts (at most 300 ticks after its last known strike); and a creature that only struck back also counts as an attacker.
- **Alternatives not taken:** decision 47 unchanged, so that only the victim itself fights an animal; asking who started a fight, which needs a lasting record of it.
- **Evidence: SUPPORTED, with one gap.** `tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py` (real kernel, default flags): a guard strikes a wolf for a neighbour, for a merchant and, from a faction at peace with wolves, for one of its own; a wolf strikes a person for a packmate; each stays its hand when the reason is missing. A landed hit either way between the defender and the named attacker counts as a last known strike (owner #1093 8067514804): `tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py`. Still missing: a body that judges it cannot win gets no target from the reason.

**Disposition: ACCEPT — decided by world-rule-catalog-design under owner delegation, 2026-10-06**
(row 18 of `docs/plans/systemic_world/owner_decision_memo.md`; the owner confirmed the
delegation directly the same day). Passes the admission test: no earlier Rule said whether
attack permission may be one-way. The number CONFLICT-02 is retired (that entry was reclassified
to Inherited).
- **Why symmetric:** legality answers "may", and the decision layer answers "will". One-way
  permission makes the target a creature that can be attacked but can never answer, which no
  fiction of "contextual threat" intends. It would also hide intent inside a permission check,
  where the decision layer (AGENCY-01/02) can neither weigh it nor show it.
- **Alternatives not taken:** keep one-way legality for wild creatures (today's accident);
  make wild creatures non-hostile both ways (removes them as a threat entirely).
- **Contextual engagement (attack when intruded on or provoked) is feature work,** parked by
  memo row 7. Until it exists, a wild creature's decision layer engages like any other hostile,
  as the spawned kinds already do on the `MONSTER_HORDE` bucket.

**How a pair's permission is resolved: declared hostility decides, and missing data declares
nothing.** Decided by world-rule-catalog-design under owner delegation, 2026-10-06 (memo row 18).
A faction "declares" when the catalog holds a perspective or a relationship row for it.
1. **Both factions declare:** attack is permitted in both directions if either side declares the
   other hostile.
2. **Exactly one faction declares:** that side's verdict decides both directions.
3. **Neither declares:** the legacy fallback applies, which is already symmetric (only an attack on
   one's own faction is refused).
- **Why:** the permissive fallback (with no catalog data, only the same-faction check applies) is
  not a judgement that two parties are enemies; it is the absence of any judgement. Letting that
  absence override the other side's declared peace would make "no data" mean "at war".
- **Consequence for `neutral` (no catalog data):** hero ↔ neutral is refused in both directions.
  `hero_guild`'s perspective does not declare neutral hostile, and neutral declares nothing. A
  neutral subject is not at war with the defenders. It remains exposed to invaders, whose declared
  data makes them hostile to it.
  - The existing pin (`test_legality_faction_mutation`: a hero may not attack an entity that
    defected to NEUTRAL) stands.
  - The change is that a neutral subject may no longer attack a hero.
- **Alternatives not taken:** union in every case (would let heroes attack neutrals and revise the
  pin); a stated NEUTRAL exception to symmetry (unneeded, since the general rule already settles it).
- **Measured at the decision:** Lane B's either-side rule over 16 factions × engaged/not (512
  directed verdicts) flipped 16 to legal and none to illegal (10 `wild_beast_pack` pairs and 6
  non-wild reverses), and left 58 asymmetric on the neutral and legacy-fallback side. Clause 2
  resolves those 58.
- **Measured as implemented** (all three clauses, DEV-016 in
  `docs/guidelines/intentional_divergences.md`): of the 512 directed verdicts, 108 were asymmetric
  before and **0** after. 16 flipped illegal→legal, and 15 flipped legal→illegal; every one of the
  15 is a pair where exactly one side declares (clause 2). On the corpus (24 worlds, seed 42,
  10,000 ticks, `audit_mode`, tick budget off, before vs after on one tree, base `7254a558c`):
  - live neutral→hero attacks lost: 0;
  - the only lost direction with corpus events is town_council→swamp_tribe (`swamp_border_world`,
    8→0);
  - attacks by a `wild_beast_pack` attacker rose from 81 to 184.

**Repository evidence: SUPPORTED since #395 (`7aa6f997b`, 2026-10-07).** Previously
CONFLICTING: legality was one-way for catalog-wild factions. hero→wild was legal, while wild→hero
returned `FRIENDLY_FIRE_ILLEGAL` through `FactionSemanticsService.is_hostile_compat`, because the
catalog hostility law makes only "invader" factions hostile and `wild_beast_pack`'s alignment is
"wild". That affected 85 compiled `wild_beast_pack` entities across 13 corpus worlds.
- **Now:** `verify_attack_legality` (`src/engine/legality.py`) resolves each pair by the three
  clauses above. The implemented text is DEV-016 (`docs/guidelines/intentional_divergences.md`)
  and Bible 02's Friendly-Fire Law (`docs/mechanics/02_combat_laws.md`, "permission is symmetric,
  CONFLICT-03"), with parity entry COMB-334 (`docs/parity_ledger/combat_movement.yaml`, verified).
- **Pinned by:**
  - `tests/unit/world/test_spawn_monster_catalog_faction.py`: both directions for spawned wolf,
    bear and golem; clauses 1, 2 and 3; the legacy-fallback pin;
  - `tests/unit/engine/test_legality_faction_mutation.py` (unchanged).
- **The spawn mapping is complete:** wolf, slime, bear, harpy and golem now spawn as
  `wild_beast_pack` (#395), closing the gap the owner held open on 2026-10-06 (memo row 18).
- **Ticket:** `TCK-20261006-WILD-BEAST-PACK-LEGALITY-IS-ONE-WAY-HERO-CAN-ATTACK-IT-IT-CANNOT-ATTACK-HERO`.
- **Still open, recorded rather than resolved:** "contextual" engagement (attack when intruded on or
  provoked) is feature work parked by memo row 7. A wild creature's decision layer still engages
  like any other hostile.

**Scenarios:** none traced in the catalog's scenario files yet. The behaviour is pinned by the
tests above: a hero may attack a spawned wolf, the wolf may attack the hero, and hero↔neutral is
refused both ways.

**Amendment, the one appraisal (ruled by rpg-designer, 2026-11-17; Milestone 1's bands-and-appraisal
item, TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL).** A subject judges another body by
what it perceives (PERC-02): can I eat it, can it eat me, and can I overcome it — my power and
condition against its apparent power and condition, counting those visibly with it. The estimate is
only as good as the subject's wits: a low-wits subject goes by apparent size and its kind's common
belief; a higher-wits subject that has watched or fought the other reads its true power band. Power
and believed danger sit on one scale. Engagement (combat posture, the outmatched check) reads this
appraisal, never the other's true attack, defence or health. Hostility between kinds comes from each
kind's declared reason to fight and from the appraisal; between people, from declared faction
relations by id; no decision guesses an allegiance from a name's spelling.
- **Amendment, a tie (decided by the owner, 2026-11-17, Q10(a), owner answers #715 6937049127 (recommended option on every question)).** When my power equals its
  perceived power, I cannot overcome it; wounds and company shift the comparison.
- **Amendment, kill rewards (decided by the owner, 2026-11-17, Q8(a)).** Experience and gold are keyed
  to the defeated body's power band and level, not its role; minted gold retires in Milestone 2.
- M1 items 2-6 rule text, drafts/rpg-designer-m1-items-2-6-rule-text.md sha256 800027b5; kernel spec docs/plans/systemic_world/m1_kernel_spec_items_2_6.md.

---

## CONFLICT-04 — A fighter stands its ground between blows; leaving an engagement is a decision, and it has a cost

> A subject fighting an adjacent opponent, and meaning to keep fighting, stays where it is
> between its blows. Being unable to strike yet is a reason to wait, not to move. Stepping away
> from an adjacent hostile is a decision to leave the engagement: flight under AGENCY-07, or a
> goal that outranks the fight. It pays the disengagement cost. Nothing mechanical, such as a
> timer or the lack of a "wait" action, may turn into a step.
>
> Corollary (owner, #715 6735931881): the cost of leaving is weighed when it is known to be fatal. A subject does not flee into a free swing that the blows it has felt say will zero it; it holds and fights instead.

**Disposition: ACCEPT — decided by rpg-designer, direction confirmed by the owner, 2026-10-08**
(row 28 of `docs/plans/systemic_world/owner_decision_memo.md`). Applies AGENCY-01/02 to melee:
a step is an action the subject chooses, so it needs a reason the subject holds. Passes the
admission test: no earlier Rule said what a fighter does while it cannot strike, and the
disengagement cost (an opportunity attack, `docs/combat/combat_movement_overhaul_spec.md`)
was declared without any Rule on when a fighter accepts it.
- **No free repositioning:** adjacency is orthogonal (MOV-07), so every step from a tile
  beside a hostile leaves its reach. A "repositioning step that does not provoke" does not
  exist; a step away is always a disengagement. A fighter that can withdraw without the cost
  needs a declared ability for it (the EVASIVE retreat that skips the attack today is one).
- **What still moves a fighter:** flight from a present threat (AGENCY-07, which already counts
  an adjacent hostile for a cautious subject), the panic retreat at low health, pursuit of a
  target that is not adjacent, or a goal that genuinely outranks the fight. A pressing need does
  not while the fighter is being struck: SURV-07 keeps that above it. An enemy that has not struck
  is weighed against hunger (SURV-07's 2026-12-24 amendment).
- **A long exchange of blows is not a stalemate.** The stall breaker exists for chase and kite
  loops (COMB-274..276). While a perceived hostile stands adjacent and the subject is fighting
  it, the breaker does not send the subject wandering.
- **Engineering, not this Rule:** how holding is represented (a typed hold or guard action, not
  an empty step); preferring an adjacent hostile the subject is engaged with as its target; the
  stall counter's bookkeeping.
- **Amendment, a hostile stepping into reach is noticed and decided (decided by the owner
  directly, 2026-10-08; row 32 of the memo):** when a perceived hostile the subject is not
  fighting comes to stand adjacent to it, because the subject walked up or the hostile came
  close, the subject decides on it then. It may fight, step away, wait, or keep walking and pay
  the disengagement cost knowingly. A committed walk does not carry it past a hostile it never
  noticed, and nothing freezes it in place until a routine decision comes round.
  - **Measured at the decision** (Lane A, relayed; 5 seeds x 3 worlds, crowded / living /
    urban). Opportunity-attack hits per run:
    - base: 185 / 158 / 87;
    - steps away blocked from an engaged hostile only: 180 / 123 / 65;
    - steps away blocked from any adjacent hostile: 14 / 37 / 8.

    Deaths stay within 1 SD in every arm. The any-adjacent movement block froze subjects for
    700 to 1,570 entity-ticks per run, up to 219 ticks beside a hostile they never decided
    about, so a freeze at the movement layer is the alternative not taken. About 90 percent of
    what remains after the engaged-only block is this case.
  - **Engineering, not this Rule:** how the event reaches the decision layer (an event-driven
    re-decision touches scheduling), and its cadence. This is feature work with its own ticket.
  - **Evidence: SUPPORTED since #457 (`edda25490`, 2026-10-09), with one disclosed gap.**
    Implemented by
    `TCK-20261008-A-SUBJECT-NOTICES-AN-UNENGAGED-HOSTILE-COMING-ADJACENT-AND-DECIDES-DECISION-32`
    (Lane A); divergence 2.95, parity COMB-343.
    - **The wake:** the scheduler wakes the brain of a subject holding no action, with an
      unengaged perceived hostile orthogonally adjacent, every 2 ticks ahead of its cadence. The
      decision follows the subject's own combat-engagement verdict: avoid steps away, watch
      holds (a typed `HOLD`, reason `WATCH_HOSTILE`), and other verdicts go to the tactical pass.
    - **Pinned by** `tests/mechanic_scenarios/test_decision32_notice_and_decide.py` (control arm,
      and the invariant that no two-tick adjacency episode ends without a decision).
    - **Measured** (pinned, seeds 42-46, 1500 ticks; crowded / living / urban):
      - opportunity-attack hits: 196.0 / 140.2 / 77.4 to 63.8 / 94.6 / 40.2;
      - DEFEAT deaths: 14.2 / 15.2 / 6.2 to 6.6 / 8.0 / 5.4;
      - total deaths: 28.6 / 33.0 / 17.4 to 21.2 / 29.8 / 17.2;
      - adjacency episodes ending with no decision: about 80 percent before, none after;
      - of the woken decisions, about half are fights (54 / 55 / 52 percent); WATCH is 21.6 /
        15.4 / 13.8 per run; AVOID 15.2 / 10.4 / 8.6.
    - **Disclosed gap:** keep walking (IGNORE) never fires, because the posture service never
      returns it for these pairs (`TCK-20261009-IGNORE-POSTURE-IS-NEVER-PRODUCED-SO-KEEP-WALKING-CANNOT-FIRE-DECISION-32`).
      Under decisions 47 and 49 the appraisal replaces faction hostility as the trigger in the
      hunting batch.
  - **Two follow-up rulings (owner, directly, 2026-10-09, on Lane A's per-world split):** a WATCH
    posture means stand and observe, as a typed wait. It does not mean fight, because the router
    withholds the attack under WATCH, so the subject would "fight on paper" and strike nothing.
    "Keep walking and pay knowingly" (IGNORE) is built but unreachable today, because the posture
    service never returns IGNORE for these pairs. That is accepted for now and disclosed;
    making it reachable is a later combat_engagement ticket.
- **Alternatives not taken:** back off between blows and re-close (today's behaviour, made
  intentional: one free hit per swing for no reason the fiction holds); hold only when winning
  (duplicates AGENCY-07's OUTMATCHED term, and a losing fighter has no better tile to step to).

**Repository evidence: SUPPORTED since #439 (`86b77abca`, 2026-10-08), with one disclosed gap.**
Implemented by `TCK-20261008-A-FIGHTER-HOLDS-BETWEEN-BLOWS-CONFLICT-04` (Lane A).
- **The hold:** with the target adjacent and only readiness missing, the decision is a queued
  blow (plain, or the skill that hurts this enemy most) with reason `HOLD_BETWEEN_BLOWS` (`src/engine/tactical_hold.py`). There is no step and
  no opportunity attack, and the swing lands at readiness 100. PURSUE applies only to a target
  that is not adjacent, and target choice ranks an adjacent hostile first. Divergence 2.86
  (Intentional Gameplay Change), parity COMB-339.
- **The stall breaker:** every ATTACK or SKILL emission, the held swing included, sets the
  counter to 0, and the breaker is skipped while the target is adjacent. Divergence 2.87 (Bug
  Fix), parity COMB-340.
- **Waiting is not a capability gap:** a queued action rejected only for readiness writes no
  capability blocker. Divergence 2.88 (Bug Fix), parity COMB-341.
- **Text:** Bible 02 §7 and the tactical contract §5 (`docs/engine/contracts/tactical_contract.md`).
- **Pinned by** the kernel scenarios CP-S18 and CP-S19
  (`tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py`). Each has its
  control arm, and both main arms fail on pre-merge main. They pass in CI (#439's run, in the
  "Perf / cert / arena" lane) and locally on `86b77abca` (4 passed). Unit tests are in
  `tests/unit/combat/test_anti_stalemate.py`.
- **Measured** (Lane A, relayed; seeds 42 to 46, 1,500 ticks, governor pinned NORMAL,
  `dcfe5de4d` vs the branch; `crowded_frontier` / `frontier_living_world` / `urban_political`):
  - holds per run: 0.6 / 0.4 / 1.6, none at HP under 15 percent, and no death after a hold;
  - `STALEMATE_BREAK` decisions: 0 in both arms;
  - total deaths: 36.4 to 36.0, 43.0 to 44.2, 23.4 to 21.6, all inside 1 SD.
  The effect is small because the "decided at contact" class this Rule governs was small. Most
  opportunity-attack hits come from held moves and from the "neither" class (moving with no
  move task), which are engine defects outside this Rule. Hits per run went 179.4 to 185.2,
  151.8 to 158.0 and 90.2 to 85.0.
- **Disclosed gap (2.86):** while a fighter holds, it is not re-decided until the swing lands
  or the task is released (`OUT_OF_RANGE`, `TARGET_INCAPACITATED`). So for up to one readiness
  refill it cannot choose to leave, though the Rule says leaving is a decision it may take. An
  already-queued ATTACK behaved the same before. Measured as a no-op (0 holds at low HP, 0
  deaths after a hold). If that stops holding, the fix is to re-decide a holding fighter when a
  present-threat term changes (AGENCY-07), not to drop the hold.

**At the movement layer, SUPPORTED since #446 (`28e29ed2e`, 2026-10-08):**
- **The rule:** an entity beside an engaged, perceived hostile takes no step from a stored or
  reaffirmed navigation target. Only a decision this tick moves it, and a blocked held move is
  released to the brain. Divergence 2.89 (Bug Fix), parity COMB-342.
- **Pinned by** `tests/mechanic_scenarios/test_conflict04_movement_layer.py` (with a control arm)
  and `tests/unit/engine/test_engaged_adjacent_hostile_takes_no_stored_step.py`.
- **Measured** (pinned, seeds 42 to 46, 1500 ticks, `d671868bb` to the branch; crowded / living
  / urban):
  - opportunity-attack hits: 185.2 / 158.0 / 87.4 to 162.0 / 128.4 / 72.0;
  - held-move hits: 102.4 / 92.6 / 40.6 to 61.2 / 46.8 / 18.2;
  - total deaths: unchanged within 1 SD.
- **What remains:** the hits left are against adjacent hostiles that are perceived but not
  engaged. That is decision 32's case (notice and decide), in Lane A's next batch.
- **Also in #446:** a chokepoint hold is a typed success that ends its task, not an
  `UNSUPPORTED_ACTION` (divergence 2.90, parity COMB-015). This is a reporting fix with no
  change to the trajectory.

**Previously CONFLICTING, traced by Lane A on main `753f98ea9`** (relayed by rpg-planner, seeds
42 to 46, 3 worlds; kept as found).
- **Who takes the free hits:** 83 to 98 percent of opportunity-attack swings land on a victim
  standing beside its attacker. Split by what the victim was doing on that tick (per world):
  - decided a move: 4 to 5 percent;
  - continuing a move already under way: 41 / 37 / 19 percent;
  - neither (an ENTITY_ACT task, no decision, yet it still moved): 55 / 59 / 77 percent.
- **Stepping between blows:** `TacticalDecisionSystem` emits ATTACK or SKILL only when
  `is_attack_legal`, which needs readiness 100 (Bible 02 §7). Otherwise it emits PURSUE toward
  the target even when the target is already adjacent (`src/engine/tactical.py:739-829`). The
  opportunity attack fires on any successful step from an engaged tile
  (`src/engine/movement.py`, `LegalityServiceV2.get_engaged_hostiles`).
- **The stall breaker in melee:** once `stale_ticks` exceeds 10, the subject wanders before any
  attack branch, even when adjacent (`src/engine/tactical.py:506-517`). The SKILL, ATTACK and
  pursuit payloads add to `stale_ticks` on every swing or step (`:772`, `:788`, `:817`), although the tactical contract's trigger is
  "without a target change or outcome" (`docs/engine/contracts/tactical_contract.md` §5). That
  half is a defect against the existing contract.
- **Non-cautious subjects have no way out but a step:** the safety retreat needs
  `safety_pressure` above 0.75, and no branch treats "adjacent and being struck" as a reason to
  hold.
- **Separate engine defect, not this Rule:** the largest class above, subjects that move with
  no move task at all (rpg-planner is filing it).

**Scenarios:** [CP-S18](../scenarios/capability-progression-batch-07.md#cp-s18) (a fighter
holds between blows; a cautious control flees and pays the cost) and
[CP-S19](../scenarios/capability-progression-batch-07.md#cp-s19) (a long exchange of blows is not
a stalemate; a two-tile control still trips the breaker). Both are kernel-level tests since
#439, and both are covered.

---

## CONFLICT-05 — Each non-people kind declares why it fights; a faction label never decides a monster's fight

> A kind that is not a people-kind (a people-kind is a species with the trait `keeps_coin_and_trades`, 2.103) fights for a reason its content declares. The reason is one of a closed set: it hates the
> living, it guards a place, or it hunts by its diet. Hostility toward and from such a kind is derived from that reason and from the
> appraisal (CONFLICT-03), never from the faction it belongs to. Faction enmity remains a reason to fight between people-kinds only.

- **Where it is declared.** A species field `fight_reasons`, a closed set (`hates_living`, `guards_place`, `hunts_by_diet`), validated at content load.
- **Reasons.**
  - `hates_living`: the kind engages a perceived body whose body model declares `living`. `living` is a REQUIRED body-model property with no
    default: true for flesh bodies, false for spirit and amorphous bodies.
  - `guards_place`: the kind engages a perceived body, not of its own species, within a reach declared per species in content, of its home
    tile. The home tile is the body's home position (`navigation.home_position`, written at placement or spawn, milestone 1 item 4 slice 0; when slice 0 lands; until then a spawned body only) and never changes. A kind that declares this reason declares a home range other than none; the content check refuses it otherwise. It keeps no territory record.
  - `hunts_by_diet`: the PREDATION appraisal (hungry, the diet can eat the body, and the hunter judges it can overcome it, by the one power judgement of CONFLICT-03); no other trigger.
- **A reason says whom, a way of fighting says how.** A reason makes a perceived body a target; whether the subject then attacks, waits or leaves is its way of fighting and its appraisal (AGENCY-07, CONFLICT-03). A kind with no reason may still strike back; a kind that always flees doesn't attack even a body its reason names.
- **People regard a declared aggressor as hostile.** A people-kind regards a body as an aggressor when THAT body's declared reason names it, so a guard
  still answers an undead sentinel with no faction label.
- **Permission is symmetric (extends CONFLICT-03).** An attack is permitted in both directions whenever either side's declared reason names the other.
- **Whom a body will not eat is declared data** (`food_taboos`): a species defaults to `own_species` and a faction adds its own (the people factions declare `own_faction` and `any_people`). A body in the taboo is never prey, and never wary or threatening for the same reason (the diet gate). There is no people branch: `any_people` is one declared taboo that reads one body fact, filled from the declared `person` trait (2.278). This replaces "a faction does not hunt its own" and "the same species is never a target" (divergence 2.277, owner #1093 7835337051).
- **No declared reason: the kind starts no fight by itself;** what it does when attacked is its declared way of fighting (AGENCY-07). Every non-people kind states the field, as a list that may be empty: an empty list is a visible choice (a plant-eater, the slime), a missing field is a content error. The check refuses a value outside the closed set. (Owner 2026-12-02, #1045 7332882672, E A: the load check requires the field, not a reason in it, for every kind, archetype or not.)
- **One source of hostility for a monster pair (species relations).** For any pair where either side is a non-people kind, the declared reason is the
  only hostility source. One reason comes from an event and not from a declaration: defending one's own side against or as a wild creature (CONFLICT-03's amendment). `species_relations` keeps people-people pairs only; a load-time check refuses an entry naming a non-people kind; the existing
  monster entries are removed in the same change, each listed in the ticket with its current effect.
- **Alternatives not taken:** the reason as a drive weight (a band, not a vocabulary); derive it from a trait name (a name check, decision 46);
  keep the invader verdict for monsters (a label decides); defence and appraisal only for people (the largest unmeasured behaviour change); coexisting species relations (two sources for one fact).
- **Disposition:** Accepted by the owner on 2026-11-19 (#715 6985558474), the recommended option on all eight questions. Not implemented yet: until the code step of TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS lands, monsters keep faction hostility (divergence 2.107, INTERIM). Currency read 2026-12-01 (rpg-designer): the home tile is `home_position`, the power judgement is the one of CONFLICT-03, and the way-of-fighting sentence is added. Owner 2026-12-02 (#1045 7332882672): dragonkin guards a place, with home range small; a kind may declare an empty reason list (the field is required, a reason in it is not).

---

## Inherited / Applied Foundational Rules

### Conflict/combat decisions must respect subject-local perception/knowledge, never an omniscient shortcut (originally drafted as CONFLICT-02)

> Assessing how dangerous an opponent is (estimation) and deciding whether that danger is worth
> heeding (consideration/risk tolerance) are two separate causal stages, and neither may be
> satisfied by reading another entity's hidden, unperceived state directly — both must route
> through the same subject-local Perception/Knowledge layer.

**Disposition: INHERITED — reclassified 2026-09-22 per follow-up review, from a Domain Rule
(originally drafted as CONFLICT-02) to this Inherited entry.** The semantic requirement itself
is already fully established by Batch 06: PERC-01/KNOW-01 already state that perception and
belief are bounded, subject-local facts a decision must route through, and AGENCY-01/AGENCY-02
already state that a decision's stages (including estimation-adjacent "wanting"/"choosing")
are causally distinct and never satisfied by omniscient access. The estimation/consideration
framing this entry adds is a restatement of that same boundary in Combat's own vocabulary, not
a new semantic claim — the batch instruction's own §15 (Agency integration) asked this batch to
*verify* the boundary holds for Conflict/Combat specifically, which is exactly what Repository
evidence is for, not grounds for a second Rule stating what Batch 06 already requires.

**Repository evidence: SUPPORTED for both halves, with one confirmed live counter-example to
Batch 06's own CONFLICTING findings — checked directly, not assumed from old evidence.**
**Estimation ≠ consideration**: `docs/mechanics/04_strategic_cognition.md` §13.4 states this
law directly ("a wolf is not bad at sensing that a human is dangerous... it charges anyway. That
is low *consideration*, not poor *estimation*") and cites `EngagementRiskEvaluator`'s own real
separation (`caution = 1.0 - bravery`; the estimate's own accuracy is untouched by bravery;
bravery only changes `risk_score`, which changes the resulting `CombatPosture`) — a concrete
instance of AGENCY-02's own already-established "influence, not determination" claim. **
Perception-gated engagement, confirmed live**: `TacticalDecisionSystem.evaluate_entity_intent()`
(`src/engine/tactical.py`) builds its `hostiles` candidate list by calling
`PerceptionGate.can_perceive(entity, get_entity_signals(n), {"distance": ...})` for every
neighbor *before* that neighbor becomes eligible as a target at all — the comment at the call
site states the law directly: "Perception gate: entity can only engage targets it can detect."
This is a genuine, live, positive counter-example to Batch 06's own two confirmed CONFLICTING
findings (`ResourceOpportunityProvider`, `HarvestScorer`) — not every decision path bypasses
perception; Combat's own live targeting path does not. **What remains INERT/OFF, not
CONFLICTING**: the richer, declared `OpponentPerceptionService`/`CombatLearning` power-
estimation pipeline (true power → apparent power → observer's estimate, §13.2–13.3) is real,
specified in detail, and "most of it already exists, unreachable" — gated behind
`ENABLE_COMBAT_ENGAGEMENT`, default OFF, never run in a real corpus profile. The live targeting
path above uses a simpler, ad hoc capability estimate (`CapabilityEstimateService`, Batch 06
evidence) instead — real and perception-gated for *which* targets are eligible, but not the
richer true/apparent/estimate power pipeline for *how dangerous* each one is judged to be.

**Scenarios:** [CP-S11](../scenarios/capability-progression-batch-07.md#cp-s11) (combat, defeat,
survival), [CP-S12](../scenarios/capability-progression-batch-07.md#cp-s12) (stronger entity
still loses).

### Combat outcomes form a real, differentiated vocabulary; victory ≠ kill and defeat ≠ death

> A combat encounter resolves into one of several distinct outcomes — for example kill,
> defeat (which need not mean death; LIFE-02), mutual survival, rejection, or withdrawal —
> never a binary victory/death pair. (Example list revised 2026-10-01: it no longer names
> specific mechanisms; the former `REBIRTH`/`PERMADEATH` outcomes were retired.)

**Disposition: INHERITED — direct reuse of Batch 05's LIFE-01/LIFE-02, which already fully
established this exact claim ("incapacitated ≠ dead," a real classification process, not one
predetermined outcome). This batch's own contribution is confirming the vocabulary is
*richer* than Batch 05 traced, not restating the claim.**

**Repository evidence: PARTIAL (revised 2026-10-01).** "Victory ≠ kill" is SUPPORTED:
`src/engine/combat.py`'s real `outcome_kind` values are `KILL`/`DEFEAT`/`SURVIVE`/`REJECTED`,
plus a separately-produced `FLED` (`src/engine/movement.py`'s
`combat_escape="EVASIVE_SUCCESS"`), so an encounter can end without anyone dying. "Defeat ≠
death" is permitted, not currently realised, inherited from LIFE-02's own status: terminal
`DEFEAT` is now a recorded, classified death (`death_reason` `DEFEAT`). The former `REBIRTH`/
`PERMADEATH` outcomes were retired as an undeclared resurrection
(`TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION`; see STR-02). **Confirmed MISSING**, checked directly: no surrender,
capture, or forced-displacement-as-a-combat-outcome exists (`src/world/displacement.py` is an
unrelated, calamity-driven World-Evolution mechanism, not a combat outcome — flagged as a
naming near-collision, not a semantic overlap).

**Scenarios:** [CP-S11](../scenarios/capability-progression-batch-07.md#cp-s11).

### Combat produces events; Life/Body owns the resulting bodily consequence

> Combat is a producer of triggering events (an attack, a defeat), never the owner of the
> bodily harm that results — Life/Body owns that consequence regardless of producer.

**Disposition: INHERITED — direct reuse of Batch 05's BODY-07 and Batch 01's OWN-02. The batch
instruction's own §8 states this exact boundary explicitly ("Combat produces causes/events.
Life/Body owns bodily consequences") — restating it as a new Rule would duplicate, not refine,
already-settled content.**

**Repository evidence: SUPPORTED**, reused directly from BODY-07's own evidence.

**Scenarios:** none newly traced; reuses BODY-07's own evidence directly.

### Capability does not guarantee a favorable conflict outcome

> A higher-capability party may still lose an encounter — context, environment, resources, and
> decision quality may all still produce an unfavorable outcome for the nominally stronger
> side.

**Disposition: INHERITED — direct reuse of CAP-01's eligibility framing and Batch 06's
AGENCY-04, restated at Combat's own point of use per `capability-progression.md`'s own
identical entry. No new claim beyond that file's own citation.**

**Repository evidence: SUPPORTED**, reused directly — see `capability-progression.md`'s fuller
evidence for this same inherited entry.

**Scenarios:** [CP-S12](../scenarios/capability-progression-batch-07.md#cp-s12).

---

## Scope / Deferred Boundaries

### Universal conflict-resolution framework

> This family does not build a universal Conflict-resolution framework covering every
> imaginable contest type (competition, chase, coercion, territorial dispute as their own named
> mechanisms) — only Combat and the resource-contention examples CONFLICT-01 already cites are
> checked here, per the batch instruction's own explicit "do not create a universal
> conflict-resolution framework merely to support every imaginable contest" instruction.

**Disposition: SCOPE BOUNDARY.**

---

## Repository Findings (significant, cross-referenced)

- **SUPPORTED — a genuine, positive, live counter-example to Batch 06's own CONFLICTING
  findings.** `TacticalDecisionSystem`'s hostile-candidate gathering routes through
  `PerceptionGate.can_perceive()` before any neighbor becomes target-eligible. See the
  Inherited perception/knowledge entry above (originally drafted as CONFLICT-02). This directly
  satisfies the batch instruction's own §15 requirement to verify current behavior rather than
  assume old findings hold everywhere.
- **INERT/OFF — the richer declared power-estimation pipeline (`combat_engagement` domain)
  never runs in production.** `OpponentPerceptionService`/`CombatLearning`/
  `EngagementRiskEvaluator` are real, detailed, specified in
  `docs/mechanics/04_strategic_cognition.md` §13, and gated behind `ENABLE_COMBAT_ENGAGEMENT`
  (default OFF) — "most of it already exists, unreachable," per that section's own explicit
  admission. No durable storage for `OpponentModel` exists on `EntityState` at all yet.
  Additionally, a live minor fallback risk: the gate call at `tactical.py`'s own call site is
  wrapped in `try/except Exception: pass` — a gate failure fails open (permissive), not closed;
  worth noting as a real, if narrow, robustness gap rather than a semantic violation.
  **Superseded note (2026-09-24):** `ENABLE_COMBAT_ENGAGEMENT` flipped to default ON via
  `TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER` (PR #190, `1e075b807`), predating this file's
  own `last_verified` date above — the INERT/OFF characterization no longer reflects live state.
  This Repository Finding is a point-in-time snapshot, not continuously re-verified; the
  Semantic Control Plane's ongoing M3 triage stream
  (`TCK-20260924-M3-TERRITORY-COMBAT-FINDING-TRIAGE`) is the current source of truth for
  `combat_engagement`'s realization status.
- **MISSING — no surrender, capture, or forced-displacement combat outcome exists.** See the
  inherited combat-outcome-vocabulary entry above.
- **MISSING — no non-combat Conflict superclass or contest-resolution mechanism is named as
  such.** Resource contention resolves through Batch 03/05's own RES-*/ECOL-04 mechanisms, not
  a dedicated "Conflict" abstraction — consistent with the Scope Boundary above, not a gap this
  family needed to fill.

  **Correction 2026-12-14 (TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING):** this is out of date. #190 (TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER) built §13 and turned `ENABLE_COMBAT_ENGAGEMENT` on by default; `OpponentModel` storage is `cognition.memory.combat.opponent_stats`. STRAT-273 is verified. Only §13.7's learning half is missing (STRAT-373).

## Cross-domain links recorded here

- CONFLICT-01 → Resource (RES-*, Batch 03), Ecology/Population (ECOL-04, Batch 05)
- CONFLICT-03 → Agency/Decision (AGENCY-01/02, Batch 06: intent lives in the decision layer;
  AGENCY-07's 2026-11-22 amendments "when to fight back" and "a first strike when it judges it can win" state when the symmetric permission is used),
  Organizations / factions (`organizations.md`; the faction catalog's hostility law)
- CONFLICT-04 → Agency/Decision (AGENCY-01/02/07, Batch 06: a step is a chosen action; flight
  is the decided way out), Movement/Navigation (MOV-07: orthogonal adjacency), Survival
  (SURV-07: a present threat outranks a need, and its 2026-12-24 amendment on an approaching
  enemy); AGENCY-07's 2026-11-22 amendment "flight holds
  once decided"
- Inherited perception/knowledge entry (formerly CONFLICT-02) → Perception (PERC-01, KNOW-01,
  Batch 06), Agency/Decision (AGENCY-01/02, Batch 06), Capability/Progression
  (`capability-progression.md`, the same ad hoc `CapabilityEstimateService` finding)
- Inherited combat-outcome entry → Life/Body (LIFE-01/02, Batch 05)
- Inherited bodily-consequence entry → Life/Body (BODY-07, Batch 05), State Ownership (OWN-02,
  Batch 01)

## Open questions carried forward

1. Whether the declared `combat_engagement` domain (§13 of `04_strategic_cognition.md`) should
   be turned on (`ENABLE_COMBAT_ENGAGEMENT`) is a rollout decision, not a semantic one — not
   decided here.
2. Whether the `try/except Exception: pass` permissive fallback around the live perception-gate
   call in `tactical.py` should instead fail closed is a real, small implementation question —
   flagged, not decided.
3. Whether surrender/capture/forced-displacement should become real combat outcomes is flagged
   for a future batch or ticket, not decided here.
4. Whether a dedicated non-combat Conflict-resolution mechanism (beyond resource contention)
   should ever be built is flagged, not decided — CONFLICT-01's own evidence shows the boundary
   is real without one.
