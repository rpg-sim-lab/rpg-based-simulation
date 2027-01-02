"""Putting on a weapon or armour takes the ticks of its row: the new piece is worn after the last one, a hard hit stops it with nothing lost, and it does not begin under
blows. A new plan does not stop it, a cry for help does. A caster does not trade its staff for a sword or for another staff. (TCK-20270102-CHANGING-GEAR-TAKES-TIME)

Real kernel, default flags. A guard and a goblin of a compiled world, each alone on calm land with the gear in its bag."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache

import pytest

from src.content import actions as content_actions
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.models.inventory import ItemStack
from src.core.state import EquipSlot
from src.engine.biological_needs import need_rates
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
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
        struck = state.entities[body_id]
        hardy = replace(struck, combat=replace(struck.combat, hp=200, max_hp=200))  # so that the blow ends the act and not the body
        return replace(state, entities={**state.entities, body_id: hardy, FOE_ID: swinging})

    hit = run_scenario(mid, ticks=10, seed=SEED, stage=put, observe=lambda s: s, until=lambda s: s.entities[body_id].action is None)

    after = hit.observed.entities[body_id]
    assert hit.first_tick is not None and after.combat.alive and after.combat.hp < 200, "the blow under way lands and ends the action"
    assert after.equipment.slots == {HAND: "rusted_sword"}
    assert "iron_sword" in {stack.item_id for stack in after.inventory.items}
    calm = run_scenario(mid, ticks=10, seed=SEED, observe=lambda s: s).observed.entities[body_id]
    assert calm.equipment.slots == {HAND: "iron_sword"}, "control: with no bandit the same act ends"


def _some_ticks_into_armour(who: str):
    """The state a few ticks into putting the leather armour on."""
    body_id = _subject(who)
    mid = _run(who, _scene(who, "leather_armor"), until=lambda s: s.entities[body_id].action is not None).final_state
    assert mid.entities[body_id].action.action == "put_on_armour"
    return _run_on(mid, who, ticks=3).final_state


def _run_on(state, who: str, *, ticks: int, stage_=None, until=None):
    body_id = _subject(who)
    return run_scenario(state, ticks=ticks, seed=SEED, stage=stage_, observe=lambda s: s, until=until,
                        trace=lambda s: (s.tick, s.entities[body_id].action, s.entities[body_id].strategic.current_project_id,
                                         s.entities[body_id].navigation.position, dict(s.entities[body_id].equipment.slots)))


def _tiles(a, b) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@pytest.mark.parametrize("who", KINDS)
def test_an_ordinary_new_plan_does_not_start_the_armour_again(who):
    body_id = _subject(who)
    mid = _some_ticks_into_armour(who)
    record, plan = mid.entities[body_id].action, mid.entities[body_id].strategic.current_project_id

    def needy(state):
        # A busy body weighs its plan only in the tick a need crosses its line, so the hunger stands just under it.
        body = state.entities[body_id]
        hunger = ESCALATION_ONSET * HUNGER_LINE - 1.5 * need_rates(body)[0]
        return replace(state, entities={**state.entities, body_id: replace(body, biological=replace(body.biological, hunger=hunger), inventory=replace(body.inventory, gold=100))})

    run = _run_on(mid, who, ticks=record.until_tick - mid.tick + 2, stage_=needy)

    plans = [(tick, project) for tick, running, project, *_ in run.trace if running is not None]
    assert any(project != plan for _, project in plans), f"the stage gives it a new plan while it puts the armour on: was {plan!r}, then {plans}"
    assert {running for _, running, *_ in run.trace if running is not None} == {record}, "the one act goes on to the end it had"
    assert run.final_state.entities[body_id].equipment.slots == {TORSO: "leather_armor"}


@pytest.mark.parametrize("who", KINDS)
def test_a_cry_for_help_stops_the_armour_and_it_goes_on_after_the_answer(who):
    body_id, ally_id = _subject(who), FOE_ID + 1
    mid = _some_ticks_into_armour(who)
    body = mid.entities[body_id]
    here = body.navigation.position
    place = (here[0] + 12.0, here[1])
    ally = replace(body, id=ally_id, action=None, inventory=replace(body.inventory, items=[]), navigation=replace(body.navigation, position=place))

    def cry(state):
        heard = DangerReport(kind=DangerKind.ATTACK, affected_id=ally_id, place=place, first_tick=state.tick - 1, last_tick=state.tick - 1, sense=DangerSense.HEARD)
        listener = state.entities[body_id]
        listener = replace(listener, cognition=replace(listener.cognition, memory=replace(listener.cognition.memory, dangers=(heard,))))
        return replace(state, entities={**state.entities, body_id: listener, ally_id: ally})

    gone = _run_on(mid, who, ticks=60, stage_=cry, until=lambda s: _tiles(s.entities[body_id].navigation.position, here) >= 4)

    assert gone.first_tick is not None, "it goes"
    assert all(running is None and not slots for _, running, _, position, slots in gone.trace if _tiles(position, here) >= 1), "nothing is begun on the way"

    answered = _run_on(gone.final_state, who, ticks=400, until=lambda s: TORSO in s.entities[body_id].equipment.slots)

    assert answered.final_state.entities[body_id].equipment.slots == {TORSO: "leather_armor"}


@pytest.mark.parametrize("who", KINDS)
def test_nobody_begins_to_change_gear_under_blows(who):
    """The whole path: a struck body with a live enemy beside it begins nothing. It does not show that the row refuses the start (here the comparison of the danger
    comes first); ``test_wear_start.py`` asks the action step itself."""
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


@pytest.mark.parametrize("carried,worn,worn_after", [("iron_sword", "wooden_staff", "wooden_staff"), ("apprentice_staff", "wooden_staff", "wooden_staff"),
                                                    ("apprentice_staff", None, "apprentice_staff")],
                         ids=["a_sword_worth_less_to_it", "another_staff_worth_the_same", "control_empty_handed_it_takes_the_staff"])
def test_a_caster_keeps_its_staff_for_anything_worth_no_more(carried, worn, worn_after):
    """A caster's blow is magical, so a staff's Attack adds nothing to it: one staff is worth as much as another."""
    bag = (carried,) if worn is None else (worn, carried)
    run = _run("guard", _scene("guard", *bag, worn={} if worn is None else {HAND: worn}, body_as=_mage()))

    assert [what for _, what, *_ in _puts(run)] == ([] if worn else [worn_after])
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
