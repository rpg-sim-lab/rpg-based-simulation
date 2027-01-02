"""The birth gift in a scenario checkpoint (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND): an older one's six multipliers, on a body and on a pregnancy,
load as no gift and the mother still bears; a saved rank with no row is refused, naming where it is."""
from __future__ import annotations

import dataclasses
import pickle

import pytest

from src.core.birth_gift import (
    BirthGift,
    UnknownBirthRankError,
    UnknownBirthTraitError,
)
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.pregnancy import PregnancyState
from src.core.state import (
    AuthoritativeState,
    LifecycleComponent,
    LifeStage,
)
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import check_birth_gifts
from src.engine.scenario_checkpoint import ScenarioCheckpointer
from src.systems.lifecycle_systems.genetics import GeneticProfile
from src.systems.world_systems.generator import EntityGenerator
from src.world.births import BirthService
from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401
from tests.unit.engine.checkpoint_helpers import (
    current_schema,
    write_checkpoint,
)

pytestmark = pytest.mark.usefixtures("remove_restored_run_dirs")


def _body(entity_id):
    return V2EntityBuilder(entity_id).kind("human").location(5.0, 5.0).identity(role=EntityRole.CITIZEN, life_stage=LifeStage.ADULT).build()


def _carrying(father_gift=None, mother_gift=None):
    """A mother whose litter of one is due at the state's tick, and the father."""
    mother = _body(1)
    pregnancy = PregnancyState(father_entity_id=2, conceived_tick=30, due_tick=2430, litter_size=1, father_gift=father_gift)
    mother = dataclasses.replace(mother, lifecycle=dataclasses.replace(mother.lifecycle, pregnancy=pregnancy, birth_gift=mother_gift))
    return AuthoritativeState(tick=2430, seed=42, entities={1: mother, 2: _body(2)}, next_entity_id=3)


def _restore(path_dir, state, schema, monkeypatch):
    """``state`` written to a checkpoint with ``schema`` and restored; returns the state the kernel is built on."""
    import src.engine.kernel as kernel_module
    from src.scenarios.schema import SimulationScenarioDefinition

    seen = {}

    class RecordingKernel:
        def __init__(self, profile, state, rng, *a, **k):
            seen["state"] = state
            self._run_id = "no_run_folder_fake_kernel"  # the restore wrapper of remove_restored_run_dirs reads it

    monkeypatch.setattr(kernel_module, "Kernel", RecordingKernel)
    path = write_checkpoint(path_dir / "c.bin", pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL), "s", schema)
    spec = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    ScenarioCheckpointer.restore(path, spec)
    return seen["state"]


def test_an_old_checkpoint_with_six_multipliers_loads_as_no_gift_and_the_mother_still_bears(tmp_path, monkeypatch):
    state = _carrying()
    mother = state.entities[1]
    # A record unpickles by position, so what an old file saved under the old name arrives in the new slot.
    object.__setattr__(mother.lifecycle, "birth_gift", GeneticProfile(strength_mult=1.2))
    object.__setattr__(mother.lifecycle.pregnancy, "father_gift", GeneticProfile(agility_mult=0.9))
    schema = current_schema(state)
    # The dict an old record had cached travels in its pickle, under the old name.
    object.__setattr__(mother.lifecycle, "_canonical_cache", {"genetic_profile": None})
    renames = {"birth_gift": "genetic_profile", "father_gift": "father_genetic_profile"}
    old_schema = {key: [renames.get(name, name) for name in names] for key, names in schema.items() if not key.endswith(".GeneticProfile")}
    assert any("genetic_profile" in names for names in old_schema.values()) and any("father_genetic_profile" in names for names in old_schema.values())

    loaded = _restore(tmp_path, state, old_schema, monkeypatch)

    assert loaded.entities[1].lifecycle.birth_gift is None
    assert loaded.entities[1].lifecycle.pregnancy.father_gift is None
    saved = loaded.entities[1].lifecycle.to_canonical_dict()
    assert "genetic_profile" not in saved and saved["birth_gift"] is None
    generator = EntityGenerator(seed=loaded.seed + loaded.tick)
    generator._last_id = loaded.next_entity_id - 1
    (child,) = BirthService.process_births(loaded, generator).entities_add
    assert child.lifecycle.birth_gift is not None


def test_a_saved_gift_loads_unchanged(tmp_path, monkeypatch):
    state = _carrying(father_gift=BirthGift("gifted"), mother_gift=BirthGift("excellent"))
    loaded = _restore(tmp_path, state, current_schema(state), monkeypatch)
    assert loaded.entities[1].lifecycle.birth_gift == BirthGift("excellent")
    assert loaded.entities[1].lifecycle.pregnancy.father_gift == BirthGift("gifted")


def test_a_checkpoint_from_before_the_traits_loads_with_none_and_the_mother_still_bears(tmp_path, monkeypatch):
    state = _carrying(father_gift=BirthGift("gifted"), mother_gift=BirthGift("excellent"))
    expected = CanonicalStateHasher.get_hash(_carrying(father_gift=BirthGift("gifted"), mother_gift=BirthGift("excellent")))
    mother = state.entities[1]
    schema = current_schema(state)
    old_schema = {key: [name for name in names if not (key.endswith(".BirthGift") and name == "traits")] for key, names in schema.items()}
    assert old_schema != schema
    # What an old file holds: the slot unset, and the kept canonical forms naming the rank alone.
    for gift in (mother.lifecycle.birth_gift, mother.lifecycle.pregnancy.father_gift):
        object.__delattr__(gift, "traits")
    old_lifecycle = {**dataclasses.replace(mother.lifecycle, birth_gift=None, pregnancy=None).to_canonical_dict(), "birth_gift": {"rank": "excellent"}}
    object.__setattr__(mother.lifecycle, "_canonical_cache", old_lifecycle)

    loaded = _restore(tmp_path, state, old_schema, monkeypatch)

    assert loaded.entities[1].lifecycle.birth_gift == BirthGift("excellent")
    assert loaded.entities[1].lifecycle.pregnancy.father_gift == BirthGift("gifted")
    assert loaded.entities[1].lifecycle.to_canonical_dict()["birth_gift"] == {"rank": "excellent", "traits": ()}
    assert CanonicalStateHasher.get_hash(loaded) == expected
    generator = EntityGenerator(seed=loaded.seed + loaded.tick)
    generator._last_id = loaded.next_entity_id - 1
    (child,) = BirthService.process_births(loaded, generator).entities_add
    assert child.lifecycle.birth_gift is not None


@pytest.mark.parametrize("gifts, where", [
    ({"mother_gift": BirthGift("common", ("wings",))}, "'wings' on entity 1,"),
    ({"father_gift": BirthGift("common", ("wings",))}, "'wings' on entity 1 pregnancy, the father's gift"),
])
def test_a_trait_without_a_row_is_refused_and_named(tmp_path, monkeypatch, gifts, where):
    state = _carrying(**gifts)
    with pytest.raises(UnknownBirthTraitError, match=where):
        _restore(tmp_path, state, current_schema(state), monkeypatch)


@pytest.mark.parametrize("gifts, where", [
    ({"mother_gift": BirthGift("mythic")}, "'mythic' on entity 1,"),
    ({"father_gift": BirthGift("mythic")}, "'mythic' on entity 1 pregnancy, the father's gift"),
])
def test_a_rank_without_a_row_is_refused_and_named(tmp_path, monkeypatch, gifts, where):
    state = _carrying(**gifts)
    with pytest.raises(UnknownBirthRankError, match=where) as err:
        _restore(tmp_path, state, current_schema(state), monkeypatch)
    assert isinstance(err.value, ValueError)  # the restore route answers ValueError as a client error


def test_a_state_with_no_gift_passes_the_rank_check():
    state = _carrying()
    check_birth_gifts(state)
    assert "birth_gift" in LifecycleComponent().to_canonical_dict()
