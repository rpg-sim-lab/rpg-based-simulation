"""A body decays through the real kernel with default flags, and its coin and items end up on the ground where it lay, once (EXCH-02).

Two scenes. A human and a wolf starve and their bodies decay 100 ticks later; the control is the same two, fed. And a wolf eats at a body that also holds coin and wood, with the
decay tick set before, on and after the meal. All coin and items in the world are counted every tick."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.actions import action_row
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, CorpseState, ItemStack
from src.core.treasury import total_coin
from tests.helpers.scenario import Arm, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("scenario")]

HUMAN, WOLF, BODY, NEVER = 1, 2, 1000051, 5000


def _count(state, *items):
    """(all coin, the quantity of each of `items`) on bodies, on the ground and in inventories."""
    stacks = [s for c in state.corpses.values() for s in c.items] + [s for g in state.ground_items.values() for s in g.stack()] \
        + [s for e in state.entities.values() for s in e.inventory.items]
    return (total_coin(state), *(sum(s.quantity for s in stacks if s.item_id == item) for item in items))


def _ground(state):
    return sorted((g.source_entity_id, g.item_id, g.quantity, g.gold) for g in state.ground_items.values())


def _human_and_wolf():
    def body(entity_id, kind, faction, x):
        entity = V2EntityBuilder(entity_id).kind(kind).properties({"faction_id": faction}).location(x, 5.0).combat(alive=True, hp=40).inventory(gold=7).build()
        return replace(entity, inventory=replace(entity.inventory, items=[ItemStack("wood", 2), ItemStack("iron_ore", 3)]))
    return AuthoritativeState(tick=0, seed=42, entities={HUMAN: body(HUMAN, "human", "town_council", 5.0), WOLF: body(WOLF, "wolf", "wild_beast_pack", 60.0)})


def _starving(state):
    return replace(state, entities={i: replace(e, combat=replace(e.combat, hp=1), biological=replace(e.biological, hunger=100.0)) for i, e in state.entities.items()})


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    assert sorted(state.entities) == [HUMAN, WOLF], "the human and the wolf"
    for body in state.entities.values():
        carried = sorted((s.item_id, s.quantity) for s in body.inventory.items)
        assert body.combat.alive and body.inventory.gold == 7 and carried == [("iron_ore", 3), ("wood", 2)], body.id
        starving = (body.combat.hp == 1, body.biological.hunger == 100.0)
        assert starving == ((True, True) if arm == "treatment" else (False, False)), "starving in the treatment only"
    return True


def test_a_human_and_a_wolf_that_die_leave_everything_they_carried_once_their_bodies_decay():
    run = run_with_control(_human_and_wolf, ticks=165, stage_treatment=_starving, observe=_ground, check_setup=_check_setup,
                           trace=lambda s: (_count(s, "wood", "iron_ore"), {c.original_entity_id for c in s.corpses.values()}))
    assert {HUMAN, WOLF} in [bodies for _goods, bodies in run.treatment.trace], "both must die and leave a body, or this shows nothing"
    assert {goods for goods, _bodies in run.treatment.trace} == {(14, 4, 6)}
    assert not run.treatment.final_state.corpses
    assert run.treatment.observed == [(i, *goods) for i in (HUMAN, WOLF) for goods in (("", 0, 7), ("iron_ore", 3, 0), ("wood", 2, 0))]
    assert run.control.observed == [] and not any(bodies for _goods, bodies in run.control.trace), "nobody dies, nothing is on the ground"


def _meal(decay_tick):
    wolf = V2EntityBuilder(1).kind("wolf").properties({"species_id": "wolf", "faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"}).location(5.0, 5.0).build()
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=85.0))
    body = CorpseState(id=BODY, original_entity_id=51, position=(5.0, 6.0), items=[ItemStack("raw_meat", 3), ItemStack("wood", 2)], decay_tick=decay_tick, gold=7)
    return run_scenario(AuthoritativeState(tick=0, seed=42, entities={1: wolf}, corpses={BODY: body}), ticks=action_row("eat").ticks + 20, observe=_ground,
                        trace=lambda s: (s.tick, _count(s, "wood", "raw_meat")))


@pytest.fixture(scope="module")
def first_meal():
    run = _meal(NEVER)
    assert run.final_state.corpses[BODY].gold == 7 and not run.observed, "control: a body that does not decay keeps its goods"
    return next(tick for tick, (_coin, _wood, meat) in run.trace if meat < 3)


@pytest.mark.parametrize("offset", [-1, 0, 1], ids=["before_the_meal", "on_the_meal_tick", "after_the_meal"])
def test_a_meal_around_the_decay_tick_neither_makes_nor_loses_coin_or_wood(first_meal, offset):
    run = _meal(first_meal + offset)
    assert {goods[:2] for _tick, goods in run.trace} == {(7, 2)}, run.trace
    assert not run.final_state.corpses and [row for row in run.observed if row[1] != "raw_meat"] == [(51, "", 0, 7), (51, "wood", 2, 0)]
    # meat on a decaying carcass never lies on the ground (the MEAT_DECAYED sink takes it); a carcass that goes during the meal stops it, and no meat is given
    assert not [row for row in run.observed if row[1] == "raw_meat"], run.observed
    assert (run.final_state.entities[1].biological.hunger < 85.0) is (offset >= 0), run.final_state.entities[1].biological.hunger
