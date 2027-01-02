"""TCK-20261229-WORK-COSTS-STAMINA: heavy harvest and the paid shift take the row's stamina a tick, and none comes back while they run. Real kernel, default flags."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.actions import action_row
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import TaskComponent
from tests.helpers.scenario import run_scenario
from tests.helpers.swing import one_tick_swings
from tests.mechanic_scenarios import (
    test_a_shift_stopped_halfway_pays_its_part as shift,
)
from tests.mechanic_scenarios import (
    test_an_exhausted_hungry_body_eats_between_its_shifts as meals,
)
from tests.mechanic_scenarios import test_gathering_takes_the_rows_ticks as gather
from tests.mechanic_scenarios.test_a_body_at_work_through_the_kernel import (
    _kernel,
    _wood,
)
from tests.mechanic_scenarios.test_the_game_follows_a_changed_action_row import _use


def _tired(state, current: float):
    body = state.entities[1]
    return replace(state, entities={**state.entities, 1: replace(body, stamina=replace(body.stamina, current=current))})


def _shift_end(species: str) -> tuple:
    """(stamina, coin, ticks) of a body that starts a shift with a full pool and works it to the end."""
    kernel = shift._kernel(shift._state(species))
    try:
        record = shift._started(kernel)
        length = record.until_tick - record.since_tick + 1
        for _ in range(length + 5):
            kernel.tick_once()
            if kernel.state.entities[1].action is None:
                break
        body = kernel.state.entities[1]
        return body.stamina.current, body.inventory.gold, length
    finally:
        kernel.shutdown()


def _harvest_end(kind: str) -> tuple:
    """(stamina, ticks of the run) of a body at half its pool when its wood is in the bag."""
    kernel = _kernel(_tired(gather._scene(kind), 50.0))
    try:
        for n in range(1, gather.TICKS + 5):
            kernel.tick_once()
            if _wood(kernel.state):
                return kernel.state.entities[1].stamina.current, n
        raise AssertionError("nothing came in")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", shift.KINDS)
def test_a_full_shift_costs_its_price_for_every_tick_and_pays_the_wage(species):
    stamina, gold, length = _shift_end(species)
    price = action_row("paid_shift").stamina_per_tick

    assert price > 0
    assert stamina == pytest.approx(100.0 - price * length)
    assert gold > 0


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_heavy_harvest_costs_its_price_for_every_tick_and_brings_the_goods(kind):
    stamina, ticks = _harvest_end(kind)
    price = action_row("harvest_heavy").stamina_per_tick

    assert price > 0
    assert stamina == pytest.approx(50.0 - price * ticks)


@pytest.mark.parametrize("species", shift.KINDS)
def test_the_same_body_left_idle_has_its_stamina_back(species):
    idle = shift._state(species)  # the full body that works the shift above
    body = replace(idle.entities[1], task=TaskComponent())
    run = run_scenario(replace(idle, entities={1: body}), ticks=action_row("paid_shift").ticks, seed=1, observe=lambda state: state.entities[1].stamina.current)

    assert run.observed == pytest.approx(100.0)


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_body_short_of_a_full_bar_that_gathers_a_light_thing_gets_stamina_back(kind):
    state = _tired(gather._scene(kind), 50.0)  # the bar of this body is at 40 and stands while it gathers
    node = replace(state.resource_nodes[gather.NODE_ID], kind="herb_patch")
    kernel = _kernel(replace(state, resource_nodes={gather.NODE_ID: node}))
    try:
        for _ in range(gather.TICKS - 1):
            kernel.tick_once()
        body = kernel.state.entities[1]
        assert body.action is not None and body.action.action == "harvest_light"
        assert body.combat.readiness == gather.BAR
        assert body.stamina.current >= 50.0 + gather.TICKS
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", shift.KINDS)
def test_the_price_of_the_changed_row_is_the_price_paid(monkeypatch, tmp_path, species):
    _use(monkeypatch, tmp_path, changed={"paid_shift": {"stamina_per_tick": 0.4}})

    stamina, gold, length = _shift_end(species)

    assert stamina == pytest.approx(100.0 - 0.4 * length)
    assert gold > 0


UNDISTURBED = 5


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_hard_hit_stops_the_work_and_only_the_ticks_done_are_paid(kind):
    def end(foe_atk: int) -> tuple:
        scene = _tired(gather._scene(kind, foe_atk=foe_atk, working=True), 50.0)  # a short pool, so a return shows
        kernel = _kernel(replace(scene, entities={1: scene.entities[1]}))
        try:
            for _ in range(UNDISTURBED):
                kernel.tick_once()
            kernel._state = replace(kernel.state, entities={**kernel.state.entities, 2: scene.entities[2]})  # the foe comes in the middle of the work
            for ticks in range(UNDISTURBED + 1, UNDISTURBED + 4):  # read on the tick the blow lands, as the gathering scene of the same staging does: a tick later the hit body has chosen again
                kernel.tick_once()
                body = kernel.state.entities[1]
                if body.combat.hp < 100:
                    hit = body.action, 50.0 - body.stamina.current, ticks
                    kernel._state = replace(kernel.state, entities={1: replace(body, task=TaskComponent())}, resource_nodes={})  # the foe and the wood are gone
                    for _ in range(40):
                        kernel.tick_once()
                    return (*hit, 50.0 - kernel.state.entities[1].stamina.current)
            raise AssertionError("no blow landed")
        finally:
            kernel.shutdown()

    with one_tick_swings():  # with a real swing the gatherer sees the blow coming and leaves before it lands
        (hit_action, hit_paid, hit_ticks, paid_later), (left_action, left_paid, left_ticks, _) = end(40), end(2)
    price = action_row("harvest_heavy").stamina_per_tick

    assert left_action is not None and left_paid == pytest.approx(left_ticks * price)  # control
    assert hit_action is None and hit_paid == pytest.approx((hit_ticks - 1) * price), ("only the ticks done before the stop", hit_action, hit_paid, hit_ticks)
    assert hit_paid > 0
    assert paid_later < hit_paid, ("and it comes back afterwards", hit_paid, paid_later)


@pytest.mark.parametrize("species", shift.KINDS)
def test_from_a_fight_to_a_shift_the_stamina_comes_back_after_the_work(species):
    state = _tired(shift._state(species), 70.0)
    body = state.entities[1]
    state = replace(state, entities={1: replace(body, combat=replace(body.combat, readiness=40.0))})  # the bar a blow has left
    kernel = shift._kernel(state)
    try:
        record = shift._started(kernel)
        while kernel.state.entities[1].action is not None:
            kernel.tick_once()
        done = kernel.state.entities[1].stamina.current
        assert done == pytest.approx(70.0 - action_row("paid_shift").stamina_per_tick * (record.until_tick - record.since_tick + 1))
        seen = []
        for _ in range(60):
            kernel.tick_once()
            seen.append(kernel.state.entities[1].stamina.current)
        assert max(seen) >= done + 8.0, seen
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", shift.KINDS)
def test_a_body_tired_by_a_real_fight_works_when_it_has_its_breath_back(species):
    state = shift._state(species)
    worker = replace(state.entities[1], task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 2}))
    worker = replace(worker, combat=replace(worker.combat, hp=100000, max_hp=100000))
    foe = (V2EntityBuilder(2).kind("goblin").location(5.0, 7.0).identity(faction=Faction.MONSTER_HORDE)
           .combat(hp=100000, max_hp=100000, atk=5, readiness=100.0, attack_range=1).lifecycle(active=True).build())
    foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    kernel = shift._kernel(replace(state, entities={1: worker, 2: foe}, next_entity_id=3))
    price = action_row("paid_shift").stamina_per_tick * action_row("paid_shift").ticks
    try:
        for _ in range(1500):  # until the fight has left it less than a shift's price; how soon differs between kinds
            kernel.tick_once()
            if kernel.state.entities[1].stamina.current < price:
                break
        tired = kernel.state.entities[1]
        assert tired.stamina.current < price, ("the fight took its breath", tired.stamina.current, tired.combat.readiness, kernel.state.entities[2].combat.hp)
        kernel._state = replace(kernel.state, entities={1: replace(tired, action=None, navigation=state.entities[1].navigation)})  # the foe is gone, the body at the inn
        for _ in range(100):
            body = kernel.state.entities[1]
            if body.action is not None and body.action.action == "paid_shift":
                break
            asks = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": shift.INN})
            kernel._state = replace(kernel.state, entities={1: replace(body, task=asks)})
            kernel.tick_once()
        body = kernel.state.entities[1]
        assert body.action is not None and body.action.action == "paid_shift", (body.stamina.current, body.combat.readiness)
        assert body.stamina.current >= price - action_row("paid_shift").stamina_per_tick - 1e-9
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", ["human", "goblin"])
def test_a_poor_hungry_body_that_cannot_pay_a_shift_rests_works_and_eats(species):
    def run(stamina: float) -> tuple:
        world = meals._world(species, inn=True)
        body = world.entities[1]
        body = replace(body, task=TaskComponent(), biological=replace(body.biological, sleep_debt=0.0),
                       stamina=replace(body.stamina, current=stamina))
        scene = run_scenario(replace(world, entities={1: body}), ticks=meals.TICKS, seed=1, observe=meals._row, trace=meals._row)
        return scene.trace

    tired, rested = run(5.0), run(100.0)

    assert meals._shifts(tired) and meals._shifts(rested), (tired[-1], rested[-1])
    assert meals._shifts(tired)[0] > meals._shifts(rested)[0], "it rests before it works"
    assert meals._meals(tired), tired[-1]
    assert tired[-1][8] and tired[-1][5] > 0, f"it died: {tired[-1]}"
