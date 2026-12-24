"""Who a body stands up for, and what knowing an attacker of that side permits (CONFLICT-03, Bible ch04 section 14)."""
import dataclasses

import pytest

import src.core.registries  # noqa: F401
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.engine import danger_reports as dr
from src.engine.appraisal import Relation
from src.engine.hostility import attack_allowed, is_feeding_kill, relation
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


def _guard_at_the_place(who, victim_kind, attacker_x):
    """A guard standing where a wolf was reported to attack ``victim_kind``, the wolf ``attacker_x`` tiles along, and the world of the three."""
    guard = _knowing(make_entity(HOLDER, kind=who[0], pos=(5.0, 0.0), properties={"faction_id": who[1], "archetype_id": "frontier_guard"}, hp=400, max_hp=400, atk=80, def_stat=15))
    return guard, _state(guard, _body(OTHER, WOLF, attacker_x), _body(VICTIM, victim_kind, 5.0))


@pytest.mark.parametrize("who", [TOWN, SWAMP])
def test_a_guard_answers_a_report_about_its_own_side_even_when_at_peace_with_the_attacker(who):
    guard, state = _guard_at_the_place(who, who, 7.0)
    assert [answer.report.source_id for answer in dr.reported_dangers(guard, state)] == [OTHER]
    guard, state = _guard_at_the_place(who, SPIDER, 7.0)
    assert dr.reported_dangers(guard, state) == ()  # control: the wolf hurt nobody of its side


def test_a_report_stays_at_its_place_while_the_attacker_the_faction_is_at_peace_with_is_in_view():
    settings = dr.danger_settings()

    def end(victim_kind, attacker_x):
        guard, state = _guard_at_the_place(SWAMP, victim_kind, attacker_x)
        return dr._end_cause(dataclasses.replace(state, tick=5), guard, guard.cognition.memory.dangers[0], settings)

    assert end(SWAMP, 7.0) is None
    assert end(SWAMP, 60.0) == end(SPIDER, 7.0) == "place_reached_empty"  # out of view, or no reason to fight it


def test_a_kill_for_ones_own_side_is_not_a_feeding_kill():
    guard, state = _guard_at_the_place(TOWN, TOWN, 7.0)
    assert relation(guard, state.entities[OTHER], state=state) is Relation.SIDE_ATTACKER
    assert not is_feeding_kill(state, HOLDER, state.entities[OTHER])
