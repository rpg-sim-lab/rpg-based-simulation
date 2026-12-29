"""TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP, through the real kernel: there is no free blow.

Two pairs of kinds in the CONFLICT-04 arena: a wolf beside a human, and an orc beside a goblin. No decision lands on either body (the tactical pass is
stood in by a no-op), so only the movement phase walking a stored target moves them and only the staged swing strikes.

- Leaving: the one that walks away from an adjacent enemy with a full bar loses no health by the step.
- Chase: the pursuer follows and swings every tick; it lands at most one blow per filled readiness bar (the control: it does land blows).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.movement_modes import MovementMode
from src.core.state import TaskComponent
from src.core.updates import EntityUpdate
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
LEAVER, PURSUER = 2, 1
START, BESIDE = (1.0, 2.0), (1.0, 1.0)
FAR = (1.0, 40.0)
PAIRS = [pytest.param("human", "wolf", id="wolf-after-human"), pytest.param("goblin_warrior", "orc_warrior", id="orc-after-goblin")]


def _state(leaver_kind: str, pursuer_kind: str, *, leaver_target, readiness_speed: float):
    state = empty_inventories(compile_world(WORLD_ID))
    (region_id, region), = state.regions.items()
    state = replace(state, regions={region_id: replace(region, bounds=(0, 0, 3, 60))}, _regions_global_bounds=None)
    staged = {}
    for eid, kind, pos, target in ((LEAVER, leaver_kind, START, leaver_target), (PURSUER, pursuer_kind, BESIDE, None)):
        body = state.entities[eid]
        staged[eid] = replace(
            body, kind=kind, task=TaskComponent(work_kind="ENTITY_ACT", payload={}),
            navigation=replace(body.navigation, position=pos, target=target, movement_mode=MovementMode.PURSUE),
            combat=replace(body.combat, hp=5000, max_hp=5000, readiness=100.0, readiness_speed=readiness_speed, atk=60, range=1),
        )
    object.__setattr__(state, "entities", staged)
    object.__setattr__(state, "feature_flags", {**(state.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": "OFF"})
    return state


@pytest.fixture
def no_decisions(monkeypatch):
    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(lambda st, entity, *a, **kw: EntityUpdate(entity_id=entity.id)))
    monkeypatch.setattr(MovementCandidateSelector, "engaged_adjacent_hostile", staticmethod(lambda *a, **k: False))  # the hold of a tile, not under test


def _row(state):
    leaver, pursuer = state.entities[LEAVER], state.entities[PURSUER]
    return tuple(leaver.navigation.position), leaver.combat.hp, pursuer.combat.readiness


@pytest.mark.parametrize("leaver_kind, pursuer_kind", PAIRS)
def test_a_step_away_from_an_adjacent_enemy_costs_no_health(no_decisions, leaver_kind, pursuer_kind):
    run = run_scenario(_state(leaver_kind, pursuer_kind, leaver_target=FAR, readiness_speed=2.0), ticks=12, observe=_row, trace=_row)
    assert run.observed[0] != START, "setup: the body did not leave"
    assert {hp for _, hp, _ in run.trace} == {5000}, "the step itself cost health"


@pytest.mark.parametrize("leaver_kind, pursuer_kind", PAIRS)
def test_a_chase_gives_at_most_one_blow_per_filled_bar(monkeypatch, no_decisions, leaver_kind, pursuer_kind):
    from src.core.updates import NavigationUpdate, TaskUpdate

    def chase(st, entity, *a, **kw):
        if entity.id != PURSUER:
            return EntityUpdate(entity_id=entity.id)
        leaver = st.entities[LEAVER]
        if entity.combat.readiness >= 100.0 and abs(leaver.navigation.position[1] - entity.navigation.position[1]) <= 1:
            return EntityUpdate(entity_id=PURSUER, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": LEAVER}))
        return EntityUpdate(entity_id=PURSUER, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_id": LEAVER}),
                            navigation=NavigationUpdate(target_set=leaver.navigation.position, movement_mode_set=MovementMode.PURSUE))

    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(chase))
    ticks, speed = 60, 5.0  # a bar fills in 20 ticks
    run = run_scenario(_state(leaver_kind, pursuer_kind, leaver_target=FAR, readiness_speed=speed), ticks=ticks, observe=_row, trace=_row)
    hps = [5000] + [hp for _, hp, _ in run.trace]
    blows = sum(1 for before, after in zip(hps, hps[1:]) if after < before)
    assert blows >= 1, "control: the pursuer never struck"
    assert blows <= 1 + int(ticks * speed // 100), f"{blows} blows in {ticks} ticks: more than one per filled bar"
