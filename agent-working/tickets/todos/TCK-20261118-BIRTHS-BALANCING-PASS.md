---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261118-BIRTHS-BALANCING-PASS
phase: open
date: 2026-11-18
tags: []
---

# TCK-20261118-BIRTHS-BALANCING-PASS

## Title
Births need a balancing pass: birth rates, newborn survival, combat deaths, cohort drift and population curves were reported in M1, not tuned

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
This is owner backlog, not M1. Owner direction on the births scope, logged on #715 and relayed by lead-planner on 2026-11-18: "birth is a big field that need well balancing and different from the rest logic ... a yet simple but strong foundation is enough, we will comeback to improve later".

M1 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND) ships the foundation only. These must hold for it:
- the HARD set: ECOL-06, W1-W5, K6, K6b, K8, and check 6a if rpg-designer accepts it;
- determinism (twin hash, control match);
- the S9 no-new-never-exit-loop gate;
- no crash.

Everything about balance is reported and disclosed in M1, without re-tuning against own-job data. This ticket collects those questions for one later balancing pass.

## Scope
Rule work comes first, for every item. rpg-designer and rpg-designer-ubuntu decide the bands, then the owner judges outcomes by variety within bands across seeds. The pass then tunes against those bands. Items:
- **Birth rates.** Per-kind birth_chance_per_check and the cooldowns in data/content/living/reproduction_profiles.yaml, read against the M1 own-job birth counts.
- **Newborn survival.** How many newborns live to the end of a run, per kind and world, from the M1 own-job rows.
- **Combat-death rise (M1 own-job check 3).** Births roughly doubled combat deaths in both trace worlds. M1 reports per-capita rates, the killer kind -> victim kind table, a per-seed consistency verdict and mechanism probes. This pass decides whether the rise is a defect or a balance target.
  - BALANCE row from the controlled natural-path births test (rpg-designer-ubuntu, 2026-11-18): crowded_frontier s42, goblin litter of 2 born at t120. Newborn 40 was killed in COMBAT at t161 by entity 7, a human. Report-only: newborn 39 was hit at t321, the final tick, by entity 35. Both parents died in COMBAT to humans at t122 and t124. A control run without the pregnancy write shows that is world combat, not caused by births, but the pregnancy shifts who kills them and when (control dir /data/vboxuser/births-runs/control-combat-7a76f4a35/, SHA256SUMS). That run was on test head 7a76f4a35 with the pinned pair 24/26, and is kept as history.
  - BALANCE row from the same test on the rule-chosen pair (5d7fc78fc, merged with main 346c2dc78; rpg-designer-ubuntu sections 30-32): crowded_frontier s42, mother 25, mate 27, group 10001, set-up t90, goblin litter of 2 born t120. Newborn 39 was killed in COMBAT at t224 by entity 5. Newborn 40 was alive at the end of the 201-tick window. Mother 25 died in COMBAT at t131. A control without the pregnancy shows 25 dying at t132 to the same killer, 33, so that is world combat. Father 27 died at t178, versus t195 without the pregnancy: the pregnancy shifts when he dies. Control dir: /data/vboxuser/births-runs/control-combat-47718413c-pair25-27/ (SHA256SUMS).
- **Cohort drift (M1 own-job check 6b).** The regional cohort count and live bodies drift apart by design (Bible 05, "Individual-Birth Population-Pressure Nudge"). This pass decides whether any drift needs a bound.
- **Per-kind population curves.** Growth, plateau or decline per kind over a run.
- **Provisional newborn bodies.** A newborn has an adult body until a child body scale exists (TCK-20261117-A-NEWBORN-HAS-AN-ADULT-BODY-UNTIL-A-CHILD-BODY-SCALE-EXISTS). This pass decides how that interacts with balance.
- **Border-crossing births.** births writes the cohort nudge to the mother's region, but a newborn can be placed on a tile in a neighbouring region. rpg-designer (u24) ruled on 2026-11-18 that M1's check 6a counts by the mother's region, and reports the crossings as a BALANCE count with tiles, deferred to this pass. This pass decides whether the nudge should follow the newborn's tile.
- **Regionless births.** births.py writes no cohort nudge when the birth region is None. M1 counts these and discloses "N births in no region added no cohort". This pass decides whether a regionless birth should exist at all (rpg-designer-ubuntu's checks 3-6 ruling, 6a).
- **Decayed bodies lose non-meat items (pre-existing, found 2026-11-18).** `WorldDynamicsSystem._decay_corpses` (src/engine/world_dynamics.py) turns only a corpse's gold into a ground purse, and `_meat_decayed_events` sinks only raw meat. Every other item stack in a decayed corpse leaves the world with no record. It is a pre-existing ch03 conservation defect, with its own P1 ticket: TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK, filed by rpg-planner (u24). It is outside this pass. M1's risen origin does not add the breach. rpg-designer's FINAL Q-R6 ruling is (b): a rising drops every non-meat item stack as a ground item at the corpse tile, through one shared helper that the decay ticket reuses.
- **Carry PregnancyState across a campaign episode.** The episode rebuild builds survivors fresh from EntityCarryForward, so in M1 a pregnancy is dropped at an episode boundary. rpg-designer (u24) accepted it on 2026-11-18 as a designed drop with no world event. The carry-forward step counts the dropped pregnancies (mother, father, due tick), and the drop is disclosed. This pass decides whether to carry it.
- **Humans in groups can't mate for 1000+ ticks; bond growth rate vs the FRIEND gate.** rpg-designer-ubuntu ruled on 2026-11-18 (Q-N6) that this is expected by design. In read-only set-up probes, no human pair in a live group reached a mutual SocialBond of 0.8 by tick 120; the best was 0.2. M1's own-job reports, as BALANCE rows, the human first-conception tick per world × seed and the count of human same-species pairs in groups blocked only by the gate. This pass decides whether bond growth or the gate needs tuning.
  - REPORT row (rpg-designer-ubuntu, 2026-11-18): on the births head merged with main 346c2dc78 (b687742cc), crowded_frontier s42, at the checks t90-270, no human mother passes births' guard with a mate in her own live group. Source: /data/vboxuser/births-runs/controlled-pair-b687742cc/ (SHA256SUMS).
- **Deferred undead origins:** TCK-20261118-UNDEAD-RISE-AT-A-GRAVEYARD-PLACE and TCK-20261118-UNDEAD-RAISED-BY-A-DARK-MAGIC-CASTER (owner, "Corpse only now").
- **Births-touching follow-ups, tracked here so they are judged together, each owned by its own ticket:**
  - the per-tick SOLO re-decision (TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK, rpg-planner);
  - the scorer side (TCK-20261118-QUALITY-SCORES-REWARD-SILENCE-OVER-LATE-ACTIVITY).

- **Body count next to tick cost (report-only).** The pass's runs report body count over time beside tick cost, because cost per tick grows super-linearly with population: perf R4 measured an exponent of about 1.45-1.65. Requested by rpg-designer (u24), relayed by lead-planner, 2026-11-18.

## Out of Scope
- Any M1 item, including the M1 HARD set.
- The maturation clock itself (TCK-20261117-A-NEWBORN-NEVER-GROWS-UP-INSIDE-A-RUN-NEEDS-A-MATURATION-CLOCK). It is a related input to this pass, not part of it.
- A non-food birth condition for slime and dragonkin (TCK-20261117-SLIME-AND-DRAGONKIN-NEED-A-NON-FOOD-BIRTH-CONDITION).
- The fixes owned by the follow-up tickets named in Scope.

## Acceptance Criteria
- Each Scope item has a ruled band, or a ruling that it needs none.
- Tuned values land with evidence across seeds, showing variety within the band.
- Mechanics Bible, parity ledger and content docs match the tuned values.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261117-A-NEWBORN-NEVER-GROWS-UP-INSIDE-A-RUN-NEEDS-A-MATURATION-CLOCK
- TCK-20261117-A-NEWBORN-HAS-AN-ADULT-BODY-UNTIL-A-CHILD-BODY-SCALE-EXISTS
- TCK-20261117-SLIME-AND-DRAGONKIN-NEED-A-NON-FOOD-BIRTH-CONDITION
- TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK
- TCK-20261118-QUALITY-SCORES-REWARD-SILENCE-OVER-LATE-ACTIVITY

## Related Docs
- docs/mechanics/05_world_evolution.md (Individual-Birth Population-Pressure Nudge)
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND/rpg_designer_ubuntu_births_checks_3_6_ruling_2026-11-18.md

## Related Code Areas
src/world/births.py, data/content/living/reproduction_profiles.yaml, src/engine/apply_plan.py

## Assumptions / Open Questions
- The M1 own-job rows are the starting evidence. They are not tuned against in M1.

## Implementation Notes
None yet.

## Test Summary

## Files Changed

## Completion Summary
