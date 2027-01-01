"""Through the real kernel, default flags: a wolf bites and an orc strikes heavily, with skills their kinds' own rows offered them when they were made
(TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY). Control: the same bodies made from the same catalog without ``natural_skills`` never do."""
import dataclasses

import pytest

import src.content.common_knowledge_seed as seed
from src.content.resolver import EntityArchetypeResolver
from src.engine.power_judgement import judge_power
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
TICKS = 120
# name: (the attacker's archetype, its kind's skill, the target's kind, faction and archetype)
SCENES = {
    "wolf": ("hungry_wolf", "bite", ("human", "town_council", "village_worker")),
    "orc": ("orc_brute", "HEAVY_STRIKE", ("human", "town_council", "village_worker")),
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
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, hp=600, max_hp=600), biological=dataclasses.replace(body.biological, hunger=65.0))


def _world(attacker, target):
    kind, faction, archetype = target
    victim = make_entity(TARGET, kind=kind, pos=(1.0, 0.0), hp=500, max_hp=500, atk=10, def_stat=4, readiness=100, attack_range=1,
                         properties={"faction_id": faction, "archetype_id": archetype})
    return make_state(entities=[attacker, victim], tick=1, seed=SEED, world_time=1200)


@pytest.mark.parametrize("name", sorted(SCENES))
def test_a_kind_strikes_with_its_own_skill_and_without_the_offer_never(name, monkeypatch):
    archetype_id, skill, target = SCENES[name]
    offered = _attacker(archetype_id)
    with monkeypatch.context() as patched:
        plain_catalog = _WithoutNaturalSkills(seed.warmed_catalog())
        patched.setattr(seed, "_warm_catalog_provider", lambda: plain_catalog)
        unoffered = _attacker(archetype_id)

    def _staged(state, arm):
        attacker = state.entities[ATTACKER]
        assert judge_power(attacker, state.entities[TARGET], state).can_overcome, "the attacker must judge it can beat the target, or it never starts the fight"
        return set(attacker.identity.learned_skills) == ({skill} if arm == "treatment" else set())

    runs = run_with_control(
        lambda: _world(offered, target), ticks=TICKS, seed=SEED, flags=FLAGS, check_setup=_staged,
        stage_treatment=lambda state: state, stage_control=lambda state: _world(unoffered, target),
        trace=lambda state: (state.entities[ATTACKER].identity.cooldowns.get(skill, 0), state.entities[TARGET].combat.last_hit_attackers),
        observe=lambda final: final.entities[TARGET].combat.hp,
    )
    for run in (runs.treatment, runs.control):
        assert any(ATTACKER in attackers for _rest, attackers in run.trace), "the attacker must land a blow"
    assert any(rest > 0 for rest, _attackers in runs.treatment.trace)
    assert not any(rest > 0 for rest, _attackers in runs.control.trace)
    print(f"HP LEFT {name}: with the skill {runs.treatment.observed}, without {runs.control.observed}")
