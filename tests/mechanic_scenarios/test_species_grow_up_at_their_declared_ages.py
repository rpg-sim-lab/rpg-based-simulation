"""In a running kernel each species grows up at its own declared adult age; declared the same, they grow up together."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.warmup import ContentWarmupService
from src.core.calendar import TICKS_PER_DAY
from src.engine.behavior_consumers import get_catalog
from src.core.state import LifeStage
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
HUMAN, WOLF = 1, 2
RUN_TICKS = 40


def _stages_after_the_run(monkeypatch, adult_days: dict[str, int]) -> dict[int, LifeStage]:
    """Two children ten ticks short of one day old, after the run, with each species' adult age declared as given."""
    warmup = ContentWarmupService.warmup

    def warmup_then_declare(repo=None):
        warmup(repo)
        species = get_catalog().species
        for species_id, days in adult_days.items():
            declared = species[species_id].life_stages.model_copy(update={"adult": days})
            monkeypatch.setitem(species, species_id, species[species_id].model_copy(update={"life_stages": declared}))

    monkeypatch.setattr(ContentWarmupService, "warmup", staticmethod(warmup_then_declare))
    # The run binds the changed ages to this catalog object; undoing this puts the earlier binding back.
    monkeypatch.setattr("src.content.life_stages._BOUND", None)
    children = [
        make_entity(i, kind=kind, pos=(float(i * 40), 5.0), properties={})
        for i, kind in ((HUMAN, "human"), (WOLF, "wolf"))
    ]
    children = [_as_child(c, TICKS_PER_DAY - 10) for c in children]

    def stages(state):
        return {i: state.entities[i].identity.life_stage for i in (HUMAN, WOLF)}

    return run_scenario(make_state(entities=children, tick=1, seed=SEED), ticks=RUN_TICKS, observe=stages, seed=SEED, flags=FLAGS).observed


def _as_child(body, age_ticks):
    return dataclasses.replace(body, identity=dataclasses.replace(body.identity, life_stage=LifeStage.CHILD),
                               lifecycle=dataclasses.replace(body.lifecycle, age_ticks=age_ticks))


@pytest.mark.parametrize("adult_days, wolf_stage", [
    ({"human": 1, "wolf": 2}, LifeStage.CHILD),
    ({"human": 1, "wolf": 1}, LifeStage.ADULT),
], ids=["different-ages", "equal-control"])
def test_each_species_grows_up_at_its_declared_adult_age(monkeypatch, adult_days, wolf_stage):
    stages = _stages_after_the_run(monkeypatch, adult_days)
    assert stages == {HUMAN: LifeStage.ADULT, WOLF: wolf_stage}
