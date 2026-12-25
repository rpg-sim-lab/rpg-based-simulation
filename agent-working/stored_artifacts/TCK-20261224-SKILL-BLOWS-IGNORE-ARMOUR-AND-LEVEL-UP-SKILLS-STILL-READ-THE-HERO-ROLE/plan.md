---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
artifact_type: plan
tags: [combat, progression]
---

# Plan: PR A (scope items 1-3); PR B (item 4) after it merges

## Steps
1. `calculate_damage` gets an optional `base_atk` (default: the attacker's `atk`). The formula stays in that one function.
2. `resolve_skill_usage` takes `_get_tactical_multipliers` and calls `calculate_damage(..., base_atk=<scaled skill number>)`, as a plain blow does. The multipliers come with the rule: a flanking skill blow gets the flank bonus.
3. Splash: the same function with `base_atk = atk // 2` (defence only, as the primary target has). Reason: otherwise armour protects from a direct hit and not from splash; atk 18 against defence 10 would give direct 8, splash 9. ch02 section 6 gets "reduced by defence like any blow". No run reaches it today.
4. `core/skills.py`: `active_skill(skill_id)` returns the definition only for an ACTIVE skill. In `evaluate_entity_intent` one name changes (`SKILL_REGISTRY.get` to `active_skill`); no line or branch is added, so its ceilings hold.
5. `judge_power`: not changed; the ticket records why: it would read skills of another body, which the observer cannot know; counting only one's own makes the two sides unequal; the band cuts are set on the current number; the scored brain is editing this file. Cost: a skill user underrates itself.
6. ch02: section 1 or 6 says a skill blow is mitigated by the same formula and modifiers; attribute contract unchanged unless the Power Strike formula changes.
7. Tests: unit (armoured < unarmoured skill blow; equals `calculate_damage`; passive-only body attacks plainly; splash reduced) and one kernel scenario.

## Power Strike: text against formula (rpg-designer to rule)
| attacker | against | plain | today, skill | formula kept, mitigated | 150% of atk, mitigated |
|---|---|---|---|---|---|
| compiled hero defaults: atk 10, strength 5 | def 0 | 9 | 16 | 15 | 14 |
| same | def 4 | 5 | 16 | 10 | 9 |
| guard numbers: atk 12, strength 10 | def 0 | 11 | 24 | 23 | 17 |
| same | def 4 | 6 | 24 | 17 | 12 |
| same | def 5 (orc brute) | 6 | 24 | 16 | 11 |

Proposal: PR A keeps the formula (one behaviour: mitigation). I recommend the text's 150% of atk as the rule afterwards, because atk already holds strength; if the designer wants it now it is one line plus ch02. Arithmetic, not a run.

## How much weaker
Against defence 0: 1 point. Against defence 4-5: about 30-38% less per skill blow, still 1.7-2.8 times a plain blow. Fewer wounds from the 25% rule. World effect today is near zero (1 skill decision in about 100); it matters for PR B.

## Kernel scenario (default flags)
Two kinds of attacker holding power_strike (a human hero and an orc brute), each against a village_worker (def 0) and a frontier_guard (def 4), each pair walled into its own two-tile pocket so the blows land. Report every body's final health.
Controls: the same scene with no skill learned (plain blows), and an attacker knowing only swift_reflexes (its health results equal the plain ones). Asserts: the armoured target loses less per skill blow than the unarmoured; a skill blow still beats a plain one.

## Out of scope
Item 4 and the name-switch allowlist entry (PR B); choosing among skills; the skill formula for magic.

## Design-fit
No durable record or field, no new shared mechanism, no cross-domain seam.
