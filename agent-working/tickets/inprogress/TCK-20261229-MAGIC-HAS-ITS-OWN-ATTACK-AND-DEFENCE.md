---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE

## Title
Magic has its own attack and defence

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 22; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807): magic apart from the body, with magic defence from spirit, before the level-up points are merged. Today there is one attack number, so strength and a sword make a fireball stronger. This is also the change that makes strength count for physical blows only (#1093 8170953266).

## Scope
1. Magic attack = 8 + 0.5 per point of intelligence. No strength, no weapon. A magic skill multiplies it.
2. Magic defence = 2 + 0.3 per point of spirit. Armour and vitality do not stop magic.
3. A body picks its blow against the defence that blow meets.
4. An element is a mark on a magic skill's row, without effect for now. The unused sums for "elemental" and "mixed" skills go.
5. A magic blow wears neither the weapon nor the armour.

## Out of Scope
Weakness of a kind against an element; a plain magic blow; staffs; wounds that weaken magic; how strong a mage looks (own ticket); opening intelligence or spirit to points; a first number of its own for a kind, until a kind needs one.

## Acceptance Criteria
- [x] A beginner's fireball does 15 to an ordinary body.
- [x] The same fireball from a body with 50 more strength and a sword does the same damage; against a body in plate armour too.
- [x] A class or breakthrough that gives intelligence or spirit counts too.
- [x] Each point of intelligence and of spirit moves the number as the table says, and a change of the row moves it without code.
- [x] A body with a fireball picks it against an armoured enemy and its physical blow against one with much spirit, when the numbers say so.
- [x] Physical blows and physical skills do exactly the same damage as before.
- [x] Real kernel, default flags, two kinds or more, a final result and a control.
- [x] The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- Builds on TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE.
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE counts magic when a body judges a fight.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
Magic pierces armour from the first day. Only Fireball is magical today, so few fights change.

## Durable state, lifecycle and clocks
None. Both numbers are worked out from saved attributes when a blow is chosen and when it lands.

## Problem
A fireball starts from the one attack number: 16 at strength 5, 40 at strength 55.

## Approach
Two rows in the attribute table, two first numbers in the combat settings, and one question: which attack and which defence does this blow use.

## Revert Path
Revert the PR; no save is touched.

## Implementation Notes
- The two sums stand in `src/engine/blow_numbers.py` (`attack_of`, `defence_against`); `attributes_in_effect` in `src/progression/class_tiers.py` is the one place class and breakthrough gifts are added.
- A blow's sort is the skill row's `category`; `Blow.sort` derives it from the row, `_Strike.sort` carries it to the landing. The landing calls `damage_from` directly, so `calculate_damage` keeps its parameters.
- `SkillScalingService.calculate_skill_damage` is gone with the magical, elemental and hybrid sums; no tuning-literal row stood for them.
- The element check is one cross-file check at load (physical row or unknown name). A missing or wrong number in `blow_settings.yaml` stops the load; a missing file raises, naming it, when the numbers are first asked, as for the progression settings.
- Nothing in `frontend/` or an API schema names the category `elemental`. No page shows skill descriptions from the catalog; Fireball's text already says fire.
- Old notes left alone (not this ticket's to edit): parity ledger `PROG-019`, `PROG-080` and `PROG-081` describe the removed elemental and hybrid sums, `PROG-079` the old magic one (rewritten with the milestone).

Reviews of 2026-12-29 (planner took these in): one old test still expected armour to weaken a fireball; the older attributes page gave other sums for magic attack and defence; the choice of a blow now asks only the defences its ready blows meet. Finished-code design check: fits, with notes for later users (a third sort of blow would count as magic today; an element with resistances needs one factor shared by choice and landing; a poison bite must relax the element check).

## Test Summary
- q1157 (38d01a5f9): "3 failed, 7328 passed, 3 skipped", mypy 0. Two failures were the kernel scene: the later fireballs did 17 instead of 15, because after a long duel the enemy itself counts as the familiar ally that lends a tenth more attack, an older defect (TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS); the scene switches that bonus off. The third was a count, one binding kept beside the new one.
- q1184 (131d64e99, main in): 637 passed, mypy 0.
- 15 for a beginner's fireball; strength and a sword, plate (high defence, leather) and vitality change nothing; each point moves its number; class and breakthrough gifts count and derived stats are as before; a changed row or first number moves the damage without code: `tests/unit/combat/test_magic_attack_and_defence.py`.
- Fireball against armour, physical blow against much spirit, ties: same file.
- Physical damage unchanged (grid) and wear: same file.
- Load refusals: same file.
- Real kernel, human and goblin mage, final result and two controls: `tests/mechanic_scenarios/test_magic_meets_spirit_not_armour_through_the_real_tick.py`.
- PR body lines (Watch / Wrong if, SimQ coverage): the planner's.

Tests changed because they stated the old magic sum or the old signature:
- `tests/unit/core/test_rpg_depth.py`: magical 46 is now (8 + 20 x 0.5) x 2 = 36; the elemental case is removed; physical cases ask `attack_of`.
- `tests/unit/progression/test_attack_and_defence_hold_fractions.py`: magic 13.2 is now 8 + 3 x 0.5 = 9.5.
- `tests/unit/combat/test_blow_choice.py`: Fireball is (8 + 2.5) x 2 = 21 whatever the attack, so the crossing points are attack 12/14 fireball, 15 power strike; a defence per sort.
- `tests/unit/combat/test_skill_blows_take_armour.py`: signatures, and the fireball leaves the test that armour weakens every skill blow (now: every physical one). `tests/unit/engine/test_set_order_follows_no_hash_seed.py`: signatures only.
- `tests/unit/content/test_attribute_uses.py`: the appended copy is now row 8 (7 shipped rows + 1).

## Files Changed
- `src/engine/blow_numbers.py` (new), `src/engine/blow_choice.py`, `src/engine/combat.py`, `src/engine/rpg_depth.py`, `src/engine/domain/skill_actions.py`, `src/progression/class_tiers.py`
- `src/content/blow_settings.py` (new), `src/content/settings_schema.py`, `src/content/repository.py`, `src/content/matrix_settings.py`, `src/content/skills.py`, `src/core/skills.py`, `src/core/derived_stats.py`
- `data/content/combat/blow_settings.yaml` (new), `data/content/progression/attribute_uses.yaml`, `data/content/progression/skills.yaml`
- Docs: Bible 01 and 02, damage formula contract, attribute progression contract, content usage matrix, intentional divergences 2.340
- The tests named above

## Completion Summary
A blow is physical or magical. Magic starts from intelligence and meets spirit; strength, weapons and armour no longer enter it. Physical blows are unchanged.
