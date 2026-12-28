---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER
artifact_type: investigation
date: 2026-12-26
tags: [combat, cognition]
---

# Investigation

Read in the source at `19770e06f`; nothing was run.

- Ruling: rpg-designer, 2026-12-26, under AGENCY-07 "standing for another" (owner, #1093 7990181556).
- Two places refuse a tie: `hostility.relation` (`SIDE_ATTACKER` asks `can_overcome`) and `decision/strike_candidates.may_start_on` (a body that could eat me). The goal layer, the tactical lists and the brain all read one of the two.
- `attacked_my_side` asks that one of the pair is a wild creature, so it cannot carry the `may_start_on` exception ("struck my side, not wild"). The wild-free part is split out as `struck_my_side`.
- Permission (`attack_allowed`) is unchanged: between people it comes from the factions, so the exception widens nothing the law refuses.
- Current content: every people faction holds `any_people`, so a person that can eat a person exists only in a faction with no culture taboo (`undead_remnants`, `neutral`, `spirit_court`).
- The help value was read by the report walk only when this was written. Since the sister ticket (own side as the only reason) the engage motive reads it, and since this one a tie asks that it is above 0.
- `danger_reports._can_win` still asks `can_overcome`: a report about an attacker the holder only ties is still weighted by `cannot_win_factor`. The ruling names two places, so it is unchanged.
- Own company raises the own band (PR #1405, in the base since the merge of main); there is no held wait action.
