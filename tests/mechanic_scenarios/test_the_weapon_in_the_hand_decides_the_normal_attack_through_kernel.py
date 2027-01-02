"""Through the real kernel, default flags, real swings: the weapon type in the hand decides the normal attack (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK).

A test catalog gives one archetype a special attack: a cast for the staff, or an edge for sword and axe. With any other weapon it gives the basic blow of that weapon. Control: the
same body without a special attack gives basic blows only."""
from dataclasses import replace

import pytest

from src.content import blow_settings
from src.content.common_knowledge_seed import warmed_catalog
from src.core.state import EquipSlot
from src.engine.apply import ApplyPath
from src.observability.review_record import _fight_marks
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import scenario_kernel

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
ATTACKER, TARGET = 1, 2
ARCHETYPE = "village_worker"
# special attack of the test catalog: id, sort, the weapon types its row lists
SPECIALS = {"cast": ("test_cast", "magical", ["staff"]), "edge": ("test_edge", "physical", ["sword", "axe"])}
CASES = [
    ("cast", "apprentice_staff", "test_cast"), ("cast", "iron_sword", "sword_blow"), ("cast", "venom_dagger", "dagger_blow"), ("cast", None, "fists"),
    ("edge", "iron_sword", "test_edge"), ("edge", "ember_axe", "test_edge"), ("edge", "apprentice_staff", "staff_blow"),
    (None, "apprentice_staff", "staff_blow"), (None, "iron_sword", "sword_blow"), (None, "ember_axe", "axe_blow"),
]


def _give_special(monkeypatch, name):
    row_id, sort, weapon_types = SPECIALS[name]
    cat = warmed_catalog()
    monkeypatch.setattr(blow_settings, "warmed_catalog", lambda: cat)  # a Kernel installs a fresh catalog when it is built; the attacks are read from this one
    row = cat.normal_attacks["sword_blow"].model_copy(update={"id": row_id, "special": True, "sort": sort, "weapon_types": weapon_types, "strength": 1.5})
    monkeypatch.setitem(cat.normal_attacks, row_id, row)
    monkeypatch.setitem(cat.entity_archetypes, ARCHETYPE, cat.entity_archetypes[ARCHETYPE].model_copy(update={"special_attack": row_id}))


def _attacker(weapon):
    body = make_entity(ATTACKER, kind="human", pos=(0.0, 0.0), atk=12, hp=100000, max_hp=100000, readiness=100.0, attack_range=1,
                       properties={"faction_id": "town_council", "archetype_id": ARCHETYPE})
    slots = {} if weapon is None else {EquipSlot.MAIN_HAND: weapon}
    return replace(body, equipment=replace(body.equipment, slots=slots, durability={slot: 100.0 for slot in slots}))


def _first_blow(monkeypatch, weapon):
    """The fight mark of the attacker's first landed blow, its swing's record and its weapon's durability afterwards."""
    target = make_entity(TARGET, kind="goblin", pos=(1.0, 0.0), atk=1, def_stat=0, hp=100000, max_hp=100000, readiness=0.0, attack_range=1,
                         properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})
    marks = []
    original = ApplyPath.apply_generation

    def apply_generation(state, refined, *args, **kwargs):
        after = original(state, refined, *args, **kwargs)
        marks.extend(mark for mark in _fight_marks(state, after, refined) if mark["attacker"] == ATTACKER)
        return after

    monkeypatch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
    kernel = scenario_kernel(make_state(entities=[_attacker(weapon), target], tick=1, seed=SEED, world_time=1200), seed=SEED,
                             flags={"no_frame_pacing": True, "no_replay": True})
    try:
        swings = set()
        for _ in range(80):
            kernel.tick_once()
            record = kernel.state.entities[ATTACKER].action
            if record is not None:
                swings.add(record.what)
            if marks:
                break
        assert marks, "the attacker never landed a blow"
        return marks[0], swings, kernel.state.entities[ATTACKER].equipment.durability.get(EquipSlot.MAIN_HAND)
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("special, weapon, row_id", CASES)
def test_the_normal_attack_follows_the_weapon_in_the_hand(monkeypatch, special, weapon, row_id):
    if special is not None:
        _give_special(monkeypatch, special)
    mark, swings, durability = _first_blow(monkeypatch, weapon)
    assert (mark["normal_attacks"], "skills" in mark, swings) == ([row_id], False, {row_id})
    if weapon is not None:  # a magical blow does not wear the weapon, a physical one does
        assert (durability == 100.0) is (row_id == "test_cast")
