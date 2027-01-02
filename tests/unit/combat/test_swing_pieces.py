"""The parts the swing of a blow is built from (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): the `blow` row and its columns, the time between two blows, whom a body
fights, and the landing apart from the start."""
from __future__ import annotations

import dataclasses
import math

import pytest
from pydantic import ValidationError

from src.content.action_schema import ActionContentError, ActionRowDefinition
from src.content.actions import action_row, action_ticks, swing_length
from src.content.settings_schema import SkillDefinition
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.busy import foe_of, share_of
from src.core.state import AttributeComponent
from src.engine.blow_time import bar_rate, ticks_between_blows
from src.engine.combat import CombatResolutionSystem
from src.engine.engagement_hold import MIN_RECOVERY_SCALE, attack_interval
from src.engine.legality import LegalityServiceV2
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, FOE = 1, 2


def _me(**changes):
    return make_entity(ME, kind="human", pos=(0.0, 0.0), atk=20, attack_range=1, hp=100, max_hp=100,
                       properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"}, **{"readiness": 100.0, **changes})


def _foe(pos=(1.0, 0.0), **changes):
    return make_entity(FOE, kind="goblin", pos=pos, atk=5, def_stat=0, attack_range=1, hp=1000, max_hp=1000,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"}, **changes)


def _strike_row(**changes):
    row = {"id": "chop", "sort": "strike", "ticks": "from_bar", "share": 0.5, "stamina_per_tick": 0.0, "bar": "fills", "when_stopped": "lost", "paid": "at_start", **changes}
    return {k: v for k, v in row.items() if v is not None}


def test_the_blow_row_and_the_defaults_of_the_other_rows() -> None:
    blow = action_row("blow")
    assert (blow.sort, blow.ticks, blow.share, blow.bar, blow.stopped_by, blow.paid, blow.hit_share) == ("strike", "from_bar", 0.5, "fills", [], "at_start", None)
    for name in ("harvest_heavy", "harvest_light", "pick_up", "loot", "paid_shift"):
        row = action_row(name)
        gear = ["target_leaves", "own_choice"]  # no new plan stops a putting on
        assert (row.share, row.stopped_by, row.paid) == (None, gear if row.sort == "wear" else [*gear, "new_plan"], "at_end")


@pytest.mark.parametrize("changes", [
    {"share": 0.0}, {"share": 1.0}, {"share": None}, {"ticks": 5}, {"sort": "take"}, {"quicker_with": "agility"}, {"stopped_by": ["a_hit"]},
    {"paid": "later"}, {"paid": "at_end"},
])
def test_a_wrong_strike_row_is_refused(changes) -> None:
    ActionRowDefinition(**_strike_row())
    with pytest.raises(ValidationError):
        ActionRowDefinition(**_strike_row(**changes))


@pytest.mark.parametrize("share", [0.0, 1.0])
def test_a_skills_own_share_is_above_none_and_below_the_whole(share: float) -> None:
    row = {"id": "x", "display_name": "X", "description": "X", "effect": "blow", "category": "physical", "power": 1.0, "cost": 1, "cooldown": 1, "range": 1, "requires": []}
    assert SkillDefinition(**row).swing_share is None
    assert SkillDefinition(**row, swing_share=0.9).swing_share == 0.9
    with pytest.raises(ValidationError):
        SkillDefinition(**row, swing_share=share)


@pytest.mark.parametrize(("between", "own", "length"), [(11, None, 6), (6, None, 3), (1, None, 1), (21, None, 11), (11, 0.9, 10), (11, 0.01, 1)])
def test_the_swing_is_a_share_of_the_time_between_two_blows(between: int, own, length: int) -> None:
    assert swing_length("blow", between, own) == length


def test_each_length_is_asked_of_its_own_function() -> None:
    with pytest.raises(ActionContentError, match="from the bar"):
        action_ticks("blow", AttributeComponent())
    with pytest.raises(ActionContentError, match="does not take its length from the bar"):
        swing_length("loot", 11)
    assert share_of(5, 0.5) == 3  # halves up


def test_the_time_between_two_blows() -> None:
    assert ticks_between_blows(10.0) == attack_interval() == 11
    assert ticks_between_blows(0.0) == math.inf
    hungry = _me(hunger=100.0)
    assert bar_rate(hungry) == hungry.combat.readiness_speed * MIN_RECOVERY_SCALE < bar_rate(_me())
    assert ticks_between_blows(bar_rate(hungry)) == attack_interval(hungry.combat.readiness_speed, MIN_RECOVERY_SCALE)


def _with_task(body, target_id):
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": target_id}))


def _with_record(body, sort: TargetSort, number: int):
    return dataclasses.replace(body, action=ActionRecord(action="blow", target=ActionTarget(sort, number), since_tick=0, until_tick=5))


def test_whom_a_body_fights_is_the_record_first_then_the_task() -> None:
    assert foe_of(_me()) is None
    assert foe_of(_with_task(_me(), 7)) == 7
    assert foe_of(_with_record(_me(), TargetSort.BODY, FOE)) == FOE
    assert foe_of(_with_record(_with_task(_me(), 7), TargetSort.BODY, FOE)) == FOE
    assert foe_of(_with_record(_with_task(_me(), 7), TargetSort.NODE, 3)) == 7  # work at a thing names no body


def test_a_blow_lands_out_of_reach_with_an_empty_bar_where_none_may_start() -> None:
    me, foe = _me(readiness=0.0), _foe(pos=(9.0, 0.0))
    state = make_state(entities=[me, foe])
    assert not LegalityServiceV2.verify_attack_legality(me, foe, state)[0]
    assert LegalityServiceV2.verify_blow_landing(foe)[0]
    hit = CombatResolutionSystem.land_blow(me, foe, state)
    assert hit.outcome_kind == "SURVIVE" and hit.damage_taken > 0


def test_a_landing_blow_in_reach_is_the_blow_of_today() -> None:
    me, foe = _me(), _foe()
    state = make_state(entities=[me, foe])
    assert CombatResolutionSystem.land_blow(me, foe, state) == CombatResolutionSystem.resolve_attack(me, foe, state)
    assert CombatResolutionSystem.land_blow(me, foe, state, skill_atk=30.0) == CombatResolutionSystem.resolve_skill_usage(me, foe, state, 30.0)


def _dead(body):
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, alive=False, hp=0))


def _indoors(body):
    return dataclasses.replace(body, navigation=dataclasses.replace(body.navigation, lodged_in=1))


def _own_side(body):
    return dataclasses.replace(body, identity=dataclasses.replace(body.identity, properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"}))


def test_a_blow_under_way_asks_no_permission_again() -> None:
    me, foe = _me(), _own_side(_foe())
    state = make_state(entities=[me, foe])
    assert not LegalityServiceV2.verify_attack_legality(me, foe, state)[0]
    assert CombatResolutionSystem.land_blow(me, foe, state).damage_taken > 0


@pytest.mark.parametrize(("change", "reason"), [(_dead, "TARGET_INCAPACITATED"), (_indoors, "TARGET_INCAPACITATED")], ids=["dead", "inside"])
def test_a_blow_on_a_target_that_may_not_be_hit_lands_on_nobody(change, reason: str) -> None:
    me, foe = _me(), change(_foe())
    hit = CombatResolutionSystem.land_blow(me, foe, make_state(entities=[me, foe]))
    assert (hit.outcome_kind, hit.damage_taken, hit.failure_reason.value) == ("REJECTED", 0, reason)
