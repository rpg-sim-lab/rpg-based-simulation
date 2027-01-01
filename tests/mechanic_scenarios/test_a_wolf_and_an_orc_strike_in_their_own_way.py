"""Through the real kernel, default flags: a wolf bites, an orc strikes heavily and a spirit bursts from two tiles away, with skills their kinds' own rows offered them
when they were made (TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY). Control: the same bodies made from the same catalog without ``natural_skills`` never do, and take
less health away with the same number of blows."""
import dataclasses

import pytest

import src.content.common_knowledge_seed as seed
from src.content.resolver import EntityArchetypeResolver
from src.engine.power_judgement import judge_power
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.observability import review_record
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity, make_state
from tests.helpers.graze import with_graze_chance
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
TICKS = 240
# name: (the attacker's archetype, its kind's skill, how many tiles away the target stands)
SCENES = {
    "wolf": ("hungry_wolf", "bite", 1.0),
    "orc": ("orc_brute", "HEAVY_STRIKE", 1.0),
    "spirit": ("spirit_guardian", "arcane_burst", 2.0),
}


class _WithoutNaturalSkills:
    """The warmed catalog, its species offering nothing."""

    def __init__(self, real):
        self._real = real

    def __getattr__(self, name):
        return getattr(self._real, name)

    def get_species(self, species_id):
        species = self._real.get_species(species_id)
        return None if species is None else species.model_copy(update={"natural_skills": []})


def _attacker(archetype_id):
    """A body made the way a catalog spawn is, made sturdy enough to fight the whole run and hungry enough for a wolf to hunt (past the hunting line, below weakness)."""
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(seed.warmed_catalog()).resolve(archetype_id))
    body = ArchetypeEntityFactory().build_entity(ATTACKER, contract, EntitySpawnContext(position=(0.0, 0.0)), SEED)
    body = dataclasses.replace(body, combat=dataclasses.replace(body.combat, hp=600, max_hp=600), biological=dataclasses.replace(body.biological, hunger=65.0))
    return choosing(body, TARGET)


def _world(attacker, distance):
    """The target stands and does nothing, so every blow of the run is the attacker's. It is never only grazed, so the two arms differ by the blows and not by luck."""
    victim = with_graze_chance(make_entity(TARGET, kind="human", pos=(distance, 0.0), hp=500, max_hp=500, atk=10, def_stat=4, readiness=100, attack_range=1,
                                           properties={"faction_id": "town_council", "archetype_id": "village_worker"}))
    return make_state(entities=[attacker, neither_steps_nor_strikes(victim)], tick=1, seed=SEED, world_time=1200)


@pytest.mark.parametrize("name", sorted(SCENES))
def test_a_kind_strikes_with_its_own_skill_and_without_the_offer_never(name, monkeypatch):
    archetype_id, skill, distance = SCENES[name]
    offered = _attacker(archetype_id)
    with monkeypatch.context() as patched:
        plain_catalog = _WithoutNaturalSkills(seed.warmed_catalog())
        patched.setattr(seed, "_warm_catalog_provider", lambda: plain_catalog)
        unoffered = _attacker(archetype_id)

    monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    marks = []
    real_marks = review_record._fight_marks

    def _kept(prior, current, update):
        rows = real_marks(prior, current, update)
        marks.extend(rows)
        return rows

    monkeypatch.setattr(review_record, "_fight_marks", _kept)

    def _staged(state, arm):
        attacker = state.entities[ATTACKER]
        assert judge_power(attacker, state.entities[TARGET], state).can_overcome, "the attacker must judge it can beat the target, or it never starts the fight"
        return set(attacker.identity.learned_skills) == ({skill} if arm == "treatment" else set())

    def _blows(_final):
        """The marks of this arm's run, the attacker's blows on the target; the next arm starts with none."""
        found = [mark for mark in marks if (mark["attacker"], mark["victim"]) == (ATTACKER, TARGET)]
        marks.clear()
        return found

    runs = run_with_control(
        lambda: _world(offered, distance), ticks=TICKS, seed=SEED, flags=FLAGS, check_setup=_staged,
        stage_treatment=lambda state: state, stage_control=lambda state: _world(unoffered, distance), observe=_blows,
    )
    struck, plain = runs.treatment.observed, runs.control.observed
    assert any(skill in mark.get("skills", ()) for mark in struck), "a fight mark must carry the kind's strike"
    assert not any(mark.get("skills") for mark in plain)
    count = min(len(struck), len(plain))
    assert count >= 3, f"both arms must land enough blows to compare: {len(struck)} and {len(plain)}"
    assert sum(mark["damage"] for mark in struck[:count]) > sum(mark["damage"] for mark in plain[:count]), f"{struck[:count]} against {plain[:count]}"
