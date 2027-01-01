"""Through the real kernel, default flags, real swings: an apprentice with a staff and a wolf walking up from 8 tiles. Its first blow is its spark, magical, landed before the wolf
is beside it (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC). Control: the same body from the same catalog without its special attack clubs with the staff, beside the wolf.

The staff is put in its hand here: this scene is about the blow, not about the choice of gear."""
import dataclasses

import pytest

import src.content.common_knowledge_seed as seed
from src.content.resolver import EntityArchetypeResolver
from src.core.state import EquipSlot
from src.core.updates import EntityUpdate, EquipmentUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.observability.review_record import _fight_marks
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_state
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import scenario_kernel

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
MAGE, WOLF = 1, 2
TICKS = 160
FLAGS = {"no_frame_pacing": True, "no_replay": True}


def _made(entity_id, archetype_id, position):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(seed.warmed_catalog()).resolve(archetype_id))
    return ArchetypeEntityFactory().build_entity(entity_id, contract, EntitySpawnContext(position=position), SEED)


def _sturdy(body):
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, hp=600, max_hp=600))


def _world():
    """The mage has chosen the wolf and stands with its staff; the wolf has chosen the mage and walks up."""
    mage = _sturdy(_made(MAGE, "apprentice_mage", (0.0, 0.0)))
    state = make_state(entities=[mage], tick=1, seed=SEED, world_time=1200)
    equip = EntityUpdate(entity_id=MAGE, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: "wooden_staff"}))
    mage = ApplyPath.apply_partial(state, StateUpdate(entity_updates={MAGE: equip})).entities[MAGE]
    wolf = _sturdy(_made(WOLF, "hungry_wolf", (8.0, 0.0)))
    wolf = dataclasses.replace(wolf, biological=dataclasses.replace(wolf.biological, hunger=65.0))
    return make_state(entities=[choosing(mage, WOLF), choosing(wolf, MAGE)], tick=1, seed=SEED, world_time=1200)


def _first_blow(monkeypatch):
    """The mage's first landed blow: its fight mark and the tiles between the two when it landed."""
    marks = []
    original = ApplyPath.apply_generation

    def apply_generation(state, refined, *args, **kwargs):
        after = original(state, refined, *args, **kwargs)
        for mark in _fight_marks(state, after, refined):
            if mark["attacker"] == MAGE:
                here, there = (after.entities[i].navigation.position for i in (MAGE, WOLF))
                marks.append((mark, abs(here[0] - there[0]) + abs(here[1] - there[1])))
        return after

    monkeypatch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
    kernel = scenario_kernel(_world(), seed=SEED, flags=FLAGS)
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            if marks:
                break
    finally:
        kernel.shutdown()
    assert marks, "the apprentice never landed a blow"
    return marks[0]


def test_an_apprentice_sparks_the_wolf_before_it_is_beside_it(monkeypatch):
    mark, apart = _first_blow(monkeypatch)
    assert (mark["normal_attacks"], apart > 1.0) == (["spark"], True), f"{mark} at {apart}"


def test_without_its_special_attack_the_same_apprentice_clubs_beside_the_wolf(monkeypatch):
    cat = seed.warmed_catalog()
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: cat)  # a Kernel installs a fresh catalog when it is built; the row without the attack is read from this one
    monkeypatch.setitem(cat.entity_archetypes, "apprentice_mage", cat.entity_archetypes["apprentice_mage"].model_copy(update={"special_attack": None}))
    mark, apart = _first_blow(monkeypatch)
    assert (mark["normal_attacks"], apart <= 1.0) == (["staff_blow"], True), f"{mark} at {apart}"
