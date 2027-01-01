---
status: active
layer: world
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261201-A-BODYS-DEFAULT-HEIR-CAN-BE-AN-ENEMY-THAT-STRUCK-IT
date: 2027-01-01
tags: [lifecycle]
---

# Test plan

Real kernel, `tests/mechanic_scenarios/test_bad_terms_with_the_dead_bar_an_heir.py`, each scene for two kinds:

| Scene | Passes when | Control, one difference |
|---|---|---|
| a body dies; its striker (feeling below 0) has the higher score, a friend (above 0) the lower | the friend has the coin and the goods, the striker nothing | the striker's feeling is above 0: it inherits |
| the same and only the striker lives | no heir; coin and goods are with the body, each counted once over all holders | the same control |

Unit, `tests/unit/progression/test_heir_on_good_terms.py`:
- feeling just below, exactly at and just above the limit;
- the limit is read from data: another value gives another answer;
- a barred creature gets no feud and no dying wish;
- a named heir below the limit: the next on good terms inherits, and with none the goods stay; a named heir without a card, or with a card without a feeling, inherits as before;
- a value outside -1 to 1 is refused at load.

Old tests: `tests/mechanic_scenarios/test_succession_heir_selection_value_differential.py` gives its loser -0.5 and stays green; correct its docstring where it quotes the old formula. Another old test changes only if it asserts that a hostile creature inherits; name divergence 2.359 then.

Run: tests/unit/progression, tests/unit/content, tests/unit/resource, tests/unit/social, tests/static, tests/integration/campaigns, the mechanic scenarios with heir, succession, estate, corpse, old_age or death in their name, tests/unit/tools.
Pins: one may move only where a hostile creature inherited. Show that death as the first differing tick before anything is re-recorded.
