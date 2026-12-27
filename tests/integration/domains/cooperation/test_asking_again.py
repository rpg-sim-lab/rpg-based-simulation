"""Real kernel, default flags: a body that asked somebody does not ask the same one again within a day, and finding nobody stores nothing.

The need is staged before every tick (the asker is kept badly wounded). In the first two scenes the asked bodies are already in a group, so no offer is
accepted and every offer runs out."""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.calendar import TICKS_PER_DAY
from src.core.state import AuthoritativeState
from src.core.strategic import ContractStatus, ObjectiveKind, ObjectiveState, ProjectKind, ProjectState
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG

SEED = 42
ASKER, FIRST, NEWCOMER = 1, 2, 3


def _body(entity_id, kind, x, **identity):
    builder = V2EntityBuilder(entity_id).kind(kind).location(float(x), 5.0).combat(hp=100, max_hp=100).lifecycle(active=True)
    return (builder.identity(**identity) if identity else builder).build()


def _walking_somewhere(strategic):
    """A walk with a place, so the asker has a task to tell."""
    objective = ObjectiveState(id="errand_step", kind=ObjectiveKind.REACH_LOCATION, target="errand", target_position=(20.0, 5.0))
    project = ProjectState(id="errand", kind=ProjectKind.COMBAT, objectives=[objective], active_objective_id=objective.id)
    return replace(strategic, projects={**strategic.projects, project.id: project}, current_project_id=project.id,
                   current_objective_id=objective.id)


def _stage(kernel, *, tick=None):
    """Keep the asker badly wounded, walking somewhere and everybody where it started; optionally move the clock."""
    state = kernel._state
    homes = {ASKER: (5.0, 5.0), FIRST: (6.0, 5.0), NEWCOMER: (4.0, 5.0)}
    entities = dict(state.entities)
    for entity_id, entity in list(entities.items()):
        combat = replace(entity.combat, hp=20 if entity_id == ASKER else 100)
        navigation = replace(entity.navigation, position=homes[entity_id], target=None)
        strategic = _walking_somewhere(entity.strategic) if entity_id == ASKER else entity.strategic
        entities[entity_id] = replace(entity, combat=combat, navigation=navigation, strategic=strategic)
    object.__setattr__(state, "entities", entities)
    if tick is not None:
        object.__setattr__(state, "tick", tick)


def _run(kernel, ticks):
    """Run ``ticks`` ticks; return the (target id, tick) of every offer the asker newly holds."""
    offers = []
    for _ in range(ticks):
        _stage(kernel)
        before = set(kernel._state.entities[ASKER].strategic.contracts)
        kernel.tick_once()
        contracts = kernel._state.entities[ASKER].strategic.contracts
        offers += [(contracts[c].target_id, contracts[c].created_tick) for c in sorted(set(contracts) - before)]
    return offers


def _kernel(entities):
    state = AuthoritativeState(entities={e.id: e for e in entities}, tick=1, seed=SEED)
    return Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})


@pytest.mark.parametrize("kind", ["HERO", "wolf"])
def test_the_same_body_is_asked_once_a_day_and_a_newcomer_is_asked(kind):
    kernel = _kernel([_body(ASKER, kind, 5), _body(FIRST, kind, 6, group_id=9)])
    try:
        assert [target for target, _ in _run(kernel, 60)] == [FIRST]

        object.__setattr__(kernel._state, "entities", {**kernel._state.entities, NEWCOMER: _body(NEWCOMER, kind, 4, group_id=9)})
        assert [target for target, _ in _run(kernel, 60)] == [NEWCOMER]

        _stage(kernel, tick=kernel._state.tick + TICKS_PER_DAY)
        assert FIRST in [target for target, _ in _run(kernel, 60)]
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["HERO", "wolf"])
def test_a_body_with_nobody_to_ask_stores_no_blocker(kind):
    kernel = _kernel([_body(ASKER, kind, 5)])
    try:
        assert _run(kernel, 500) == []
        strategic = kernel._state.entities[ASKER].strategic
        assert [b.id for b in strategic.blockers.values() if b.subject == "suitable_partner"] == []
        assert strategic.ask_again_at == {}
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["HERO", "wolf"])
def test_the_helper_holds_the_task_as_long_as_the_agreement(kind):
    kernel = _kernel([_body(ASKER, kind, 5), _body(FIRST, kind, 6)])
    try:
        _run(kernel, 60)
        (agreement,) = kernel._state.entities[ASKER].strategic.contracts.values()
        entry = kernel._state.entities[FIRST].strategic.agreed_tasks[agreement.id]
        assert (entry.asker_id, entry.until_tick, entry.task.place) == (ASKER, agreement.expiry_tick, (20.0, 5.0))

        _run(kernel, 100)
        assert agreement.id not in kernel._state.entities[FIRST].strategic.agreed_tasks
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["HERO", "wolf"])
def test_one_helper_serves_a_task_and_the_next_body_is_asked_when_the_agreement_ends(kind):
    """Nobody is in a group here, so the asked body accepts; the agreement runs out by itself."""
    kernel = _kernel([_body(ASKER, kind, 5), _body(FIRST, kind, 6), _body(NEWCOMER, kind, 4)])

    def agreements():
        return [(c.target_id, c.status) for _, c in sorted(kernel._state.entities[ASKER].strategic.contracts.items())]

    try:
        assert [target for target, _ in _run(kernel, 60)] == [FIRST]  # two willing neighbours, one is asked
        assert agreements() == [(FIRST, ContractStatus.ACTIVE)]

        offers = []
        for _ in range(100):
            offers += _run(kernel, 1)
            if agreements()[0][1] != ContractStatus.ACTIVE:
                break
            assert offers == []  # while the agreement lives, nobody else is asked for the task
        assert agreements()[0] == (FIRST, ContractStatus.FULFILLED)

        offers += _run(kernel, 5)
        assert [target for target, _ in offers] == [NEWCOMER]
    finally:
        kernel.shutdown()
