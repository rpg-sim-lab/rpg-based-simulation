"""Putting on a weapon or armour takes the ticks of its row: the new piece is worn after the last one, a hard hit stops it with nothing lost, and it does not begin under
blows. A caster does not trade its staff for a sword, and does trade it for a better staff. (TCK-20270102-CHANGING-GEAR-TAKES-TIME)

Real kernel, default flags. A guard and a goblin of a compiled world, each alone on calm land with the gear in its bag."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache

import pytest

from src.content import actions as content_actions
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.models.inventory import ItemStack
from src.core.state import EquipSlot
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.entities import make_entity
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario
from tests.helpers.staging import at_time, stage

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "crowded_frontier", 42
KINDS = ("guard", "goblin")
WINDOW = 60
FOE_ID = 900_002
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO
GEAR = [("iron_sword", HAND, "put_on_weapon"), ("leather_armor", TORSO, "put_on_armour")]


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(who: str) -> int:
    return min(i for i, e in _compiled().entities.items() if who in (e.identity.occupation, e.kind) and e.combat.alive)


def _scene(who: str, *bag: str, worn: dict | None = None, extra=(), body_as=None):
    """The body of ``who`` alone, ``bag`` carried, ``worn`` on; ``extra`` bodies added; ``body_as`` stands in for it under its id."""
    body_id = _subject(who)

    def apply(state):
        body = state.entities[body_id]
        if body_as is not None:
            body = replace(body_as, id=body_id, navigation=replace(body_as.navigation, position=body.navigation.position))
        body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item, 1) for item in bag]),
                       biological=replace(body.biological, hunger=0.0, sleep_debt=0.0),
                       equipment=replace(body.equipment, slots=worn or {}, durability={}))
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body, **{other.id: other for other in extra}}, ground_items={}, corpses={}, regions=calm)

    return stage(empty_inventories, at_time(DAWN_WORLD_TIME), apply)


def _run(who: str, staged, *, ticks: int = WINDOW, until=None):
    body_id = _subject(who)
    return run_scenario(_compiled(), ticks=ticks, seed=SEED, stage=staged, observe=lambda s: s, until=until,
                        trace=lambda s: (s.tick, s.entities[body_id].action, dict(s.entities[body_id].equipment.slots)))


def _puts(run):
    """The distinct acts of putting on the run held, as ``(row, what, since_tick, until_tick)``."""
    return sorted({(a.action, a.what, a.since_tick, a.until_tick) for _, a, _ in run.trace if a is not None and a.action.startswith("put_on")},
                  key=lambda act: act[2])


@pytest.mark.parametrize("item,slot,row", GEAR, ids=["weapon", "armour"])
@pytest.mark.parametrize("who", KINDS)
def test_the_better_thing_is_worn_only_after_the_last_tick(who, item, slot, row):
    run = _run(who, _scene(who, item))

    ((action, what, since, until),) = _puts(run)
    body = run.final_state.entities[_subject(who)]
    assert (action, what) == (row, item)
    assert until - since + 1 == content_actions.action_ticks(row, body.attributes)
    assert all(not slots for _, record, slots in run.trace if record is not None), "nothing is worn while it lasts"
    assert body.equipment.slots == {slot: item}


@pytest.mark.parametrize("who", KINDS)
def test_a_hard_hit_before_the_end_leaves_the_old_piece_worn_and_the_new_one_in_the_bag(who):
    body_id = _subject(who)
    started = _run(who, _scene(who, "iron_sword", "rusted_sword", worn={HAND: "rusted_sword"}),
                   until=lambda s: s.entities[body_id].action is not None)
    mid = started.final_state
    body = mid.entities[body_id]
    assert body.action is not None and body.action.action == "put_on_weapon"
    x, y = (int(v) for v in body.navigation.position)
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x - 1), float(y)), hp=200, max_hp=200, atk=40, def_stat=2, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), body_id)

    def put(state):
        swinging = replace(bandit, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, body_id), since_tick=state.tick, until_tick=state.tick + 1))
        return replace(state, entities={**state.entities, FOE_ID: swinging})

    hit = run_scenario(mid, ticks=10, seed=SEED, stage=put, observe=lambda s: s, until=lambda s: s.entities[body_id].action is None)

    after = hit.observed.entities[body_id]
    assert hit.first_tick is not None and after.combat.hp < body.combat.hp, "the blow under way lands and ends the action"
    assert after.equipment.slots == {HAND: "rusted_sword"}
    assert "iron_sword" in {stack.item_id for stack in after.inventory.items}
    calm = run_scenario(mid, ticks=10, seed=SEED, observe=lambda s: s).observed.entities[body_id]
    assert calm.equipment.slots == {HAND: "iron_sword"}, "control: with no bandit the same act ends"


@pytest.mark.parametrize("who", KINDS)
def test_nobody_begins_to_change_gear_under_blows(who):
    body_id = _subject(who)
    x, y = (int(v) for v in _compiled().entities[body_id].navigation.position)
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x + 1), float(y)), hp=900, max_hp=900, atk=1, def_stat=60, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), body_id)
    dead = replace(bandit, combat=replace(bandit.combat, hp=0, alive=False), lifecycle=replace(bandit.lifecycle, active=False))

    def struck(foe):
        scene = _scene(who, "leather_armor", extra=(foe,))

        def apply(state):
            staged = scene(state)
            body = struck_by(staged.entities[body_id], FOE_ID, tick=staged.tick)
            return replace(staged, entities={**staged.entities, body_id: body})
        return apply

    assert _puts(_run(who, struck(bandit), ticks=20)) == []
    assert _puts(_run(who, struck(dead), ticks=20)) != [], "control: the enemy dead, it begins"


def _mage():
    return make_entity(1, kind="human", pos=(0.0, 0.0), hp=120, max_hp=120, atk=12, def_stat=2, readiness=100, attack_range=1,
                       properties={"faction_id": "hero_guild", "archetype_id": "arcane_mage"})


@pytest.mark.parametrize("carried,worn_after", [("iron_sword", "wooden_staff"), ("apprentice_staff", "apprentice_staff")],
                         ids=["a_sword_worth_less_to_it", "a_better_staff"])
def test_a_caster_changes_its_staff_only_for_a_better_one(carried, worn_after):
    run = _run("guard", _scene("guard", "wooden_staff", carried, worn={HAND: "wooden_staff"}, body_as=_mage()))

    assert [what for _, what, *_ in _puts(run)] == ([] if worn_after == "wooden_staff" else [worn_after])
    assert run.final_state.entities[_subject("guard")].equipment.slots == {HAND: worn_after}


def test_one_changed_row_value_changes_the_length():
    @contextmanager
    def longer():
        real = content_actions.action_row

        def row(action_id, catalog=None):
            found = real(action_id, catalog)
            return found.model_copy(update={"ticks": 30, "quicker_with": None}) if action_id == "put_on_armour" else found

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(content_actions, "action_row", row)
            yield

    with longer():
        ((_, _, since, until),) = _puts(_run("guard", _scene("guard", "leather_armor")))

    assert until - since + 1 == 30
