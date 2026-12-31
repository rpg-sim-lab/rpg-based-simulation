"""A blow may only graze: the keyed draw, who is never grazed, the damage that is left, and what estimates see."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.settings_schema import BlowSettingsError
from src.core.state import StatusEffectState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.combat import CombatResolutionSystem
from src.engine.graze import (
    PLAIN_BLOW,
    SKILL_BLOW,
    check_graze_conditions,
    grazes,
    luck_draw,
)
from src.engine.sleep_debt import collapse_update
from src.observability.config import ObservabilityMode
from src.observability.hit_events import hit_events
from src.observability.review_record import _fight_marks
from tests.helpers.changed_blow_data import BLOW_FILE, warm_changed_content
from tests.helpers.entities import make_entity, make_state
from tests.helpers.graze import with_graze_chance
from tests.unit.kernel.test_executor_context_parity import _packet

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, FOE = 1, 2


def _me(atk=20):
    return make_entity(ME, kind="human", pos=(0.0, 0.0), atk=atk, attack_range=1, readiness=100.0, hp=100, max_hp=100,
                       properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})


def _foe(chance=0.05, defence=0):
    return with_graze_chance(make_entity(FOE, kind="goblin", pos=(1.0, 0.0), atk=5, def_stat=defence, attack_range=1, hp=1000, max_hp=1000,
                                         properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"}), chance)


def _grazed(seed, chance, ticks=2000):
    me, foe = _me(), _foe(chance)
    return [tick for tick in range(ticks) if grazes(me, foe, seed, tick, PLAIN_BLOW)]


@pytest.mark.parametrize(("chance", "low", "high"), [(0.05, 70, 130), (0.15, 250, 350)])
def test_the_share_of_grazed_blows_follows_the_chance(chance, low, high):
    assert low <= len(_grazed(42, chance)) <= high


def test_the_same_seed_gives_the_same_grazes_and_another_seed_others():
    assert _grazed(42, 0.15) == _grazed(42, 0.15)
    assert _grazed(42, 0.15) != _grazed(9000, 0.15)


def _asleep(body):
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _collapsed(body):
    update: TaskUpdate = collapse_update(body).task
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind=update.work_kind_set, payload=update.payload_set))


def _holding(kind):
    def give(body):
        return dataclasses.replace(body, combat=dataclasses.replace(body.combat, status_effects=(StatusEffectState(kind=kind, source="test"),)))
    return give


@pytest.mark.parametrize("state", [_asleep, _collapsed, _holding("stunned"), _holding("frozen"), _holding("out_of_breath")],
                         ids=["asleep", "collapsed", "stunned", "frozen", "out_of_breath"])
def test_a_body_in_these_states_is_never_grazed(state):
    me, foe = _me(), state(_foe(1.0))

    assert not any(grazes(me, foe, 42, tick, PLAIN_BLOW) for tick in range(50))
    assert grazes(me, _foe(1.0), 42, 0, PLAIN_BLOW)


def test_an_unknown_condition_name_is_refused_at_load(monkeypatch, tmp_path):
    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update(never_grazed=["asleep", "dizzy"]))

    with pytest.raises(BlowSettingsError, match="dizzy"):
        check_graze_conditions()


@pytest.mark.parametrize(("attack", "defence", "share", "damage"), [
    (20.0, 0.0, 1.0, 19), (21.0, 0.0, 0.25, 5), (2.0, 0.0, 0.25, 1),
    (10.0, 1.75, 0.3, 2),  # 6.9 x 0.3 = 2.07: the share is taken before the rounding (6 x 0.3 would give 1)
])
def test_the_share_is_applied_before_the_one_rounding_and_the_least_of_one(attack, defence, share, damage):
    assert CombatResolutionSystem.damage_from(attack, defence, share) == damage


def test_two_blows_of_one_attacker_in_one_tick_are_two_draws():
    draws = {luck_draw((42, 7), ME, other, sort, 0) for other in (2, 3) for sort in (PLAIN_BLOW, SKILL_BLOW)}

    assert len(draws) == 4


def test_a_grazed_blow_does_a_quarter_and_is_remembered_at_its_full_size():
    me, foe = _me(), _foe(1.0)
    plain = CombatResolutionSystem.resolve_attack(me, _foe(0.0), make_state(entities=[me, _foe(0.0)], tick=100, seed=1, world_time=1200))
    grazed = CombatResolutionSystem.resolve_attack(me, foe, make_state(entities=[me, foe], tick=100, seed=1, world_time=1200))

    assert plain.damage_taken > 1
    assert grazed.damage_taken == max(1, int(20 * (20 / 21) * 0.25))
    assert grazed.hit_damage_set == plain.damage_taken


def test_a_worker_packet_grazes_the_same_blows_as_the_state_view():
    me, foe = _me(), _foe(0.5)
    results = []
    for seed in range(0, 20_000, 1000):  # seeds far apart: neighbouring ones share draws
        state = make_state(entities=[me, foe], tick=100, seed=seed, world_time=1200)
        in_process = CombatResolutionSystem.resolve_attack(me, foe, state.readonly_view())
        in_worker = CombatResolutionSystem.resolve_attack(me, foe, _packet(state))
        assert in_worker.fight_blows == in_process.fight_blows
        results.append(in_process.fight_blows[0].grazed)

    assert True in results and False in results


def test_a_graze_stands_on_the_damage_event_and_on_the_fight_mark():
    me, foe = _me(), _foe(1.0)
    state = make_state(entities=[me, foe], tick=100, seed=1, world_time=1200)
    blow = CombatResolutionSystem.resolve_attack(me, foe, state)
    update = StateUpdate(entity_updates={FOE: EntityUpdate(entity_id=FOE, combat=blow)})

    damage_event = hit_events(state, FOE, blow, 100, ObservabilityMode.DEBUG)[0]
    mark = _fight_marks(state, ApplyPath.apply_generation(state, update), update)[0]

    assert damage_event.payload["grazed"] == 1
    assert mark["grazed"] == 1
