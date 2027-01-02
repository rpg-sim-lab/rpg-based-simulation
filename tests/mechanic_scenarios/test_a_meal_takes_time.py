"""TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME: a meal takes the ticks of the ``eat`` row, and lands (and is paid) only after the last one. A hard hit stops a meal at a
carcass with the food left where it was; an inn that closes stops its meal with the coin kept and the reason recorded.

Real kernel, default flags. A guard and a goblin of a compiled world, each alone on calm land, judged by the final state."""
from __future__ import annotations

import shutil
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import pytest
import yaml

from src.content import actions as content_actions
from src.content import service_rows as content_service_rows
from src.content.repository import CatalogRepository
from src.content.service_rows import inn_meal
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.enums import ReasonCode
from src.core.models.inventory import ItemStack
from src.core.state import CorpseState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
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


def _with_a_ration(state, body):
    return replace(state, entities={body.id: replace(body, inventory=replace(body.inventory, items=[ItemStack("travel_ration", 1)]))})


def _food_left(state, body_id: int, source: str) -> int:
    return _meat_left(state) if source == "carcass" else sum(stack.quantity for stack in state.entities[body_id].inventory.items)


@pytest.mark.parametrize("source", ("carcass", "bag"))
@pytest.mark.parametrize("who", KINDS)
def test_a_hard_hit_before_the_end_of_a_meal_leaves_the_hunger_and_the_food(who, source):
    body_id = _subject(who)
    extra = _with_corpse if source == "carcass" else _with_a_ration
    started = _run(who, _alone(who, extra=extra), until=lambda s: s.entities[body_id].action is not None)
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
    assert after.biological.hunger >= HUNGRY and _food_left(hit.observed, body_id, source) == 1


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


def _beside_a_striker(who: str, *, alive: bool):
    """A ration in the bag and a bandit at the body's side that has chosen to defeat it (dead in the control)."""
    body_id = _subject(who)

    def apply(state, body):
        x, y = (int(v) for v in body.navigation.position)
        bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x - 1), float(y)), hp=10_000, max_hp=10_000, atk=1, def_stat=50, readiness=100,
                                      attack_range=1, properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), body_id)
        if not alive:
            bandit = replace(bandit, combat=replace(bandit.combat, alive=False, hp=0))
        hardy = replace(body, combat=replace(body.combat, hp=200, max_hp=200), inventory=replace(body.inventory, items=[ItemStack("travel_ration", 1)]))
        return replace(state, entities={body_id: hardy, FOE_ID: bandit})

    return _alone(who, extra=apply)


def _at_its_side(state, body_id: int) -> bool:
    here, there = state.entities[body_id].navigation.position, state.entities[FOE_ID].navigation.position
    return abs(here[0] - there[0]) + abs(here[1] - there[1]) <= 1


@pytest.mark.parametrize("who", KINDS)
def test_no_meal_is_begun_while_an_enemy_strikes(who):
    body_id = _subject(who)

    def watch(s):
        return s.tick, s.entities[body_id].action, _at_its_side(s, body_id), s.entities[body_id].combat.hp

    struck = run_scenario(_compiled(), ticks=40, seed=SEED, stage=_beside_a_striker(who, alive=True), observe=lambda s: s, trace=watch)
    calm = _run(who, _beside_a_striker(who, alive=False))

    assert any(beside for _, _, beside, _ in struck.trace) and struck.trace[-1][3] < 200, "it was struck"
    begun_beside = [tick for tick, record, beside, _ in struck.trace if record is not None and record.action == "eat" and record.since_tick == tick and beside]
    assert not begun_beside, (begun_beside, struck.trace[:10])
    assert _meals(calm) and calm.final_state.entities[body_id].biological.hunger < HUNGRY - 10, "control: with the enemy dead it eats"


#: A townsman and a goblin, both of which keep coin and use an inn; the goblin carries berries too.
VISITORS = (("guard", ()), ("goblin", ("wild_berries",)))


def _on_a_visit(who: str, bag: tuple, *, hunger: float):
    """The body at the inn's door with coin for two meals and a hunger project that stands at that inn."""
    body_id = _subject(who)

    def apply(state, body):
        inn = _inn_of(state)
        objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=str(inn.id), target_position=(inn.position[0], inn.position[1]),
                                   status=ObjectiveStatus.ACTIVE)
        project = ProjectState(id="visit", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
        visitor = replace(body, strategic=replace(body.strategic, projects={"visit": project}, current_project_id="visit", current_objective_id="o1"),
                          inventory=replace(body.inventory, items=[ItemStack(item, 1) for item in bag]))
        return _at_the_inn(replace(state, entities={body_id: visitor}), visitor)

    return _alone(who, hunger=hunger, gold=2 * inn_meal().price, extra=apply)


def _inn_meals(run):
    return [meal for meal in _meals(run) if meal[2] is TargetSort.BUILDING]


def _visit_run(who: str, bag: tuple, *, hunger: float):
    """The run, its inn meals, the hunger project each one began under, and each sum that left the purse."""
    body_id = _subject(who)

    def watch(s):
        body = s.entities[body_id]
        return s.tick, body.action, body.strategic.current_project_id, body.inventory.gold

    run = run_scenario(_compiled(), ticks=200, seed=SEED, stage=_on_a_visit(who, bag, hunger=hunger), observe=lambda s: s, trace=watch)
    meals = sorted({(a.since_tick, a.until_tick, a.target.sort) for _, a, _, _ in run.trace if a is not None and a.action == "eat"})
    assert all(earlier[1] < later[0] for earlier, later in zip(meals, meals[1:])), ("never two meals on one tick", meals)
    under = [next(project for tick, _, project, _ in run.trace if tick == since) for since, _, sort in meals if sort is TargetSort.BUILDING]
    paid = [before[3] - after[3] for before, after in zip(run.trace, run.trace[1:]) if after[3] < before[3]]
    return run, meals, under, paid


@pytest.mark.parametrize(("who", "bag"), VISITORS)
def test_a_visit_to_an_inn_is_one_meal(who, bag):
    run, meals, under, paid = _visit_run(who, bag, hunger=83.0)

    # a body still past the hunger line after its meal may choose hunger again (rpg-designer, 2027-01-02): that is another visit, under another project
    assert under and under[0] == "visit" and "visit" not in under[1:], (meals, under)
    assert len(set(under)) == len(under), ("one meal under each project", under)
    assert paid == [inn_meal().price] * len(under)
    assert run.final_state.entities[_subject(who)].strategic.projects["visit"].status is ProjectStatus.COMPLETED


@pytest.mark.parametrize("who", [who for who, _ in VISITORS])
def test_a_body_still_hungry_after_its_visit_chooses_again_and_eats_a_second_meal(who):
    _, meals, under, paid = _visit_run(who, (), hunger=100.0)

    assert len(under) == 2 and under[0] == "visit" and under[1] != "visit", (meals, under)
    assert paid == [inn_meal().price] * 2


def _with_rows_changed(monkeypatch, tmp_path: Path) -> None:
    """The game reads a copy of the content in which a meal takes 30 ticks and the inn's meal costs 7."""
    root = tmp_path / "content"
    shutil.copytree("data/content", root)
    for name, row_id, changes in (("actions/action_rows.yaml", "eat", {"ticks": 30}), ("world/service_rows.yaml", "inn_meal", {"price": 7})):
        rows = yaml.safe_load((root / name).read_text(encoding="utf-8"))
        (root / name).write_text(yaml.safe_dump([{**row, **changes} if row["id"] == row_id else row for row in rows]), encoding="utf-8")
    repo = CatalogRepository(root)
    repo.load_all()
    for module in (content_actions, content_service_rows):
        monkeypatch.setattr(module, "warmed_catalog", lambda: repo)


@pytest.mark.parametrize("who", PEOPLE)
def test_the_length_and_the_price_of_an_inn_meal_follow_their_changed_rows(monkeypatch, tmp_path, who):
    def visit():
        run = _run(who, stage(_alone(who, gold=50, extra=_at_the_inn), _ask_for_the_inn_meal(who)), ticks=40)
        since, until, _ = _meals(run)[0]
        return until - since + 1, next(50 - gold for _, _, _, gold in run.trace if gold != 50)

    assert visit() == (20, 5), "control: the shipped rows"
    _with_rows_changed(monkeypatch, tmp_path)
    assert visit() == (30, 7)
