"""Through the real kernel, default flags: magic users cast and guards slash (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC). Every body comes from the production factory.

An apprentice, a druid, a mage and a spirit each meet a wolf walking up from 8 tiles, with real swings. Control: the same body from the same catalog without its special attack strikes
physically, beside the wolf. Where a scene is about the ordinary attack, the body's skills are taken away, so that a spell on the skill row does not stand in for it.

The other scenes ask what is struck, not when, so their blows land at once."""
import dataclasses

import pytest

import src.content.common_knowledge_seed as seed
from src.content.resolver import EntityArchetypeResolver
from src.core.models.inventory import ItemStack
from src.core.state import EquipSlot
from src.core.updates import EntityUpdate, EquipmentUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.observability.review_record import _fight_marks
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity, make_state
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import scenario_kernel

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
BODY, FOE = 1, 2
TICKS = 160
FLAGS = {"no_frame_pacing": True, "no_replay": True}


def _made(entity_id, archetype_id, position, *, held=None, bag=()):
    """A body of the archetype with ``held`` in its hand and only ``held`` and ``bag`` in its bag."""
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(seed.warmed_catalog()).resolve(archetype_id))
    body = ArchetypeEntityFactory().build_entity(entity_id, contract, EntitySpawnContext(position=position), SEED)
    items = [ItemStack(item_id=item_id, quantity=1) for item_id in (*(() if held is None else (held,)), *bag)]
    body = dataclasses.replace(body, inventory=dataclasses.replace(body.inventory, items=items))
    if held is None:
        return body
    equip = EntityUpdate(entity_id=entity_id, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: held}))
    state = make_state(entities=[body], tick=1, seed=SEED, world_time=1200)
    return ApplyPath.apply_partial(state, StateUpdate(entity_updates={entity_id: equip})).entities[entity_id]


def _sturdy(body, *, skills=(), **combat):
    body = dataclasses.replace(body, combat=dataclasses.replace(body.combat, hp=600, max_hp=600, **combat))
    return dataclasses.replace(body, identity=dataclasses.replace(body.identity, learned_skills=frozenset(skills)),
                               stamina=dataclasses.replace(body.stamina, current=500.0, max_stamina=500.0))


def _wolf(*, still):
    wolf = _sturdy(_made(FOE, "hungry_wolf", (8.0, 0.0)))
    wolf = dataclasses.replace(wolf, biological=dataclasses.replace(wolf.biological, hunger=65.0))
    return neither_steps_nor_strikes(wolf) if still else choosing(wolf, BODY)


def _run(monkeypatch, body, foe, *, enough, ticks=TICKS):
    """Until ``enough`` of the body's landed blows: each blow's fight mark with the tiles between the two, the tiles at each swing's start by what is swung, and the final body."""
    marks, begun = [], {}
    original = ApplyPath.apply_generation

    def apart(state):
        here, there = (state.entities[i].navigation.position for i in (BODY, FOE))
        return abs(here[0] - there[0]) + abs(here[1] - there[1])

    def apply_generation(state, refined, *args, **kwargs):
        after = original(state, refined, *args, **kwargs)
        marks.extend((mark, apart(after)) for mark in _fight_marks(state, after, refined) if mark["attacker"] == BODY)
        return after

    monkeypatch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
    world = make_state(entities=[choosing(body, FOE), foe], tick=1, seed=SEED, world_time=1200)
    kernel = scenario_kernel(world, seed=SEED, flags=FLAGS)
    try:
        for _ in range(ticks):
            kernel.tick_once()
            record = kernel.state.entities[BODY].action
            if record is not None:
                begun.setdefault(record.what, apart(kernel.state))
            if enough([mark for mark, _ in marks]):
                break
        final = kernel.state.entities[BODY]
    finally:
        kernel.shutdown()
    assert enough([mark for mark, _ in marks]), f"the body never struck what the scene waits for: {marks}"
    return marks, begun, final


def _without_special(monkeypatch, archetype_id):
    cat = seed.warmed_catalog()
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: cat)  # a Kernel installs a fresh catalog when it is built; the row without the attack is read from this one
    monkeypatch.setitem(cat.entity_archetypes, archetype_id, cat.entity_archetypes[archetype_id].model_copy(update={"special_attack": None}))


# archetype: (weapon in hand, its special attack, the blow without it)
CASTERS = {
    "apprentice_mage": ("wooden_staff", "spark", "staff_blow"),
    "forest_druid": ("wooden_staff", "thorn_shot", "staff_blow"),
    "arcane_mage": ("wooden_staff", "arcane_bolt", "staff_blow"),
    "spirit_guardian": (None, "cold_touch", "fists"),
}


def _first_at_the_wolf(monkeypatch, archetype_id):
    held = CASTERS[archetype_id][0]
    body = _sturdy(_made(BODY, archetype_id, (0.0, 0.0), held=held))
    marks, begun, _final = _run(monkeypatch, body, _wolf(still=False), enough=bool)
    mark, apart = marks[0]
    return mark["normal_attacks"], apart, begun[mark["normal_attacks"][0]]


def test_an_apprentice_begins_its_spark_before_the_wolf_is_beside_it(monkeypatch):
    attacks, _landed, begun = _first_at_the_wolf(monkeypatch, "apprentice_mage")
    assert (attacks, begun > 1.0) == (["spark"], True), f"begun at {begun}"


@pytest.mark.parametrize("archetype_id", ["forest_druid", "arcane_mage"])
def test_a_longer_reach_lands_before_the_wolf_is_beside_it(monkeypatch, archetype_id):
    attacks, landed, _begun = _first_at_the_wolf(monkeypatch, archetype_id)
    assert (attacks, landed > 1.0) == ([CASTERS[archetype_id][1]], True), f"landed at {landed}"


def test_a_spirit_touches_the_wolf_only_beside_it(monkeypatch):
    attacks, landed, _begun = _first_at_the_wolf(monkeypatch, "spirit_guardian")
    assert (attacks, landed <= 1.0) == (["cold_touch"], True), f"landed at {landed}"


@pytest.mark.parametrize("archetype_id", sorted(CASTERS))
def test_without_its_special_attack_the_same_body_strikes_beside_the_wolf(monkeypatch, archetype_id):
    _without_special(monkeypatch, archetype_id)
    attacks, landed, begun = _first_at_the_wolf(monkeypatch, archetype_id)
    assert (attacks, landed <= 1.0, begun <= 1.0) == ([CASTERS[archetype_id][2]], True, True), f"begun at {begun}, landed at {landed}"


def test_zz_temporary_diagnosis(monkeypatch):
    from tests.helpers.clock import DAWN_WORLD_TIME
    from tests.helpers.lone_strike import first_hit
    from tests.helpers.scenario import compile_world, empty_inventories, run_scenario
    from tests.helpers.staging import at_time, stage
    from tests.mechanic_scenarios.test_a_staff_keeps_a_casters_reach import _alone, _given

    lines = []
    for world_id, archetype, staff, reach in (("generated_frontier_3_42", "apprentice_mage", "wooden_staff", 2), ("frontier_marches", "lizardfolk_shaman", "apprentice_staff", 3)):
        for item in (staff, None):
            staged = stage(empty_inventories, _alone(archetype), at_time(DAWN_WORLD_TIME), *(() if item is None else (_given(item),)))
            body = run_scenario(staged(compile_world(world_id)), ticks=30, observe=lambda s: next(iter(s.entities.values()))).observed
            try:
                hit = first_hit(body, distance=reach if item else 1)
            except AssertionError as err:
                hit = str(err)[:60]
            c = body.combat
            lines.append(f"STAFF {archetype} {item}: rng={c.range} atk={c.atk} worn={dict(body.equipment.slots)} int={body.attributes.intelligence} hit={hit}")
    original = ApplyPath.apply_generation
    for special in (True, False):
        for archetype, (held, _row, _basic) in sorted(CASTERS.items()):
            with monkeypatch.context() as patch:
                if not special:
                    _without_special(patch, archetype)
                marks, trail, begun = [], [], []

                def apply_generation(state, refined, *args, **kwargs):
                    after = original(state, refined, *args, **kwargs)
                    marks.extend((m.get("normal_attacks"), m.get("skills"), after.tick) for m in _fight_marks(state, after, refined) if m["attacker"] == BODY)
                    return after

                patch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
                body = _sturdy(_made(BODY, archetype, (0.0, 0.0), held=held))
                kernel = scenario_kernel(make_state(entities=[choosing(body, FOE), _wolf(still=False)], tick=1, seed=SEED, world_time=1200), seed=SEED, flags=FLAGS)
                try:
                    for tick in range(60):
                        kernel.tick_once()
                        me, him = (kernel.state.entities[i] for i in (BODY, FOE))
                        spot = (int(me.navigation.position[0]), int(him.navigation.position[0]))
                        if me.action is not None and not begun:
                            begun.append((me.action.what, spot, tick))
                        if not trail or trail[-1][1] != spot:
                            trail.append((tick, spot))
                        if marks:
                            break
                finally:
                    kernel.shutdown()
                lines.append(f"WOLF {archetype} special={special}: begun={begun} mark={marks[:1]} at={trail[-1]} trail={trail[:7]} rng={body.combat.range}")
    pytest.fail("\n".join(lines), pytrace=False)


@pytest.mark.usefixtures("blows_land_at_once")
def test_a_mage_stops_at_its_reach_and_casts_without_walking_up(monkeypatch):
    body = _sturdy(_made(BODY, "arcane_mage", (0.0, 0.0), held="wooden_staff"))
    marks, _begun, final = _run(monkeypatch, body, _wolf(still=True), enough=bool)
    assert (marks[0][0]["normal_attacks"], marks[0][1], final.navigation.position) == (["arcane_bolt"], 4.0, (4.0, 0.0))


def _goblin(*, armour):
    return make_entity(FOE, kind="goblin", pos=(1.0, 0.0), atk=1, def_stat=armour, hp=600, max_hp=600, readiness=0.0, attack_range=1,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})


@pytest.mark.usefixtures("blows_land_at_once")
@pytest.mark.parametrize("archetype_id, held, bag, row_id", [
    ("arcane_mage", "wooden_staff", ("iron_sword",), "arcane_bolt"),  # keeps the staff
    ("arcane_mage", "iron_sword", (), "sword_blow"),
    ("arcane_mage", None, (), "fists"),
    ("frontier_guard", "wooden_staff", (), "staff_blow"),
    ("frontier_guard", "iron_sword", ("apprentice_staff",), "slash"),  # keeps the sword
])
def test_the_hand_decides_what_a_body_strikes_with(monkeypatch, archetype_id, held, bag, row_id):
    body = _sturdy(_made(BODY, archetype_id, (0.0, 0.0), held=held, bag=bag))
    marks, _begun, final = _run(monkeypatch, body, _goblin(armour=0), enough=bool)
    assert (marks[0][0]["normal_attacks"], final.equipment.slots.get(EquipSlot.MAIN_HAND)) == ([row_id], held)


def _cast(mark):
    return "fireball" in mark.get("skills", ())


@pytest.mark.usefixtures("blows_land_at_once")
@pytest.mark.parametrize("held, between", [("iron_sword", "slash"), ("wooden_staff", "staff_blow")])
def test_a_guard_who_knows_fireball_casts_it_at_armour_and_strikes_in_between(monkeypatch, held, between):
    body = _sturdy(_made(BODY, "frontier_guard", (0.0, 0.0), held=held), skills=("fireball",), atk=30)
    marks, _begun, _final = _run(monkeypatch, body, _goblin(armour=60), ticks=600,
                                 enough=lambda found: any(map(_cast, found)) and any("normal_attacks" in mark for mark in found))
    assert {row for mark, _ in marks for row in mark.get("normal_attacks", ())} == {between}


@pytest.mark.usefixtures("blows_land_at_once")
def test_the_same_guard_slashes_a_lightly_armoured_foe_and_casts_nothing(monkeypatch):
    body = _sturdy(_made(BODY, "frontier_guard", (0.0, 0.0), held="iron_sword"), skills=("fireball",), atk=30)
    marks, _begun, _final = _run(monkeypatch, body, _goblin(armour=0), ticks=600, enough=lambda found: len(found) >= 3)
    assert [(mark.get("normal_attacks"), _cast(mark)) for mark, _ in marks] == [(["slash"], False)] * len(marks)
