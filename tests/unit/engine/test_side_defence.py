"""Who a body stands up for, and what knowing an attacker of that side permits (CONFLICT-03, Bible ch04 section 14)."""
import dataclasses

import pytest

import src.core.registries  # noqa: F401
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.engine.appraisal import Relation
from src.engine.hostility import attack_allowed, relation
from src.engine.side_defence import attacked_my_side, on_own_side
from tests.helpers.entities import make_entity, make_state

HOLDER, OTHER, VICTIM = 1, 2, 3
WOLF, SPIDER = ("wolf", "wild_beast_pack"), ("spider", "wild_beast_pack")
TOWN, MERCHANT, BANDIT = ("human", "town_council"), ("human", "merchant_league"), ("human", "bandit_company")
WARDEN, DWARF, SWAMP = ("human", "forest_wardens"), ("dwarf", "dwarven_mine_clan"), ("human", "swamp_tribe")


def _body(body_id, who, x=0.0, **combat):
    kind, faction = who
    return make_entity(body_id, kind=kind, pos=(x, 0.0), properties={"faction_id": faction}, **{"hp": 100, "max_hp": 100, "atk": 10, "def_stat": 0, **combat})


def _knowing(body, source_id=OTHER):
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=(5.0, 0.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=source_id)
    memory = dataclasses.replace(body.cognition.memory, dangers=(report,))
    return dataclasses.replace(body, cognition=dataclasses.replace(body.cognition, memory=memory))


def _state(*bodies):
    return make_state(entities=bodies, tick=100, world_time=1200)


@pytest.mark.parametrize("holder, victim, expected", [
    (TOWN, TOWN, True), (TOWN, MERCHANT, True), (TOWN, BANDIT, False),
    (TOWN, WARDEN, True), (TOWN, DWARF, False),                         # a trusted faction; no relationship row
    (SWAMP, WOLF, False), (WOLF, SWAMP, False),                         # at peace, but a wild creature is on nobody else's side
    (WOLF, WOLF, True), (WOLF, SPIDER, False), (SPIDER, SPIDER, True),  # its own kind, not its whole faction
])
def test_whom_a_body_stands_up_for(holder, victim, expected):
    assert on_own_side(_body(HOLDER, holder), _body(VICTIM, victim)) is expected


@pytest.mark.parametrize("holder, other, victim, expected", [
    (TOWN, WOLF, TOWN, True), (TOWN, WOLF, MERCHANT, True), (SWAMP, WOLF, SWAMP, True), (WOLF, TOWN, WOLF, True), (WOLF, SPIDER, WOLF, True),
    (TOWN, WOLF, BANDIT, False), (TOWN, WOLF, SPIDER, False), (WOLF, WOLF, WOLF, False), (WOLF, WOLF, SPIDER, False),
    (TOWN, BANDIT, TOWN, False),                                        # between people the factions decide
])
def test_who_counts_as_an_attacker_of_my_side(holder, other, victim, expected):
    bodies = {OTHER: _body(OTHER, other), VICTIM: _body(VICTIM, victim)}
    assert attacked_my_side(_knowing(_body(HOLDER, holder)), bodies[OTHER], bodies) is expected
    assert not attacked_my_side(_body(HOLDER, holder), bodies[OTHER], bodies)
    assert not attacked_my_side(_knowing(_body(HOLDER, holder), source_id=None), bodies[OTHER], bodies)
    assert not attacked_my_side(_knowing(_body(HOLDER, holder)), bodies[OTHER], {OTHER: bodies[OTHER]})  # the victim is gone


@pytest.mark.parametrize("holder_kind, other_kind", [(TOWN, WOLF), (WOLF, TOWN)])
def test_a_body_that_cannot_win_has_permission_and_no_target(holder_kind, other_kind):
    def pair(**combat):
        holder, other = _knowing(_body(HOLDER, holder_kind, 0.0, **combat)), _body(OTHER, other_kind, 3.0)
        state = _state(holder, other, _body(VICTIM, holder_kind, 5.0))
        return relation(holder, other, state=state), relation(other, holder, state=state), attack_allowed(holder, other, False, state=state), attack_allowed(other, holder, False, state=state)

    strong, back, *permitted = pair(hp=400, max_hp=400, atk=80, def_stat=15)
    assert strong is Relation.SIDE_ATTACKER and back is not Relation.SIDE_ATTACKER and permitted == [True, True]
    weak, back, *permitted = pair(hp=20, max_hp=100, atk=1)
    assert Relation.SIDE_ATTACKER not in (weak, back) and permitted == [True, True]


def test_without_a_report_or_out_of_sight_there_is_no_permission():
    for holder, x in ((_body(HOLDER, TOWN), 3.0), (_knowing(_body(HOLDER, TOWN)), 60.0)):
        other = _body(OTHER, WOLF, x)
        assert not attack_allowed(holder, other, False, state=_state(holder, other, _body(VICTIM, TOWN, 5.0)))
