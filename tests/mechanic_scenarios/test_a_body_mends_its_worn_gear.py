"""A body whose sword is half worn or worse walks to a smith it knows, stands 40 ticks, pays and leaves with it whole; with a repair kit it does this where it
stands. (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR)

Two kinds of person (the compiled frontier guard and an adventurer), each with no curiosity, fed and rested on calm land nobody holds, with one smith put at a
chosen tile. The kept-back coin is the real one (``engine.coin_reserve``). Runs stop before the upkeep period, which tops up a building's purse."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.ai.goals import gear_scorer
from src.content import actions as content_actions
from src.content.perception_settings import perception_settings
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.cognition import KnownPlace
from src.core.models.inventory import ItemStack
from src.core.state import BuildingState, EquipSlot, InventoryComponent
from src.core.strategic import GoalKind, ProjectEnd
from src.engine import known_places
from src.engine.coin_reserve import coin_reserve
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.entities import make_entity
from tests.helpers.scenario import (
    compile_world,
    empty_inventories,
    run_scenario,
    run_with_control,
)
from tests.helpers.staging import at, at_time, stage

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
KINDS = ("guard", "adventurer")
INCURIOUS = "disciplined_protector"
STEP = 8
WALK = 250              # before the upkeep period, and far under the 2400 ticks a smith rests
RESERVE, COIN = coin_reserve(), 500
SMITH_ID, SMITH_COIN = 900_001, 250
FOE_ID = 900_002
HAND = EquipSlot.MAIN_HAND


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject() -> int:
    return min(i for i, e in _compiled().entities.items() if e.identity.properties.get("archetype_id") == "frontier_guard")


@lru_cache(maxsize=1)
def _sites() -> Tuple[Tuple[float, float], ...]:
    """A start tile and the tile ``STEP`` east of it, both open, with an open tile north of the second."""
    state = _compiled()

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    for body in state.entities.values():
        x, y = (int(v) for v in body.navigation.position)
        sites = (float(x), float(y)), (float(x + STEP), float(y))
        if all(usable(p) for p in (*sites, (float(x + STEP - 1), float(y)), (float(x + 1), float(y)))):
            return sites
    raise LookupError("no open row of tiles in the world")


def _smith() -> BuildingState:
    return BuildingState(id=SMITH_ID, kind="blacksmith", position=_sites()[1], inventory=InventoryComponent(gold=SMITH_COIN))


def _scene(kind: str, *, item: str = "iron_sword", worn: float = 30.0, coin: int = COIN, knows: bool = True, kit: bool = False, extra=()):
    """One body of ``kind`` at the start tile, holding ``item`` at durability ``worn``; ``extra`` bodies are added as given."""
    body_id = _subject()

    def apply(state):
        body = state.entities[body_id]
        if kind == "adventurer":
            body = make_entity(body_id, kind="human", pos=_sites()[0], hp=120, max_hp=120, atk=12, def_stat=2, readiness=100, attack_range=1,
                               properties={"faction_id": "hero_guild", "archetype_id": "adventurer_hero"})
        settings = perception_settings()
        smith = _smith()
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                       identity=replace(body.identity, properties={**body.identity.properties, "drive_profile_id": INCURIOUS}),
                       biological=replace(body.biological, hunger=0.0, sleep_debt=0.0),
                       inventory=replace(body.inventory, gold=coin, items=[ItemStack("repair_kit", 1)] if kit else []),
                       equipment=replace(body.equipment, slots={HAND: item}, durability={HAND: worn}))
        if knows:
            place = KnownPlace(f"building:{smith.id}", smith.kind, smith.position, 0, known_places.building_sign(state, smith, settings))
            body = known_places.with_known_places(body, [place], settings.known_places_per_kind)
        calm = {region_id: replace(region, hazard_level=0.0, owner_faction_id=None) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body, **{other.id: other for other in extra}}, buildings={smith.id: smith},
                       building_tiles={(int(smith.position[0]), int(smith.position[1])): smith.kind},
                       resource_nodes={}, ground_items={}, corpses={}, regions=calm, town_center=None)

    return stage(empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]), apply)


def _ends(body):
    return [p.ended_by for p in body.strategic.projects.values() if p.kind == GoalKind.GEAR]


def _worn(state) -> float:
    return state.entities[_subject()].equipment.durability[HAND]


def _seen(state):
    """One tick: where the body stands, its action, its sword, both purses and the kits it carries."""
    body = state.entities[_subject()]
    smith = state.buildings.get(SMITH_ID)
    return (tuple(body.navigation.position), body.action, body.equipment.durability[HAND], body.inventory.gold,
            None if smith is None else smith.inventory.gold, sum(s.quantity for s in body.inventory.items if s.item_id == "repair_kit"))


def _check(state, arm):
    return _subject() in state.entities


def _run(treatment, control=None, *, ticks: int = WALK, rule_off=None):
    return run_with_control(_compiled, ticks=ticks, seed=SEED, check_setup=_check, stage_treatment=treatment, stage_control=control,
                            control_rule_off=rule_off, observe=lambda s: (s.entities[_subject()], s.buildings[SMITH_ID]), trace=_seen)


def _mends(arm):
    """The distinct repair actions the run held, as ``(since_tick, until_tick)``."""
    return sorted({(a.since_tick, a.until_tick) for _, a, *_ in arm.trace if a is not None and a.action == "repair"})


@contextmanager
def _without_the_mend_row():
    real = gear_scorer.gear_settings
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(gear_scorer, "gear_settings", lambda: real().model_copy(update={"options": [o for o in real().options if o.id != "mend"]}))
        yield


@pytest.mark.parametrize("kind", KINDS)
def test_it_walks_to_the_smith_stands_forty_ticks_and_pays_28_and_without_the_option_row_it_does_nothing(kind):
    result = _run(_scene(kind), rule_off=_without_the_mend_row)

    body, smith = result.treatment.observed
    assert (body.equipment.durability[HAND], body.inventory.gold, smith.inventory.gold) == (100.0, COIN - 28, SMITH_COIN + 28)
    assert _ends(body) == [ProjectEnd.ARRIVED], "one errand, no second visit"
    ((since, until),) = _mends(result.treatment)
    assert until - since == 39
    held = [row for row in result.treatment.trace if row[1] is not None and row[1].action == "repair"]
    assert {row[0] for row in held} == {held[0][0]} and held[0][0] != _sites()[0], "it walked, then stood"
    assert {row[2] for row in held} == {30.0}, "nothing is mended before the end"
    idle, idle_smith = result.control.observed
    assert (_ends(idle), idle.equipment.durability[HAND], idle.inventory.gold, idle_smith.inventory.gold) == ([], 30.0, COIN, SMITH_COIN)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("held", [{"worn": 60.0}, {"coin": RESERVE}], ids=["a_sword_at_60", "no_coin_to_spare"])
def test_a_sword_that_is_not_half_worn_or_that_it_cannot_pay_for_stays(kind, held):
    result = _run(_scene(kind, **held), _scene(kind))

    body, smith = result.treatment.observed
    assert (_ends(body), body.equipment.durability[HAND], smith.inventory.gold) == ([], held.get("worn", 30.0), SMITH_COIN)
    assert result.control.observed[0].equipment.durability[HAND] == 100.0


@pytest.mark.parametrize("kind", KINDS)
def test_a_rusted_sword_at_0_costs_5(kind):
    result = _run(_scene(kind, item="rusted_sword", worn=0.0), _scene(kind, item="rusted_sword", worn=100.0))

    body, smith = result.treatment.observed
    assert (body.equipment.durability[HAND], body.inventory.gold, smith.inventory.gold) == (100.0, COIN - 5, SMITH_COIN + 5)
    assert result.control.observed[1].inventory.gold == SMITH_COIN


@pytest.mark.parametrize("kind", KINDS)
def test_a_hard_hit_in_the_middle_leaves_sword_and_purses_unchanged(kind):
    """Runs of the helper's kernel: to the start of the repair and twenty ticks on, then a bandit is put beside the mending body and the run stops at the tick its action is gone."""
    started = run_scenario(_compiled(), ticks=WALK, seed=SEED, stage=_scene(kind), observe=lambda s: s, until=lambda s: s.entities[_subject()].action is not None)
    mid = run_scenario(started.observed, ticks=20, seed=SEED, observe=lambda s: s).observed
    body = mid.entities[_subject()]
    assert body.action is not None and body.action.action == "repair" and _worn(mid) == 30.0, "it is twenty ticks into mending"
    x, y = (int(v) for v in body.navigation.position)
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x - 1), float(y)), hp=200, max_hp=200, atk=40, def_stat=2, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), _subject())

    def put(state):
        swinging = replace(bandit, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, _subject()), since_tick=state.tick, until_tick=state.tick + 1))
        return replace(state, entities={**state.entities, FOE_ID: swinging})

    hit = run_scenario(mid, ticks=20, seed=SEED, stage=put, observe=lambda s: s, until=lambda s: s.entities[_subject()].action is None)

    after = hit.observed
    assert hit.first_tick is not None and after.entities[_subject()].combat.hp < body.combat.hp, "the blow under way lands and ends the action"
    assert (_worn(after), after.entities[_subject()].inventory.gold, after.buildings[SMITH_ID].inventory.gold) == (30.0, COIN, SMITH_COIN)
    calm = run_scenario(mid, ticks=40, seed=SEED, observe=lambda s: s)
    assert _worn(calm.observed) == 100.0, "control: with no bandit the same action ends and mends"


@pytest.mark.parametrize("kind", KINDS)
def test_a_wolf_beside_the_same_smith_does_nothing(kind):
    x, y = (int(v) for v in _sites()[1])
    wolf = make_entity(FOE_ID, kind="wolf", pos=(float(x - 1), float(y)), hp=60, max_hp=60, readiness=0,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})

    def only_the_wolf(state):
        staged = _scene(kind, extra=(wolf,))(state)
        return replace(staged, entities={FOE_ID: staged.entities[FOE_ID]})

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=lambda state, arm: bool(state.entities), stage_treatment=only_the_wolf,
                              stage_control=_scene(kind), observe=lambda s: (s.entities.get(FOE_ID), s.buildings[SMITH_ID]))

    body, smith = result.treatment.observed
    assert body is not None and _ends(body) == [] and body.inventory.gold == 0 and smith.inventory.gold == SMITH_COIN
    assert result.control.observed[1].inventory.gold == SMITH_COIN + 28


@pytest.mark.parametrize("kind", KINDS)
def test_a_kit_far_from_a_smith_is_used_where_the_body_stands(kind):
    result = _run(_scene(kind, kit=True, knows=False, coin=0), _scene(kind, knows=False, coin=0))

    body, smith = result.treatment.observed
    assert (body.equipment.durability[HAND], body.inventory.gold, smith.inventory.gold) == (100.0, 0, SMITH_COIN)
    assert result.treatment.trace[-1][5] == 0 and _ends(body) == [ProjectEnd.ARRIVED]
    ((since, until),) = _mends(result.treatment)
    assert until - since == 39 and {row[0] for row in result.treatment.trace if row[1] is not None and row[1].action == "repair"} == {_sites()[0]}
    assert result.control.observed[0].equipment.durability[HAND] == 30.0


@pytest.mark.parametrize("kind", KINDS)
def test_with_an_enemy_striking_it_the_kit_repair_does_not_start(kind):
    x, y = (int(v) for v in _sites()[0])
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x + 1), float(y)), hp=400, max_hp=400, atk=1, def_stat=20, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), _subject())

    def struck(state):
        staged = _scene(kind, kit=True, knows=False, extra=(bandit,))(state)
        body = struck_by(staged.entities[_subject()], FOE_ID, tick=staged.tick)
        return replace(staged, entities={**staged.entities, _subject(): body})

    result = _run(struck, _scene(kind, kit=True, knows=False), ticks=100)

    assert _mends(result.treatment) == [] and result.treatment.trace[-1][5] == 1
    assert _mends(result.control) != []


def test_one_changed_row_value_changes_the_length():
    @contextmanager
    def shorter():
        real = content_actions.action_row

        def row(action_id, catalog=None):
            found = real(action_id, catalog)
            return found.model_copy(update={"ticks": 20}) if action_id == "repair" else found

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(content_actions, "action_row", row)
            yield

    result = _run(_scene("guard"), rule_off=shorter)

    assert [until - since for since, until in _mends(result.treatment)] == [39]
    assert [until - since for since, until in _mends(result.control)] == [19]
