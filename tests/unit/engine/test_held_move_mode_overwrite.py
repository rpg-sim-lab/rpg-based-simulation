"""TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED (divergence 2.272): an update that changes the movement mode of a body holding
ENTITY_MOVE, and decides no task, ends the held move in the apply path. Left held, the task re-emits its old point over the new walk and the mode read by
``tracked_move_kind`` no longer tracks, so neither the cadence wake nor the dead-target completion fires. A held move also owns the direction: the strategic
pass's two town fallbacks stay quiet while one is held."""
from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
from typing import Callable, Optional

import pytest

from src.core.approach_memory import ApproachMemory
from src.core.builder import V2EntityBuilder
from src.core.inventory import ItemStack
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of, ungated_purpose
from src.core.state import AuthoritativeState, EntityState, TaskComponent
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.tactical_objective import _walk_to
from src.strategy.destination_suppression import (
    reaffirm_move_update,
    regroup_to_town_update,
)
from src.systems.strategic import StrategicIntelligenceSystem
from tests.helpers.judgement import clock

OLD = (14.0, 10.0)
NEW = (3.0, 3.0)
QUARRY = 2


def _holding(mode: MovementMode = MovementMode.PURSUE, *, reason: Optional[str] = None, items: bool = False) -> EntityState:
    builder = V2EntityBuilder(1).kind("hero").location(10.0, 10.0)
    if items:
        builder = builder.inventory(items=[ItemStack(item_id="wood", quantity=1)])
    body = builder.build()
    navigation = replace(body.navigation, target=OLD, movement_mode=mode, target_purpose=purpose_of(body, None, mode), target_gated=True)
    payload = {"target_position": OLD, "target_id": QUARRY}
    if reason:
        payload["reason"] = reason
    return replace(body, navigation=navigation, task=TaskComponent(work_kind="ENTITY_MOVE", payload=payload))


def _walk(body: EntityState, where: tuple = NEW) -> EntityUpdate:
    return _walk_to(body, where, purpose_of(body, None, MovementMode.WANDER))


def _ended(body: EntityState) -> bool:
    return body.task.work_kind == "ENTITY_ACT" and not body.task.payload


def _pin(body: EntityState) -> EntityUpdate:
    """The flight guard's and the low-HP reflex's hold on the subject's own tile: RETREAT mode, no task."""
    return EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=body.navigation.position, movement_mode_set=MovementMode.RETREAT,
                                                                 target_purpose_set=ungated_purpose(body, MovementMode.RETREAT), target_gated_set=False))


def test_a_walk_written_over_a_held_pursuit_ends_it_and_the_new_walk_stands() -> None:
    """An objective walk over a held pursuit ends it and keeps its own target."""
    body = _holding()
    after = ApplyPath._apply_entity_update(body, _walk(body))
    assert _ended(after)
    assert after.navigation.target == NEW and after.navigation.movement_mode == MovementMode.WANDER


def test_the_town_regroup_merged_over_the_same_ticks_re_emission_ends_it() -> None:
    """The town walk merged with the same tick's re-emission still ends the held move."""
    body = _holding()
    emitted = reaffirm_move_update(body, OLD, 5)
    update = regroup_to_town_update(1, emitted, NEW, purpose_of(body, None, MovementMode.REGROUP))
    after = ApplyPath._apply_entity_update(body, update)
    assert _ended(after)
    assert after.navigation.target == NEW and after.navigation.movement_mode == MovementMode.REGROUP


def test_a_retreat_pin_on_the_own_tile_ends_a_held_pursuit() -> None:
    """The pin changes the mode, so the pursuit does not walk on under it."""
    body = _holding()
    after = ApplyPath._apply_entity_update(body, _pin(body))
    assert _ended(after)
    assert after.navigation.target == body.navigation.position and after.navigation.movement_mode == MovementMode.RETREAT


@pytest.mark.parametrize("name,mode,update", [
    ("re-emission", MovementMode.PURSUE, lambda b: reaffirm_move_update(b, OLD, 5)),
    ("no navigation", MovementMode.PURSUE, lambda b: EntityUpdate(entity_id=1, readiness_delta=1.0)),
    ("same mode walk", MovementMode.WANDER, _walk),
    ("new move with its task", MovementMode.PURSUE, lambda b: EntityUpdate(
        entity_id=1, navigation=NavigationUpdate(target_set=NEW, movement_mode_set=MovementMode.INTERCEPT),
        task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": NEW, "target_id": QUARRY}))),
])
def test_the_moves_own_refreshes_keep_the_task(name: str, mode: MovementMode, update: Callable[[EntityState], EntityUpdate]) -> None:
    """A refresh, a same-mode walk or a new move with its task leaves a move held."""
    body = _holding(mode)
    after = ApplyPath._apply_entity_update(body, update(body))
    assert after.task.work_kind == "ENTITY_MOVE", name


def test_a_task_update_that_only_carries_the_approach_memory_still_ends_the_move_and_drops_the_memory() -> None:
    """A task update with no work kind or payload does not protect the move."""
    body = _holding()
    memory = ApproachMemory(QUARRY, 4, OLD, body.navigation.position)
    after = ApplyPath._apply_entity_update(body, replace(_walk(body), task=TaskUpdate(approach_set=memory)))
    assert _ended(after) and after.task.approach is None


@pytest.mark.parametrize("task", [TaskComponent(work_kind="ENTITY_ACT", payload={}), TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": QUARRY})])
def test_a_body_with_no_held_move_is_untouched(task: TaskComponent) -> None:
    """The rule reads only held moves."""
    body = replace(_holding(), task=task)
    after = ApplyPath._apply_entity_update(body, _walk(body))
    assert after.task == task


def _pass(body: EntityState, update: StateUpdate, *, slow: bool) -> Optional[EntityUpdate]:
    state = AuthoritativeState(tick=5, seed=1, entities={1: body}, town_center=(50.0, 50.0))
    every = 1 if slow else 1000
    result = StrategicIntelligenceSystem.fused_strategic_pass(state, update, cadence=SystemCadence(strategic_intelligence=every, concern_evaluation=every))
    return result.entity_updates.get(1)


def _regroups(update: Optional[EntityUpdate]) -> bool:
    return update is not None and update.navigation is not None and update.navigation.movement_mode_set == MovementMode.REGROUP


@pytest.mark.parametrize("slow", [False, True])
def test_a_held_move_keeps_both_town_fallbacks_quiet_and_an_idle_body_still_walks_home(slow: bool) -> None:
    """Fast and slow town fallbacks both yield to a held move."""
    held = _holding(items=True)
    assert not _regroups(_pass(held, StateUpdate(), slow=slow))
    idle = replace(held, task=TaskComponent(work_kind="ENTITY_ACT", payload={}))
    assert _regroups(_pass(idle, StateUpdate(), slow=slow))


@pytest.mark.parametrize("slow", [False, True])
def test_the_fallback_follows_the_task_the_tick_is_about_to_apply(slow: bool) -> None:
    """A move this tick ends frees the direction; a move this tick starts takes it."""
    held = _holding(items=True)
    end = MovementCandidateSelector.tracked_move_completion_update(held)
    ending = _pass(held, StateUpdate(entity_updates={1: end}), slow=slow)
    assert _regroups(ending)
    idle = replace(held, task=TaskComponent(work_kind="ENTITY_ACT", payload={}))
    start = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": NEW, "reason": "KEEP_WALKING"}))
    assert not _regroups(_pass(idle, StateUpdate(entity_updates={1: start}), slow=slow))


def test_no_apply_route_skips_the_rule() -> None:
    """``extract_patches`` turns an EntityUpdate into state only inside ``_apply_entity_update_to_dict``, where the rule sits."""
    root = Path(__file__).resolve().parents[3] / "src"
    callers = []
    for path in root.rglob("*.py"):
        for function in (n for n in ast.walk(ast.parse(path.read_text())) if isinstance(n, ast.FunctionDef)):
            calls = [n.func for n in ast.walk(function) if isinstance(n, ast.Call)]
            if any(getattr(c, "id", getattr(c, "attr", None)) == "extract_patches" for c in calls):
                callers.append((path.relative_to(root).as_posix(), function.name))
    assert callers == [("engine/apply.py", "_apply_entity_update_to_dict")]


@pytest.mark.parametrize("target", ["live", "dead", "inactive", "gone"])
def test_an_untracked_cover_move_ends_when_the_entity_it_names_is_dead_inactive_or_gone(target: str) -> None:
    """Divergence 2.273: a held move that names a lost entity ends, tracked or not."""
    body = _holding(MovementMode.REPOSITION, reason="SEEK_COVER")
    assert MovementCandidateSelector.tracked_move_kind(body) is None
    threat = V2EntityBuilder(QUARRY).kind("monster").location(20.0, 20.0).build()
    if target == "dead":
        threat = replace(threat, combat=replace(threat.combat, alive=False))
    if target == "inactive":
        threat = replace(threat, lifecycle=replace(threat.lifecycle, active=False))
    entities = {1: body} if target == "gone" else {1: body, QUARRY: threat}
    assert MovementCandidateSelector.move_ends_here(body, entities, context=clock()) is (target != "live")
