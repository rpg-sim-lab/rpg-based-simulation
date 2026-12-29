"""TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP, through the real kernel: there is no free blow, and every flight that ends well is noted.

Pairs of compiled bodies with their own kinds' values, placed in the CONFLICT-04 arena: a wolf beside a human, and an orc beside a goblin. Only health
is raised, so the body that leaves outlives the chase, and the arena's harmful ground is made harmless (it hurts a human and not a goblin). No decision lands on either body (the tactical pass is stood in by a no-op), so only the movement
phase walking a stored target moves them and only the staged swing strikes.

- Leaving: the one that walks away from an adjacent enemy with a full bar loses no health by the step.
- Chase: the pursuer follows the one that walks a few tiles and stops, stands beside it and swings at a full bar; no blow comes before the bar is full again. Its reason to strike is taken as given: it would lapse on the
  way (21 ticks after the last hit), and it is not under test; the bar, the reach and the blow are the real ones.
- Getting away (the real brain): one body gets away from one enemy and later from another, and each ending gives its memory and its ESCAPED event.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

import src.observability.event_shapers as shapers
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.state import TaskComponent
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.legality import LegalityServiceV2
from src.engine.tactical import TacticalDecisionSystem
from src.observability.config import ObservabilityMode
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario
from tests.helpers.staging import pick_body

ARENA = "mechanic_scenario_combat_judgement_withdrawal"
LEAVER, PURSUER = 2, 1
START, BESIDE = (1.0, 2.0), (1.0, 1.0)
FAR, NEAR = (1.0, 40.0), (1.0, 6.0)
PAIRS = [pytest.param(("frontier_living_world", "human", "wolf"), id="wolf-after-human"), pytest.param((ARENA, "goblin", "orc"), id="orc-after-goblin")]


@lru_cache(maxsize=None)
def _compiled(world_id: str):
    return empty_inventories(compile_world(world_id))


def _placed(world_id: str, species: str, entity_id: int, pos, region_id: str):
    """The compiled body of ``species`` in ``world_id``, as ``entity_id`` on ``pos`` of the arena."""
    world = _compiled(world_id)
    body = world.entities[pick_body(world, species=species)]
    return replace(body, id=entity_id, task=TaskComponent(work_kind="ENTITY_ACT", payload={}),
                   navigation=replace(body.navigation, position=pos, target=None, region_id=region_id, movement_mode=MovementMode.PURSUE),
                   combat=replace(body.combat, hp=5000, max_hp=5000, readiness=100.0))


def _arena(bodies, *, engagement: str):
    state = _compiled(ARENA)
    (region_id, region), = state.regions.items()
    state = replace(state, regions={region_id: replace(region, bounds=(0, 0, 3, 60), hazard_level=0.0)}, _regions_global_bounds=None,
                    entities={eid: _placed(world_id, species, eid, pos, region_id) for eid, (world_id, species, pos) in bodies.items()})
    object.__setattr__(state, "feature_flags", {**(state.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": engagement})
    return state


def _pair(pair, *, leaver_target):
    world_id, leaver, pursuer = pair
    state = _arena({LEAVER: (world_id, leaver, START), PURSUER: (world_id, pursuer, BESIDE)}, engagement="OFF")
    body = state.entities[LEAVER]
    just_hit = replace(body.combat, last_attacker_id=PURSUER, last_hit_tick=state.tick, last_hit_damage=1, last_hit_attackers=(PURSUER,), last_hit_damages=(1,))
    state = replace(state, entities={**state.entities, LEAVER: replace(body, combat=just_hit, navigation=replace(body.navigation, target=leaver_target))})
    assert LegalityServiceV2.get_engaged_hostiles(state.entities[LEAVER], state) == [PURSUER], "setup: the pair is not hostile and engaged"
    assert LegalityServiceV2.verify_attack_legality(state.entities[PURSUER], state.entities[LEAVER], state)[0], "setup: the pursuer may not strike at all"
    return state


@pytest.fixture
def no_decisions(monkeypatch):
    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(lambda st, entity, *a, **kw: EntityUpdate(entity_id=entity.id)))
    monkeypatch.setattr(MovementCandidateSelector, "engaged_adjacent_hostile", staticmethod(lambda *a, **k: False))  # the hold of a tile, not under test


def _row(state):
    leaver, pursuer = state.entities[LEAVER], state.entities[PURSUER]
    return tuple(leaver.navigation.position), leaver.combat.hp, pursuer.combat.readiness


@pytest.mark.parametrize("pair", PAIRS)
def test_a_step_away_from_an_adjacent_enemy_costs_no_health(no_decisions, pair):
    run = run_scenario(_pair(pair, leaver_target=FAR), ticks=12, observe=_row, trace=_row)
    assert run.observed[0] != START, "setup: the body did not leave"
    assert {hp for _, hp, _ in run.trace} == {5000}, "the step itself cost health"


@pytest.mark.parametrize("pair", PAIRS)
def test_a_chase_gives_at_most_one_blow_per_filled_bar(monkeypatch, no_decisions, pair):
    def chase(st, entity, *a, **kw):
        if entity.id != PURSUER:
            return EntityUpdate(entity_id=entity.id)
        leaver = st.entities[LEAVER]
        if abs(leaver.navigation.position[1] - entity.navigation.position[1]) <= 1:  # beside it the brain stands and keeps its blow ready
            waiting = {} if entity.combat.readiness >= 100.0 else {"reason": "HOLD_BETWEEN_BLOWS"}
            return EntityUpdate(entity_id=PURSUER, navigation=NavigationUpdate(target_clear=True),
                                task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": LEAVER, **waiting}))
        return EntityUpdate(entity_id=PURSUER, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_id": LEAVER}),
                            navigation=NavigationUpdate(target_set=leaver.navigation.position, movement_mode_set=MovementMode.PURSUE))

    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(chase))
    monkeypatch.setattr("src.engine.legality.attack_allowed", lambda *a, **k: True)
    state = _pair(pair, leaver_target=NEAR)
    speed = state.entities[PURSUER].combat.readiness_speed
    ticks = int(400 // speed) + 60  # the pursuer takes one step per turn, so the chase lasts about 50 ticks; then time for several refills of its bar
    run = run_scenario(state, ticks=ticks, observe=_row, trace=_row)
    hps = [5000] + [hp for _, hp, _ in run.trace]
    blows = [tick for tick, (before, after) in enumerate(zip(hps, hps[1:]), start=1) if after < before]
    assert run.observed[0] != START, "setup: the body did not leave"
    assert len(blows) >= 2, f"control: the pursuer struck at {blows} in {ticks} ticks"
    assert all(later - earlier >= 100 / speed for earlier, later in zip(blows, blows[1:])), f"blows at {blows}: one came before the bar was full again"


ME, FIRST, SECOND = 1, 2, 3


def _fleeing_from(state, foe_id: int):
    """``state`` with the body holding flight from ``foe_id``, which stands too far to be perceived."""
    me = state.entities[ME]
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (foe_id,)), state.tick)
    return replace(state, entities={**state.entities, ME: replace(me, task=replace(me.task, held_intent=held))})


def _escapes(state):
    """Run the real brain and give the ESCAPED endings of the body and the final state."""
    built = []
    real = shapers.run_shadow_shapers

    def keep(*args):
        events = real(*args[:3], ObservabilityMode.NORMAL)
        built.extend(events)
        return events

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(shapers, "run_shadow_shapers", keep)
        run = run_scenario(state, ticks=10, observe=lambda s: None)
    ended = [e.payload["evaded_ids"] for e in built
             if e.event_type == "combat_engagement_ended" and e.entity_id == ME and e.payload["outcome"] == "ESCAPED"]
    return ended, run.final_state


def test_a_body_that_gets_away_twice_is_remembered_and_recorded_twice():
    state = _arena({ME: ("frontier_living_world", "human", START), FIRST: ("frontier_living_world", "goblin", (1.0, 50.0)),
                    SECOND: ("frontier_living_world", "wolf", (2.0, 55.0))}, engagement="ON")

    first, after = _escapes(_fleeing_from(state, FIRST))
    second, final = _escapes(_fleeing_from(after, SECOND))

    assert first == [[FIRST]] and second == [[SECOND]]
    stats = final.entities[ME].cognition.memory.combat.opponent_stats
    assert stats[f"entity.{FIRST}"].outcomes[-1] == "FLED" and stats[f"entity.{SECOND}"].outcomes[-1] == "FLED"
