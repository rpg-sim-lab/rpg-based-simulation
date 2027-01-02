"""TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME: a meal takes the ticks of the ``eat`` row, and lands (and is paid) only after the last one. A hard hit stops a meal at a
carcass with the food left where it was; an inn that closes stops its meal with the coin kept and the reason recorded.

Real kernel, default flags. A guard and a goblin of a compiled world, each alone on calm land, judged by the final state."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

from src.content import actions as content_actions
from src.content.service_rows import inn_meal
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.enums import ReasonCode
from src.core.models.inventory import ItemStack
from src.core.state import CorpseState
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.entities import make_entity
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario
from tests.helpers.staging import at_time, stage

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "crowded_frontier", 42
KINDS = ("guard", "goblin")
WINDOW = 60
HUNGRY = 95.0
CORPSE_ID, FOE_ID = 900_001, 900_002


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(who: str) -> int:
    return min(i for i, e in _compiled().entities.items() if who in (e.identity.occupation, e.kind) and e.combat.alive)


def _alone(who: str, *, hunger: float = HUNGRY, gold: int = 0, extra=None):
    """The body of ``who`` alone on calm land, hungry, its bag empty; ``extra`` adds to the state."""
    body_id = _subject(who)

    def apply(state):
        body = state.entities[body_id]
        body = replace(body, biological=replace(body.biological, hunger=hunger, sleep_debt=0.0), inventory=replace(body.inventory, items=[], gold=gold))
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        state = replace(state, entities={body_id: body}, ground_items={}, corpses={}, regions=calm)
        return state if extra is None else extra(state, body)

    return stage(empty_inventories, at_time(DAWN_WORLD_TIME), apply)


def _with_corpse(state, body):
    corpse = CorpseState(id=CORPSE_ID, original_entity_id=0, position=body.navigation.position, items=[ItemStack("raw_meat", 1)],
                         decay_tick=state.tick + 10_000)
    return replace(state, corpses={CORPSE_ID: corpse})


def _run(who: str, staged, *, ticks: int = WINDOW, until=None, world=None):
    body_id = _subject(who)
    return run_scenario(world or _compiled(), ticks=ticks, seed=SEED, stage=staged, observe=lambda s: s, until=until,
                        trace=lambda s: (s.tick, s.entities[body_id].action, s.entities[body_id].biological.hunger, s.entities[body_id].inventory.gold))


def _meals(run):
    return sorted({(a.since_tick, a.until_tick, a.target.sort) for _, a, _, _ in run.trace if a is not None and a.action == "eat"})


def _meat_left(state) -> int:
    return sum(stack.quantity for stack in state.corpses[CORPSE_ID].items)


@pytest.mark.parametrize("who", KINDS)
def test_a_meal_at_a_carcass_lowers_hunger_only_after_the_last_tick(who):
    run = _run(who, _alone(who, extra=_with_corpse))

    body = run.final_state.entities[_subject(who)]
    since, until, sort = _meals(run)[0]  # a later meal, of what the world gave it since, is not this one
    assert sort is TargetSort.CORPSE
    assert until - since + 1 == content_actions.action_ticks("eat", body.attributes)
    assert all(hunger >= HUNGRY for _, record, hunger, _ in run.trace if record is not None and record.action == "eat" and record.since_tick == since), "nothing is eaten while it lasts"
    assert all(hunger >= HUNGRY for tick, _, hunger, _ in run.trace if tick <= until)
    assert next(hunger for tick, _, hunger, _ in run.trace if tick > until) < HUNGRY - 10 and _meat_left(run.final_state) == 0


@pytest.mark.parametrize("who", KINDS)
def test_a_hard_hit_before_the_end_of_a_meal_leaves_the_hunger_and_the_food(who):
    body_id = _subject(who)
    started = _run(who, _alone(who, extra=_with_corpse), until=lambda s: s.entities[body_id].action is not None)
    mid = started.final_state
    body = mid.entities[body_id]
    assert body.action is not None and body.action.action == "eat"
    x, y = (int(v) for v in body.navigation.position)
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x - 1), float(y)), hp=200, max_hp=200, atk=90, def_stat=2, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), body_id)

    def put(state):
        swinging = replace(bandit, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, body_id), since_tick=state.tick, until_tick=state.tick + 1))
        struck = state.entities[body_id]
        hardy = replace(struck, combat=replace(struck.combat, hp=200, max_hp=200))  # so that the blow ends the meal and not the body
        return replace(state, entities={**state.entities, body_id: hardy, FOE_ID: swinging})

    def not_eating(s):  # it may strike back at once, which is another action
        return s.entities[body_id].action is None or s.entities[body_id].action.action != "eat"

    hit = run_scenario(mid, ticks=10, seed=SEED, stage=put, observe=lambda s: s, until=not_eating)

    after = hit.observed.entities[body_id]
    assert hit.first_tick is not None and after.combat.alive and after.combat.hp < 200
    assert after.biological.hunger >= HUNGRY and _meat_left(hit.observed) == 1


def _worn_out(state, body):
    tired = state.entities[body.id]
    asleep = replace(tired.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True})
    tired = replace(tired, task=asleep, biological=replace(tired.biological, sleep_debt=COLLAPSE_LINE - 1.0))
    return replace(_with_corpse(state, tired), entities={body.id: tired})


@pytest.mark.parametrize("who", KINDS)
def test_a_worn_out_hungry_body_ends_every_meal_it_begins(who):
    run = _run(who, _alone(who, extra=_worn_out), ticks=200)

    begun = _meals(run)
    ended = [tick for (_, _, before, _), (tick, _, after, _) in zip(run.trace, run.trace[1:]) if before - after > 10.0]
    assert begun and len(ended) == len(begun), (begun, ended, run.trace[-1])
    assert _meat_left(run.final_state) == 0


def _inn_of(state):
    return min((b for b in state.buildings.values() if b.kind == "inn" and b.functional), key=lambda b: b.id)


def _at_the_inn(state, body):
    inn = _inn_of(state)
    tile = (float(inn.position[0]) + 1, float(inn.position[1]))
    return replace(state, entities={body.id: replace(body, navigation=replace(body.navigation, position=tile))})


def _ask_for_the_inn_meal(who):
    body_id = _subject(who)

    def apply(state):
        body = state.entities[body_id]
        task = replace(body.task, work_kind="ENTITY_ACT", payload={"action": "EAT", "target_id": _inn_of(state).id})
        return replace(state, entities={**state.entities, body_id: replace(body, task=task)})

    return apply


# The inn serves the people only: a wild creature has no inn meal, so the two kinds here are two people.
PEOPLE = ("guard", "merchant")


@pytest.mark.parametrize("who", PEOPLE)
def test_an_inn_meal_is_paid_and_eaten_on_the_same_last_tick(who):
    run = _run(who, stage(_alone(who, gold=50, extra=_at_the_inn), _ask_for_the_inn_meal(who)), ticks=25)

    body = run.final_state.entities[_subject(who)]
    first = _meals(run)[0]
    assert first[2] is TargetSort.BUILDING
    during = [(tick, hunger, gold) for tick, record, hunger, gold in run.trace if record is not None and record.action == "eat" and record.since_tick == first[0]]
    assert during and all(gold == 50 and hunger >= HUNGRY for _, hunger, gold in during), ("nothing is paid or eaten while it lasts", during[:3], during[-3:])
    paid = [(tick, hunger, gold) for tick, _, hunger, gold in run.trace if gold != 50]
    assert paid and paid[0][2] == 50 - inn_meal().price and paid[0][1] < HUNGRY - 30, ("the coin and the meal on one tick", paid[:2])
    assert body.inventory.gold == 50 - inn_meal().price


@pytest.mark.parametrize("who", PEOPLE)
def test_an_inn_that_closes_during_a_meal_leaves_the_coin_and_says_why(who):
    body_id = _subject(who)
    started = _run(who, stage(_alone(who, gold=50, extra=_at_the_inn), _ask_for_the_inn_meal(who)), until=lambda s: s.entities[body_id].action is not None)
    mid = started.final_state
    assert mid.entities[body_id].action.action == "eat"

    def close(state):
        inn = _inn_of(state)
        return replace(state, buildings={**state.buildings, inn.id: replace(inn, functional=False)})

    stopped = run_scenario(mid, ticks=5, seed=SEED, stage=close, observe=lambda s: s, until=lambda s: s.entities[body_id].action is None)

    after = stopped.observed.entities[body_id]
    assert stopped.first_tick is not None
    assert after.inventory.gold == 50 and after.biological.hunger >= HUNGRY
    assert after.navigation.last_failure_reason == ReasonCode.PLACE_CLOSED
