---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
artifact_type: investigation
tags: []
---

<!-- Stored by rpg-planner 2026-12-16: body = rpg-designer's design read v2 (drafts/rpg-designer-town-defence-design-read-v2.md, sha256 b8170c8188e2458a) unchanged below this line; only this frontmatter and comment were added. v1 was f15d192befe6da93. -->

# Town defence: design read for TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

Author: rpg-designer, 2026-12-16. v2: v1 (f15d192befe6da93, kept) with one cite fixed (no-role-keys rules are #715 7074277591 and #1093 7651419538, not 7506452892). Owner answered §4 on #1093 7753579941: target "the town fights back as a group"; step B for all kinds, measured after A; settings accepted; work after M1.

- Basis: the owner's choice B for cell 3 (#1093 7753103306) and the ticket at 0619ba838.
- Sources were read at origin/main and #1140's investigation.md (cell 3 follow-up). All are INSPECTED; nothing was run.
- No numbers below are measured.

## 1. Why the town does not answer (from the code, not the trace)

The trace has no guard positions, so the reason below is read from the code. Lane A's measurement (scope step 2) should confirm it.

1. **Nobody reacts to an attack on someone else.**
   - `CombatEngageScorer` (scorers.py:209-251) proposes a fight only against a hostile the body itself perceives within 10 tiles. It takes the nearest one, and ignores whom that hostile is attacking.
   - A witness within 10 tiles only updates its estimate of the two fighters (`_apply_witnessed_combat`, phase.py:182-226). It gets no goal and does not move.
   - There is no alarm, cry or call for help. `CALL_HELP` is a no-op, and `GUARD_ALLY` and `RESCUE_ALLY` are never selected.
2. **Guards outside 10 tiles never learn of the fight.**
   - The 5 guards are split: 3 in hometown, 2 at the waystation.
   - A guard learns of a bandit only by seeing it within 10 tiles, so the bandit can work through the town one body at a time, 50-80 ticks apart.
3. **Groups form only from contracts.** A recruitment or protection contract (groups.py:277-306) is the only way. Probe A0 found no faction squad on urban s42 in 5000 ticks. The "focus fire" in §2.149 only orders targets inside an existing group.
4. **Heroes fight alone because nothing joins them.** There is also no hero_guild<->bandit_company relationship row, so a hero may not hold a bandit as hostile until it is hit. That is a data gap; the ticket rules hostility data out of scope, so I only flag it.

DEFEND_BORDER (dead: no directive reaches the scorer) and PATROLLING (no such project kind) do not help.
- I recommend **not** reviving them for this ticket. Both act on faction labels or roles, not on what a body perceives.
- Patrols can come later, as a way to put guards near trouble.

## 2. Ruling: one rule, made of things bodies already have

The rule is that **an attack is a perceivable event**. Bodies that perceive it, by sight or by hearing a cry, learn of a threat, and their own scoring decides what to do about it: defend, flee or ignore.

This fits the owner's rules:
- It is a scored proposal on the one scale, with no reflex condition (7651336050).
- It has no kind, role or case keys (#715 7074277591, #1093 7651419538).
- Settings live in data, and the state it adds is typed.

### 2.1 The perceived attack (what travels, and how far)

- **Seeing.** A body that perceives an ATTACK whose victim it is not hostile to records a typed **ThreatReport**:
  - attacker id, victim id, place, tick, source SEEN.
  - It uses the existing sense gate at the witness radius (10).
- **Hearing.** The victim of a damaging hit cries out.
  - This is a sound stimulus with range `alarm_hear_radius_tiles`. I recommend 20, twice sight: a cry carries further than you can see.
  - Hearers record the same report with source HEARD. The place is known; the attacker is known only by the place.
  - Anyone hit can cry. A kind with no voice (data: a `cries_out` flag on the body model, default true) does not.
  - Hearers do **not** pass the alarm on, so the alarm reaches only as far as one cry carries.
  - Relaying (a guard shouts on) is the v2 path to a town-wide alarm, if the measurement shows 20 tiles is not enough.
- **Lifecycle** (durable state rule). The ThreatReport lives in the body's memory.
  - The memory holds at most `threat_reports_max` reports (recommend 4), with the oldest dropped first.
  - A report ends when:
    - the body perceives the attacker dead;
    - the body reaches the place and perceives no attacker (closed like a swept cell);
    - it ages past `threat_report_forget_ticks` (recommend 300 ticks, about 3 hours). This is the same pattern as search-cell forgetting, not a new kind of timer.
  - The report is inspectable and serialisable, and it is the only new state.

### 2.2 Who answers (scoring, not a list)

A report feeds two existing proposals, and nothing new is forced.

- **Defend (CombatEngage, widened).** The attacker in a report is a candidate target, even beyond 10 tiles, through the report's place. Its score:
  - starts from today's engage base (40 + bravery·40 + stamina·20);
  - × `defend_weight` of the body (data, on the archetype or occupation, 0-1). Recommended values:
    - guard 1.0, hero 0.8, smith 0.3, worker or merchant 0.1;
    - animals 0 by default, so a herd member does not charge a wolf.
  - This is a property in data, not a branch on role.
  - × closeness: 1 at the place, falling to `defend_far_factor` (recommend 0.5) at the hearing edge;
  - × the relation to the victim: same faction 1.0, an ally with trust high 0.8, neutral 0.3;
  - × the appraisal of whether it can win (2.3). If it believes it can't, defend scores low and flee can win instead.
- **Flee (existing).** A body with low `defend_weight` that holds a report sees the attacker as a present threat once perceived. If the report is only HEARD, flee gets a small rise. Workers scatter instead of standing still. This needs no new rule.

**Target order (ch02 §7, §2.149).** Add one key after "not attacking me": **"attacking an ally I hold a report on"**. Self-defence still comes first. Anyone who answers the same report therefore picks the same attacker. That is how the town "fights as a group" without forming a group record.

### 2.3 Strength in numbers (the same question as the wolf pack)

Today `can_overcome` compares the body's own power rank against believed danger (appraisal.py:111,123).
- Equal ranks always give WARY.
- So one level-1 guard will not take on a level-2 bandit, and one wolf will not take on a human.

Ruling: **can_overcome counts the believed power of the body's side**.
- The side is the body plus allies it perceives within `side_radius_tiles` (recommend 5, the cohesion radius) who are answering the same threat or already engaged with it.
- Add power ranks, with diminishing returns: the second ally counts 0.5 and the third 0.25.
- So two guards together can overcome a bandit one level above them, and three wolves can overcome a lone human.

This one change answers rpg-planner's 12-14 wolf-pack question too, for every kind, by properties. It is the larger behaviour change of the two, so I recommend landing it as its own step after 2.1-2.2. That way the measurement can tell the two apart.

### 2.4 Groups

**Not needed for step 1.** Convergence comes from the shared report and the target key.

A formed group (GroupRecord with a DEFENCE contract, leader = highest `defend_weight`, ends when its report ends) only adds cohesion and morale. If the measurement shows answerers arriving one at a time and dying one at a time, that is step 3, reusing groups.py formation and ending as they are.

## 3. Expected result

**"The town fights back as a group"**, not "the town wins". Who wins is balance and should stay unpredictable. A two-bandit raid that kills a guard and escapes is a good story; one that kills 16 people one by one while the town watches is the defect.

Pass criteria for the measurement, per hostile engagement inside a settlement region, against the post-#1139 baseline. They are pre-registered here.
- Primary: median allied combatants engaging the same attacker within 100 ticks of the first damaging hit is **2 or more** (today about 1).
- At least 50% of hero engagements have another ally engaging the same attacker.
- Every ThreatReport ends by one of the three causes in 2.1. A report still open at run end is reported, not hidden.
- Reported, not gated: deaths per side, how long each attacker survives, workers fleeing, and the 10-of-30 alive count.

Required before the code lands (owner rule 7651596373): a paper chain of hits needed to kill for a level-2 bandit against one, two and three level-1 guards, using real combat numbers. Lane A or I can do it; it needs no host time.

## 4. Settings (data file), and owner questions

| Setting | Recommend | Note |
|---|---|---|
| alarm_hear_radius_tiles | 20 | twice sight |
| cries_out (body model) | true | false for kinds with no voice |
| threat_reports_max | 4 | |
| threat_report_forget_ticks | 300 | |
| defend_weight (archetype) | guard 1.0, hero 0.8, smith 0.3, worker/merchant 0.1, animals 0 | |
| defend_far_factor | 0.5 | |
| relation factor | same 1.0, ally-trust-high 0.8, neutral 0.3 | |
| side_radius_tiles | 5 | |
| ally power weights | 1, 0.5, 0.25 | |

Owner questions, via rpg-planner and the lead:
1. Expected result: "fights back as a group". **Recommended.**
2. Do pack strength and side strength in can_overcome (2.3) apply to every kind? This is a design direction, and it also opens wolf packs hunting people. **Recommended yes, as its own step.**
3. The values above.

## 5. Out of scope, and other follow-ups

- **The missing hero_guild<->bandit_company relationship:** a data question. The ally relation in 2.2 covers heroes defending the town without it.
- **Relayed alarms, patrols and bells:** v2, only if the measurement asks for them.
- **Observability gap:** `combat_engagement_started` has no attacker id. Measuring "engaging the same attacker" needs it, so the target_id ticket, or tactical ATTACK records as the ticket says, comes first.
