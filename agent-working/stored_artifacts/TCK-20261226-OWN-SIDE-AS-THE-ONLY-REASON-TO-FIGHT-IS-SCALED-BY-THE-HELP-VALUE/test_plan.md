---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE
artifact_type: test_plan
date: 2026-12-29
tags: [combat, cognition]
---

# Test plan

**New scenes**, `tests/mechanic_scenarios/test_a_body_stands_for_its_side_as_strongly_as_its_kind_helps.py`, `run_with_control`, real kernel, default flags, midday, on the staging of `test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py` (holder out of reach, in sight, not hungry, stronger than the attacker, one report naming the attacker). The control switches the rule off by making `side_is_only_reason` answer False where it is read. Each asserts who the holder struck.

| holder | help value | treatment | control (rule off) |
|---|---|---|---|
| a cave spider for a spider | 0.0 | never strikes | strikes |
| a village worker for a neighbour, against a wolf | 0.1 | never strikes | strikes |
| a frontier guard for a neighbour, against a wolf | its real value | strikes | strikes |
| a wolf for its packmate, against a person | its real value | whatever it does, written down, not tuned | strikes |
| the cave spider, itself struck by that attacker | 0.0 | strikes back | strikes back |

The setup check of every row asserts the archetype id, `can_overcome`, that the attacker is alive and reachable, and that `side_is_only_reason` is what the row says.

**Unit rows**
- `side_is_only_reason`: True for the plain case; False with no report, when the other hit the holder, when it is prey, when a faction enemy (both bodies people), when not perceived. Same answer for a stronger, equal and weaker holder.
- `answer_weight`: archetype value; a child's is times the answer factor; no archetype is 0; the report factor is unchanged to the last bit.
- `engage_motive_against`: scaled and unscaled; a child counts its stage once.
- The goal: a scaled side attacker near and an unscaled target farther: the farther is chosen, at its full score. Control at help value 1.0: the nearer. Motive 0: no candidate. Two equal motives: the nearest, score as before.
- The bid: the chosen side attacker's motive is scaled; danger share and grudge are not; a hunt's bid is not.

**Changed stagings.** A test body that now needs an archetype gets one in the test (never a default in `src`); list each in the ticket. A test whose meaning would change is not edited: report it.

**Checks.** The new file; every test that names a changed function or `SIDE_ATTACKER`, `attacked_my_side`, `defend_weight`, `CombatEngageScorer`, `engage_motive`; `tests/unit/engine`, `tests/unit/strategic`, `tests/mechanic_scenarios`, `tests/architecture`, `tests/unit/tools`; mypy on every changed file.
