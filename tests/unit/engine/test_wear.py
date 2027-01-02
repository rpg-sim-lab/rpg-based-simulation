"""TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES: what a body puts on, what it lets go of, and what its stats are afterwards."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.attribute_uses import attribute_uses
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.items import ItemRegistry
from src.core.models.inventory import EquipSlot, ItemStack
from src.core.state import AuthoritativeState, EntityState, TaskComponent
from src.core.updates import EntityUpdate, EquipmentUpdate, InventoryUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.decision.decide import comparison_due
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.tactical import TacticalDecisionSystem
from src.engine.wear import wear_choice
from src.progression.leveling import LevelingService
from tests.helpers.clock import DAWN_WORLD_TIME

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

BODY = 1
WORSE, BETTER, ARMOR, BOW = "rusted_sword", "iron_sword", "leather_armor", "basic_bow"
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO

CATALOG = CatalogRepository("data/content")
CATALOG.load_all()


def _body(*bag: str, kind: str = "human", worn: dict | None = None, durability: dict | None = None, **combat: int) -> EntityState:
    body = (V2EntityBuilder(BODY).kind(kind).location(10.0, 10.0).combat(**{"hp": 80, "max_hp": 80, "atk": 10, "readiness": 100.0, **combat})
            .lifecycle(active=True).spawn_combat_stats_are_final(attribute_uses(CATALOG)).build())
    equipment = replace(body.equipment, slots=worn or {}, durability=durability or {})
    return replace(body, equipment=equipment, inventory=replace(body.inventory, items=[ItemStack(item, 1) for item in bag]))


def _apply(body: EntityState, **parts: object) -> EntityState:
    state = AuthoritativeState(tick=1, seed=1, entities={BODY: body})
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, **parts)})
    return ApplyPath.apply_generation(state, update, 2, 2).entities[BODY]


def _asking(body: EntityState, tick: int = 1, **payload: str) -> AuthoritativeState:
    task = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "EQUIP", **payload})
    return AuthoritativeState(tick=tick, seed=1, entities={BODY: replace(body, task=task)})


def _stepped(state: AuthoritativeState) -> AuthoritativeState:
    return ApplyPath.apply_generation(state, BodyActionPhase.run(state, StateUpdate()), 2, 2)


def _act(body: EntityState) -> EntityState:
    """The whole act: asked for, started, and its last tick."""
    started = _stepped(_asking(body, what=wear_choice(body)[1]))
    record = started.entities[BODY].action
    return _stepped(replace(started, tick=record.until_tick)).entities[BODY]


def _bag(body: EntityState) -> list[tuple[str, int]]:
    return sorted((stack.item_id, stack.quantity) for stack in body.inventory.items)


def test_an_empty_hand_takes_the_best_carried_weapon() -> None:
    assert wear_choice(_body(WORSE, BETTER)) == (HAND, BETTER)


def test_a_worse_carried_weapon_changes_nothing() -> None:
    assert wear_choice(_body(WORSE, BETTER, worn={HAND: BETTER})) is None


def test_equal_items_never_trade_places(monkeypatch: pytest.MonkeyPatch) -> None:
    twin = "twin_of_the_iron_sword"
    monkeypatch.setitem(ItemRegistry._items, twin, replace(ItemRegistry.get(BETTER), id=twin))

    for worn in (BETTER, twin):
        assert wear_choice(_body(BETTER, twin, worn={HAND: worn})) is None


def test_a_broken_slot_takes_nothing() -> None:
    assert wear_choice(_body(WORSE, BETTER, worn={HAND: WORSE}, durability={HAND: 0.0})) is None


@pytest.mark.parametrize("sword", [WORSE, BETTER])
def test_an_archer_does_not_trade_its_reach_for_an_ordinary_sword(sword: str) -> None:
    assert wear_choice(_body(sword, attack_range=3)) is None


def test_an_archer_wears_a_weapon_worth_more_than_the_reach_it_costs(monkeypatch: pytest.MonkeyPatch) -> None:
    great = "great_sword_of_the_test"
    monkeypatch.setitem(ItemRegistry._items, great, replace(ItemRegistry.get(BETTER), id=great, properties={**ItemRegistry.get(BETTER).properties, "atk_bonus": 13}))

    assert wear_choice(_body(great, attack_range=3)) == (HAND, great)


def test_a_worn_sword_is_judged_by_the_same_rule() -> None:
    assert wear_choice(_body(BETTER, BOW, attack_range=3, worn={HAND: BETTER})) == (HAND, BOW)
    assert wear_choice(_body(BETTER, BOW, worn={HAND: BETTER})) is None


@pytest.mark.parametrize("kind", ["wolf", "no_such_kind"])
def test_a_body_with_no_place_for_it_wears_nothing(kind: str) -> None:
    assert wear_choice(_body(BETTER, ARMOR, kind=kind)) is None


def test_one_item_goes_on_per_act_and_no_item_appears_or_vanishes() -> None:
    body = _body(BETTER, ARMOR, readiness=0.0)

    first = _act(body)
    second = _act(first)

    assert len(first.equipment.slots) == 1
    assert dict(second.equipment.slots) == {HAND: BETTER, TORSO: ARMOR}
    assert _bag(second) == _bag(body)
    assert wear_choice(second) is None


def test_it_begins_with_an_empty_bar_and_takes_nothing_from_it() -> None:
    state = _asking(_body(BETTER, readiness=0.0), what=BETTER)
    turn = BodyActionPhase.run(state, StateUpdate()).entity_updates[BODY]

    assert turn.action.set_record.what == BETTER and turn.equipment is None and turn.readiness_delta == 0.0


@pytest.mark.parametrize("payload", [{}, {"what": WORSE}], ids=["nothing_named", "a_worse_item_named"])
def test_a_request_for_nothing_worth_wearing_is_taken_up_and_begins_nothing(payload: dict) -> None:
    turn = BodyActionPhase.run(_asking(_body(WORSE, worn={HAND: BETTER}), **payload), StateUpdate()).entity_updates[BODY]

    assert turn.action is None and turn.equipment is None and turn.task.payload_set == {}


def test_a_saved_request_that_names_no_item_is_for_the_one_worth_wearing() -> None:
    turn = BodyActionPhase.run(_asking(_body(WORSE, BETTER)), StateUpdate()).entity_updates[BODY]

    assert (turn.action.set_record.action, turn.action.set_record.what) == ("put_on_weapon", BETTER)


def test_apply_refuses_a_wear_of_an_item_the_body_does_not_hold() -> None:
    after = _apply(_body(WORSE), equipment=EquipmentUpdate(wear={HAND: BETTER}))

    assert dict(after.equipment.slots) == {}
    assert after.combat.atk == 10


def test_apply_refuses_a_wear_of_an_item_that_leaves_the_bag_in_the_same_update() -> None:
    after = _apply(_body(BETTER), inventory=InventoryUpdate(items_remove=[ItemStack(BETTER, 1)]), equipment=EquipmentUpdate(wear={HAND: BETTER}))

    assert dict(after.equipment.slots) == {}


def test_a_worn_item_that_leaves_the_bag_comes_off() -> None:
    body = _act(_body(BETTER))

    after = _apply(body, inventory=InventoryUpdate(items_remove=[ItemStack(BETTER, 1)]))

    assert (body.combat.atk, dict(after.equipment.slots), after.combat.atk) == (20, {}, 10)


def test_a_slot_stays_while_another_unit_is_still_carried() -> None:
    body = _body(worn={HAND: BETTER})
    body = replace(body, inventory=replace(body.inventory, items=[ItemStack(BETTER, 1), ItemStack(BETTER, 1)]))

    after = _apply(body, inventory=InventoryUpdate(items_remove=[ItemStack(BETTER, 1)]))

    assert dict(after.equipment.slots) == {HAND: BETTER}


def test_a_slot_that_refers_to_nothing_carried_is_left_alone() -> None:
    body = _body("wild_berries", worn={HAND: BETTER})

    after = _apply(body, inventory=InventoryUpdate(items_remove=[ItemStack("wild_berries", 1)]))

    assert dict(after.equipment.slots) == {HAND: BETTER}


@pytest.mark.parametrize("archetype_id", sorted(CATALOG.entity_archetypes))
def test_taking_everything_off_or_breaking_it_gives_back_the_start_values(archetype_id: str) -> None:
    """Range, attack, defence and health come back exactly. Step cost comes back to the formula's bare value: a spawned body carries the component
    default until its first recompute (stated as a limit in the ticket)."""
    archetype = CATALOG.entity_archetypes[archetype_id]
    profile = CATALOG.stats_profiles[archetype.stat_profile]
    body = _body(kind=archetype.species, hp=profile.hp, max_hp=profile.max_hp, atk=profile.atk, def_stat=profile.def_stat,
                 attack_range=profile.attack_range)
    start = body.combat
    bag = [ItemStack(item, 1) for item in (BOW, ARMOR)]
    body = replace(body, inventory=replace(body.inventory, items=bag))
    worn = _apply(body, equipment=EquipmentUpdate(wear={HAND: BOW, TORSO: ARMOR}))

    broken = _apply(worn, equipment=EquipmentUpdate(durability_set={HAND: 0.0, TORSO: 0.0}))
    taken_off = _apply(worn, inventory=InventoryUpdate(items_remove=bag))

    bare_step = LevelingService.recalculate_combat_stats(body.attributes)["move_cost"]
    assert worn.combat.atk > start.atk and worn.combat.def_stat > start.def_stat
    for after in (broken, taken_off):
        assert (after.combat.range, after.combat.atk, after.combat.def_stat, after.combat.max_hp) == (start.range, start.atk, start.def_stat, start.max_hp)
    assert taken_off.combat.move_cost == bare_step


def _scene(body: EntityState, *others: EntityState) -> AuthoritativeState:
    return AuthoritativeState(tick=300, seed=1, world_time=DAWN_WORLD_TIME, entities={BODY: body, **{other.id: other for other in others}})


def _danger(body: EntityState, *others: EntityState) -> tuple[DangerReading, bool]:
    """The reading the tactical pass makes of this scene, and whether it calls for a comparison."""
    reading = read_danger(body, _scene(body, *others))
    return reading, comparison_due(body, reading)


def _decide(body: EntityState, *others: EntityState):
    state = _scene(body, *others)
    return TacticalDecisionSystem.evaluate_entity_intent(state, body, list(others), 0.0)


def _reason(update) -> str | None:
    return (update.task.payload_set or {}).get("reason") if update.task is not None else None


def test_a_body_with_nothing_to_compare_puts_on_what_it_carries() -> None:
    assert _reason(_decide(_body(BETTER))) == "EQUIP_CARRIED"


def test_the_meal_at_hand_comes_first() -> None:
    body = _body(BETTER, "wild_berries")
    body = replace(body, biological=replace(body.biological, hunger=80.0))

    assert _reason(_decide(body)) == "EAT_CARRIED"


def test_a_body_in_a_fight_does_not_change_clothes() -> None:
    wolf = (V2EntityBuilder(2).kind("wolf").location(11.0, 10.0).identity(properties={"faction_id": "wild_beast_pack"})
            .combat(hp=45, max_hp=45, atk=12, readiness=100.0).lifecycle(active=True).build())
    body = _body(BETTER, hp=2)
    reading, due = _danger(body, wolf)
    assert [threat.body.id for threat in reading.threats] == [wolf.id] and due, "the scene is a fight"

    assert _reason(_decide(body, wolf)) != "EQUIP_CARRIED"
    assert _reason(_decide(body)) == "EQUIP_CARRIED", "control: the same body with no foe"


def test_a_body_being_hit_from_a_distance_does_not_change_clothes() -> None:
    archer = (V2EntityBuilder(2).kind("goblin").location(13.0, 10.0).identity(faction=Faction.MONSTER_HORDE)
              .combat(hp=45, max_hp=45, atk=12, attack_range=3, readiness=100.0).lifecycle(active=True).build())
    body = _body(BETTER)
    body = replace(body, combat=replace(body.combat, last_hit_tick=299, last_hit_attackers=(archer.id,)))
    reading, due = _danger(body, archer)
    assert [(threat.body.id, threat.adjacent, threat.struck_me) for threat in reading.threats] == [(archer.id, False, True)] and due, "hit from afar"

    assert _reason(_decide(body, archer)) != "EQUIP_CARRIED"
    assert _reason(_decide(body)) == "EQUIP_CARRIED", "control: the same body with no foe"


def test_a_body_wearing_its_best_is_not_asked_again() -> None:
    assert _reason(_decide(_body(BETTER, worn={HAND: BETTER}))) != "EQUIP_CARRIED"
