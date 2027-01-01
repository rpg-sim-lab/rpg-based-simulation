"""The end of a swing (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): the body decides at once, a swing on nobody is told with its reason, the hold covers the spread of the
shares, and of two blows with exactly equal leftover a seeded draw says which goes first."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.core.enums import Faction
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import check_schema, dump_with_schema, load_payload
from src.engine.domain.combat_actions import CombatActions
from src.engine.engagement_hold import (
    EngagementHoldError,
    engagement_hold_ticks,
    longest_default_attack_interval,
    swing_spread,
)
from src.engine.interruption import swing_is_over
from src.engine.observed_acts import attacking_me
from src.engine.pipeline_phases.actions import (
    ActionRoutingPhase,
    blows_by_readiness,
)
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.observability.shapers.combat import CombatShaper
from tests.helpers.entities import make_entity, make_state
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, FOE = 1, 2
TICK = 7


def _me():
    return make_entity(ME, kind="human", pos=(0.0, 0.0), atk=20, attack_range=1, hp=100, max_hp=100, readiness=100.0,
                       properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})


def _foe(hp=1000):
    return make_entity(FOE, kind="goblin", pos=(1.0, 0.0), atk=5, def_stat=0, attack_range=1, hp=hp, max_hp=1000,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})


def _mid_swing(foe):
    me = _me()
    state = make_state(entities=[me, foe], tick=TICK, world_time=1200)
    started = CombatActions.execute_attack(me, {"target_id": foe.id}, TICK, None, state)[ME]
    return dataclasses.replace(me, action=started.action.set_record)


def _tick_of(entities, tick):
    """The state, and what the blow part and then the action step make of it."""
    state = make_state(entities=entities, tick=tick, world_time=1200)
    return state, BodyActionPhase.run(state, ActionRoutingPhase.route(state, StateUpdate()))


def _lost(entities, tick):
    state, update = _tick_of(entities, tick)
    return [event.payload["reason"] for event in CombatShaper().shape(state, update, tick) if event.event_type == "swing_lost"]


def _with(body, part, **changes):
    return dataclasses.replace(body, **{part: dataclasses.replace(getattr(body, part), **changes)})


def _dead(body):
    return _with(body, "combat", alive=False, hp=0)


@pytest.mark.parametrize("reason", ["striker_dead", "striker_collapsed", "target_dead", "target_inside", "target_gone"])
def test_a_swing_on_nobody_is_told_with_its_reason(reason: str) -> None:
    me, foe = _mid_swing(_foe()), _foe()
    entities = {
        "striker_dead": [_dead(me), foe],
        "striker_collapsed": [_with(me, "biological", sleep_debt=1000.0), foe],
        "target_dead": [me, _dead(foe)],
        "target_inside": [me, _with(foe, "navigation", lodged_in=5)],
        "target_gone": [me],
    }[reason]
    assert _lost(entities, me.action.until_tick) == [reason]


def test_a_target_the_striker_may_no_longer_attack_is_hit_and_nothing_is_told() -> None:
    me = _mid_swing(_foe())
    ally = make_entity(FOE, kind="human", pos=(1.0, 0.0), hp=100, max_hp=100, properties={"faction_id": "town_council", "archetype_id": "village_worker"})
    assert _lost([me, ally], me.action.until_tick) == []
    assert _tick_of([me, ally], me.action.until_tick)[1].entity_updates[FOE].combat.damage_taken > 0


def test_a_swing_that_lands_or_still_runs_tells_no_loss() -> None:
    me = _mid_swing(_foe())
    assert _lost([me, _foe()], me.action.until_tick) == []
    assert _lost([me, _foe()], me.action.until_tick - 1) == []


@pytest.mark.parametrize("landed", [True, False])
def test_after_a_swing_the_body_is_left_to_decide_at_once(landed: bool) -> None:
    me = _mid_swing(_foe())
    foe = _foe() if landed else _dead(_foe())
    task = _tick_of([me, foe], me.action.until_tick)[1].entity_updates[ME].task
    assert (task.payload_set["action"], task.payload_set["outcome"]) == ("ATTACK", "SUCCESS" if landed else "FAILURE")
    assert swing_is_over(_with(me, "task", work_kind="ENTITY_ACT", payload=task.payload_set))


def test_a_striker_hit_in_the_middle_of_its_swing_weighs_that_hit_when_it_decides_after_it() -> None:
    me = _mid_swing(_foe())
    foe = dataclasses.replace(_foe(), combat=dataclasses.replace(_foe().combat, readiness=100.0))
    middle = make_state(entities=[me, foe], tick=TICK + 1, world_time=1200)
    assert TICK + 1 < me.action.until_tick and not attacking_me(foe, me, TICK + 1)
    with one_tick_swings():  # the foe's blow is a real one, landed at once
        hit = CombatActions.execute_attack(foe, {"target_id": ME}, TICK + 1, None, middle)[ME]
    me = ApplyPath._apply_entity_update(me, hit)
    assert me.action is not None and FOE in me.combat.last_hit_attackers, "the hit breaks nothing off"

    state, update = _tick_of([me, foe], me.action.until_tick)
    after = ApplyPath._apply_entity_update(me, update.entity_updates[ME])

    assert after.action is None and swing_is_over(after)
    assert attacking_me(foe, after, state.tick + 1)


def test_a_swing_saved_and_loaded_in_its_middle_lands_the_same_blow_on_the_same_tick() -> None:
    me = _mid_swing(_foe())
    saved = make_state(entities=[me, _foe()], tick=TICK + 1, world_time=1200)
    payload, schema = dump_with_schema(saved)
    check_schema(schema)
    loaded = fill_missing_fields(load_payload(payload, schema))
    assert loaded.entities[ME].action == me.action

    def landing(state, tick):
        update = ActionRoutingPhase.route(dataclasses.replace(state, tick=tick), StateUpdate())
        return update.entity_updates[FOE].combat if FOE in update.entity_updates else None

    for tick in range(TICK + 1, me.action.until_tick):
        assert landing(loaded, tick) is None and landing(saved, tick) is None
    unbroken, resumed = landing(saved, me.action.until_tick), landing(loaded, me.action.until_tick)
    assert unbroken.damage_taken > 0 and resumed == unbroken


def test_a_swing_under_way_or_one_that_kills_leaves_no_such_task() -> None:
    me = _mid_swing(_foe())
    early = _tick_of([me, _foe()], me.action.until_tick - 1)[1].entity_updates.get(ME)
    assert early is None or early.task is None
    killed = _tick_of([me, _foe(hp=1)], me.action.until_tick)[1].entity_updates[ME].task
    assert killed is None or not killed.payload_set


def test_the_hold_covers_the_spread_of_the_swing_shares(monkeypatch: pytest.MonkeyPatch) -> None:
    interval = longest_default_attack_interval()
    assert swing_spread(interval) == 0 and engagement_hold_ticks() >= interval
    skills = warmed_catalog().skills
    monkeypatch.setitem(skills, "power_strike", skills["power_strike"].model_copy(update={"swing_share": 0.9}))
    assert swing_spread(interval) > 0
    with pytest.raises(EngagementHoldError, match="swing shares"):
        engagement_hold_ticks()


def _blows(tick, seed, readiness=(100.0, 100.0)):
    bodies = {eid: make_entity(eid, faction=Faction.HERO_GUILD, readiness=bar) for eid, bar in zip((ME, FOE), readiness)}
    actors = [(eid, EntityUpdate(entity_id=eid, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": ME + FOE - eid}))) for eid in bodies]
    return [eid for eid, _ in blows_by_readiness(actors, bodies, 100.0, tick, seed)]


def test_equal_leftovers_are_parted_by_a_draw_that_the_seed_repeats() -> None:
    orders = [_blows(tick, 42) for tick in range(40)]
    assert [ME, FOE] in orders and [FOE, ME] in orders
    assert orders == [_blows(tick, 42) for tick in range(40)]
    assert orders != [_blows(tick, 43) for tick in range(40)]


def test_a_fuller_bar_still_goes_first_whatever_is_drawn() -> None:
    assert {tuple(_blows(tick, 42, readiness=(100.0, 104.0))) for tick in range(40)} == {(FOE, ME)}
