"""Owner decision 32 ("notice and decide"): an unengaged perceived hostile coming adjacent prompts a fresh decision.

The scheduler wakes the brain of an entity beside such a hostile every ADJACENCY_WAKE_COOLDOWN (2) ticks ahead of its cadence. What it decides is the
scored comparison's (the posture-verdict branch is gone); the walk and flight reasons the decision may have left held keep their movement rules.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.navigation_purpose import TargetPurpose
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.cadence import SystemCadence
from src.engine.policy import GovernorPolicy
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.candidate_selector import MovementCandidateSelector as MCS
from src.engine.scheduler import ADJACENCY_WAKE_COOLDOWN, DeterministicScheduler
from tests.helpers.judgement import clock

GOAL = (40.0, 40.0)


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _fighter(eid, pos, faction):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (V2EntityBuilder(eid).kind("hero" if role == EntityRole.HERO else "monster").location(*pos)
            .identity(role=role, faction=faction).combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True)
            .lifecycle(active=True).build())


def _walker(target=GOAL, task=None):
    e = _fighter(1, (10.0, 10.0), Faction.HERO_GUILD)
    return replace(e, navigation=replace(e.navigation, target=target, movement_mode=MovementMode.PURSUE, target_purpose=TargetPurpose("none", "PURSUE")),
                   task=task or TaskComponent(work_kind="ENTITY_ACT", payload={}))


def _hostile(pos=(10.0, 11.0), targets_walker=False, closing=True):
    """PERC-02b (divergence 2.211): the pair is engaged by what is observable. ``targets_walker`` gives the hostile the attack task naming the walker AND (``closing``) the step that just brought
    it onto the walker (its previous tile one further away); ``closing=False`` is the still targeter, whose task alone engages nothing."""
    m = _fighter(2, pos, Faction.MONSTER_HORDE)
    m = replace(m, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1} if targets_walker else {}))
    if targets_walker and closing:
        m = replace(m, navigation=replace(m.navigation, last_position=(pos[0], pos[1] + 1.0), last_moved_tick=0))  # the step was made at tick 0: recent at the brain ticks 1-4 read below (closing is an act only while recent)
    return m


def _ents(walker, hostile):
    return {1: walker, 2: hostile}


def test_the_predicate_is_true_for_an_adjacent_unengaged_perceived_hostile_only():
    w = _walker()
    assert MCS.unengaged_adjacent_hostile(w, _ents(w, _hostile()), context=clock()) is True
    assert MCS.unengaged_adjacent_hostile(w, _ents(w, _hostile(targets_walker=True)), context=clock(False, 1)) is False  # engaged: CONFLICT-04's case (it came up beside the walker); read at tick 1, the step made at tick 0
    assert MCS.unengaged_adjacent_hostile(w, _ents(w, _hostile(targets_walker=True, closing=False)), context=clock()) is True  # names the walker but neither closed nor hit: unengaged (2.211)
    assert MCS.unengaged_adjacent_hostile(w, _ents(w, _hostile(pos=(11.0, 11.0))), context=clock()) is False      # diagonal
    assert MCS.unengaged_adjacent_hostile(w, _ents(w, _hostile(pos=(10.0, 14.0))), context=clock()) is False      # far


def _brain_items(walker, hostile, tick):
    # world_time 1200 is a day tick: ticks 0-599 are NIGHT under the night helper (divergence 2.209), and a day-eyed fixture body does not see a medium-visibility hostile at night (PERC-02).
    state = AuthoritativeState(tick=tick, seed=1, entities=_ents(walker, hostile), world_time=1200)
    items, _dropped = DeterministicScheduler().select_work(state, GovernorPolicy(system_cadence=SystemCadence(strategic_intelligence=10)))
    return [i for i in items if i.owner_id == 1 and i.work_kind == "ENTITY_BRAIN"]


def test_the_scheduler_wakes_the_brain_of_an_entity_beside_an_unengaged_hostile_within_the_cooldown():
    woken_ticks = [t for t in range(1, 1 + 2 * ADJACENCY_WAKE_COOLDOWN) if _brain_items(_walker(), _hostile(), t)]
    assert len(woken_ticks) == 2 and woken_ticks[1] - woken_ticks[0] == ADJACENCY_WAKE_COOLDOWN
    far = [t for t in range(1, 1 + 2 * ADJACENCY_WAKE_COOLDOWN) if _brain_items(_walker(), _hostile(pos=(10.0, 14.0)), t)]
    assert far == []  # without the hostile it waits for its cadence (tick 10 + id parity not in this window)


def test_a_held_move_is_woken_but_an_action_holder_and_an_engaged_pair_are_not():
    held = _walker(task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": GOAL, "reason": "REGROUP"}))
    assert any(_brain_items(held, _hostile(), t) for t in (1, 2))
    attacking = _walker(task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 9}))
    assert not any(_brain_items(attacking, _hostile(), t) for t in (1, 2, 3, 4))
    assert not any(_brain_items(_walker(), _hostile(targets_walker=True), t) for t in (1, 2, 3, 4))


def test_a_held_avoid_step_is_a_decided_flight():
    held = _walker(task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": GOAL, "reason": "AVOID_HOSTILE"}))
    assert MCS.is_decided_flight(held) is True


def test_a_keep_walking_move_ends_on_arrival_and_not_before():
    arrived = _walker(task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (10.0, 10.0), "reason": "KEEP_WALKING"}))
    en_route = _walker(task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": GOAL, "reason": "KEEP_WALKING"}))
    assert MCS.move_ends_here(arrived, {1: arrived}, context=clock()) is True
    assert MCS.move_ends_here(en_route, {1: en_route}, context=clock()) is False
